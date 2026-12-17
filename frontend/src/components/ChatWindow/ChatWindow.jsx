import { useEffect, useRef } from "react";
import { ChatInput } from "../ChatInput/ChatInput";
import { ClarificationOptions } from "../ClarificationOptions/ClarificationOptions";
import { ErrorBanner } from "../ErrorBanner/ErrorBanner";
import { ResultChart } from "../ResultChart/ResultChart";
import { ResultTable } from "../ResultTable/ResultTable";
import { SqlViewer } from "../SqlViewer/SqlViewer";
import { StarterChips } from "../StarterChips/StarterChips";
import { TypingIndicator } from "../TypingIndicator/TypingIndicator";
import styles from "./ChatWindow.module.css";

export function ChatWindow({
  entries,
  activeId,
  pendingQuestion,
  promptText,
  onPromptChange,
  isLoading,
  error,
  onSendMessage,
  onDismissError,
}) {
  const bottomRef = useRef(null);
  const entryRefs = useRef({});

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [entries.length, isLoading, pendingQuestion]);

  useEffect(() => {
    if (activeId && entryRefs.current[activeId]) {
      entryRefs.current[activeId].scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }
  }, [activeId]);

  const handleSelectChip = (prompt) => {
    onPromptChange("");
    onSendMessage(prompt);
  };

  return (
    <div className={styles.workspace}>
      <div className={styles.scrollArea}>
        {!isLoading && entries.length === 0 && (
          <section className={styles.emptyCard}>
            <h2 className={styles.emptyTitle}>
              Ready to query your PostgreSQL data
            </h2>
            <p className={styles.emptyText}>
              Type a question below or pick an example chip. Ambiguous questions
              trigger clickable clarifications first; confirmed queries display
              the generated SQL and results right on screen.
            </p>
          </section>
        )}

        {entries.map((entry) => (
          <div
            key={entry.id}
            ref={(el) => {
              entryRefs.current[entry.id] = el;
            }}
            className={styles.turnBlock}
          >
            <div className={styles.userRow}>
              <div className={styles.userBubble}>
                <span className={styles.questionText}>{entry.question}</span>
                {entry.timestamp && (
                  <span className={styles.questionTime}>{entry.timestamp}</span>
                )}
              </div>
            </div>

            {entry.status === "needs_clarification" && (
              <ClarificationOptions
                reason={entry.ambiguity_reason || entry.reply}
                options={entry.options || []}
                onSelect={(opt) => onSendMessage(opt)}
                disabled={isLoading}
              />
            )}

            {entry.status === "result" && (
              <div className={styles.outputStack}>
                <SqlViewer
                  sql={entry.sql}
                  explanation={entry.explanation}
                  onRunAgain={() => onSendMessage(entry.question)}
                  isLoading={isLoading}
                />
                <ResultTable
                  columns={entry.columns}
                  rows={entry.rows}
                  rowCount={entry.row_count}
                />
                <ResultChart columns={entry.columns} rows={entry.rows} />
              </div>
            )}

            {entry.status === "chitchat" && (
              <section className={styles.replyCard}>
                <p className={styles.replyText}>{entry.reply}</p>
              </section>
            )}

            {entry.status === "error" && (
              <section className={styles.errorCard}>
                <p className={styles.errorText}>{entry.reply}</p>
              </section>
            )}
          </div>
        ))}

        {isLoading && pendingQuestion && (
          <div className={styles.turnBlock}>
            <div className={styles.userRow}>
              <div className={styles.userBubble}>
                <span className={styles.questionText}>{pendingQuestion}</span>
              </div>
            </div>
            <TypingIndicator />
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      <div className={styles.bottomDock}>
        {error && <ErrorBanner message={error} onDismiss={onDismissError} />}
        <StarterChips onSelect={handleSelectChip} disabled={isLoading} />
        <ChatInput
          value={promptText}
          onChange={onPromptChange}
          onSend={onSendMessage}
          disabled={isLoading}
        />
      </div>
    </div>
  );
}
