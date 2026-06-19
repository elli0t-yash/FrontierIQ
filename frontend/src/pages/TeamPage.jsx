import { useEffect, useState } from "react";
import { createOrg, inviteMember, listOrgWorkspaces, listOrgs } from "../api";
import { useAuth } from "../auth/AuthProvider.jsx";

export default function TeamPage() {
  const { user, session, requireAuth } = useAuth();
  const [orgs, setOrgs] = useState([]);
  const [selected, setSelected] = useState(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [workspaces, setWorkspaces] = useState([]);
  const token = session?.access_token;

  async function load() {
    if (!token) return;
    const next = await listOrgs(token);
    setOrgs(next);
    if (next[0]) setSelected(next[0]);
  }

  useEffect(() => {
    if (user) load();
  }, [user, token]);

  useEffect(() => {
    if (selected && token) listOrgWorkspaces(selected.id, token).then(setWorkspaces);
  }, [selected, token]);

  if (!user) return <div className="p-6"><button className="rounded-lg bg-accent px-4 py-2 text-white" onClick={requireAuth} type="button">Sign in for teams</button></div>;

  async function addOrg() {
    await createOrg(name, token);
    setName("");
    await load();
  }

  async function addMember() {
    if (selected) await inviteMember(selected.id, email, token);
    setEmail("");
  }

  return (
    <div className="mx-auto grid max-w-[980px] gap-5 p-6">
      <section className="rounded-card border bg-white p-4">
        <h2 className="font-semibold">Create org</h2>
        <div className="mt-3 flex gap-2"><input className="flex-1 rounded-lg border px-3 py-2" value={name} onChange={(e) => setName(e.target.value)} /><button className="rounded-lg bg-accent px-4 text-white" onClick={addOrg} type="button">Create</button></div>
      </section>
      <section className="rounded-card border bg-white p-4">
        <h2 className="font-semibold">Organisations</h2>
        <div className="mt-2 flex flex-wrap gap-2">{orgs.map((org) => <button className="tag" key={org.id} onClick={() => setSelected(org)} type="button">{org.name}</button>)}</div>
      </section>
      {selected && <section className="rounded-card border bg-white p-4"><h2 className="font-semibold">Invite member to {selected.name}</h2><div className="mt-3 flex gap-2"><input className="flex-1 rounded-lg border px-3 py-2" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" /><button className="rounded-lg bg-accent px-4 text-white" onClick={addMember} type="button">Invite</button></div></section>}
      <section className="grid gap-3 md:grid-cols-2">{workspaces.map((workspace) => <article className="rounded-card border bg-white p-4" key={workspace.id}><h3 className="font-semibold">{workspace.topic}</h3><p className="text-sm text-slate-500">{workspace.created_at}</p></article>)}</section>
    </div>
  );
}
