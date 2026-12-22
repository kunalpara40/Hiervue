"""End-to-end API tests covering session isolation, text interview, report, and deletion."""

from unittest.mock import patch

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "groq_configured" in body


def test_session_validation_and_consistent_error_format(client: TestClient) -> None:
    resp = client.post("/api/v1/sessions", json={"candidate_name": "   ", "target_role": "Dev"})
    assert resp.status_code == 422
    assert "error" in resp.json()
    assert "code" in resp.json()["error"]
    assert "message" in resp.json()["error"]


def test_session_isolation_blocks_missing_or_wrong_token(client: TestClient) -> None:
    created = client.post(
        "/api/v1/sessions",
        json={"candidate_name": "Alice", "target_role": "Python Developer"},
    )
    assert created.status_code == 201
    sid = created.json()["id"]

    no_tok = client.get(f"/api/v1/sessions/{sid}")
    assert no_tok.status_code == 401
    assert no_tok.json()["error"]["code"] == "UNAUTHORIZED_SESSION"

    bad_tok = client.get(
        f"/api/v1/sessions/{sid}",
        headers={"X-Session-Token": "wrong-token"},
    )
    assert bad_tok.status_code == 401


def test_full_text_interview_end_to_end(client: TestClient) -> None:
    # 1. Create session
    s_resp = client.post(
        "/api/v1/sessions",
        json={
            "candidate_name": "Priya",
            "target_role": "Python Developer",
            "role_description": "APIs and SQL",
        },
    )
    assert s_resp.status_code == 201
    session_id = s_resp.json()["id"]
    token = s_resp.json()["session_token"]
    headers = {"X-Session-Token": token}

    # 2. Upload valid PDF resume
    extracted = "Priya Sharma. Python Developer skilled in FastAPI, SQL, pytest, and Docker."
    with patch("app.services.resume_service._extract_text_from_pdf_bytes", return_value=extracted):
        r_resp = client.post(
            f"/api/v1/sessions/{session_id}/resume",
            headers=headers,
            files={"file": ("priya_resume.pdf", b"%PDF-1.4 fake pdf bytes", "application/pdf")},
        )
    assert r_resp.status_code == 201
    assert "Python" in r_resp.json()["structured_profile"]["skills"]

    # 3. Review & patch extracted profile (FR-09)
    p_resp = client.patch(
        f"/api/v1/sessions/{session_id}/resume-profile",
        headers=headers,
        json={"skills": ["Python", "FastAPI", "PostgreSQL", "pytest"]},
    )
    assert p_resp.status_code == 200
    assert "PostgreSQL" in p_resp.json()["structured_profile"]["skills"]

    # 4. Generate interview plan
    plan_resp = client.post(
        f"/api/v1/sessions/{session_id}/interview-plan",
        headers=headers,
        json={"num_questions": 4, "difficulty": "medium", "max_followups": 2},
    )
    assert plan_resp.status_code == 200
    assert len(plan_resp.json()["questions"]) == 4

    # 5. Video status reports unconfigured cleanly; video create requires consent
    vs_status = client.get(f"/api/v1/sessions/{session_id}/video-session/status", headers=headers)
    assert vs_status.status_code == 200
    assert vs_status.json()["fallback_mode"] == "text"

    vc_resp = client.post(
        f"/api/v1/sessions/{session_id}/video-session",
        headers=headers,
        json={"consent_confirmed": False},
    )
    assert vc_resp.status_code == 400
    assert vc_resp.json()["error"]["code"] == "CONSENT_REQUIRED"

    # 6. Start text interview
    start_resp = client.post(
        f"/api/v1/sessions/{session_id}/interview/start",
        headers=headers,
        json={"mode": "text"},
    )
    assert start_resp.status_code == 200
    assert start_resp.json()["status"] == "active"

    # 7. Answer all questions (FakeGroq triggers 1 follow-up -> 5 total questions)
    answered = 0
    followup_seen = False
    while True:
        cur = client.get(f"/api/v1/sessions/{session_id}/interview/current", headers=headers)
        assert cur.status_code == 200
        q = cur.json()["current_question"]
        if q is None:
            break
        ans = client.post(
            f"/api/v1/sessions/{session_id}/answers",
            headers=headers,
            json={
                "question_id": q["id"],
                "answer_text": f"Structured answer {answered + 1} with concrete FastAPI and SQL details.",
            },
        )
        assert ans.status_code == 200
        if ans.json()["followup_asked"]:
            followup_seen = True
        answered += 1

    assert followup_seen is True
    assert answered == 5

    # Reject blank answer
    blank_ans = client.post(
        f"/api/v1/sessions/{session_id}/answers",
        headers=headers,
        json={"answer_text": "   "},
    )
    assert blank_ans.status_code == 422

    # 8. Complete interview & verify backend-calculated score (4,4,3,4,3 -> 73.0)
    # relevance=4 (16) + role_knowledge=4 (24) + reasoning=3 (12) + clarity=4 (12) + evidence=3 (9) = 73.0
    comp = client.post(f"/api/v1/sessions/{session_id}/interview/complete", headers=headers)
    assert comp.status_code == 200
    report = comp.json()
    assert report["overall_score"] == 73.0
    assert report["score_label"] == "Good"
    assert len(report["question_feedback"]) == 5

    # 9. Idempotent completion returns same report id
    comp2 = client.post(f"/api/v1/sessions/{session_id}/interview/complete", headers=headers)
    assert comp2.status_code == 200
    assert comp2.json()["id"] == report["id"]

    # 10. Reject answers after completion
    after_done = client.post(
        f"/api/v1/sessions/{session_id}/answers",
        headers=headers,
        json={"answer_text": "Trying to answer after completion."},
    )
    assert after_done.status_code == 409
    assert after_done.json()["error"]["code"] == "INVALID_SESSION_STATE"

    # 11. Fetch report
    get_rep = client.get(f"/api/v1/sessions/{session_id}/report", headers=headers)
    assert get_rep.status_code == 200
    assert get_rep.json()["overall_score"] == 73.0

    # 12. Delete session data
    del_resp = client.delete(f"/api/v1/sessions/{session_id}", headers=headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    # Confirm deleted
    gone = client.get(f"/api/v1/sessions/{session_id}", headers=headers)
    assert gone.status_code == 404
