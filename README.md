# PlacementGuard AI

**Smarter Placement Decisions. Backed by Evidence.**

PlacementGuard AI is a full-stack AI web application built for the **Context War** problem statement of the Klymb Vibe Code Hackathon. It determines whether a student is eligible for a company's placement drive by analyzing official policies, superseded revisions, unapproved drafts, official corrections, and student academic records—returning a verifiable decision backed by the **smallest necessary set of unique document IDs (1–5)**.

## Architecture

- **Frontend**: React.js (Vite), Tailwind CSS, Framer Motion, Lucide React, Axios, React Router
- **Backend**: Python, Flask REST API, Gunicorn (production), serves the built React SPA
- **AI / RAG Core (reused intact)**: LangChain, Groq API (`ChatGroq`), HuggingFace `all-MiniLM-L6-v2` embeddings, FAISS vector database, `PyPDFLoader` + TXT + CSV ingestion, policy conflict resolver, and post-decision minimal-evidence auditor

## Project Structure

```text
Klymb/
├── backend/
│   ├── app.py                 # Flask app factory + SPA static serving
│   ├── requirements.txt       # Production Python dependencies
│   ├── routes/
│   │   ├── health.py          # /api/health, /api/settings, /api/settings/test-groq
│   │   ├── dashboard.py       # /api/dashboard/stats
│   │   ├── documents.py       # /api/documents/*
│   │   └── eligibility.py     # /api/eligibility/*
│   └── services/
│       └── store_service.py   # Thread-safe DocumentStore & server-side Groq config
├── frontend/
│   ├── src/
│   │   ├── components/        # Badges, EvidenceViewer, Modal, DocumentPreviewModal, StatCard, Toast
│   │   ├── layouts/           # Persistent collapsible AppLayout sidebar
│   │   ├── pages/             # Dashboard, Eligibility, Documents, History, Settings
│   │   ├── services/api.js    # Axios API client
│   │   └── App.jsx
│   ├── package.json
│   └── vite.config.js
├── core/                      # Existing AI/RAG engine (preserved intact)
├── config/settings.py         # Env-driven config
├── prompts/                   # Prompt-injection-safe LLM templates
├── data/
│   ├── sample_documents/      # 10 sample docs (DOC001–DOC010)
│   ├── uploads/
│   └── faiss_index/
├── tests/test_cases.py        # 8-scenario evaluation suite
└── .env.example
```

## Local Development (Windows PowerShell)

### 1. Backend Setup & Run
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r backend\requirements.txt

Copy-Item .env.example .env
# Edit .env and set your GROQ_API_KEY and GROQ_MODEL (e.g., llama-3.3-70b-versatile)

python -m backend.app
```
Backend runs at `http://127.0.0.1:5000`.

### 2. Frontend Setup & Run (Development with HMR)
In a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173` (proxies `/api` to Flask on port `5000`).

### 3. Production Build (Single Service Mode)
```powershell
cd frontend
npm run build
cd ..
.\venv\Scripts\python.exe -m backend.app
```
Open `http://localhost:5000` — Flask serves both the built React app and `/api/*`.

## Free Deployment on Render

This repository includes a single-service **`render.yaml`** configured for the **Render Free** plan (`plan: free`, no paid disk).

### Important Free-Tier Notes
- **Ephemeral storage:** Render Free has no persistent disk. Uploaded files, generated history, and the runtime FAISS index are stored in `/tmp/placementguard_data` and reset whenever the service restarts or redeploys.
- **Automatic sample rebuild:** With `AUTO_LOAD_SAMPLES=true`, the backend automatically reloads the bundled `data/sample_documents/` and rebuilds the FAISS index on startup if the index is empty or missing.
- **Cold starts & memory:** Free instances sleep after inactivity and have 512 MB RAM; `render.yaml` installs CPU-only PyTorch and runs a single Gunicorn worker (`--workers 1`) to minimize memory usage.

### Steps to Deploy
1. Push your latest code to GitHub (make sure `.env` is **not** committed).
2. Go to [Render Dashboard](https://dashboard.render.com) → **New → Blueprint**.
3. Connect this GitHub repository — Render reads `render.yaml` automatically.
4. When prompted for environment variables, set:
   - `GROQ_API_KEY` = your Groq API key (`gsk_...`)
5. Click **Apply** and wait for the build to complete.
6. Verify deployment:
   - Open `https://<your-service>.onrender.com/api/health` → confirm `"status": "ok"`.
   - Open `https://<your-service>.onrender.com` → the React app loads with sample documents indexed.

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/api/health` | Backend, FAISS & Groq status |
| `GET` | `/api/dashboard/stats` | Real KPI metrics, recent checks & system status |
| `GET` | `/api/documents` | List/search/filter indexed documents |
| `GET` | `/api/documents/<doc_id>` | Metadata + full readable document content |
| `POST` | `/api/documents/upload` | Upload PDF/TXT/CSV & index into FAISS |
| `DELETE` | `/api/documents/<doc_id>` | Delete document & rebuild FAISS index |
| `POST` | `/api/documents/reindex` | Rebuild entire FAISS vector index |
| `POST` | `/api/documents/load-samples` | Load bundled 10-document sample dataset |
| `POST` | `/api/eligibility/check` | Run full RAG + conflict resolution + evidence audit |
| `GET` | `/api/eligibility/history` | List/filter saved eligibility checks |
| `GET` | `/api/eligibility/history/<id>` | Full detail + enriched evidence for a check |
| `DELETE` | `/api/eligibility/history` | Clear saved history |
| `GET/POST` | `/api/settings` | Read non-secret settings / update server-side Groq config |
| `POST` | `/api/settings/test-groq` | Live Groq API connectivity check |

## Automated Evaluation

```powershell
.\venv\Scripts\python.exe -m tests.test_cases
```
