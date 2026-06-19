import { useState } from "react";

const BADGE_COLORS = [
  "bg-blue-600",
  "bg-green-600",
  "bg-orange-500",
  "bg-purple-600",
  "bg-sky-600",
  "bg-slate-700",
];

export default function PaperList({ papers }) {
  const [openTitle, setOpenTitle] = useState(null);
  if (!papers.length) return null;

  return (
    <section>
      <h2 className="mb-3 text-lg font-semibold">Key Papers</h2>
      <div className="grid gap-3">
        {papers.map((paper, index) => {
          const open = openTitle === paper.title;
          return (
            <article
              className="rounded-card border border-cardBorder bg-white p-4 shadow-sm"
              key={`${paper.title}-${index}`}
            >
              <button
                className="w-full text-left"
                type="button"
                onClick={() => setOpenTitle(open ? null : paper.title)}
              >
                <div className="flex items-start gap-3">
                  <span
                    className={`${BADGE_COLORS[index % BADGE_COLORS.length]} mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold text-white`}
                  >
                    {index + 1}
                  </span>
                  <div className="min-w-0 flex-1">
                    <h3 className="font-semibold leading-snug text-slate-950">{paper.title}</h3>
                    <p className="mt-1 text-sm text-slate-500">
                      {(paper.authors || []).join(", ") || "Unknown authors"}
                      {paper.year ? ` · ${paper.year}` : ""}
                    </p>
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      {paper.relevance_score && (
                        <span className="rounded-md bg-blue-50 px-2 py-1 text-xs font-semibold text-accent">
                          {paper.relevance_score}/10
                        </span>
                      )}
                      {(paper.tags || []).map((tag) => (
                        <span className="tag" key={tag}>
                          {tag}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </button>

              {open && (
                <div className="mt-4 border-t border-slate-100 pt-4">
                  {paper.why_important && (
                    <div className="mb-4 rounded-lg border border-blue-100 bg-blue-50 p-3">
                      <p className="text-xs font-semibold uppercase tracking-wide text-accent">
                        Why read
                      </p>
                      <p className="mt-1 text-sm leading-6 text-slate-700">
                        {paper.why_important}
                      </p>
                    </div>
                  )}

                  <div className="grid gap-3 sm:grid-cols-2">
                    <Detail title="Problem" value={paper.problem} />
                    <Detail title="Method" value={paper.method} />
                    <Detail title="Results" value={paper.results} />
                    <Detail title="Contribution" value={paper.contribution} />
                  </div>

                  <a
                    className="mt-4 inline-flex text-sm font-semibold text-accent hover:text-blue-700"
                    href={paper.url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Open arXiv link
                  </a>
                </div>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}

function Detail({ title, value }) {
  return (
    <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{title}</p>
      <p className="mt-1 text-sm leading-6 text-slate-700">
        {value || "Not extracted for this paper."}
      </p>
    </div>
  );
}
