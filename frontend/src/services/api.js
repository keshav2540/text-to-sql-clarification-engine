const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");

const JSON_HEADERS = { "Content-Type": "application/json" };

function buildUrl(path) {
  return `${API_BASE_URL}${path}`;
}

async function parseErrorDetail(response, fallback) {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
  } catch {
    // Ignore non-JSON error responses.
  }
  return fallback;
}

export async function sendChatMessage(sessionId, message) {
  const response = await fetch(buildUrl("/api/chat"), {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ session_id: sessionId, message }),
  });

  if (!response.ok) {
    throw new Error(
      await parseErrorDetail(response, "Unable to process your question right now.")
    );
  }
  return response.json();
}

export async function fetchSchema() {
  const response = await fetch(buildUrl("/api/schema"));
  if (!response.ok) {
    throw new Error(
      await parseErrorDetail(response, "Failed to load database schema.")
    );
  }
  return response.json();
}

export async function resetChatSession(sessionId) {
  const response = await fetch(buildUrl("/api/reset"), {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ session_id: sessionId }),
  });
  if (!response.ok) {
    throw new Error(
      await parseErrorDetail(response, "Failed to reset conversation.")
    );
  }
  return response.json();
}
