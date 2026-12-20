"""Text cleaning and chunking while preserving document IDs and metadata."""

import re
from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import settings


def clean_text(text: str) -> str:
    """Normalize whitespace and strip non-printable control characters."""
    if not text:
        return ""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def process_documents(raw_docs: List[Document]) -> List[Document]:
    """Clean and split documents into chunks while preserving original document metadata."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: List[Document] = []
    for doc in raw_docs:
        cleaned_content = clean_text(doc.page_content)
        if not cleaned_content:
            continue

        # Keep structured CSV student rows intact if they fit within chunk size
        is_csv_row = bool(doc.metadata.get("row_student_id"))
        if is_csv_row and len(cleaned_content) <= settings.CHUNK_SIZE * 1.5:
            chunk = Document(page_content=cleaned_content, metadata=dict(doc.metadata))
            chunks.append(chunk)
            continue

        split_docs = splitter.split_documents(
            [Document(page_content=cleaned_content, metadata=dict(doc.metadata))]
        )
        for idx, split_doc in enumerate(split_docs):
            # Explicitly preserve original document_id and metadata
            split_doc.metadata["chunk_index"] = idx
            split_doc.metadata["document_id"] = doc.metadata.get("document_id", "")
            chunks.append(split_doc)

    return chunks
