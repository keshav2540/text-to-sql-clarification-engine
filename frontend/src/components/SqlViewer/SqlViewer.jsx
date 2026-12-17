import { useState } from "react";
import styles from "./SqlViewer.module.css";

const SQL_KEYWORDS = new Set([
  "SELECT",
  "FROM",
  "WHERE",
  "JOIN",
  "LEFT",
  "RIGHT",
  "INNER",
  "OUTER",
  "ON",
  "AS",
  "AND",
  "OR",
  "NOT",
  "IN",
  "IS",
  "NULL",
  "GROUP",
  "BY",
  "HAVING",
  "ORDER",
  "ASC",
  "DESC",
  "LIMIT",
  "OFFSET",
  "WITH",
  "DISTINCT",
  "COUNT",
  "SUM",
  "AVG",
  "MIN",
  "MAX",
  "COALESCE",
  "CASE",
  "WHEN",
  "THEN",
  "ELSE",
  "END",
]);

function formatSqlLines(sql) {
  if (!sql) return [];
  const formatted = sql
    .replace(
      /\s+(FROM|WHERE|JOIN|LEFT JOIN|RIGHT JOIN|INNER JOIN|GROUP BY|HAVING|ORDER BY|LIMIT)\s+/gi,
      "\n$1 "
    )
    .trim();
  return formatted.split("\n");
}

function renderSqlTokens(line) {
  const parts = line.split(/(\s+|'[^']*'|[(),.;])/g).filter(Boolean);
  return parts.map((part, idx) => {
    if (part.startsWith("'") && part.endsWith("'")) {
      return (
        <span key={idx} className={styles.string}>
          {part}
        </span>
      );
    }
    if (SQL_KEYWORDS.has(part.toUpperCase())) {
      return (
        <span key={idx} className={styles.keyword}>
          {part}
        </span>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

export function SqlViewer({ sql, explanation, onRunAgain, isLoading }) {
  const [copied, setCopied] = useState(false);

  if (!sql) return null;

  const lines = formatSqlLines(sql);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(sql);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard may be blocked in non-HTTPS contexts.
    }
  };

  return (
    <section className={styles.card} aria-label="Generated SQL">
      <div className={styles.header}>
        <div className={styles.titleRow}>
          <span className={styles.icon} aria-hidden="true">
            ✦
          </span>
          <h2 className={styles.title}>Generated SQL</h2>
        </div>

        <div className={styles.actions}>
          <button
            type="button"
            className={styles.actionBtn}
            onClick={handleCopy}
          >
            {copied ? "Copied" : "Copy"}
          </button>
          {onRunAgain && (
            <button
              type="button"
              className={styles.runBtn}
              disabled={isLoading}
              onClick={onRunAgain}
            >
              ▶ Run Query
            </button>
          )}
        </div>
      </div>

      <div className={styles.codeBox}>
        {lines.map((line, index) => (
          <div key={index} className={styles.codeLine}>
            <span className={styles.lineNum}>{index + 1}</span>
            <code className={styles.lineCode}>{renderSqlTokens(line)}</code>
          </div>
        ))}
      </div>

      {explanation && <p className={styles.explanation}>{explanation}</p>}
    </section>
  );
}
