export default function Overview({ landscape }) {
  return (
    <section className="rounded-card bg-gradient-to-br from-[#0D1117] via-[#172554] to-[#1E3A8A] p-6 text-white shadow-sm">
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-blue-200">
        Research Landscape
      </p>
      <h2 className="mb-4 text-2xl font-semibold leading-tight">{landscape.topic}</h2>
      <p className="text-sm leading-6 text-blue-50">{landscape.overview}</p>
    </section>
  );
}
