import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { getWorkspace, listOrgWorkspaces, listOrgs, listWorkspaces } from "../api";
import { useAuth } from "../auth/AuthProvider.jsx";
import DigestModal from "./DigestModal.jsx";

export default function Sidebar({ onWorkspaceLoad }) {
  const { user, session, signOut } = useAuth();
  const [workspaces, setWorkspaces] = useState([]);
  const [teamWorkspaces, setTeamWorkspaces] = useState([]);
  const [digestsOpen, setDigestsOpen] = useState(false);
  const navigate = useNavigate();
  const token = session?.access_token;

  useEffect(() => {
    async function load() {
      if (!token) return;
      const mine = await listWorkspaces(token);
      setWorkspaces(mine);
      const orgs = await listOrgs(token);
      const shared = (await Promise.all(orgs.map((org) => listOrgWorkspaces(org.id, token)))).flat();
      setTeamWorkspaces(shared);
    }
    load();
  }, [token]);

  if (!user) return null;

  async function openWorkspace(id) {
    const row = await getWorkspace(id, token);
    onWorkspaceLoad?.(row);
    navigate("/");
  }

  return (
    <aside className="flex min-h-screen w-[240px] shrink-0 flex-col bg-chrome p-4 text-white">
      <button className="mb-4 rounded-lg bg-accent px-3 py-2 text-sm font-semibold" type="button" onClick={() => navigate("/")}>New Research</button>
      <nav className="mb-4 grid gap-2 text-sm">
        <Link to="/collision">Collision</Link>
        <Link to="/diff">Diff</Link>
        <Link to="/team">Team</Link>
        <button className="text-left" type="button" onClick={() => setDigestsOpen(true)}>Digests</button>
      </nav>
      <Section title="My Workspaces" items={workspaces} onOpen={openWorkspace} />
      <Section title="Team Workspaces" items={teamWorkspaces} onOpen={openWorkspace} />
      <div className="mt-auto border-t border-white/10 pt-4">
        <div className="mb-2 truncate text-sm">{user.email}</div>
        <button className="text-sm text-blue-200" type="button" onClick={signOut}>Sign out</button>
      </div>
      {digestsOpen && <DigestModal onClose={() => setDigestsOpen(false)} />}
    </aside>
  );
}

function Section({ title, items, onOpen }) {
  return (
    <section className="mb-4">
      <h3 className="mb-2 text-xs font-semibold uppercase text-slate-400">{title}</h3>
      <div className="grid gap-1">
        {items.map((item) => (
          <button className="truncate rounded-md px-2 py-1 text-left text-sm text-slate-200 hover:bg-white/10" type="button" key={item.id} onClick={() => onOpen(item.id)}>
            {item.topic}
          </button>
        ))}
      </div>
    </section>
  );
}
