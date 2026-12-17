import { useMemo, useState } from "react";
import styles from "./SchemaPanel.module.css";

function formatTypeBadge(rawType = "") {
  const upper = rawType.toUpperCase();
  if (upper.startsWith("CHARACTER VARYING")) return "VARCHAR";
  if (upper === "TIMESTAMP WITH TIME ZONE") return "TIMESTAMPTZ";
  if (upper === "TIMESTAMP WITHOUT TIME ZONE") return "TIMESTAMP";
  if (upper === "DOUBLE PRECISION") return "FLOAT8";
  return upper;
}

export function SchemaPanel({ tables, isLoading, error, isOpen, onClose }) {
  const [collapsed, setCollapsed] = useState({});
  const [filter, setFilter] = useState("");

  const filteredTables = useMemo(() => {
    const query = filter.trim().toLowerCase();
    if (!query) return tables;
    return tables
      .map((table) => {
        const tableMatches = table.name.toLowerCase().includes(query);
        const matchingCols = table.columns.filter((col) =>
          col.name.toLowerCase().includes(query)
        );
        if (tableMatches) return table;
        if (matchingCols.length > 0) {
          return { ...table, columns: matchingCols };
        }
        return null;
      })
      .filter(Boolean);
  }, [tables, filter]);

  if (!isOpen) return null;

  const toggleTable = (name) => {
    setCollapsed((prev) => ({ ...prev, [name]: !prev[name] }));
  };

  const allCollapsed =
    filteredTables.length > 0 &&
    filteredTables.every((tbl) => Boolean(collapsed[tbl.name]));

  const toggleAll = () => {
    const nextState = !allCollapsed;
    const next = {};
    filteredTables.forEach((tbl) => {
      next[tbl.name] = nextState;
    });
    setCollapsed(next);
  };

  return (
    <aside className={styles.panel} aria-label="Database Schema">
      <div className={styles.header}>
        <div className={styles.titleRow}>
          <span className={styles.dbBadge} aria-hidden="true">
            ⛁
          </span>
          <div>
            <h2 className={styles.heading}>Database Schema</h2>
            {!isLoading && !error && (
              <span className={styles.subCount}>
                {tables.length} {tables.length === 1 ? "table" : "tables"}
              </span>
            )}
          </div>
        </div>

        <div className={styles.headerActions}>
          {filteredTables.length > 0 && (
            <button
              type="button"
              className={styles.collapseAllBtn}
              onClick={toggleAll}
            >
              {allCollapsed ? "Expand all" : "Collapse"}
            </button>
          )}
          <button
            type="button"
            className={styles.closeBtn}
            onClick={onClose}
            aria-label="Close schema panel"
          >
            ×
          </button>
        </div>
      </div>

      <div className={styles.searchWrap}>
        <input
          type="search"
          className={styles.searchInput}
          placeholder="Search tables or columns..."
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          aria-label="Filter schema tables or columns"
        />
      </div>

      {isLoading && <p className={styles.status}>Loading schema...</p>}
      {error && <p className={styles.error}>{error}</p>}
      {!isLoading && !error && filteredTables.length === 0 && (
        <p className={styles.status}>No matching tables or columns.</p>
      )}

      <div className={styles.list}>
        {filteredTables.map((table) => {
          const isCollapsed = !filter.trim() && Boolean(collapsed[table.name]);
          return (
            <section key={table.name} className={styles.tableCard}>
              <button
                type="button"
                className={styles.tableToggle}
                onClick={() => toggleTable(table.name)}
                aria-expanded={!isCollapsed}
              >
                <span className={styles.tableLeft}>
                  <span className={styles.chevron}>
                    {isCollapsed ? "›" : "⌄"}
                  </span>
                  <span className={styles.tableIcon} aria-hidden="true">
                    ⊞
                  </span>
                  <span className={styles.tableName}>{table.name}</span>
                </span>
                <span className={styles.rowCount}>
                  {table.row_count.toLocaleString("en-IN")} rows
                </span>
              </button>

              {!isCollapsed && (
                <ul className={styles.columns}>
                  {table.columns.map((col) => (
                    <li key={col.name} className={styles.column}>
                      <span className={styles.colName}>
                        <span className={styles.colLabel}>{col.name}</span>
                        {col.is_pk && (
                          <span className={styles.pk} title="Primary key">
                            PK
                          </span>
                        )}
                        {col.is_fk && (
                          <span
                            className={styles.fk}
                            title={
                              col.references
                                ? `Foreign key → ${col.references}`
                                : "Foreign key"
                            }
                          >
                            FK
                          </span>
                        )}
                      </span>
                      <span className={styles.colType}>
                        {formatTypeBadge(col.type)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          );
        })}
      </div>
    </aside>
  );
}
