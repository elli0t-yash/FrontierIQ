import BuilderModeToggle from "./BuilderModeToggle.jsx";

export default function SearchBar({ topic, running, onChange, onRun, builderMode = false, onBuilderModeChange }) {
  return (
    <div className="rounded-card border border-cardBorder bg-white p-3 shadow-sm">
      <div className="flex gap-3">
        <input
          className="min-w-0 flex-1 rounded-lg border border-slate-200 px-4 py-3 text-base outline-none transition focus:border-accent focus:ring-2 focus:ring-blue-100"
          value={topic}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") onRun();
          }}
          placeholder="e.g. retrieval augmented generation evaluation"
        />
        <button
          className="rounded-lg bg-accent px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-400"
          type="button"
          disabled={running || topic.trim().length < 2}
          onClick={onRun}
        >
          {running ? "Running" : "Run"}
        </button>
      </div>
      {onBuilderModeChange && (
        <div className="mt-3">
          <BuilderModeToggle enabled={builderMode} onChange={onBuilderModeChange} />
        </div>
      )}
    </div>
  );
}
