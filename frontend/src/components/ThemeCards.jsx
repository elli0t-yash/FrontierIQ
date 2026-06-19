const COLORS = [
  "border-l-indigo-500",
  "border-l-green-500",
  "border-l-orange-500",
  "border-l-purple-500",
  "border-l-sky-500",
];

export default function ThemeCards({ themes }) {
  if (!themes.length) return null;

  return (
    <section>
      <h2 className="mb-3 text-lg font-semibold">Research Threads</h2>
      <div className="grid gap-3">
        {themes.map((theme, index) => (
          <article
            className={`rounded-card border border-l-4 border-cardBorder bg-white p-4 shadow-sm ${COLORS[index % COLORS.length]}`}
            key={`${theme.name}-${index}`}
          >
            <h3 className="font-semibold text-slate-950">{theme.name}</h3>
            <p className="mt-1 text-sm leading-6 text-slate-600">{theme.description}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {(theme.papers || []).map((title) => (
                <span className="tag" key={title}>
                  {title}
                </span>
              ))}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
