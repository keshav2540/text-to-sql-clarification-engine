import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { detectBarChartShape, formatCellValue } from "../../utils/formatters";
import styles from "./ResultChart.module.css";

export function ResultChart({ columns = [], rows = [] }) {
  const shape = detectBarChartShape(columns, rows);
  if (!shape) return null;

  return (
    <div className={styles.wrapper}>
      <div className={styles.caption}>
        {shape.valueKey} by {shape.labelKey}
      </div>
      <div className={styles.chartBox}>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart
            data={shape.data}
            margin={{ top: 8, right: 12, left: 8, bottom: 20 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
            <XAxis
              dataKey="label"
              tick={{ fontSize: 11, fill: "var(--text-muted)" }}
              axisLine={{ stroke: "var(--border)" }}
              tickLine={false}
              interval={0}
              angle={shape.data.length > 5 ? -20 : 0}
              textAnchor={shape.data.length > 5 ? "end" : "middle"}
            />
            <YAxis
              tick={{ fontSize: 11, fill: "var(--text-muted)" }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              cursor={{ fill: "var(--accent-soft)" }}
              formatter={(val) => formatCellValue(val, shape.valueKey)}
              contentStyle={{
                backgroundColor: "var(--bg-surface)",
                border: "1px solid var(--border)",
                borderRadius: "10px",
                color: "var(--text-primary)",
                fontSize: "12px",
                boxShadow: "var(--shadow)",
              }}
            />
            <Bar dataKey="value" fill="var(--chart-bar)" radius={[5, 5, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
