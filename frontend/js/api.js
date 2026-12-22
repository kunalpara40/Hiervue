/**
 * Typed REST client for InterviewAI backend (/api/v1).
 * Automatically attaches X-Session-Token for session isolation.
 */
const API = (() => {
  const BASE = "/api/v1";

  class ApiError extends Error {
    constructor(code, message, status, details = null) {
      super(message);
      this.name = "ApiError";
      this.code = code;
      this.status = status;
      this.details = details;
    }
  }

  async function request(path, { method = "GET", body = null, token = null, isForm = false } = {}) {
    const headers = {};
    if (token) {
      headers["X-Session-Token"] = token;
    }
    let payload = body;
    if (body && !isForm) {
      headers["Content-Type"] = "application/json";
      payload = JSON.stringify(body);
    }

    let response;
    try {
      response = await fetch(`${BASE}${path}`, { method, headers, body: payload });
    } catch (_networkErr) {
      throw new ApiError(
        "NETWORK_ERROR",
        "Network interruption — could not reach the server. Your saved answers remain safe.",
        0
      );
    }

    if (!response.ok) {
      let code = `HTTP_${response.status}`;
      let message = "Request failed. Please try again.";
      let details = null;
      try {
        const data = await response.json();
        if (data && data.error) {
          code = data.error.code || code;
          message = data.error.message || message;
          details = data.error.details || null;
        }
      } catch (_ignored) {
        // leave defaults
      }
      throw new ApiError(code, message, response.status, details);
    }

    if (response.status === 204) return null;
    return response.json();
  }

  return {
    ApiError,
    createSession: (data) => request("/sessions", { method: "POST", body: data }),
    getSession: (id, token) => request(`/sessions/${id}`, { token }),
    deleteSession: (id, token) => request(`/sessions/${id}`, { method: "DELETE", token }),
    uploadResume: (id, token, file) => {
      const form = new FormData();
      form.append("file", file);
      return request(`/sessions/${id}/resume`, { method: "POST", body: form, token, isForm: true });
    },
    getResumeProfile: (id, token) => request(`/sessions/${id}/resume-profile`, { token }),
    patchResumeProfile: (id, token, patch) =>
      request(`/sessions/${id}/resume-profile`, { method: "PATCH", body: patch, token }),
    generatePlan: (id, token, options) =>
      request(`/sessions/${id}/interview-plan`, { method: "POST", body: options, token }),
    startInterview: (id, token, payload) =>
      request(`/sessions/${id}/interview/start`, { method: "POST", body: payload, token }),
    getCurrentInterview: (id, token) => request(`/sessions/${id}/interview/current`, { token }),
    submitAnswer: (id, token, payload) =>
      request(`/sessions/${id}/answers`, { method: "POST", body: payload, token }),
    completeInterview: (id, token) =>
      request(`/sessions/${id}/interview/complete`, { method: "POST", token }),
    getReport: (id, token) => request(`/sessions/${id}/report`, { token }),
    retryReport: (id, token) =>
      request(`/sessions/${id}/report/retry`, { method: "POST", token }),
    getVideoStatus: (id, token) => request(`/sessions/${id}/video-session/status`, { token }),
    createVideoSession: (id, token, payload) =>
      request(`/sessions/${id}/video-session`, { method: "POST", body: payload, token }),
    downloadReportPdf: async (id, token) => {
      const response = await fetch(`${BASE}/sessions/${id}/report/pdf`, {
        headers: { "X-Session-Token": token },
      });
      if (!response.ok) {
        let message = "Could not download PDF report.";
        try {
          const err = await response.json();
          if (err?.error?.message) message = err.error.message;
        } catch (_ignored) {}
        throw new ApiError("PDF_DOWNLOAD_ERROR", message, response.status);
      }
      return response.blob();
    },
  };
})();
