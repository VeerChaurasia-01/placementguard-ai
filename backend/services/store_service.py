"""Thread-safe singleton service wrapping PlacementGuard AI core modules."""

import os
import threading
from typing import Dict, Tuple

from config import settings
from core.vector_store import DocumentStore


_store_lock = threading.Lock()
_store_instance: DocumentStore | None = None

# Runtime overrides for Groq settings (kept server-side in memory; never exposed to client)
_config_lock = threading.Lock()
_runtime_groq_key: str = settings.GROQ_API_KEY
_runtime_groq_model: str = settings.GROQ_MODEL


def get_document_store() -> DocumentStore:
    """Return the shared DocumentStore instance, initializing it lazily."""
    global _store_instance
    if _store_instance is None:
        with _store_lock:
            if _store_instance is None:
                _store_instance = DocumentStore()
                auto_load = os.getenv("AUTO_LOAD_SAMPLES", "false").lower() == "true"
                # Stateless/free-tier recovery: seed sample docs or rebuild missing FAISS index
                if auto_load:
                    try:
                        if not _store_instance.list_documents():
                            _store_instance.load_sample_dataset()
                        elif _store_instance.vector_store is None:
                            _store_instance.rebuild_index()
                    except Exception:
                        pass
    return _store_instance


def get_groq_config() -> Tuple[str, str]:
    """Return (api_key, model_name) for backend use only."""
    with _config_lock:
        return _runtime_groq_key.strip(), _runtime_groq_model.strip()


def update_groq_config(api_key: str | None = None, model: str | None = None) -> Dict[str, object]:
    """Update runtime Groq configuration safely on the backend."""
    global _runtime_groq_key, _runtime_groq_model
    with _config_lock:
        if api_key is not None and api_key.strip():
            _runtime_groq_key = api_key.strip()
        if model is not None and model.strip():
            _runtime_groq_model = model.strip()
        return {
            "groq_configured": bool(_runtime_groq_key.strip()),
            "groq_model": _runtime_groq_model.strip(),
        }


def get_public_groq_status() -> Dict[str, object]:
    """Return non-sensitive Groq configuration status for the frontend."""
    key, model = get_groq_config()
    return {
        "configured": bool(key),
        "model": model,
        "status": "configured" if key else "missing_api_key",
    }


def probe_groq_connection() -> Dict[str, object]:
    """Perform a real lightweight connection test against the configured Groq API."""
    key, model = get_groq_config()
    if not key:
        return {
            "connected": False,
            "status": "missing_api_key",
            "model": model,
            "message": "GROQ_API_KEY is not configured on the backend.",
        }
    try:
        from langchain_groq import ChatGroq

        llm = ChatGroq(api_key=key, model=model, temperature=0.0, max_tokens=5)
        llm.invoke("Reply with OK.")
        return {
            "connected": True,
            "status": "connected",
            "model": model,
            "message": f"Successfully connected to Groq ({model}).",
        }
    except Exception as exc:
        return {
            "connected": False,
            "status": "error",
            "model": model,
            "message": f"Groq connection failed: {exc}",
        }
