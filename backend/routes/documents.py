"""Document management API routes."""

from datetime import date
from pathlib import Path

from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from config import settings
from core.document_loader import (
    extract_header_hints,
    read_full_document_text,
    validate_upload_file,
)
from backend.services.store_service import get_document_store

documents_bp = Blueprint("documents", __name__, url_prefix="/api/documents")


@documents_bp.get("")
def list_documents():
    store = get_document_store()
    search = (request.args.get("search") or "").strip().lower()
    status_filter = (request.args.get("status") or "").strip().lower()
    type_filter = (request.args.get("type") or "").strip().lower()

    docs = store.list_documents()
    items = []
    for d in docs:
        if search:
            hay = f"{d.document_id} {d.document_name} {d.company_name} {d.source}".lower()
            if search not in hay:
                continue
        if status_filter and status_filter != "all" and d.document_status.lower() != status_filter:
            continue
        if type_filter and type_filter != "all" and d.document_type.lower() != type_filter:
            continue
        items.append(d.model_dump())

    return jsonify(
        {
            "documents": items,
            "total": len(items),
            "companies": store.list_companies(),
            "students": store.list_student_ids(),
        }
    )


@documents_bp.get("/<doc_id>")
def get_document_detail(doc_id: str):
    store = get_document_store()
    meta = store.get_document(doc_id.strip().upper())
    if meta is None:
        return jsonify({"error": f"Document '{doc_id}' not found."}), 404

    content = read_full_document_text(Path(meta.file_path), max_chars=25000)
    return jsonify(
        {
            "document": meta.model_dump(),
            "content": content,
        }
    )


@documents_bp.post("/upload")
def upload_document():
    if "file" not in request.files:
        return jsonify({"error": "No file part provided in request."}), 400

    uploaded = request.files["file"]
    if not uploaded or not uploaded.filename:
        return jsonify({"error": "No file selected."}), 400

    filename = secure_filename(uploaded.filename)
    if not filename:
        return jsonify({"error": "Invalid filename."}), 400

    file_bytes = uploaded.read()
    ok, err = validate_upload_file(filename, len(file_bytes))
    if not ok:
        return jsonify({"error": err}), 400

    dest_path = settings.UPLOADS_DIR / filename
    dest_path.write_bytes(file_bytes)

    doc_name = (request.form.get("document_name") or "").strip() or filename
    doc_type = (request.form.get("document_type") or "Other").strip()
    doc_status = (request.form.get("document_status") or "Unknown").strip()
    company_name = (request.form.get("company_name") or "").strip()
    version = (request.form.get("version") or "1.0").strip()
    doc_date = (request.form.get("document_date") or date.today().isoformat()).strip()
    source = (request.form.get("source") or "Web Upload").strip()
    refs_doc = (request.form.get("references_doc_id") or "").strip() or None
    sups_doc = (request.form.get("supersedes_doc_id") or "").strip() or None

    if dest_path.suffix.lower() == ".txt" and not company_name:
        hints = extract_header_hints(dest_path.read_text(encoding="utf-8", errors="ignore"))
        company_name = hints.get("company_name", "")

    store = get_document_store()
    success, message, meta = store.add_document(
        file_path=dest_path,
        document_name=doc_name,
        document_type=doc_type,
        company_name=company_name,
        document_date=doc_date,
        document_status=doc_status,
        version=version,
        source=source,
        references_doc_id=refs_doc,
        supersedes_doc_id=sups_doc,
    )

    if not success:
        # Remove unused duplicate file
        if meta is None or Path(meta.file_path).resolve() != dest_path.resolve():
            dest_path.unlink(missing_ok=True)
        return jsonify({"error": message}), 409

    return (
        jsonify(
            {
                "message": message,
                "document": meta.model_dump() if meta else None,
            }
        ),
        201,
    )


@documents_bp.delete("/<doc_id>")
def delete_document(doc_id: str):
    store = get_document_store()
    ok, msg = store.delete_document(doc_id.strip().upper())
    if not ok:
        status = 404 if "not found" in msg.lower() else 500
        return jsonify({"error": msg}), status
    return jsonify({"message": msg})


@documents_bp.post("/reindex")
def reindex_documents():
    store = get_document_store()
    ok, msg = store.rebuild_index()
    if not ok:
        return jsonify({"error": msg}), 500
    return jsonify(
        {
            "message": msg,
            "document_count": len(store.list_documents()),
            "total_chunks": sum(d.chunk_count for d in store.list_documents()),
        }
    )


@documents_bp.post("/load-samples")
def load_samples():
    store = get_document_store()
    loaded, messages = store.load_sample_dataset()
    return jsonify(
        {
            "loaded": loaded,
            "messages": messages,
            "document_count": len(store.list_documents()),
        }
    )
