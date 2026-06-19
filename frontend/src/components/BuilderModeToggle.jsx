export default function BuilderModeToggle({ enabled, onChange }) {
  return (
    <button
      className={`rounded-lg border px-3 py-2 text-sm font-semibold ${enabled ? "border-accent bg-blue-50 text-accent" : "border-slate-200 text-slate-600"}`}
      type="button"
      onClick={() => onChange(!enabled)}
    >
      Engineer mode {enabled ? "on" : "off"}
    </button>
  );
}
