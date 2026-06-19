const DEFAULT_STAGES = [
  { id: 1, label: "Search" },
  { id: 2, label: "Rerank" },
  { id: 3, label: "Extract" },
  { id: 4, label: "Synthesize" },
];

export default function Pipeline({ stage, running, stages = DEFAULT_STAGES }) {
  const activeStage = stage > stages.length ? stages.length : stage;
  const completeAll = stage > stages.length;

  return (
    <div className="rounded-card border border-cardBorder bg-white p-5 shadow-sm">
      <div className="relative grid gap-2" style={{ gridTemplateColumns: `repeat(${stages.length}, minmax(0, 1fr))` }}>
        <div className="absolute left-[12.5%] right-[12.5%] top-5 h-0.5 bg-slate-200" />
        {stages.map((item) => {
          const complete = completeAll || item.id < activeStage;
          const active = running && item.id === activeStage;
          return (
            <div key={item.id} className="relative flex flex-col items-center gap-2">
              <div
                className={[
                  "z-10 flex h-10 w-10 items-center justify-center rounded-full border-2 text-sm font-bold",
                  complete
                    ? "border-green-500 bg-green-500 text-white"
                    : active
                      ? "animate-pulse border-accent bg-blue-50 text-accent"
                      : "border-slate-300 bg-white text-slate-500",
                ].join(" ")}
              >
                {complete ? "\u2713" : item.id}
              </div>
              <span className="text-center text-xs font-medium text-slate-600">
                {item.label}
              </span>
            </div>
          );
        })}
      </div>
      <p className="mt-5 text-center text-sm font-medium text-slate-600">
        {completeAll ? "Pipeline complete" : `${stages[activeStage - 1]?.label || "Starting"} in progress`}
      </p>
    </div>
  );
}
