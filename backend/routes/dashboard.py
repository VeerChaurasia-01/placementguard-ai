"""Dashboard analytics API routes."""

from flask import Blueprint, jsonify

from core.history_store import compute_metrics, load_history
from backend.services.store_service import get_document_store, get_public_groq_status

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("/stats")
def dashboard_stats():
    store = get_document_store()
    docs = store.list_documents()
    history = load_history()
    metrics = compute_metrics(history)
    total_chunks = sum(d.chunk_count for d in docs)

    recent_checks = []
    for entry in history[:10]:
        res = entry.get("result", {})
        recent_checks.append(
            {
                "id": entry.get("id", ""),
                "timestamp": entry.get("timestamp", ""),
                "student_id": res.get("student_id", ""),
                "company_name": res.get("company_name", ""),
                "decision": res.get("decision", ""),
                "reason": res.get("reason", ""),
                "evidence_count": len(res.get("evidence", [])),
                "evidence": res.get("evidence", []),
            }
        )

    status_breakdown: dict[str, int] = {}
    for d in docs:
        status_breakdown[d.document_status] = status_breakdown.get(d.document_status, 0) + 1

    return jsonify(
        {
            "total_documents": len(docs),
            "total_student_records": store.count_student_records(),
            "total_checks": metrics["total_checks"],
            "eligible": metrics["eligible"],
            "ineligible": metrics["ineligible"],
            "insufficient_info": metrics["insufficient_info"],
            "total_chunks": total_chunks,
            "companies": store.list_companies(),
            "status_breakdown": status_breakdown,
            "recent_checks": recent_checks,
            "system_status": {
                "groq": get_public_groq_status(),
                "vector_db": {
                    "ready": store.vector_store is not None,
                    "status": "ready" if store.vector_store is not None else "empty",
                    "chunks": total_chunks,
                },
                "indexing": {
                    "status": "indexed" if len(docs) > 0 and store.vector_store is not None else "idle",
                    "documents": len(docs),
                },
            },
        }
    )
