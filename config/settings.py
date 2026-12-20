"""Configuration and path settings for PlacementGuard AI."""

from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Directories (DATA_DIR overridable via env for Render persistent disk)
_env_data_dir = os.getenv("DATA_DIR", "").strip()
DATA_DIR = Path(_env_data_dir) if _env_data_dir else BASE_DIR / "data"
SAMPLE_DOCS_DIR = BASE_DIR / "data" / "sample_documents"
UPLOADS_DIR = DATA_DIR / "uploads"
FAISS_INDEX_DIR = DATA_DIR / "faiss_index"
PROMPTS_DIR = BASE_DIR / "prompts"
ASSETS_DIR = BASE_DIR / "assets"

# Persistent metadata & history files
REGISTRY_FILE = DATA_DIR / "document_registry.json"
HISTORY_FILE = DATA_DIR / "check_history.json"

# Ensure required runtime directories exist
for _dir in (DATA_DIR, SAMPLE_DOCS_DIR, UPLOADS_DIR, FAISS_INDEX_DIR, PROMPTS_DIR, ASSETS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# LLM Configuration (Groq)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

# Embedding & Vector Store Configuration
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2").strip()
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "900"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
TOP_K_RETRIEVAL = int(os.getenv("TOP_K_RETRIEVAL", "12"))

# Upload Security Constraints
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".csv"}
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "10"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

# Document Status Options
VALID_STATUSES = ("Official", "Draft", "Superseded", "Correction", "Unknown")
VALID_DOC_TYPES = (
    "Placement Policy",
    "Policy Correction",
    "Student Record",
    "Email / Note",
    "Other",
)

# Evidence Constraints
MIN_EVIDENCE = 1
MAX_EVIDENCE = 5

# Prompt paths
ELIGIBILITY_PROMPT_PATH = PROMPTS_DIR / "eligibility_prompt.txt"
EVIDENCE_PROMPT_PATH = PROMPTS_DIR / "evidence_prompt.txt"
STYLE_CSS_PATH = ASSETS_DIR / "style.css"
