# PlacementGuard AI — Build & Iteration Log (`PROMPTS.md`)

> Redacted summary of the prompts, testing checkpoints, bugs caught, and revisions used to build **PlacementGuard AI** for the **Context War** hackathon. No API keys or secrets are included.

---

## Phase 1: Initial Architecture & Streamlit Prototype

**Goal prompt (summary):**
> Build a complete AI-powered placement eligibility verification app (**PlacementGuard AI**) using Streamlit, LangChain, Groq API, HuggingFace sentence-transformer embeddings, FAISS, and PyPDFLoader/TXT/CSV. Return exactly `eligible`, `ineligible`, or `insufficient_info` with **1–5 unique, authoritative document IDs** as supporting evidence. Include conflict resolution (Official vs Draft vs Superseded vs Correction), prompt-injection defense, sample dataset (10 docs, 8 test cases), and automated evaluation.

**What was built:**
- Modular backend in `core/` (`schemas.py`, `document_loader.py`, `document_processor.py`, `embeddings.py`, `vector_store.py`, `retriever.py`, `policy_resolver.py`, `decision_engine.py`, `evidence_selector.py`, `history_store.py`, `pipeline.py`).
- Structured prompts in `prompts/eligibility_prompt.txt` and `prompts/evidence_prompt.txt` with `<UNTRUSTED_DOCUMENTS>` isolation.
- Sample dataset (`DOC001`–`DOC010`) covering ABC Technologies, GlobalFin Corp, Nova Systems, superseded policies, draft policy, official correction, 10 student records (`STU101`–`STU110`), contradictory unverified update (`DOC009`), and a prompt-injection test note (`DOC010`).
- Initial Streamlit UI (`app.py`, `assets/style.css`) and automated evaluation script (`tests/test_cases.py`).

**Issues caught & revised during testing:**
1. **Python environment & dependencies**: Installed all packages into a dedicated `venv` on Python 3.14 (`langchain`, `langchain-groq`, `langchain-huggingface`, `sentence-transformers`, `faiss-cpu`, `pypdf`, `pandas`, `streamlit`, `pydantic`).
2. **Offline HuggingFace Hub retry delay**: `all-MiniLM-L6-v2` was cached locally, but `sentence-transformers` attempted Hub metadata requests causing startup failures offline.
   - *Fix:* Updated `core/embeddings.py` to try `local_files_only=True` first and fall back to online download only if absent.
3. **Streamlit credentials permission issue in sandbox**: Added workspace-local `.streamlit/config.toml` (`gatherUsageStats = false`).
4. **Verification**: `python -m tests.test_cases` Stage 1 passed **8/8** (all retrieval, draft filtering, superseded detection, official correction application, missing record, and student conflict flags). Streamlit `/_stcore/health` returned `200 ok`.

---

## Phase 2: Full-Stack Migration (React + Vite + Tailwind + Flask)

**Goal prompt (summary):**
> Convert PlacementGuard AI from Streamlit into a professional full-stack web application using React.js, Vite, Tailwind CSS, Framer Motion, Lucide React, Axios, React Router, and a Flask REST API—reusing the existing `core/` AI/RAG modules without rewriting working logic.

**What was built:**
- Flask REST API in `backend/` (`app.py`, `services/store_service.py`, `routes/health.py`, `routes/dashboard.py`, `routes/documents.py`, `routes/eligibility.py`).
- Single-service SPA architecture: Flask serves both `/api/*` and the built React frontend (`frontend/dist`).
- Full React UI with persistent collapsible sidebar (`AppLayout.jsx`), **Dashboard**, **Eligibility Check**, **Evidence Viewer**, **Document Management** (drag-and-drop upload with progress, search/filters, preview & delete modals), **History**, and **Settings**.
- Added stable IDs to `core/history_store.py` (preserving existing records) and configurable `DATA_DIR` in `config/settings.py`.

**Issues caught & revised during testing:**
1. **API 404 returning SPA HTML**: Smoke testing revealed `GET /api/nonexistent` hit Flask's `404` handler and returned `index.html` (`200`).
   - *Fix:* Updated `backend/app.py` to return JSON `404` whenever `request.path.startswith("/api/")`.
2. **Verification**: `compileall` passed, `npm --prefix frontend run build` built cleanly (`frontend/dist`), and all **9/9 Flask API + SPA smoke tests** passed (including verifying `/api/settings` never leaks `GROQ_API_KEY`).

---

## Phase 3: Security Hygiene & GitHub Push

**Goal prompt (summary):**
> Add `.gitignore`, verify no Groq API key is committed in source code, push to GitHub, and clean up README.

**What was verified:**
- Added `.gitignore` excluding `.env`, `venv/`, `frontend/node_modules/`, `frontend/dist/`, and runtime data files.
- Verified `git grep -i "gsk_"` returned **0 matches** and `git ls-files .env` returned empty.
- Committed and pushed cleanly to GitHub (`VeerChaurasia-01/placementguard-ai`).

---

## Phase 4: Free Deployment & Live Model Verification

**Goal prompt (summary):**
> Configure `render.yaml` for Render Free (no Starter plan, no paid persistent disk), ensure Flask serves the built frontend with Gunicorn and `/api/health`, auto-rebuild FAISS index from bundled sample documents on restart, and test end-to-end.

**What was changed:**
- Updated `render.yaml` to `plan: free`, removed `disk:`, set `DATA_DIR=/tmp/placementguard_data`, `AUTO_LOAD_SAMPLES="true"`, CPU-only PyTorch install, single Gunicorn worker on `$PORT`.
- Updated `backend/services/store_service.py` to automatically seed `data/sample_documents/` or rebuild a missing FAISS index when `AUTO_LOAD_SAMPLES=true`.
- Added multi-stage `Dockerfile` and `.dockerignore` as an alternative free deployment path (Hugging Face Spaces, 16 GB RAM).
- Updated `README.md` with clear free-tier deployment instructions and ephemeral storage caveats.

**Issues caught & revised during testing:**
1. **Groq model `llama-3.3-70b-versatile` returned 404 (`model_not_found`)**: Running Stage 2 live LLM evaluation revealed the account did not have access to `llama-3.3-70b-versatile`.
   - *Fix:* Switched `GROQ_MODEL` to `openai/gpt-oss-120b` in `.env`, `.env.example`, and `render.yaml` and re-ran the full 8-case live evaluation.
2. **Cold-start FAISS recovery test**: Verified with a brand-new temp `DATA_DIR` and `AUTO_LOAD_SAMPLES=true` that `/api/health` returned `200 ok` with `vector_store_ready: true` and `document_count: 10`.
3. **Final End-to-End Live Groq Evaluation (`openai/gpt-oss-120b`)**:
   - **Stage 1 (Retrieval & Policy Authority)**: **8/8 passed**
   - **Stage 2 (Decision Accuracy)**: **8/8 (100.0%)**
   - **Evidence Validity**: **8/8 (100.0%)**
   - **Evidence Relevance**: **8/8 (100.0%)**
   - **Average Evidence Count**: **2.12 docs/case** (within 1–5 limit, zero duplicates, draft/superseded/injection docs excluded)
   - Case results:
     - `CASE 1`: `eligible` — `['DOC001', 'DOC008']`
     - `CASE 2`: `ineligible` — `['DOC001', 'DOC008']`
     - `CASE 3`: `ineligible` — `['DOC001', 'DOC008']`
     - `CASE 4`: `insufficient_info` — `['DOC001']`
     - `CASE 5`: `ineligible` — `['DOC001', 'DOC008']`
     - `CASE 6`: `eligible` — `['DOC001', 'DOC008']`
     - `CASE 7`: `eligible` — `['DOC004', 'DOC005', 'DOC008']`
     - `CASE 8`: `insufficient_info` — `['DOC001', 'DOC008', 'DOC009']`
