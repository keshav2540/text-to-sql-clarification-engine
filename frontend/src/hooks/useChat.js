import { useCallback, useState } from "react";
import { sendChatMessage } from "../services/api";

export function useChat(sessionId) {
  const [entries, setEntries] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [pendingQuestion, setPendingQuestion] = useState("");
  const [promptText, setPromptText] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const sendMessage = useCallback(
    async (rawText) => {
      const text = rawText.trim();
      if (!text || isLoading) return;

      setPromptText("");
      setPendingQuestion(text);
      setError("");
      setIsLoading(true);

      try {
        const data = await sendChatMessage(sessionId, text);
        const entry = {
          id: `q_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
          question: text,
          timestamp: new Date().toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          }),
          ...data,
        };
        setEntries((prev) => [...prev, entry]);
        setActiveId(entry.id);
      } catch (err) {
        setError(err?.message || "Something went wrong. Please try again.");
      } finally {
        setPendingQuestion("");
        setIsLoading(false);
      }
    },
    [isLoading, sessionId]
  );

  const activeEntry =
    entries.find((item) => item.id === activeId) ||
    entries[entries.length - 1] ||
    null;

  const selectEntry = useCallback((entryId) => {
    setActiveId(entryId);
  }, []);

  const clearMessages = useCallback(() => {
    setEntries([]);
    setActiveId(null);
    setPendingQuestion("");
    setPromptText("");
    setError("");
  }, []);

  const dismissError = useCallback(() => {
    setError("");
  }, []);

  return {
    entries,
    activeEntry,
    activeId,
    pendingQuestion,
    promptText,
    setPromptText,
    isLoading,
    error,
    sendMessage,
    selectEntry,
    clearMessages,
    dismissError,
  };
}
