import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const COLORS = ["#4f46e5", "#16a34a", "#f97316", "#9333ea", "#0284c7"];

export default function VelocityChart({ velocity }) {
  if (!velocity?.themes?.length) return null;
  const months = velocity.themes[0].monthly_counts.map((row) => row.month);
  const rows = months.map((month) => {
    const row = { month };
    velocity.themes.forEach((theme) => {
      row[theme.name] = theme.monthly_counts.find((item) => item.month === month)?.count || 0;
    });
    return row;
  });
  return (
    <section className="rounded-card border border-cardBorder bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap gap-2">
        {velocity.themes.map((theme) => <span className="tag" key={theme.name}>{theme.name}: {theme.trend}</span>)}
      </div>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows}>
            <XAxis dataKey="month" tick={{ fontSize: 11 }} />
            <YAxis allowDecimals={false} />
            <Tooltip />
            {velocity.themes.map((theme, index) => <Line key={theme.name} dataKey={theme.name} stroke={COLORS[index % COLORS.length]} strokeWidth={2} dot={false} />)}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
