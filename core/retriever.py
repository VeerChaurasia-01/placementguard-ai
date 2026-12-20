"""Hybrid retrieval engine combining FAISS semantic search with metadata filtering."""

from dataclasses import dataclass, field
from typing import Dict, List, Set

from langchain_core.documents import Document

from config import settings
from core.schemas import DocumentMetadata
from core.vector_store import DocumentStore


@dataclass
class RetrievalResult:
    student_id: str
    company_name: str
    company_docs: List[DocumentMetadata] = field(default_factory=list)
    student_docs: List[DocumentMetadata] = field(default_factory=list)
    retrieved_chunks: List[Document] = field(default_factory=list)
    retrieved_doc_ids: List[str] = field(default_factory=list)
    student_record_found: bool = False


def _company_matches(doc_company: str, target_company: str) -> bool:
    if not doc_company or not target_company:
        return False
    a = doc_company.strip().lower()
    b = target_company.strip().lower()
    return a == b or a in b or b in a


def _chunk_key(doc: Document) -> str:
    return f"{doc.metadata.get('document_id', '')}::{doc.metadata.get('row_student_id', '')}::{hash(doc.page_content[:120])}"


class PlacementRetriever:
    """Retrieves only relevant policy, correction, and student record chunks."""

    def __init__(self, store: DocumentStore) -> None:
        self.store = store

    def retrieve(
        self,
        student_id: str,
        company_name: str,
        branch_hint: str = "",
        grad_year_hint: str = "",
        top_k: int | None = None,
    ) -> RetrievalResult:
        sid = student_id.strip().upper()
        company = company_name.strip()
        k = top_k or settings.TOP_K_RETRIEVAL

        result = RetrievalResult(student_id=sid, company_name=company)
        seen_chunks: Set[str] = set()
        seen_doc_ids: Set[str] = set()

        def add_chunk(chunk: Document) -> None:
            doc_id = str(chunk.metadata.get("document_id", "")).strip()
            if not doc_id or doc_id not in self.store.registry:
                return
            key = _chunk_key(chunk)
            if key in seen_chunks:
                return
            seen_chunks.add(key)
            result.retrieved_chunks.append(chunk)
            seen_doc_ids.add(doc_id)

        # 1. Exact metadata match for company policies & corrections
        for meta in self.store.list_documents():
            if _company_matches(meta.company_name, company):
                result.company_docs.append(meta)
                for chunk in self.store.get_document_chunks(meta.document_id):
                    add_chunk(chunk)

        # 2. Exact structured student row match from CSV files
        csv_rows = self.store.get_student_csv_rows(sid)
        for row_doc in csv_rows:
            add_chunk(row_doc)
            doc_id = row_doc.metadata.get("document_id", "")
            meta = self.store.get_document(doc_id)
            if meta and meta not in result.student_docs:
                result.student_docs.append(meta)
                result.student_record_found = True

        # 3. Exact student ID mention match in unstructured docs (TXT/PDF updates, emails, corrections)
        for meta in self.store.list_documents():
            if sid in [s.upper() for s in meta.student_ids]:
                if meta not in result.student_docs:
                    result.student_docs.append(meta)
                    result.student_record_found = True
                for chunk in self.store.get_document_chunks(meta.document_id):
                    row_sid = (chunk.metadata.get("row_student_id") or "").upper()
                    if row_sid and row_sid != sid:
                        continue
                    if not row_sid or row_sid == sid:
                        if sid in chunk.page_content.upper() or meta.document_type in ("Email / Note", "Policy Correction"):
                            add_chunk(chunk)

        # 4. FAISS semantic search (scoped carefully to avoid pulling unrelated companies)
        if self.store.vector_store is not None:
            query = (
                f"Placement eligibility policy for {company}. "
                f"CGPA, active backlogs, previous backlogs, branch {branch_hint}, graduation year {grad_year_hint}. "
                f"Student record for {sid}."
            )
            try:
                semantic_hits = self.store.vector_store.similarity_search(query, k=k)
            except Exception:
                semantic_hits = []

            for doc in semantic_hits:
                doc_company = str(doc.metadata.get("company_name", "")).strip()
                row_sid = str(doc.metadata.get("row_student_id", "")).strip().upper()
                content_upper = doc.page_content.upper()

                # Skip rows belonging explicitly to a different student
                if row_sid and row_sid != sid:
                    continue
                # Skip policies belonging explicitly to a different company
                if doc_company and not _company_matches(doc_company, company):
                    continue
                # For generic non-company docs, only keep if relevant to this student or company
                if not doc_company:
                    is_student_hit = sid in content_upper
                    is_company_hit = bool(company) and company.lower() in doc.page_content.lower()
                    if not (is_student_hit or is_company_hit):
                        continue
                    if is_student_hit:
                        meta = self.store.get_document(doc.metadata.get("document_id", ""))
                        if meta and meta not in result.student_docs:
                            result.student_docs.append(meta)
                            result.student_record_found = True

                add_chunk(doc)

        result.retrieved_doc_ids = sorted(seen_doc_ids)
        return result


def format_chunks_for_prompt(
    chunks: List[Document],
    registry: Dict[str, DocumentMetadata],
    max_chars: int = 16000,
) -> str:
    """Format retrieved chunks cleanly with document metadata headers for LLM prompts."""
    blocks: List[str] = []
    total_len = 0
    for chunk in chunks:
        doc_id = str(chunk.metadata.get("document_id", "")).strip()
        meta = registry.get(doc_id)
        header = (
            f"---\n"
            f"DOCUMENT_ID: {doc_id}\n"
            f"NAME: {meta.document_name if meta else chunk.metadata.get('document_name', '')}\n"
            f"TYPE: {meta.document_type if meta else chunk.metadata.get('document_type', '')}\n"
            f"STATUS: {meta.document_status if meta else chunk.metadata.get('document_status', 'Unknown')}\n"
            f"VERSION: {meta.version if meta else chunk.metadata.get('version', '')}\n"
            f"DATE: {meta.document_date if meta else chunk.metadata.get('document_date', '')}\n"
            f"COMPANY: {meta.company_name if meta else chunk.metadata.get('company_name', '')}\n"
            f"SOURCE: {meta.source if meta else chunk.metadata.get('source', '')}\n"
        )
        if meta and meta.supersedes_doc_id:
            header += f"SUPERSEDES: {meta.supersedes_doc_id}\n"
        if meta and meta.references_doc_id:
            header += f"REFERENCES: {meta.references_doc_id}\n"
        block = f"{header}CONTENT:\n{chunk.page_content.strip()}\n"
        if total_len + len(block) > max_chars:
            break
        blocks.append(block)
        total_len += len(block)
    return "\n".join(blocks) if blocks else "[No relevant documents retrieved.]"
