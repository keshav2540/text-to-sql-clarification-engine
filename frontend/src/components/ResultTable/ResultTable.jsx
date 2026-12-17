import {
  downloadRowsAsCsv,
  formatCellValue,
  formatColumnHeader,
} from "../../utils/formatters";
import styles from "./ResultTable.module.css";

export function ResultTable({ columns = [], rows = [], rowCount = 0 }) {
  if (!columns.length) {
    return null;
  }

  return (
    <section className={styles.card} aria-label="Query Results">
      <div className={styles.header}>
        <div className={styles.titleRow}>
          <span className={styles.icon} aria-hidden="true">
            ılı
          </span>
          <h2 className={styles.title}>Query Results</h2>
        </div>

        <div className={styles.metaRow}>
          <span className={styles.countText}>
            Showing {rows.length} of {rowCount} {rowCount === 1 ? "row" : "rows"}
          </span>
          {rows.length > 0 && (
            <button
              type="button"
              className={styles.downloadBtn}
              onClick={() => downloadRowsAsCsv(columns, rows)}
              title="Download CSV"
            >
              ↓ CSV
            </button>
          )}
        </div>
      </div>

      {rows.length === 0 ? (
        <div className={styles.empty}>No matching rows returned (0 rows).</div>
      ) : (
        <div className={styles.scroll}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th className={styles.rowNumHeader}>#</th>
                {columns.map((col) => (
                  <th key={col}>{formatColumnHeader(col)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, rowIdx) => (
                <tr key={rowIdx}>
                  <td className={styles.rowNumCell}>{rowIdx + 1}</td>
                  {columns.map((col, colIdx) => (
                    <td key={col}>{formatCellValue(row[colIdx], col)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
