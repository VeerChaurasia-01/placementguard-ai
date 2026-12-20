"""Eligibility verification and history API routes."""

from flask import Blueprint, jsonify, request

from core.history_store import append_history, clear_history, get_history_entry, load_history
from core.pipeline import run_eligibility_check
from backend.services.store_service import get_document_store, get_groq_config

eligibility_bp = Blueprint("eligibility", __name__, url_prefix="/api/eligibility")


def _enrich_evidence(store, evidence_ids: list[str], evidence_notes: dict[str, str]) -> list[dict]:
    enriched = []
    for doc_id in evidence_ids:
        meta = store.get_document(doc_id)
        enriched.append(
            {
                "document_id": doc_id,
                "document_name": meta.document_name if meta else doc_id,
                "document_type": meta.document_type if meta else "Unknown",
                "document_status": meta.document_status if meta else "Unknown",
                "company_name": meta.company_name if meta else "",
                "document_date": meta.document_date if meta else "",
                "version": meta.version if meta else "",
                "source": meta.source if meta else "",
                "explanation": evidence_notes.get(doc_id, ""),
            }
        )
    return enriched


@eligibility_bp.post("/check")
def check_eligibility():
    data = request.get_json(silent=True) or {}
    student_id = str(data.get("student_id") or "").strip().upper()
    company_name = str(data.get("company_name") or "").strip()
    branch_hint = str(data.get("branch_hint") or "").strip()
    grad_year_hint = str(data.get("grad_year_hint") or "").strip()

    if not student_id:
        return jsonify({"error": "Student ID is required."}), 400
    if not company_name:
        return jsonify({"error": "Company Name is required."}), 400

    store = get_document_store()
    if not store.list_documents():
        return (
            jsonify(
                {
                    "error": "No documents are indexed yet. Upload documents or load the sample dataset first."
                }
            ),
            400,
        )

    api_key, model = get_groq_config()
    if not api_key:
        return (
            jsonify(
                {
                    "error": "GROQ_API_KEY is not configured on the backend. Add it in .env or Settings."
                }
            ),
            400,
        )

    try:
        run = run_eligibility_check(
            store=store,
            student_id=student_id,
            company_name=company_name,
            branch_hint=branch_hint,
            grad_year_hint=grad_year_hint,
            api_key=api_key,
            model=model,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Eligibility verification failed: {exc}"}), 500

    entry = append_history(run.result, run.evidence_notes)
    enriched_evidence = _enrich_evidence(store, run.result.evidence, run.evidence_notes)

    policy_summary = None
    if run.resolution is not None:
        policy_summary = {
            "authoritative_doc_ids": run.resolution.authoritative_doc_ids,
            "ignored_draft_ids": [d.document_id for d in run.resolution.ignored_drafts],
            "ignored_superseded_ids": [d.document_id for d in run.resolution.ignored_superseded],
            "has_unresolved_policy_conflict": run.resolution.has_unresolved_policy_conflict,
            "has_student_record_conflict": run.resolution.has_student_record_conflict,
            "conflict_details": run.resolution.conflict_details,
            "summary_text": run.resolution.to_summary_text(),
        }

    return jsonify(
        {
            "history_id": entry["id"],
            "timestamp": entry["timestamp"],
            "result": run.result.model_dump(),
            "evidence_details": enriched_evidence,
            "policy_resolution": policy_summary,
        }
    )


@eligibility_bp.get("/history")
def list_history():
    store = get_document_store()
    search = (request.args.get("search") or "").strip().lower()
    decision_filter = (request.args.get("decision") or "").strip().lower()

    history = load_history()
    items = []
    for entry in history:
        res = entry.get("result", {})
        if search:
            hay = f"{res.get('student_id', '')} {res.get('company_name', '')} {res.get('reason', '')}".lower()
            if search not in hay:
                continue
        if decision_filter and decision_filter != "all" and res.get("decision", "").lower() != decision_filter:
            continue
        items.append(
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

    return jsonify({"history": items, "total": len(items)})


@eligibility_bp.get("/history/<entry_id>")
def history_detail(entry_id: str):
    entry = get_history_entry(entry_id)
    if entry is None:
        return jsonify({"error": f"History record '{entry_id}' not found."}), 404

    store = get_document_store()
    res = entry.get("result", {})
    notes = entry.get("evidence_notes", {})
    return jsonify(
        {
            "id": entry.get("id", ""),
            "timestamp": entry.get("timestamp", ""),
            "result": res,
            "evidence_details": _enrich_evidence(store, res.get("evidence", []), notes),
        }
    )


@eligibility_bp.delete("/history")
def delete_all_history():
    clear_history()
    return jsonify({"message": "Eligibility history cleared."})
