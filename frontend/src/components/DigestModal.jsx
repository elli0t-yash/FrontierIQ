import { useEffect, useState } from "react";
import { createDigest, deleteDigest, listDigests } from "../api";
import { useAuth } from "../auth/AuthProvider.jsx";

export default function DigestModal({ onClose }) {
  const { session } = useAuth();
  const token = session?.access_token;
  const [items, setItems] = useState([]);
  const [topic, setTopic] = useState("");
  const [email, setEmail] = useState("");
  const [frequency, setFrequency] = useState("weekly");

  async function load() {
    if (token) setItems(await listDigests(token));
  }

  useEffect(() => {
    load();
  }, [token]);

  async function add() {
    await createDigest(topic, email, frequency, token);
    setTopic("");
    await load();
  }

  async function remove(id) {
    await deleteDigest(id, token);
    await load();
  }

  return (
    <div className="fixed inset-0 z-40 grid place-items-center bg-slate-950/50 px-4">
      <div className="w-full max-w-lg rounded-card border border-cardBorder bg-white p-5 shadow-xl">
        <div className="mb-4 flex justify-between">
          <h2 className="text-lg font-semibold">Digests</h2>
          <button type="button" onClick={onClose}>Close</button>
        </div>
        <div className="grid gap-2">
          {items.map((item) => (
            <div className="rounded-lg border border-slate-200 p-3" key={item.id}>
              <div className="font-semibold">{item.topic}</div>
              <div className="text-sm text-slate-500">{item.frequency} · {item.last_sent_at || "never sent"}</div>
              <button className="mt-2 text-sm text-red-600" type="button" onClick={() => remove(item.id)}>Delete</button>
            </div>
          ))}
        </div>
        <div className="mt-4 grid gap-2">
          <input className="rounded-lg border px-3 py-2" value={topic} onChange={(event) => setTopic(event.target.value)} placeholder="Topic" />
          <input className="rounded-lg border px-3 py-2" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email" />
          <select className="rounded-lg border px-3 py-2" value={frequency} onChange={(event) => setFrequency(event.target.value)}>
            <option value="weekly">weekly</option>
            <option value="biweekly">biweekly</option>
          </select>
          <button className="rounded-lg bg-accent px-4 py-2 font-semibold text-white" type="button" onClick={add}>Add subscription</button>
        </div>
      </div>
    </div>
  );
}
