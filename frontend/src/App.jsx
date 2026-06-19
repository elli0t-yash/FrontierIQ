import { useState } from "react";
import { runPipeline } from "./api";
import BottomGrid from "./components/BottomGrid.jsx";
import Overview from "./components/Overview.jsx";
import PaperList from "./components/PaperList.jsx";
import Pipeline from "./components/Pipeline.jsx";
import SearchBar from "./components/SearchBar.jsx";
import ThemeCards from "./components/ThemeCards.jsx";

export default function App() {
  const [topic, setTopic] = useState("");
  const [stage, setStage] = useState(0);
  const [papers, setPapers] = useState([]);
  const [landscape, setLandscape] = useState(null);
  const [error, setError] = useState(null);
  const [running, setRunning] = useState(false);

  function startPipeline() {
    const trimmed = topic.trim();
    if (!trimmed || running) return;

    setStage(1);
    setPapers([]);
    setLandscape(null);
    setError(null);
    setRunning(true);

    runPipeline(trimmed, {
      onStageStart: (nextStage) => setStage(nextStage),
      onStageData: (doneStage, data) => {
        setStage(doneStage + 1);
        if (doneStage >= 1 && doneStage <= 3) {
          setPapers(data || []);
        }
        if (doneStage === 4) {
          setLandscape(data);
        }
      },
      onComplete: () => {
        setStage(5);
        setRunning(false);
      },
      onError: (message) => {
        setError(message);
        setRunning(false);
      },
    });
  }

  return (
    <main className="min-h-screen bg-page px-4 py-8 text-slate-950">
      <div className="mx-auto flex max-w-[720px] flex-col gap-6">
        <div className="rounded-card border border-cardBorder bg-chrome p-5 text-white shadow-sm">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-blue-300">
            ML Research Landscape Agent
          </p>
          <h1 className="text-3xl font-semibold leading-tight">
            Turn a research topic into a structured field map.
          </h1>
        </div>

        <SearchBar
          topic={topic}
          running={running}
          onChange={setTopic}
          onRun={startPipeline}
        />

        {(running || stage === 5) && <Pipeline stage={stage} running={running} />}

        {error !== null && (
          <div className="rounded-card border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {landscape && (
          <section className="flex flex-col gap-6">
            <Overview landscape={landscape} />
            <ThemeCards themes={landscape.key_themes || []} />
            <PaperList papers={papers} />
            <BottomGrid landscape={landscape} />
          </section>
        )}
      </div>
    </main>
  );
}
