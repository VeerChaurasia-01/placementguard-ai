"""PlacementGuard AI — Streamlit Application.

Smarter Placement Decisions. Backed by Evidence.
"""

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from config import settings
from core.document_loader import (
    extract_header_hints,
    read_full_document_text,
    validate_upload_file,
)
from core.history_store import append_history, clear_history, compute_metrics, load_history
from core.pipeline import run_eligibility_check
from core.vector_store import DocumentStore


st.set_page_config(
    page_title="PlacementGuard AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def load_css() -> None:
    if settings.STYLE_CSS_PATH.exists():
        css = settings.STYLE_CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def get_store() -> DocumentStore:
    if "doc_store" not in st.session_state:
        st.session_state.doc_store = DocumentStore()
    return st.session_state.doc_store


def render_hero() -> None:
    st.markdown(
        """
        <div class="pg-hero">
            <h1>PlacementGuard AI</h1>
            <p>Smarter Placement Decisions. Backed by Evidence.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: int, tone: str = "") -> None:
    st.markdown(
        f"""
        <div class="pg-metric-card {tone}">
            <div class="pg-metric-label">{label}</div>
            <div class="pg-metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(store: DocumentStore) -> tuple[str, str, str]:
    with st.sidebar:
        st.markdown("## Navigation")
        page = st.radio(
            "Go to",
            ["Dashboard", "Eligibility Check", "Document Management"],
            label_visibility="collapsed",
        )

        st.markdown("---")
        st.markdown("### Groq API Settings")
        api_key_input = st.text_input(
            "GROQ_API_KEY",
            value=settings.GROQ_API_KEY,
            type="password",
            help="Loaded from .env by default. Enter here to override for this session.",
        )
        model_input = st.text_input(
            "GROQ_MODEL",
            value=settings.GROQ_MODEL,
            help="Configured via GROQ_MODEL in .env (e.g., llama-3.3-70b-versatile).",
        )
        if api_key_input.strip():
            st.success("API key configured", icon="✅")
        else:
            st.warning("Set GROQ_API_KEY in .env or above to run AI checks.", icon="⚠️")

        st.markdown("---")
        st.markdown("### Index Status")
        docs = store.list_documents()
        st.caption(f"Documents indexed: **{len(docs)}**")
        st.caption(f"Unique student IDs: **{store.count_student_records()}**")
        st.caption(f"Embeddings: `{settings.EMBEDDING_MODEL.split('/')[-1]}`")

    return page, api_key_input.strip(), model_input.strip()


def render_dashboard(store: DocumentStore) -> None:
    docs = store.list_documents()
    history = load_history()
    metrics = compute_metrics(history)

    c1, c2, c3 = st.columns(3)
    with c1:
        render_metric_card("Uploaded Documents", len(docs))
    with c2:
        render_metric_card("Student Records", store.count_student_records())
    with c3:
        render_metric_card("Eligibility Checks", metrics["total_checks"])

    c4, c5, c6 = st.columns(3)
    with c4:
        render_metric_card("Eligible Students", metrics["eligible"], "green")
    with c5:
        render_metric_card("Ineligible Students", metrics["ineligible"], "red")
    with c6:
        render_metric_card("Insufficient Info", metrics["insufficient_info"], "amber")

    st.markdown("### Quick Start")
    col_a, col_b = st.columns([2, 1])
    with col_a:
        if not docs:
            st.info(
                "No documents are indexed yet. Load the bundled sample dataset (10 documents, "
                "3 companies, policies, draft, superseded, correction, and 10 student records) "
                "to test all scenarios immediately."
            )
        else:
            st.success(
                f"Knowledge base is active with **{len(docs)}** documents and "
                f"**{store.count_student_records()}** unique student records."
            )
    with col_b:
        if st.button("Load Sample Dataset", type="primary", use_container_width=True):
            with st.spinner("Embedding sample documents into FAISS..."):
                loaded, msgs = store.load_sample_dataset()
            if loaded > 0:
                st.success(f"Loaded {loaded} sample documents.")
            else:
                st.info(" ".join(msgs))
            st.rerun()

    st.markdown("### Recent Eligibility Checks")
    if not history:
        st.caption("No eligibility checks recorded yet. Go to **Eligibility Check** to verify a student.")
    else:
        rows = []
        for entry in history[:15]:
            res = entry.get("result", {})
            rows.append(
                {
                    "Timestamp": entry.get("timestamp", ""),
                    "Student ID": res.get("student_id", ""),
                    "Company": res.get("company_name", ""),
                    "Decision": res.get("decision", ""),
                    "Evidence IDs": ", ".join(res.get("evidence", [])),
                    "Reason": res.get("reason", ""),
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        if st.button("Clear Check History"):
            clear_history()
            st.rerun()


def render_eligibility_check(store: DocumentStore, api_key: str, model: str) -> None:
    st.markdown("### Student Eligibility Verification")
    docs = store.list_documents()
    if not docs:
        st.warning("Please upload documents or load the sample dataset from **Dashboard** first.")
        return

    companies = store.list_companies()
    students = store.list_student_ids()

    with st.form("eligibility_form"):
        col1, col2 = st.columns(2)
        with col1:
            student_id = st.text_input(
                "Student ID *",
                placeholder="e.g., STU101",
                help=f"Known IDs in index: {', '.join(students[:10])}" if students else "",
            )
            branch_hint = st.text_input("Branch (optional)", placeholder="e.g., CSE, IT, ECE")
        with col2:
            company_name = st.text_input(
                "Company Name *",
                placeholder="e.g., ABC Technologies",
                help=f"Known companies: {', '.join(companies)}" if companies else "",
            )
            grad_year_hint = st.text_input("Graduation Year (optional)", placeholder="e.g., 2027")

        submitted = st.form_submit_button("Check Eligibility", type="primary", use_container_width=True)

    if submitted:
        if not student_id.strip() or not company_name.strip():
            st.error("Both **Student ID** and **Company Name** are required.")
        elif not api_key:
            st.error("Please configure `GROQ_API_KEY` in `.env` or in the left sidebar.")
        else:
            with st.spinner("Retrieving documents, resolving policy authority, and verifying evidence..."):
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
                    st.session_state.last_run = run
                    append_history(run.result, run.evidence_notes)
                except Exception as exc:
                    st.error(f"Eligibility check failed: {exc}")

    # Display latest result
    last_run = st.session_state.get("last_run")
    if not last_run:
        return

    res = last_run.result
    notes = last_run.evidence_notes or {}
    resolution = last_run.resolution

    decision_label_map = {
        "eligible": "✅ ELIGIBLE",
        "ineligible": "❌ INELIGIBLE",
        "insufficient_info": "⚠️ INSUFFICIENT INFORMATION",
    }
    label = decision_label_map.get(res.decision, res.decision.upper())

    st.markdown(
        f"""
        <div class="pg-decision-banner {res.decision}">
            <div class="pg-decision-title">{label} — {res.student_id} for {res.company_name}</div>
            <p class="pg-decision-reason">{res.reason}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_details, tab_evidence, tab_json = st.tabs(
        ["Criteria Analysis", "Supporting Evidence", "Structured JSON"]
    )

    with tab_details:
        if res.criteria_analysis:
            rows = []
            for c in res.criteria_analysis:
                rows.append(
                    {
                        "Criterion": c.criterion,
                        "Required": c.required,
                        "Actual": c.actual,
                        "Status": c.status,
                        "Source Document ID": c.source_document_id,
                    }
                )
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("No individual criteria rows were returned for this decision.")

        if resolution:
            with st.expander("Policy Authority Summary"):
                st.text(resolution.to_summary_text())

    with tab_evidence:
        if res.evidence:
            badges_html = "".join(
                f'<span class="pg-doc-badge">{doc_id}</span>' for doc_id in res.evidence
            )
            st.markdown(
                f'<div class="pg-badge-row">{badges_html}</div>',
                unsafe_allow_html=True,
            )
            for doc_id in res.evidence:
                meta = store.get_document(doc_id)
                note = notes.get(doc_id, "")
                title = (
                    f"{doc_id} — {meta.document_name} [{meta.document_status}]"
                    if meta
                    else doc_id
                )
                with st.expander(title, expanded=False):
                    if note:
                        st.markdown(f"**Why selected:** {note}")
                    if meta:
                        st.caption(
                            f"Type: {meta.document_type} | Company: {meta.company_name or 'N/A'} | "
                            f"Version: {meta.version} | Date: {meta.document_date or 'N/A'} | "
                            f"Source: {meta.source}"
                        )
                        content = read_full_document_text(Path(meta.file_path))
                        st.code(content, language="text")
        else:
            st.warning("No evidence documents attached.")

    with tab_json:
        st.json(res.model_dump())


def render_document_management(store: DocumentStore) -> None:
    st.markdown("### Upload New Document")
    with st.expander("Upload PDF, TXT, or CSV", expanded=True):
        uploaded_file = st.file_uploader(
            "Choose a document (max 10 MB)",
            type=["pdf", "txt", "csv"],
            help="Supported formats: PDF, TXT, CSV.",
        )

        col1, col2, col3 = st.columns(3)
        with col1:
            doc_name = st.text_input("Document Name", placeholder="Leave blank to use filename")
            company_name = st.text_input("Company Name", placeholder="e.g., ABC Technologies")
        with col2:
            doc_type = st.selectbox("Document Type", settings.VALID_DOC_TYPES)
            doc_status = st.selectbox(
                "Document Status",
                settings.VALID_STATUSES,
                index=settings.VALID_STATUSES.index("Unknown"),
                help="Do not mark unverified documents as Official.",
            )
        with col3:
            version = st.text_input("Version", value="1.0")
            doc_date = st.date_input("Document Date", value=date.today())

        c_src, c_ref, c_sup = st.columns(3)
        with c_src:
            source = st.text_input("Source", value="Placement Cell Upload")
        with c_ref:
            refs_doc = st.text_input("References Doc ID (optional)", placeholder="e.g., DOC004")
        with c_sup:
            sups_doc = st.text_input("Supersedes Doc ID (optional)", placeholder="e.g., DOC002")

        if st.button("Upload & Index Document", type="primary"):
            if uploaded_file is None:
                st.error("Please select a file to upload.")
            else:
                file_bytes = uploaded_file.getvalue()
                ok, err = validate_upload_file(uploaded_file.name, len(file_bytes))
                if not ok:
                    st.error(err)
                else:
                    safe_name = Path(uploaded_file.name).name
                    dest_path = settings.UPLOADS_DIR / safe_name
                    dest_path.write_bytes(file_bytes)

                    # Read header hints only for blank optional metadata fields
                    inferred_company = company_name.strip()
                    if dest_path.suffix.lower() == ".txt" and not inferred_company:
                        hints = extract_header_hints(dest_path.read_text(encoding="utf-8", errors="ignore"))
                        inferred_company = hints.get("company_name", "")

                    with st.spinner("Processing, chunking, and embedding into FAISS..."):
                        success, message, _ = store.add_document(
                            file_path=dest_path,
                            document_name=doc_name.strip() or safe_name,
                            document_type=doc_type,
                            company_name=inferred_company,
                            document_date=doc_date.isoformat(),
                            document_status=doc_status,
                            version=version.strip() or "1.0",
                            source=source.strip() or "Uploaded",
                            references_doc_id=refs_doc.strip() or None,
                            supersedes_doc_id=sups_doc.strip() or None,
                        )
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        # Clean up rejected duplicate file from uploads if unused
                        if dest_path.exists():
                            dest_path.unlink(missing_ok=True)
                        st.warning(message)

    st.markdown("### Indexed Documents")
    top_col1, top_col2, _ = st.columns([1.2, 1.2, 2.6])
    with top_col1:
        if st.button("Load Sample Dataset", use_container_width=True):
            with st.spinner("Loading sample documents..."):
                loaded, msgs = store.load_sample_dataset()
            st.success(f"Loaded {loaded} documents.") if loaded else st.info(" ".join(msgs))
            st.rerun()
    with top_col2:
        if st.button("Rebuild FAISS Index", use_container_width=True):
            with st.spinner("Rebuilding FAISS index from registry..."):
                ok, msg = store.rebuild_index()
            st.success(msg) if ok else st.error(msg)
            st.rerun()

    docs = store.list_documents()
    if not docs:
        st.info("No documents uploaded yet.")
        return

    table_rows = [
        {
            "ID": d.document_id,
            "Name": d.document_name,
            "Type": d.document_type,
            "Status": d.document_status,
            "Company": d.company_name or "—",
            "Version": d.version,
            "Date": d.document_date or "—",
            "Chunks": d.chunk_count,
        }
        for d in docs
    ]
    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

    st.markdown("#### Inspect or Delete Document")
    doc_ids = [d.document_id for d in docs]
    selected_id = st.selectbox(
        "Select Document ID",
        doc_ids,
        format_func=lambda x: f"{x} — {store.get_document(x).document_name}",
    )
    if selected_id:
        meta = store.get_document(selected_id)
        btn_col1, btn_col2 = st.columns([1, 4])
        with btn_col1:
            if st.button("Delete Document", type="secondary"):
                ok, msg = store.delete_document(selected_id)
                st.success(msg) if ok else st.error(msg)
                st.rerun()
        with btn_col2:
            with st.expander("Preview Document Text"):
                if meta:
                    st.code(read_full_document_text(Path(meta.file_path)), language="text")


def main() -> None:
    load_css()
    store = get_store()
    page, api_key, model = render_sidebar(store)
    render_hero()

    if page == "Dashboard":
        render_dashboard(store)
    elif page == "Eligibility Check":
        render_eligibility_check(store, api_key, model)
    elif page == "Document Management":
        render_document_management(store)


if __name__ == "__main__":
    main()
