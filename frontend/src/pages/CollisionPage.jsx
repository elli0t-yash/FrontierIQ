import { useState } from "react";
import { runCollision } from "../api";
import PaperList from "../components/PaperList.jsx";
import Pipeline from "../components/Pipeline.jsx";

const STAGES = [
  { id: 1, label: "Search Both" },
  { id: 2, label: "Rerank Both" },
  { id: 3, label: "Extract Both" },
  { id: 4, label: "Collision" },
];

export default function CollisionPage() {
  const [topicA, setTopicA] = useState("");
  const [topicB, setTopicB] = useState("");
  const [stage, setStage] = useState(0);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  function start() {
    setRunning(true);
    setError("");
    setResult(null);
    runCollision(topicA, topicB, {
      onStageStart: setStage,
      onStageData: (done, data) => {
        setStage(done + 1);
        if (done === 4) setResult(data);
      },
      onComplete: () => setRunning(false),
      onError: (message) => {
        setError(message);
        setRunning(false);
      },
    });
  }

  const collision = result?.collision;
  return (
    <div className="mx-auto flex max-w-[980px] flex-col gap-6 p-6">
      <div className="grid items-center gap-3 md:grid-cols-[1fr_auto_1fr_auto]">
        <input className="rounded-lg border px-3 py-2" value={topicA} onChange={(e) => setTopicA(e.target.value)} placeholder="Topic A" />
        <span className="text-center font-bold">+</span>
        <input className="rounded-lg border px-3 py-2" value={topicB} onChange={(e) => setTopicB(e.target.value)} placeholder="Topic B" />
        <button className="rounded-lg bg-accent px-4 py-2 font-semibold text-white" type="button" onClick={start}>Collide →</button>
      </div>
      {running && <Pipeline stage={stage} running={running} stages={STAGES} />}
      {error && <p className="rounded-card bg-red-50 p-3 text-red-700">{error}</p>}
      {collision && (
        <section className="grid gap-5">
          <div className="rounded-card bg-gradient-to-r from-indigo-700 to-purple-700 p-5 text-white">{collision.collision_summary}</div>
          <Panel title="Bridge Papers" items={collision.bridge_papers || []} />
          <div className="grid gap-3 md:grid-cols-2">
            <Panel title="From A → B" items={collision.techniques_a_to_b || []} />
            <Panel title="From B → A" items={collision.techniques_b_to_a || []} />
          </div>
          <div className="grid gap-3 md:grid-cols-2">{(collision.unexplored_combinations || []).map((item) => <article className="rounded-card border bg-white p-4" key={item.idea}><h3 className="font-semibold">{item.idea}</h3><p className="text-sm text-slate-600">{item.why_promising}</p></article>)}</div>
          {collision.emerging_subfield && <div className="rounded-card border border-amber-200 bg-amber-50 p-4">{collision.emerging_subfield}</div>}
          <div className="grid gap-4 lg:grid-cols-2"><PaperList papers={result.papers_a || []} /><PaperList papers={result.papers_b || []} /></div>
        </section>
      )}
    </div>
  );
}

function Panel({ title, items }) {
  return <section className="rounded-card border border-cardBorder bg-white p-4"><h2 className="mb-2 font-semibold">{title}</h2><ul className="list-disc pl-5 text-sm text-slate-700">{items.map((item) => <li key={item}>{item}</li>)}</ul></section>;
}
