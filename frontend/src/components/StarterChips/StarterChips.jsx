import styles from "./StarterChips.module.css";

const STARTER_PROMPTS = [
  "Who is our best customer?",
  "Top 5 products",
  "Orders by status",
  "Revenue by city",
];

export function StarterChips({ onSelect, disabled }) {
  return (
    <div className={styles.wrapper}>
      <p className={styles.label}>Try asking:</p>
      <div className={styles.chips}>
        {STARTER_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            className={styles.chip}
            disabled={disabled}
            onClick={() => onSelect(prompt)}
          >
            {prompt}
          </button>
        ))}
      </div>
    </div>
  );
}
