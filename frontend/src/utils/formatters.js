const CURRENCY_COLUMN_PATTERN =
  /(revenue|price|amount|total_spent|spend|sales|value|cost|budget|income)/i;
const ID_COLUMN_PATTERN = /(^id$|_id$|year|count|qty|quantity|orders|items)/i;
const ISO_DATE_PATTERN = /^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}.*)?$/;

export function isCurrencyColumn(columnName = "") {
  return (
    CURRENCY_COLUMN_PATTERN.test(columnName) &&
    !ID_COLUMN_PATTERN.test(columnName)
  );
}

export function formatColumnHeader(columnName = "") {
  return columnName
    .replace(/_/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

export function formatCellValue(value, columnName = "") {
  if (value === null || value === undefined) {
    return "—";
  }
  if (typeof value === "number") {
    if (isCurrencyColumn(columnName)) {
      return `₹${value.toLocaleString("en-IN", {
        minimumFractionDigits: Number.isInteger(value) ? 0 : 2,
        maximumFractionDigits: 2,
      })}`;
    }
    if (Number.isInteger(value)) {
      return value.toLocaleString("en-IN");
    }
    return value.toLocaleString("en-IN", { maximumFractionDigits: 2 });
  }
  if (typeof value === "string" && ISO_DATE_PATTERN.test(value)) {
    const parsed = new Date(value);
    if (!Number.isNaN(parsed.getTime())) {
      return value.includes("T")
        ? parsed.toLocaleString("en-IN", {
            dateStyle: "medium",
            timeStyle: "short",
          })
        : parsed.toLocaleDateString("en-IN", { dateStyle: "medium" });
    }
  }
  return String(value);
}

export function detectBarChartShape(columns = [], rows = []) {
  if (!Array.isArray(columns) || columns.length !== 2 || !rows.length) {
    return null;
  }

  let textIdx = -1;
  let numIdx = -1;

  for (let i = 0; i < 2; i += 1) {
    const nonNull = rows.map((r) => r[i]).filter((v) => v !== null && v !== undefined);
    if (!nonNull.length) return null;
    const allNumeric = nonNull.every((v) => typeof v === "number");
    const allText = nonNull.every((v) => typeof v === "string");
    if (allText && textIdx === -1) textIdx = i;
    else if (allNumeric && numIdx === -1) numIdx = i;
  }

  if (textIdx === -1 || numIdx === -1) {
    return null;
  }

  const labelKey = columns[textIdx];
  const valueKey = columns[numIdx];
  const data = rows.slice(0, 20).map((row) => ({
    label: String(row[textIdx] ?? ""),
    value: Number(row[numIdx] ?? 0),
  }));

  return { labelKey, valueKey, data };
}

function escapeCsvCell(value) {
  const str = value === null || value === undefined ? "" : String(value);
  if (/[",\n\r]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function downloadRowsAsCsv(columns = [], rows = [], filename = "query-results.csv") {
  if (!columns.length) return;
  const headerLine = columns.map(escapeCsvCell).join(",");
  const bodyLines = rows.map((row) => row.map(escapeCsvCell).join(","));
  const csv = [headerLine, ...bodyLines].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
