import styles from "./Sidebar.module.css";

const NAV_ITEMS = [
  { id: "home", label: "Home", icon: "⌂" },
  { id: "history", label: "Query History", icon: "↺" },
  { id: "database", label: "Database", icon: "⛁" },
];

export function Sidebar({
  activeTab,
  onSelectTab,
  onNewChat,
  historyCount,
}) {
  return (
    <aside className={styles.sidebar} aria-label="Primary navigation">
      <div className={styles.brand}>
        <div className={styles.logoMark} aria-hidden="true">
          ⛁
        </div>
        <div>
          <div className={styles.brandName}>QueryAI</div>
          <div className={styles.brandSub}>Text to SQL Engine</div>
        </div>
      </div>

      <nav className={styles.nav}>
        {NAV_ITEMS.map((item) => {
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              className={`${styles.navItem} ${isActive ? styles.navActive : ""}`}
              onClick={() => onSelectTab(item.id)}
            >
              <span className={styles.navIcon} aria-hidden="true">
                {item.icon}
              </span>
              <span className={styles.navLabel}>{item.label}</span>
              {item.id === "history" && historyCount > 0 && (
                <span className={styles.countBadge}>{historyCount}</span>
              )}
            </button>
          );
        })}

        <button
          type="button"
          className={styles.newChatBtn}
          onClick={onNewChat}
        >
          <span className={styles.navIcon} aria-hidden="true">
            +
          </span>
          <span>New Session</span>
        </button>
      </nav>

      <div className={styles.bottom}>
        <div className={styles.promoCard}>
          <span className={styles.promoIcon} aria-hidden="true">
            ✦
          </span>
          <div className={styles.promoTitle}>Ask. Clarify. Query.</div>
          <p className={styles.promoText}>
            Turn natural language into safe, read-only PostgreSQL instantly.
          </p>
        </div>
        <div className={styles.footerNote}>Read-only · 8s timeout</div>
      </div>
    </aside>
  );
}
