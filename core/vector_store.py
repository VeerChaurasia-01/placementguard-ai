"""FAISS vector store and document registry management."""

import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from config import settings
from core.document_loader import (
    compute_file_hash,
    extract_student_ids,
    load_file_as_documents,
    normalize_status,
)
from core.document_processor import process_documents
from core.embeddings import get_embeddings
from core.schemas import DocumentMetadata


class DocumentStore:
    """Manages uploaded documents, persistent metadata registry, and FAISS index."""

    def __init__(self) -> None:
        self.registry_path: Path = settings.REGISTRY_FILE
        self.index_dir: Path = settings.FAISS_INDEX_DIR
        self.registry: Dict[str, DocumentMetadata] = self._load_registry()
        self.vector_store: Optional[FAISS] = self._load_index()

    def _load_registry(self) -> Dict[str, DocumentMetadata]:
        if not self.registry_path.exists():
            return {}
        try:
            raw = json.loads(self.registry_path.read_text(encoding="utf-8"))
            return {doc_id: DocumentMetadata(**data) for doc_id, data in raw.items()}
        except Exception:
            return {}

    def _save_registry(self) -> None:
        payload = {doc_id: meta.model_dump() for doc_id, meta in self.registry.items()}
        self.registry_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _load_index(self) -> Optional[FAISS]:
        index_file = self.index_dir / "index.faiss"
        pkl_file = self.index_dir / "index.pkl"
        if not (index_file.exists() and pkl_file.exists()):
            return None
        try:
            return FAISS.load_local(
                str(self.index_dir),
                get_embeddings(),
                allow_dangerous_deserialization=True,
            )
        except Exception:
            return None

    def _save_index(self) -> None:
        if self.vector_store is not None:
            self.index_dir.mkdir(parents=True, exist_ok=True)
            self.vector_store.save_local(str(self.index_dir))

    def _clear_index_files(self) -> None:
        if self.index_dir.exists():
            shutil.rmtree(self.index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.vector_store = None

    def next_document_id(self) -> str:
        """Generate the next sequential unique document ID (e.g., DOC011)."""
        max_num = 0
        for doc_id in self.registry:
            if doc_id.upper().startswith("DOC"):
                suffix = doc_id[3:]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
        return f"DOC{max_num + 1:03d}"

    def find_duplicate_by_hash(self, file_hash: str) -> Optional[DocumentMetadata]:
        """Return existing metadata if an identical file has already been uploaded."""
        for meta in self.registry.values():
            if meta.file_hash and meta.file_hash == file_hash:
                return meta
        return None

    def list_documents(self) -> List[DocumentMetadata]:
        """Return all registered documents sorted by document_id."""
        return sorted(self.registry.values(), key=lambda m: m.document_id)

    def get_document(self, doc_id: str) -> Optional[DocumentMetadata]:
        return self.registry.get(doc_id)

    def list_companies(self) -> List[str]:
        companies = {m.company_name.strip() for m in self.registry.values() if m.company_name.strip()}
        return sorted(companies)

    def list_student_ids(self) -> List[str]:
        students = set()
        for m in self.registry.values():
            students.update(m.student_ids)
        return sorted(students)

    def count_student_records(self) -> int:
        return len(self.list_student_ids())

    def add_document(
        self,
        file_path: Path,
        document_name: str,
        document_type: str = "Other",
        company_name: str = "",
        document_date: str = "",
        document_status: str = "Unknown",
        version: str = "1.0",
        source: str = "Uploaded",
        references_doc_id: Optional[str] = None,
        supersedes_doc_id: Optional[str] = None,
        document_id: Optional[str] = None,
        is_sample: bool = False,
        allow_duplicate: bool = False,
    ) -> Tuple[bool, str, Optional[DocumentMetadata]]:
        """Ingest a single file, chunk it, embed into FAISS, and persist metadata."""
        if not file_path.exists():
            return False, f"File not found: {file_path}", None

        file_hash = compute_file_hash(file_path)
        if not allow_duplicate:
            dup = self.find_duplicate_by_hash(file_hash)
            if dup is not None:
                return (
                    False,
                    f"Duplicate file detected. Already registered as {dup.document_id} ({dup.document_name}).",
                    dup,
                )

        doc_id = document_id or self.next_document_id()
        meta = DocumentMetadata(
            document_id=doc_id,
            document_name=document_name.strip() or file_path.name,
            document_type=document_type.strip() or "Other",
            company_name=company_name.strip(),
            document_date=document_date.strip(),
            document_status=normalize_status(document_status),
            version=version.strip() or "1.0",
            source=source.strip() or "Uploaded",
            file_path=str(file_path),
            file_hash=file_hash,
            references_doc_id=(references_doc_id or "").strip() or None,
            supersedes_doc_id=(supersedes_doc_id or "").strip() or None,
            is_sample=is_sample,
        )

        raw_docs = load_file_as_documents(file_path, meta)
        chunks = process_documents(raw_docs)
        if not chunks:
            return False, "No readable text could be extracted from this file.", None

        # Collect student IDs mentioned in the document
        student_ids = set()
        for c in chunks:
            row_sid = (c.metadata.get("row_student_id") or "").upper()
            if row_sid:
                student_ids.add(row_sid)
            student_ids.update(extract_student_ids(c.page_content))
        meta.student_ids = sorted(student_ids)
        meta.chunk_count = len(chunks)

        # Add to FAISS
        embeddings = get_embeddings()
        if self.vector_store is None:
            self.vector_store = FAISS.from_documents(chunks, embeddings)
        else:
            self.vector_store.add_documents(chunks)

        self.registry[doc_id] = meta
        self._save_registry()
        self._save_index()
        return True, f"Indexed {doc_id} ({len(chunks)} chunks).", meta

    def delete_document(self, doc_id: str) -> Tuple[bool, str]:
        """Remove a document from the registry and rebuild the FAISS index."""
        if doc_id not in self.registry:
            return False, f"Document {doc_id} not found."

        meta = self.registry.pop(doc_id)
        # Only delete files stored inside data/uploads (preserve sample_documents)
        try:
            fp = Path(meta.file_path)
            if fp.exists() and settings.UPLOADS_DIR in fp.resolve().parents:
                fp.unlink()
        except Exception:
            pass

        self._save_registry()
        ok, msg = self.rebuild_index()
        if not ok:
            return False, f"Removed {doc_id} from registry, but index rebuild failed: {msg}"
        return True, f"Deleted {doc_id} and rebuilt FAISS index."

    def rebuild_index(self) -> Tuple[bool, str]:
        """Rebuild the entire FAISS vector index from all registered documents."""
        all_chunks: List[Document] = []
        for meta in self.list_documents():
            fp = Path(meta.file_path)
            if not fp.exists():
                continue
            raw_docs = load_file_as_documents(fp, meta)
            chunks = process_documents(raw_docs)
            meta.chunk_count = len(chunks)
            all_chunks.extend(chunks)

        self._clear_index_files()
        if not all_chunks:
            self._save_registry()
            return True, "Registry is empty. FAISS index cleared."

        self.vector_store = FAISS.from_documents(all_chunks, get_embeddings())
        self._save_registry()
        self._save_index()
        return True, f"Rebuilt FAISS index with {len(all_chunks)} chunks across {len(self.registry)} documents."

    def load_sample_dataset(self) -> Tuple[int, List[str]]:
        """Load the bundled sample dataset from data/sample_documents/sample_manifest.json."""
        manifest_path = settings.SAMPLE_DOCS_DIR / "sample_manifest.json"
        if not manifest_path.exists():
            return 0, ["Sample manifest not found."]

        entries = json.loads(manifest_path.read_text(encoding="utf-8"))
        loaded = 0
        messages: List[str] = []

        # Temporarily collect all chunks to build the index in one fast batch
        new_chunks: List[Document] = []
        new_metas: List[DocumentMetadata] = []
        for entry in entries:
            doc_id = entry["document_id"]
            if doc_id in self.registry:
                messages.append(f"Skipped {doc_id} (already loaded).")
                continue
            fp = settings.SAMPLE_DOCS_DIR / entry["filename"]
            if not fp.exists():
                messages.append(f"Missing sample file: {entry['filename']}")
                continue

            file_hash = compute_file_hash(fp)
            meta = DocumentMetadata(
                document_id=doc_id,
                document_name=entry["document_name"],
                document_type=entry.get("document_type", "Other"),
                company_name=entry.get("company_name", ""),
                document_date=entry.get("document_date", ""),
                document_status=normalize_status(entry.get("document_status")),
                version=entry.get("version", "1.0"),
                source=entry.get("source", "Sample Dataset"),
                file_path=str(fp),
                file_hash=file_hash,
                references_doc_id=entry.get("references_doc_id"),
                supersedes_doc_id=entry.get("supersedes_doc_id"),
                is_sample=True,
            )
            raw_docs = load_file_as_documents(fp, meta)
            chunks = process_documents(raw_docs)
            student_ids = set()
            for c in chunks:
                row_sid = (c.metadata.get("row_student_id") or "").upper()
                if row_sid:
                    student_ids.add(row_sid)
                student_ids.update(extract_student_ids(c.page_content))
            meta.student_ids = sorted(student_ids)
            meta.chunk_count = len(chunks)
            new_chunks.extend(chunks)
            new_metas.append(meta)
            loaded += 1

        if new_chunks:
            embeddings = get_embeddings()
            if self.vector_store is None:
                self.vector_store = FAISS.from_documents(new_chunks, embeddings)
            else:
                self.vector_store.add_documents(new_chunks)
            for meta in new_metas:
                self.registry[meta.document_id] = meta
            self._save_registry()
            self._save_index()
            messages.append(f"Loaded {loaded} sample documents ({len(new_chunks)} chunks).")

        return loaded, messages

    def get_document_chunks(self, doc_id: str) -> List[Document]:
        """Reload chunks for a specific registered document (used for exact metadata hits)."""
        meta = self.registry.get(doc_id)
        if not meta:
            return []
        fp = Path(meta.file_path)
        if not fp.exists():
            return []
        raw_docs = load_file_as_documents(fp, meta)
        return process_documents(raw_docs)

    def get_student_csv_rows(self, student_id: str) -> List[Document]:
        """Directly fetch exact student record rows from CSV files for reliability."""
        target = student_id.strip().upper()
        matched: List[Document] = []
        for meta in self.list_documents():
            fp = Path(meta.file_path)
            if fp.suffix.lower() != ".csv" or not fp.exists():
                continue
            try:
                raw_docs = load_file_as_documents(fp, meta)
                for doc in raw_docs:
                    if (doc.metadata.get("row_student_id") or "").upper() == target:
                        matched.append(doc)
            except Exception:
                continue
        return matched
