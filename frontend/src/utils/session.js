const SESSION_STORAGE_KEY = "ask_your_data_session_id";

export function generateSessionId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `sess_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
}

export function getStoredSessionId() {
  const existing = window.sessionStorage.getItem(SESSION_STORAGE_KEY);
  if (existing) {
    return existing;
  }
  const fresh = generateSessionId();
  window.sessionStorage.setItem(SESSION_STORAGE_KEY, fresh);
  return fresh;
}

export function replaceStoredSessionId() {
  const fresh = generateSessionId();
  window.sessionStorage.setItem(SESSION_STORAGE_KEY, fresh);
  return fresh;
}
