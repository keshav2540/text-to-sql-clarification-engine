import styles from "./ErrorBanner.module.css";

export function ErrorBanner({ message, onDismiss }) {
  if (!message) return null;

  return (
    <div className={styles.banner} role="alert">
      <span className={styles.text}>{message}</span>
      {onDismiss && (
        <button
          type="button"
          className={styles.closeBtn}
          onClick={onDismiss}
          aria-label="Dismiss error"
        >
          ×
        </button>
      )}
    </div>
  );
}
