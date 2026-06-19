import { createContext, useContext, useEffect, useState } from "react";
import { createClient } from "@supabase/supabase-js";

const AuthContext = createContext(null);

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || "";
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || "";
export const supabase = supabaseUrl && supabaseAnonKey ? createClient(supabaseUrl, supabaseAnonKey) : null;

export function AuthProvider({ children }) {
  const [session, setSession] = useState(null);
  const [user, setUser] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);

  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setUser(data.session?.user || null);
    });
    const { data } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession);
      setUser(nextSession?.user || null);
      if (nextSession) setModalOpen(false);
    });
    return () => data.subscription.unsubscribe();
  }, []);

  async function signIn(email, password) {
    if (!supabase) throw new Error("Supabase frontend env vars are missing");
    return supabase.auth.signInWithPassword({ email, password });
  }

  async function signUp(email, password) {
    if (!supabase) throw new Error("Supabase frontend env vars are missing");
    return supabase.auth.signUp({ email, password });
  }

  async function signOut() {
    if (supabase) await supabase.auth.signOut();
  }

  function requireAuth() {
    if (!user) {
      setModalOpen(true);
      return false;
    }
    return true;
  }

  return (
    <AuthContext.Provider value={{ user, session, signIn, signUp, signOut, requireAuth, openAuth: () => setModalOpen(true) }}>
      {children}
      {modalOpen && <AuthModal onClose={() => setModalOpen(false)} />}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}

function AuthModal({ onClose }) {
  const { signIn, signUp } = useAuth();
  const [mode, setMode] = useState("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit() {
    setError("");
    const result = mode === "signin" ? await signIn(email, password) : await signUp(email, password);
    if (result.error) setError(result.error.message);
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/50 px-4">
      <div className="w-full max-w-sm rounded-card border border-cardBorder bg-white p-5 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold">{mode === "signin" ? "Sign in" : "Create account"}</h2>
          <button className="text-sm text-slate-500" type="button" onClick={onClose}>Close</button>
        </div>
        <div className="grid gap-3">
          <input className="rounded-lg border border-slate-200 px-3 py-2" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Email" />
          <input className="rounded-lg border border-slate-200 px-3 py-2" value={password} onChange={(event) => setPassword(event.target.value)} type="password" placeholder="Password" />
          {error && <p className="text-sm text-red-600">{error}</p>}
          <button className="rounded-lg bg-accent px-4 py-2 font-semibold text-white" type="button" onClick={submit}>
            {mode === "signin" ? "Sign in" : "Sign up"}
          </button>
          <button className="text-sm text-accent" type="button" onClick={() => setMode(mode === "signin" ? "signup" : "signin")}>
            {mode === "signin" ? "Need an account?" : "Already have an account?"}
          </button>
        </div>
      </div>
    </div>
  );
}
