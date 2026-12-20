"""Document loading, validation, hashing, and metadata extraction."""

import hashlib
import re
from pathlib import Path
from typing import List, Optional, Tuple

import pandas as pd
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

from config import settings
from core.schemas import DocumentMetadata, DocumentStatus


STUDENT_ID_PATTERN = re.compile(r"\b(STU\d{2,6})\b", re.IGNORECASE)
HEADER_PATTERNS = {
    "company_name": re.compile(r"^Company(?:\s+Name)?\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE),
    "document_date": re.compile(r"^(?:Document\s+)?Date\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE),
    "version": re.compile(r"^Version\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE),
    "source": re.compile(r"^Source\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE),
    "document_type": re.compile(r"^Document\s+Type\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE),
    "references_doc_id": re.compile(r"^References\s*:\s*(DOC\d+)", re.IGNORECASE | re.MULTILINE),
    "supersedes_doc_id": re.compile(r"^Supersedes\s*:\s*(DOC\d+)", re.IGNORECASE | re.MULTILINE),
}


def compute_file_hash(file_path: Path) -> str:
    """Compute SHA-256 hash of a file for duplicate detection."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def validate_upload_file(filename: str, size_bytes: int) -> Tuple[bool, str]:
    """Validate uploaded file extension and size."""
    ext = Path(filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(settings.ALLOWED_EXTENSIONS))
        return False, f"Unsupported file type '{ext}'. Allowed types: {allowed}."
    if size_bytes <= 0:
        return False, "Uploaded file is empty."
    if size_bytes > settings.MAX_UPLOAD_BYTES:
        return False, f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB."
    return True, ""


def extract_student_ids(text: str) -> List[str]:
    """Extract unique uppercase student IDs (e.g., STU101) from text."""
    matches = STUDENT_ID_PATTERN.findall(text or "")
    seen = set()
    result = []
    for match in matches:
        sid = match.upper()
        if sid not in seen:
            seen.add(sid)
            result.append(sid)
    return result


def extract_header_hints(text: str) -> dict:
    """Parse optional structured metadata headers from text without auto-promoting status."""
    hints: dict = {}
    sample = (text or "")[:1500]
    for key, pattern in HEADER_PATTERNS.items():
        match = pattern.search(sample)
        if match:
            val = match.group(1).strip()
            if val:
                hints[key] = val
    return hints


def normalize_status(raw_status: Optional[str]) -> DocumentStatus:
    """Validate document status; defaults unverified values to Unknown."""
    if not raw_status:
        return "Unknown"
    cleaned = raw_status.strip().capitalize()
    if cleaned in settings.VALID_STATUSES:
        return cleaned  # type: ignore[return-value]
    return "Unknown"


def load_file_as_documents(
    file_path: Path,
    metadata: DocumentMetadata,
) -> List[Document]:
    """Load a PDF, TXT, or CSV file into LangChain Document objects with full metadata."""
    ext = file_path.suffix.lower()
    base_meta = {
        "document_id": metadata.document_id,
        "document_name": metadata.document_name,
        "document_type": metadata.document_type,
        "company_name": metadata.company_name,
        "document_date": metadata.document_date,
        "document_status": metadata.document_status,
        "version": metadata.version,
        "source": metadata.source,
        "references_doc_id": metadata.references_doc_id or "",
        "supersedes_doc_id": metadata.supersedes_doc_id or "",
    }

    if ext == ".pdf":
        loader = PyPDFLoader(str(file_path))
        docs = loader.load()
        for doc in docs:
            doc.metadata.update(base_meta)
            doc.metadata["row_student_id"] = ""
        return docs

    if ext == ".txt":
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = file_path.read_text(encoding="latin-1", errors="ignore")
        return [Document(page_content=text, metadata={**base_meta, "row_student_id": ""})]

    if ext == ".csv":
        df = pd.read_csv(file_path).fillna("")
        docs: List[Document] = []
        for idx, row in df.iterrows():
            row_dict = {str(col).strip(): str(row[col]).strip() for col in df.columns}
            sid = (
                row_dict.get("student_id")
                or row_dict.get("Student ID")
                or row_dict.get("STUDENT_ID")
                or ""
            ).upper()
            lines = [f"{k}: {v}" for k, v in row_dict.items() if v != ""]
            row_text = (
                f"Document ID: {metadata.document_id}\n"
                f"Record Type: Structured Student Academic Record (Row {idx + 1})\n"
                f"Document Status: {metadata.document_status}\n"
                + "\n".join(lines)
            )
            row_meta = {**base_meta, "row_student_id": sid, "row_index": int(idx) + 1}
            docs.append(Document(page_content=row_text, metadata=row_meta))
        return docs

    raise ValueError(f"Unsupported file format: {ext}")


def read_full_document_text(file_path: Path, max_chars: int = 12000) -> str:
    """Return a clean human-readable preview of an uploaded document for UI inspection."""
    if not file_path.exists():
        return "[Document file not found on disk.]"
    ext = file_path.suffix.lower()
    try:
        if ext == ".txt":
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        elif ext == ".csv":
            df = pd.read_csv(file_path).fillna("")
            text = df.to_string(index=False)
        elif ext == ".pdf":
            loader = PyPDFLoader(str(file_path))
            pages = loader.load()
            text = "\n\n--- Page Break ---\n\n".join(p.page_content for p in pages)
        else:
            text = "[Preview unavailable for this file type.]"
    except Exception as exc:
        return f"[Error reading document: {exc}]"
    if len(text) > max_chars:
        return text[:max_chars] + "\n\n... [truncated]"
    return text
