import styles from "./ChatInput.module.css";

const MAX_LENGTH = 500;

export function ChatInput({ value, onChange, onSend, disabled }) {
  const handleSubmit = (event) => {
    event.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onChange("");
    onSend(trimmed);
  };

  return (
    <form className={styles.bar} onSubmit={handleSubmit}>
      <span className={styles.iconCircle} aria-hidden="true">
        💬
      </span>
      <input
        type="text"
        className={styles.input}
        maxLength={MAX_LENGTH}
        value={value}
        disabled={disabled}
        placeholder="e.g. Show top 5 customers by total order amount..."
        onChange={(e) => onChange(e.target.value)}
        aria-label="Ask a question in plain English"
      />
      <span className={styles.counter}>
        {value.length}/{MAX_LENGTH}
      </span>
      <button
        type="submit"
        className={styles.generateBtn}
        disabled={disabled || !value.trim()}
      >
        {disabled ? "Running..." : "✦ Generate →"}
      </button>
    </form>
  );
}
