import styles from "./Header.module.css";

export function Header({ isConnected, isSchemaOpen, onToggleSchema }) {
  return (
    <header className={styles.header}>
      <div className={styles.titleBlock}>
        <div className={styles.titleRow}>
          <span className={styles.spark} aria-hidden="true">
            ✦
          </span>
          <h1 className={styles.title}>Text to SQL</h1>
        </div>
        <p className={styles.subtitle}>
          Ask questions about your database in plain English.
        </p>
      </div>

      <div className={styles.actions}>
        <div className={styles.statusPill}>
          <span
            className={`${styles.statusDot} ${
              isConnected ? styles.dotLive : styles.dotWait
            }`}
          />
          <span>{isConnected ? "Connected" : "Connecting"}</span>
        </div>

        <button
          type="button"
          className={styles.schemaToggle}
          onClick={onToggleSchema}
          aria-expanded={isSchemaOpen}
        >
          {isSchemaOpen ? "Hide Schema" : "Schema"}
        </button>
      </div>
    </header>
  );
}
