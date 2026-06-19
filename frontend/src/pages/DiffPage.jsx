import { useState } from "react";
import { fetchVelocity, runDiff } from "../api";
import Pipeline from "../components/Pipeline.jsx";
import VelocityChart from "../components/VelocityChart.jsx";

const STAGES = [
  { id: 1, label: "Earlier" },
  { id: 2, label: "Recent" },
  { id: 3, label: "Prepare" },
  { id: 4, label: "Diff" },
];

export default function DiffPage() {
  const [topic, setTopic] = useState("");
  const [windowA, setWindowA] = useState(3);
  const [windowB, setWindowB] = useState(0);
  const [stage, setStage] = useState(0);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [velocity, setVelocity] = useState(null);

  function start() {
    setRunning(true);
    runDiff(topic, windowA, windowB, {
      onStageStart: setStage,
      onStageData: async (done, data) => {
        setStage(done + 1);
        if (done === 4) {
          setResult(data);
          const themes = (data.window_b?.landscape?.key_themes || []).map((theme) => theme.name);
          setVelocity(await fetchVelocity(topic, themes, 12));
        }
      },
      onComplete: () => setRunning(false),
      onError: () => setRunning(false),
    });
  }

  const diff = result?.diff;
  return (
    <div className="mx-auto flex max-w-[980px] flex-col gap-6 p-6">
      <div className="rounded-card border bg-white p-4">
        <input className="mb-3 w-full rounded-lg border px-3 py-2" value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Topic" />
        <div className="grid gap-3 md:grid-cols-2">
          <label className="text-sm">Earlier years ago: {windowA}<input className="w-full" type="range" min="1" max="10" value={windowA} onChange={(e) => setWindowA(Number(e.target.value))} /></label>
          <label className="text-sm">Recent years ago: {windowB}<input className="w-full" type="range" min="0" max="5" value={windowB} onChange={(e) => setWindowB(Number(e.target.value))} /></label>
        </div>
        <button className="mt-3 rounded-lg bg-accent px-4 py-2 font-semibold text-white" type="button" onClick={start}>Compare →</button>
      </div>
      {running && <Pipeline stage={stage} running={running} stages={STAGES} />}
      {diff && (
        <section className="grid gap-4">
          <div className="rounded-card bg-chrome p-5 text-white"><span className="tag">{diff.velocity}</span><p className="mt-3">{diff.trajectory}</p></div>
          <div className="grid gap-3 md:grid-cols-2"><LandscapeCard title="Earlier" data={result.window_a} /><LandscapeCard title="Recent" data={result.window_b} /></div>
          <DiffList title="Themes appeared" items={diff.themes_appeared} tone="green" />
          <DiffList title="Themes disappeared" items={diff.themes_disappeared} tone="red" />
          <DiffList title="Problems emerged" items={diff.problems_emerged} tone="red" />
          <DiffList title="Methods ascended" items={diff.methods_ascended} tone="green" />
          <VelocityChart velocity={velocity} />
        </section>
      )}
    </div>
  );
}

function LandscapeCard({ title, data }) {
  return <article className="rounded-card border bg-white p-4"><h3 className="font-semibold">{title}: {data.label}</h3><p className="mt-2 text-sm text-slate-600">{data.landscape.overview}</p></article>;
}

function DiffList({ title, items = [], tone }) {
  const color = tone === "green" ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700";
  return <section className="rounded-card border bg-white p-4"><h3 className="font-semibold">{title}</h3><div className="mt-2 flex flex-wrap gap-2">{items.map((item) => <span className={`rounded-md px-2 py-1 text-xs ${color}`} key={item}>{item}</span>)}</div></section>;
}
