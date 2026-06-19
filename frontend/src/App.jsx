import { useEffect, useState } from "react";
import { Route, Routes } from "react-router-dom";
import { runBuilderMode, runPipeline, saveWorkspace } from "./api";
import { useAuth } from "./auth/AuthProvider.jsx";
import BottomGrid from "./components/BottomGrid.jsx";
import BuilderMode from "./components/BuilderMode.jsx";
import GapFinder from "./components/GapFinder.jsx";
import Overview from "./components/Overview.jsx";
import PaperList from "./components/PaperList.jsx";
import Pipeline from "./components/Pipeline.jsx";
import SearchBar from "./components/SearchBar.jsx";
import Sidebar from "./components/Sidebar.jsx";
import ThemeCards from "./components/ThemeCards.jsx";
import CollisionPage from "./pages/CollisionPage.jsx";
import DiffPage from "./pages/DiffPage.jsx";
import TeamPage from "./pages/TeamPage.jsx";

export default function App() {
  const [workspace, setWorkspace] = useState(null);

  return (
    <div className="min-h-screen bg-page text-slate-950">
      <div className="flex min-h-screen">
        <Sidebar onWorkspaceLoad={(row) => setWorkspace(row)} />
        <div className="min-w-0 flex-1">
          <Routes>
            <Route path="/" element={<Home loadedWorkspace={workspace} clearLoadedWorkspace={() => setWorkspace(null)} />} />
            <Route path="/collision" element={<CollisionPage />} />
            <Route path="/diff" element={<DiffPage />} />
            <Route path="/team" element={<TeamPage />} />
          </Routes>
        </div>
      </div>
    </div>
  );
}

function Home({ loadedWorkspace, clearLoadedWorkspace }) {
  const { session, requireAuth } = useAuth();
  const [topic, setTopic] = useState("");
  const [stage, setStage] = useState(0);
  const [papers, setPapers] = useState([]);
  const [landscape, setLandscape] = useState(null);
  const [gaps, setGaps] = useState(null);
  const [projects, setProjects] = useState(null);
  const [error, setError] = useState(null);
  const [running, setRunning] = useState(false);
  const [builderMode, setBuilderMode] = useState(false);

  useEffect(() => {
    if (!loadedWorkspace) return;
    const result = loadedWorkspace.result_json || {};
    setTopic(loadedWorkspace.topic);
    setPapers(result.papers || []);
    setLandscape(result.landscape || null);
    setGaps(result.gaps || null);
    setProjects(result.projects || null);
    setStage(5);
    clearLoadedWorkspace();
  }, [loadedWorkspace, clearLoadedWorkspace]);

  function startPipeline() {
    const trimmed = topic.trim();
    if (!trimmed || running) return;

    setStage(1);
    setPapers([]);
    setLandscape(null);
    setGaps(null);
    setProjects(null);
    setError(null);
    setRunning(true);

    runPipeline(
      trimmed,
      {
        onStageStart: (nextStage) => setStage(nextStage),
        onStageData: (doneStage, data) => {
          setStage(doneStage + 1);
          if (doneStage >= 1 && doneStage <= 3) setPapers(data || []);
          if (doneStage === 4) setLandscape(data);
          if (doneStage === 5) setGaps(data);
          if (doneStage === 6) setProjects(data);
        },
        onComplete: () => {
          setStage(builderMode ? 7 : 5);
          setRunning(false);
        },
        onError: (message) => {
          setError(message);
          setRunning(false);
        },
      },
      { builderMode },
    );
  }

  async function persistWorkspace() {
    if (!requireAuth()) return;
    await saveWorkspace(topic, { papers, landscape, gaps, projects }, false, session.access_token);
  }

  async function handleGaps(nextGaps) {
    setGaps(nextGaps);
    if (builderMode && landscape) {
      setProjects(await runBuilderMode(topic, landscape, nextGaps));
    }
  }

  return (
    <main className="px-4 py-8">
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
          builderMode={builderMode}
          onBuilderModeChange={setBuilderMode}
        />

        {(running || stage >= 5) && <Pipeline stage={stage} running={running} />}

        {error !== null && (
          <div className="rounded-card border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {landscape && (
          <section className="flex flex-col gap-6">
            <div className="flex justify-end">
              <button className="rounded-lg border border-accent px-3 py-2 text-sm font-semibold text-accent" type="button" onClick={persistWorkspace}>
                Save workspace
              </button>
            </div>
            <Overview landscape={landscape} />
            <ThemeCards themes={landscape.key_themes || []} />
            <PaperList papers={papers} />
            <BottomGrid landscape={landscape} />
            <GapFinder topic={topic} papers={papers} landscape={landscape} onGaps={handleGaps} />
            <BuilderMode projects={projects} />
          </section>
        )}
      </div>
    </main>
  );
}
