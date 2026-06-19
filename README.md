# ML Research Landscape Agent

A full-stack FastAPI and React app that turns a research topic into a four-stage ML research landscape:

1. Search papers
2. Rerank by importance
3. Extract structured paper notes
4. Synthesize a field map

## Backend

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 3002
```

The backend runs on `http://localhost:3002`.

The app only uses a local Ollama-compatible LLM for rerank, extract, and synthesize. arXiv search still calls the public arXiv API.

```bash
ollama pull llama3.1:8b
ollama serve
```

Set this in `backend/.env`:

```bash
LOCAL_LLM_URL=http://localhost:11434/api/generate
LOCAL_LLM_MODEL=llama3.1:8b
```

If the local LLM is unavailable or returns invalid JSON, the backend falls back to deterministic local heuristics so the SSE run still completes.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs on `http://localhost:3001`.

## Supabase

Create a Supabase project, run `backend/db/migrations/001_initial.sql` in the SQL editor, then set these values in `backend/.env`:

```bash
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
RESEND_API_KEY=
FRONTEND_URL=http://localhost:3001
```

Use `frontend/.env` for browser auth keys:

```bash
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
```
