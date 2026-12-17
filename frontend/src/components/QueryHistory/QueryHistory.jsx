import styles from "./QueryHistory.module.css";

export function QueryHistory({ entries, activeId, onSelect }) {
  if (!entries.length) {
    return (
      <section className={styles.emptyCard}>
        <h2 className={styles.title}>Query History</h2>
        <p className={styles.emptyText}>
          No queries in this session yet. Ask a question on Home to see your
          generated SQL and outputs here.
        </p>
      </section>
    );
  }

  return (
    <section className={styles.wrapper} aria-label="Query History">
      <div className={styles.header}>
        <h2 className={styles.title}>Query History</h2>
        <span className={styles.count}>{entries.length} runs</span>
      </div>

      <div className={styles.list}>
        {[...entries].reverse().map((item) => {
          const isActive = item.id === activeId;
          return (
            <button
              key={item.id}
              type="button"
              className={`${styles.item} ${isActive ? styles.activeItem : ""}`}
              onClick={() => onSelect(item.id)}
            >
              <div className={styles.topRow}>
                <span className={styles.question}>{item.question}</span>
                <span className={styles.time}>{item.timestamp}</span>
              </div>

              <div className={styles.metaRow}>
                <span className={styles.badge}>{item.status}</span>
                {typeof item.row_count === "number" && (
                  <span className={styles.rows}>{item.row_count} rows</span>
                )}
              </div>

              {item.sql && <code className={styles.sqlPreview}>{item.sql}</code>}
            </button>
          );
        })}
      </div>
    </section>
  );
}
