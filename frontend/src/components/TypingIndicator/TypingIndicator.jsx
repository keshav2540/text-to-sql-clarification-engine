import styles from "./TypingIndicator.module.css";

export function TypingIndicator() {
  return (
    <div className={styles.row} aria-live="polite" aria-label="Analyzing">
      <div className={styles.bubble}>
        <span className={styles.dot} />
        <span className={styles.dot} />
        <span className={styles.dot} />
        <span className={styles.text}>Analyzing your question...</span>
      </div>
    </div>
  );
}
