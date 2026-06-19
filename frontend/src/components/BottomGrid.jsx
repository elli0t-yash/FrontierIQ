export default function BottomGrid({ landscape }) {
  return (
    <section className="grid gap-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-card border border-cardBorder bg-white p-4 shadow-sm">
          <h2 className="mb-3 text-lg font-semibold">Reading Order</h2>
          <ol className="space-y-2 pl-5 text-sm leading-6 text-slate-700">
            {(landscape.reading_order || []).map((title) => (
              <li className="list-decimal" key={title}>
                {title}
              </li>
            ))}
          </ol>
        </div>

        <div className="rounded-card border border-cardBorder bg-white p-4 shadow-sm">
          <h2 className="mb-3 text-lg font-semibold">Open Problems</h2>
          <ul className="space-y-2 pl-5 text-sm leading-6 text-slate-700">
            {(landscape.open_problems || []).map((problem) => (
              <li className="list-disc" key={problem}>
                {problem}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="rounded-card border border-amber-200 bg-amber-50 p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-amber-950">Key Insights</h2>
        <ul className="space-y-2 text-sm leading-6 text-amber-900">
          {(landscape.key_insights || []).map((insight) => (
            <li className="flex gap-2" key={insight}>
              <span aria-hidden="true">→</span>
              <span>{insight}</span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
