import { useCallback, useState } from "react";
import { resetChatSession } from "../services/api";
import {
  getStoredSessionId,
  replaceStoredSessionId,
} from "../utils/session";

export function useSession() {
  const [sessionId, setSessionId] = useState(() => getStoredSessionId());

  const resetSession = useCallback(async () => {
    try {
      await resetChatSession(sessionId);
    } catch {
      // Even if reset call fails, rotate local session ID for a clean chat.
    }
    const nextId = replaceStoredSessionId();
    setSessionId(nextId);
    return nextId;
  }, [sessionId]);

  return { sessionId, resetSession };
}
