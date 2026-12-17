import { useState } from "react";
import styles from "./ClarificationOptions.module.css";

export function ClarificationOptions({
  reason,
  options = [],
  onSelect,
  disabled,
}) {
  const [customText, setCustomText] = useState("");

  const submitCustom = (event) => {
    event.preventDefault();
    const trimmed = customText.trim();
    if (!trimmed || disabled) return;
    onSelect(trimmed);
    setCustomText("");
  };

  return (
    <section className={styles.card} aria-label="Clarification needed">
      <div className={styles.header}>
        <span className={styles.badge}>Clarification Needed</span>
      </div>
      {reason && <p className={styles.reason}>{reason}</p>}
      <div className={styles.options}>
        {options.map((option) => (
          <button
            key={option}
            type="button"
            className={styles.optionBtn}
            disabled={disabled}
            onClick={() => onSelect(option)}
          >
            {option}
          </button>
        ))}
      </div>
      <form className={styles.customForm} onSubmit={submitCustom}>
        <input
          type="text"
          className={styles.customInput}
          placeholder="Or type your own clarification..."
          maxLength={500}
          value={customText}
          disabled={disabled}
          onChange={(e) => setCustomText(e.target.value)}
        />
        <button
          type="submit"
          className={styles.customBtn}
          disabled={disabled || !customText.trim()}
        >
          Apply
        </button>
      </form>
    </section>
  );
}
