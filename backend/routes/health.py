"""Health and settings API routes."""

from flask import Blueprint, jsonify, request

from config import settings
from backend.services.store_service import (
    get_document_store,
    get_public_groq_status,
    probe_groq_connection,
    update_groq_config,
)

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health_check():
    store = get_document_store()
    docs = store.list_documents()
    faiss_ready = store.vector_store is not None
    return jsonify(
        {
            "status": "ok",
            "service": "PlacementGuard AI API",
            "vector_store_ready": faiss_ready,
            "document_count": len(docs),
            "student_record_count": store.count_student_records(),
            "groq": get_public_groq_status(),
        }
    )


@health_bp.get("/settings")
def get_settings():
    store = get_document_store()
    docs = store.list_documents()
    total_chunks = sum(d.chunk_count for d in docs)
    return jsonify(
        {
            "groq": get_public_groq_status(),
            "embeddings": {
                "model": settings.EMBEDDING_MODEL,
                "chunk_size": settings.CHUNK_SIZE,
                "chunk_overlap": settings.CHUNK_OVERLAP,
                "top_k": settings.TOP_K_RETRIEVAL,
            },
            "index": {
                "vector_store_ready": store.vector_store is not None,
                "document_count": len(docs),
                "total_chunks": total_chunks,
                "student_count": store.count_student_records(),
                "index_dir": str(settings.FAISS_INDEX_DIR.name),
            },
            "upload": {
                "allowed_extensions": sorted(settings.ALLOWED_EXTENSIONS),
                "max_upload_mb": settings.MAX_UPLOAD_MB,
            },
        }
    )


@health_bp.post("/settings")
def update_settings():
    data = request.get_json(silent=True) or {}
    api_key = data.get("groq_api_key")
    model = data.get("groq_model")

    if api_key is not None and not isinstance(api_key, str):
        return jsonify({"error": "groq_api_key must be a string."}), 400
    if model is not None and not isinstance(model, str):
        return jsonify({"error": "groq_model must be a string."}), 400

    updated = update_groq_config(api_key=api_key, model=model)
    return jsonify(
        {
            "message": "Settings updated for the active server session.",
            "groq": get_public_groq_status(),
            **updated,
        }
    )


@health_bp.post("/settings/test-groq")
def test_groq():
    result = probe_groq_connection()
    status_code = 200 if result.get("connected") else 400
    return jsonify(result), status_code
