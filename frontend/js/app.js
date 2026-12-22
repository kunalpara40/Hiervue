/**
 * InterviewAI frontend controller covering all 8 PRD Section 11 screens.
 * Uses safe DOM creation (textContent) for all user and LLM-provided strings.
 */
(() => {
  const STORAGE_KEY = "interviewai_session_v1";
  const STEP_ORDER = ["details", "upload", "profile", "mode", "interview", "results"];

  const state = {
    sessionId: null,
    sessionToken: null,
    candidateName: "",
    targetRole: "",
    mode: "text",
    profile: null,
    currentQuestion: null,
    selectedFile: null,
  };

  // --- Utilities ---
  const $ = (id) => document.getElementById(id);

  function saveState() {
    if (state.sessionId && state.sessionToken) {
      sessionStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          sessionId: state.sessionId,
          sessionToken: state.sessionToken,
          candidateName: state.candidateName,
          targetRole: state.targetRole,
          mode: state.mode,
        })
      );
    } else {
      sessionStorage.removeItem(STORAGE_KEY);
    }
  }

  function clearState() {
    state.sessionId = null;
    state.sessionToken = null;
    state.candidateName = "";
    state.targetRole = "";
    state.mode = "text";
    state.profile = null;
    state.currentQuestion = null;
    state.selectedFile = null;
    sessionStorage.removeItem(STORAGE_KEY);
    updateHeader();
  }

  function showAlert(title, message, { variant = "error", actionLabel = null, onAction = null } = {}) {
    const el = $("global-alert");
    el.className = "alert";
    if (variant === "info") el.classList.add("alert-info");
    if (variant === "success") el.classList.add("alert-success");
    $("global-alert-title").textContent = title;
    $("global-alert-message").textContent = message;
    const actionBtn = $("global-alert-action");
    if (actionLabel && onAction) {
      actionBtn.textContent = actionLabel;
      actionBtn.classList.remove("hidden");
      actionBtn.onclick = () => {
        hideAlert();
        onAction();
      };
    } else {
      actionBtn.classList.add("hidden");
      actionBtn.onclick = null;
    }
    el.classList.remove("hidden");
    el.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function hideAlert() {
    $("global-alert").classList.add("hidden");
  }

  function showScreen(name) {
    hideAlert();
    document.querySelectorAll(".screen").forEach((sec) => sec.classList.add("hidden"));
    const target = $(`screen-${name}`);
    if (target) target.classList.remove("hidden");

    const stepper = $("stepper");
    if (name === "landing") {
      stepper.classList.add("hidden");
    } else {
      stepper.classList.remove("hidden");
      const activeIdx = STEP_ORDER.indexOf(name);
      stepper.querySelectorAll("li").forEach((li) => {
        const idx = STEP_ORDER.indexOf(li.dataset.step);
        li.classList.toggle("active", idx === activeIdx);
        li.classList.toggle("done", idx < activeIdx);
      });
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function updateHeader() {
    const badge = $("session-badge");
    const delBtn = $("btn-delete-session");
    if (state.sessionId) {
      badge.textContent = `${state.targetRole || "Session"}`;
      badge.classList.remove("hidden");
      delBtn.classList.remove("hidden");
    } else {
      badge.classList.add("hidden");
      delBtn.classList.add("hidden");
    }
  }

  function formatCategory(cat) {
    return String(cat || "general").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  }

  function makeEl(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function fillList(el, items, emptyText = "None listed") {
    el.textContent = "";
    if (!items || !items.length) {
      el.appendChild(makeEl("li", "muted", emptyText));
      return;
    }
    items.forEach((item) => el.appendChild(makeEl("li", "", item)));
  }

  // --- Profile rendering ---
  function renderProfile(profileResp) {
    const p = profileResp.structured_profile || {};
    state.profile = p;
    $("profile-filename").textContent = profileResp.original_filename || "resume.pdf";
    $("profile-summary").value = p.summary || "";
    $("profile-skills").value = (p.skills || []).join(", ");
    $("profile-tools").value = (p.tools_and_technologies || []).join(", ");
    $("profile-certs").value = (p.certifications || []).join("\n");
    $("profile-achievements").value = (p.achievements || []).join("\n");

    const expItems = (p.experience || []).map((e) =>
      [e.role, e.company, e.duration].filter(Boolean).join(" — ")
    );
    const projItems = (p.projects || []).map((pr) =>
      [pr.name, pr.description].filter(Boolean).join(": ")
    );
    const eduItems = (p.education || []).map((ed) =>
      [ed.degree, ed.institution, ed.year].filter(Boolean).join(" — ")
    );

    fillList($("profile-experience-list"), expItems);
    fillList($("profile-projects-list"), projItems);
    fillList($("profile-education-list"), eduItems);
    fillList($("profile-verify-list"), p.areas_to_verify || [], "None flagged");
  }

  function collectProfileEdits() {
    const splitCsv = (val) =>
      val.split(",").map((s) => s.trim()).filter(Boolean);
    const splitLines = (val) =>
      val.split("\n").map((s) => s.trim()).filter(Boolean);
    return {
      summary: $("profile-summary").value.trim(),
      skills: splitCsv($("profile-skills").value),
      tools_and_technologies: splitCsv($("profile-tools").value),
      certifications: splitLines($("profile-certs").value),
      achievements: splitLines($("profile-achievements").value),
    };
  }

  // --- Interview rendering ---
  function appendBubble(roleLabel, text, isUser = false) {
    const box = $("chat-history");
    const bubble = makeEl("div", `chat-bubble ${isUser ? "user" : "ai"}`);
    bubble.appendChild(makeEl("span", "bubble-meta", roleLabel));
    bubble.appendChild(makeEl("span", "", text));
    box.appendChild(bubble);
    box.scrollTop = box.scrollHeight;
  }

  function updateProgress(progress) {
    if (!progress) return;
    const total = progress.total_questions || 1;
    const currentNum = Math.min(progress.answered_count + 1, total);
    $("interview-counter").textContent = `Question ${currentNum} of ${total}`;
    $("followup-counter").textContent = `Follow-ups: ${progress.followups_used}/${progress.max_followups}`;
    $("interview-progress-fill").style.width = `${progress.percent_complete}%`;
    $("interview-progressbar").setAttribute("aria-valuenow", String(progress.percent_complete));
  }

  function renderCurrentQuestion(question) {
    state.currentQuestion = question;
    if (!question) {
      $("current-question-card").classList.add("hidden");
      $("form-answer").classList.add("hidden");
      $("interview-finished-banner").classList.remove("hidden");
      return;
    }
    $("current-question-card").classList.remove("hidden");
    $("form-answer").classList.remove("hidden");
    $("interview-finished-banner").classList.add("hidden");
    $("current-question-category").textContent = formatCategory(question.category);
    $("current-question-difficulty").textContent = question.difficulty || "medium";
    $("current-followup-tag").classList.toggle("hidden", !question.is_followup);
    $("current-question-text").textContent = question.question_text;
    $("input-answer").value = "";
    $("answer-char-count").textContent = "0 / 5000 characters";
    $("input-answer").focus();
  }

  function hydrateInterviewRoom(current) {
    state.mode = current.mode || "text";
    const isVideo = state.mode === "video";
    $("interview-mode-badge").textContent = isVideo ? "Video Mode (AI Avatar)" : "Text Mode";
    $("video-avatar-panel").classList.toggle("hidden", !isVideo);
    $("btn-switch-to-text").classList.toggle("hidden", !isVideo);

    $("chat-history").textContent = "";
    (current.transcript || []).forEach((item) => {
      appendBubble(`Interviewer · ${formatCategory(item.category)}`, item.question_text, false);
      if (item.answer_text) {
        appendBubble("You", item.answer_text, true);
      }
    });
    updateProgress(current.progress);
    renderCurrentQuestion(current.current_question);
  }

  // --- Results rendering ---
  function renderBars(container, scoresObj) {
    container.textContent = "";
    const entries = Object.entries(scoresObj || {});
    if (!entries.length) {
      container.appendChild(makeEl("p", "muted", "No breakdown available."));
      return;
    }
    entries.forEach(([key, value]) => {
      const pct = Math.max(0, Math.min(100, Number(value) || 0));
      const row = makeEl("div", "bar-row");
      const top = makeEl("div", "bar-row-top");
      top.appendChild(makeEl("span", "", formatCategory(key)));
      top.appendChild(makeEl("span", "", `${pct.toFixed(1)}%`));
      const track = makeEl("div", "bar-track");
      const fill = makeEl("div", "bar-value");
      fill.style.width = `${pct}%`;
      track.appendChild(fill);
      row.appendChild(top);
      row.appendChild(track);
      container.appendChild(row);
    });
  }

  function renderReport(report) {
    $("results-score-value").textContent = Number(report.overall_score).toFixed(1);
    $("results-score-label").textContent = report.score_label;
    $("results-disclaimer").textContent = report.disclaimer;

    renderBars($("dimension-bars"), report.dimension_scores);
    renderBars($("category-bars"), report.category_scores);
    fillList($("results-strengths"), report.strengths);
    fillList($("results-improvements"), report.improvements);
    fillList($("results-recommendations"), report.recommendations);
    fillList($("results-prep-plan"), report.preparation_plan);

    const qaList = $("results-questions");
    qaList.textContent = "";
    (report.question_feedback || []).forEach((item) => {
      const card = makeEl("article", "qa-item");
      const header = makeEl("div", "qa-item-header");
      header.appendChild(
        makeEl("strong", "", `Q${item.sequence_number} · ${formatCategory(item.category)}`)
      );
      header.appendChild(makeEl("span", "badge badge-info", `${Number(item.weighted_score).toFixed(1)} / 100`));
      card.appendChild(header);
      card.appendChild(makeEl("p", "", item.question_text));
      const ansP = makeEl("p", "muted");
      ansP.appendChild(makeEl("strong", "", "Your answer: "));
      ansP.appendChild(document.createTextNode(item.answer_text));
      card.appendChild(ansP);
      const fbP = makeEl("p", "");
      fbP.appendChild(makeEl("strong", "", "Feedback: "));
      fbP.appendChild(document.createTextNode(item.feedback));
      card.appendChild(fbP);
      qaList.appendChild(card);
    });
  }

  // --- Event Handlers ---
  $("global-alert-close").addEventListener("click", hideAlert);

  document.querySelectorAll("[data-go]").forEach((btn) => {
    btn.addEventListener("click", () => showScreen(btn.dataset.go));
  });

  $("btn-start-journey").addEventListener("click", () => showScreen("details"));

  $("btn-delete-session").addEventListener("click", async () => {
    if (!state.sessionId) return;
    if (!confirm("Delete this session and all associated resume, transcript, and report data?")) {
      return;
    }
    try {
      await API.deleteSession(state.sessionId, state.sessionToken);
    } catch (_ignored) {
      // still clear local state if already gone
    }
    clearState();
    showScreen("landing");
    showAlert("Data deleted", "Your interview session and associated data have been removed.", {
      variant: "success",
    });
  });

  // Candidate details form
  $("form-details").addEventListener("submit", async (e) => {
    e.preventDefault();
    const candidate_name = $("input-name").value.trim();
    const target_role = $("input-role").value.trim();
    const role_description = $("input-role-desc").value.trim() || null;

    if (!candidate_name || !target_role) {
      showAlert("Missing fields", "Please enter both your name and target role.");
      return;
    }

    const btn = $("btn-create-session");
    btn.disabled = true;
    try {
      const created = await API.createSession({ candidate_name, target_role, role_description });
      state.sessionId = created.id;
      state.sessionToken = created.session_token;
      state.candidateName = created.candidate_name;
      state.targetRole = created.target_role;
      saveState();
      updateHeader();
      showScreen("upload");
    } catch (err) {
      showAlert("Could not create session", err.message);
    } finally {
      btn.disabled = false;
    }
  });

  // Dropzone / file input
  const dropzone = $("dropzone");
  const fileInput = $("input-resume");

  function setSelectedFile(file) {
    if (!file) return;
    state.selectedFile = file;
    $("selected-file-label").textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
    $("btn-upload-resume").disabled = false;
  }

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });
  fileInput.addEventListener("change", () => setSelectedFile(fileInput.files[0]));
  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length) setSelectedFile(e.dataTransfer.files[0]);
  });

  $("form-upload").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.selectedFile) return;

    const btn = $("btn-upload-resume");
    btn.disabled = true;
    $("upload-progress-wrap").classList.remove("hidden");
    try {
      const profileResp = await API.uploadResume(state.sessionId, state.sessionToken, state.selectedFile);
      renderProfile(profileResp);
      showScreen("profile");
    } catch (err) {
      showAlert("Resume upload failed", err.message);
    } finally {
      btn.disabled = false;
      $("upload-progress-wrap").classList.add("hidden");
    }
  });

  // Profile edit & continue
  $("btn-save-profile").addEventListener("click", async () => {
    const btn = $("btn-save-profile");
    btn.disabled = true;
    try {
      const updated = await API.patchResumeProfile(
        state.sessionId,
        state.sessionToken,
        collectProfileEdits()
      );
      renderProfile(updated);
      showAlert("Profile saved", "Your edits to the extracted profile have been saved.", {
        variant: "success",
      });
    } catch (err) {
      showAlert("Could not save edits", err.message);
    } finally {
      btn.disabled = false;
    }
  });

  $("btn-continue-mode").addEventListener("click", async () => {
    showScreen("mode");
    try {
      const vs = await API.getVideoStatus(state.sessionId, state.sessionToken);
      $("video-status-note").textContent = vs.available
        ? "Beyond Presence adapter is configured."
        : "Not configured yet — selecting it will offer fallback to Text Mode.";
    } catch (_ignored) {
      $("video-status-note").textContent = "";
    }
  });

  // Mode radio styling
  document.querySelectorAll('input[name="interview_mode"]').forEach((radio) => {
    radio.addEventListener("change", () => {
      const isVideo = radio.value === "video" && radio.checked;
      $("card-mode-text").classList.toggle("selected", !isVideo);
      $("card-mode-video").classList.toggle("selected", isVideo);
      $("video-consent-box").classList.toggle("hidden", !isVideo);
    });
  });

  function renderAvatarEmbed(streamUrl, statusMessage) {
    const wrap = $("avatar-frame-wrap");
    const iframe = $("avatar-iframe");
    const link = $("avatar-open-tab");
    const indicator = $("recording-indicator");
    $("avatar-panel-status").textContent = statusMessage || "AI-generated avatar session ready.";
    if (streamUrl && streamUrl.startsWith("https://")) {
      iframe.src = streamUrl;
      wrap.classList.remove("hidden");
      link.href = streamUrl;
      link.classList.remove("hidden");
      indicator.classList.remove("hidden");
    } else {
      iframe.src = "about:blank";
      wrap.classList.add("hidden");
      link.classList.add("hidden");
      indicator.classList.add("hidden");
    }
  }

  // Generate plan & start interview
  $("btn-generate-and-start").addEventListener("click", async () => {
    const chosenMode = document.querySelector('input[name="interview_mode"]:checked')?.value || "text";
    const videoConsent = $("input-video-consent").checked;

    if (chosenMode === "video" && !videoConsent) {
      showAlert("Consent required", "Please confirm the audio/video consent checkbox to use video mode.");
      return;
    }

    const btn = $("btn-generate-and-start");
    btn.disabled = true;
    $("plan-loading").classList.remove("hidden");
    try {
      await API.generatePlan(state.sessionId, state.sessionToken, {
        num_questions: Number($("select-num-questions").value),
        difficulty: $("select-difficulty").value,
        max_followups: 3,
      });

      let activeMode = chosenMode;
      let avatarMessage = "";
      let avatarStreamUrl = null;
      if (chosenMode === "video") {
        try {
          const vs = await API.createVideoSession(state.sessionId, state.sessionToken, {
            consent_confirmed: true,
          });
          avatarMessage = vs.message || "Avatar session initialized.";
          avatarStreamUrl = vs.stream_url || null;
        } catch (videoErr) {
          // FR-25: preserve session and offer seamless fallback to text mode
          await API.startInterview(state.sessionId, state.sessionToken, {
            mode: "text",
            video_consent: false,
          });
          const current = await API.getCurrentInterview(state.sessionId, state.sessionToken);
          hydrateInterviewRoom(current);
          showScreen("interview");
          showAlert("Video avatar unavailable — switched to Text Mode", videoErr.message, {
            variant: "info",
          });
          return;
        }
      }

      await API.startInterview(state.sessionId, state.sessionToken, {
        mode: activeMode,
        video_consent: videoConsent,
      });
      const current = await API.getCurrentInterview(state.sessionId, state.sessionToken);
      hydrateInterviewRoom(current);
      if (activeMode === "video") {
        renderAvatarEmbed(avatarStreamUrl, avatarMessage);
      }
      showScreen("interview");
    } catch (err) {
      showAlert("Could not start interview", err.message);
    } finally {
      btn.disabled = false;
      $("plan-loading").classList.add("hidden");
    }
  });

  $("btn-switch-to-text").addEventListener("click", async () => {
    try {
      renderAvatarEmbed(null, "");
      await API.startInterview(state.sessionId, state.sessionToken, {
        mode: "text",
        video_consent: false,
      });
      const current = await API.getCurrentInterview(state.sessionId, state.sessionToken);
      hydrateInterviewRoom(current);
      showAlert("Switched to Text Mode", "Your saved answers and progress have been preserved.", {
        variant: "info",
      });
    } catch (err) {
      showAlert("Could not switch mode", err.message);
    }
  });

  // Answer char counter
  $("input-answer").addEventListener("input", () => {
    $("answer-char-count").textContent = `${$("input-answer").value.length} / 5000 characters`;
  });

  // Submit answer
  $("form-answer").addEventListener("submit", async (e) => {
    e.preventDefault();
    const answerText = $("input-answer").value.trim();
    if (!answerText) {
      showAlert("Empty answer", "Please enter your answer before submitting.");
      return;
    }

    const btn = $("btn-submit-answer");
    btn.disabled = true;
    $("answer-saving-indicator").classList.remove("hidden");
    const askedQuestion = state.currentQuestion;
    try {
      const resp = await API.submitAnswer(state.sessionId, state.sessionToken, {
        question_id: askedQuestion ? askedQuestion.id : null,
        answer_text: answerText,
      });
      if (askedQuestion) {
        appendBubble(`Interviewer · ${formatCategory(askedQuestion.category)}`, askedQuestion.question_text, false);
      }
      appendBubble("You", answerText, true);
      if (resp.interviewer_message) {
        appendBubble("Interviewer", resp.interviewer_message, false);
      }
      updateProgress(resp.progress);
      renderCurrentQuestion(resp.next_question);
    } catch (err) {
      showAlert("Could not submit answer", err.message);
    } finally {
      btn.disabled = false;
      $("answer-saving-indicator").classList.add("hidden");
    }
  });

  // Complete interview & evaluate
  async function runEvaluation() {
    $("eval-loading").classList.remove("hidden");
    $("btn-end-interview").disabled = true;
    $("btn-complete-report").disabled = true;
    try {
      const report = await API.completeInterview(state.sessionId, state.sessionToken);
      renderReport(report);
      showScreen("results");
    } catch (err) {
      showAlert("Evaluation failed", err.message, {
        actionLabel: "Retry Evaluation",
        onAction: runEvaluation,
      });
    } finally {
      $("eval-loading").classList.add("hidden");
      $("btn-end-interview").disabled = false;
      $("btn-complete-report").disabled = false;
    }
  }

  $("btn-end-interview").addEventListener("click", () => {
    if (confirm("End the interview now and generate your evaluation report from saved answers?")) {
      runEvaluation();
    }
  });
  $("btn-complete-report").addEventListener("click", runEvaluation);

  // Report actions
  $("btn-retry-eval").addEventListener("click", async () => {
    const btn = $("btn-retry-eval");
    btn.disabled = true;
    try {
      const report = await API.retryReport(state.sessionId, state.sessionToken);
      renderReport(report);
      showAlert("Report regenerated", "Your report has been recalculated from saved answers.", {
        variant: "success",
      });
    } catch (err) {
      showAlert("Regeneration failed", err.message);
    } finally {
      btn.disabled = false;
    }
  });

  $("btn-download-pdf").addEventListener("click", async () => {
    try {
      const blob = await API.downloadReportPdf(state.sessionId, state.sessionToken);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `interviewai-report-${state.sessionId.slice(0, 8)}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      showAlert("PDF export failed", err.message);
    }
  });

  $("btn-new-interview").addEventListener("click", () => {
    clearState();
    showScreen("details");
  });

  // --- Refresh recovery (FR-20) ---
  async function tryRestoreSession() {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return showScreen("landing");
    try {
      const saved = JSON.parse(raw);
      const session = await API.getSession(saved.sessionId, saved.sessionToken);
      state.sessionId = session.id;
      state.sessionToken = saved.sessionToken;
      state.candidateName = session.candidate_name;
      state.targetRole = session.target_role;
      state.mode = session.mode;
      updateHeader();

      if (session.status === "completed") {
        const report = await API.getReport(session.id, state.sessionToken);
        renderReport(report);
        showScreen("results");
      } else if (session.status === "active") {
        const current = await API.getCurrentInterview(session.id, state.sessionToken);
        hydrateInterviewRoom(current);
        if (session.mode === "video" && session.video_session_id) {
          renderAvatarEmbed(
            `https://bey.chat/${encodeURIComponent(session.video_session_id)}`,
            "Reconnected to your AI-generated avatar session. Allow camera/microphone access to continue."
          );
        }
        showScreen("interview");
      } else if (session.status === "ready") {
        showScreen("mode");
      } else if (session.status === "resume_uploaded") {
        const profile = await API.getResumeProfile(session.id, state.sessionToken);
        renderProfile(profile);
        showScreen("profile");
      } else {
        showScreen("upload");
      }
    } catch (_err) {
      clearState();
      showScreen("landing");
    }
  }

  tryRestoreSession();
})();
