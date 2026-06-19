const COLORS = {
  weekend: "bg-green-50 text-green-700",
  "1-month": "bg-amber-50 text-amber-700",
  "6-month": "bg-red-50 text-red-700",
};

export default function BuilderMode({ projects }) {
  if (!projects?.projects?.length) return null;
  return (
    <section>
      <h2 className="mb-3 text-lg font-semibold">What Should I Build?</h2>
      <div className="grid gap-3 md:grid-cols-2">
        {projects.projects.map((project) => (
          <article className="rounded-card border border-cardBorder bg-white p-4 shadow-sm" key={project.name}>
            <div className="flex items-start justify-between gap-3">
              <h3 className="text-lg font-semibold">{project.name}</h3>
              <span className={`shrink-0 rounded-md px-2 py-1 text-xs font-semibold ${COLORS[project.difficulty] || COLORS.weekend}`}>{project.difficulty}</span>
            </div>
            <p className="mt-1 text-sm text-slate-500">{project.tagline}</p>
            <p className="mt-3 text-sm leading-6">{project.what_to_build}</p>
            <pre className="mt-3 whitespace-pre-wrap rounded-lg bg-slate-100 p-3 font-mono text-xs text-slate-700">{project.technical_approach}</pre>
            <div className="mt-3 flex flex-wrap gap-2">{(project.existing_tools || []).map((tool) => <span className="tag" key={tool}>{tool}</span>)}</div>
            <p className="mt-3 text-sm italic text-slate-600">{project.why_now}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
