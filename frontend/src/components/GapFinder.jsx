import { useState } from "react";
import { runGapFinder } from "../api";

const BADGES = {
  unexplored_intersection: "bg-indigo-50 text-indigo-700",
  methodological_gap: "bg-purple-50 text-purple-700",
  missing_benchmark: "bg-orange-50 text-orange-700",
  cross_domain_import: "bg-sky-50 text-sky-700",
  contradictory_findings: "bg-red-50 text-red-700",
};

export default function GapFinder({ topic, papers, landscape, onGaps }) {
  const [loading, setLoading] = useState(false);
  const [gaps, setGaps] = useState(null);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const result = await runGapFinder(topic, papers, landscape);
      setGaps(result);
      onGaps?.(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section>
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-semibold">Research Gaps</h2>
        <button className="rounded-lg border border-accent px-4 py-2 text-sm font-semibold text-accent" type="button" onClick={load} disabled={loading}>
          {loading ? "Finding..." : "Find Research Gaps"}
        </button>
      </div>
      {error && <p className="mb-3 rounded-card border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {gaps?.summary && <p className="mb-3 rounded-card border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">{gaps.summary}</p>}
      <div className="grid gap-3">
        {(gaps?.gaps || []).map((rawGap, index) => {
          const gap = normalizeGap(rawGap, index);
          return (
            <article className="rounded-card border border-cardBorder bg-white p-4 shadow-sm" key={`${gap.title}-${index}`}>
              <span className={`rounded-md px-2 py-1 text-xs font-semibold ${BADGES[gap.type] || "bg-slate-100 text-slate-700"}`}>{gap.type}</span>
              <h3 className="mt-3 font-semibold">{gap.title}</h3>
              <p className="mt-2 text-sm leading-6 text-slate-700">{gap.description}</p>
              <p className="mt-2 text-sm italic text-slate-500">{gap.evidence}</p>
              <p className="mt-3 rounded-lg bg-blue-50 p-3 text-sm text-blue-900">{gap.suggested_direction}</p>
            </article>
          );
        })}
      </div>
    </section>
  );
}

function normalizeGap(gap, index) {
  return {
    type: gap.type || gap.gap_type || gap.category || "methodological_gap",
    title: gap.title || gap.name || gap.gap || `Research gap ${index + 1}`,
    description: gap.description || gap.details || gap.why_it_matters || "This gap needs a more precise description from the model response.",
    evidence: gap.evidence || gap.supporting_evidence || gap.basis || "Evidence was not provided in the model response.",
    suggested_direction: gap.suggested_direction || gap.direction || gap.recommendation || gap.proposal || "Create a concrete benchmark or tool to investigate this gap.",
  };
}
