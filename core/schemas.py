"""Pydantic schemas for strict structured validation across PlacementGuard AI."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


DecisionType = Literal["eligible", "ineligible", "insufficient_info"]
CriterionStatus = Literal["satisfied", "not_satisfied", "unknown"]
DocumentStatus = Literal["Official", "Draft", "Superseded", "Correction", "Unknown"]


class DocumentMetadata(BaseModel):
    document_id: str
    document_name: str
    document_type: str = "Other"
    company_name: str = ""
    document_date: str = ""
    document_status: DocumentStatus = "Unknown"
    version: str = "1.0"
    source: str = "Uploaded"
    file_path: str = ""
    file_hash: str = ""
    chunk_count: int = 0
    student_ids: List[str] = Field(default_factory=list)
    references_doc_id: Optional[str] = None
    supersedes_doc_id: Optional[str] = None
    is_sample: bool = False


class CriterionAnalysis(BaseModel):
    criterion: str
    required: str
    actual: str
    status: CriterionStatus
    source_document_id: str = ""


class EligibilityResult(BaseModel):
    student_id: str
    company_name: str
    decision: DecisionType
    reason: str
    evidence: List[str] = Field(default_factory=list)
    criteria_analysis: List[CriterionAnalysis] = Field(default_factory=list)

    @field_validator("evidence")
    @classmethod
    def deduplicate_evidence(cls, value: List[str]) -> List[str]:
        seen = set()
        unique = []
        for item in value:
            doc_id = str(item).strip()
            if doc_id and doc_id not in seen:
                seen.add(doc_id)
                unique.append(doc_id)
        return unique


class EvidenceSelectionOutput(BaseModel):
    selected_evidence: List[str] = Field(default_factory=list)
    evidence_notes: dict[str, str] = Field(default_factory=dict)
    sufficient: bool = True
    adjusted_reason: Optional[str] = None
