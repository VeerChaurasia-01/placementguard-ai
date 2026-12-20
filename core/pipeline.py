"""End-to-end eligibility verification pipeline connecting all PlacementGuard AI modules."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from core.decision_engine import evaluate_eligibility
from core.evidence_selector import select_minimal_evidence
from core.policy_resolver import PolicyResolution, resolve_policy_authority
from core.retriever import PlacementRetriever, RetrievalResult, format_chunks_for_prompt
from core.schemas import EligibilityResult
from core.vector_store import DocumentStore


@dataclass
class VerificationRun:
    result: EligibilityResult
    evidence_notes: Dict[str, str] = field(default_factory=dict)
    resolution: Optional[PolicyResolution] = None
    retrieval: Optional[RetrievalResult] = None


def run_eligibility_check(
    store: DocumentStore,
    student_id: str,
    company_name: str,
    branch_hint: str = "",
    grad_year_hint: str = "",
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> VerificationRun:
    """Execute retrieval -> policy resolution -> LLM decision -> evidence selection."""
    sid = student_id.strip().upper()
    company = company_name.strip()

    if not sid:
        raise ValueError("Please enter a valid Student ID.")
    if not company:
        raise ValueError("Please enter a valid Company Name.")

    retriever = PlacementRetriever(store)
    retrieval = retriever.retrieve(
        student_id=sid,
        company_name=company,
        branch_hint=branch_hint,
        grad_year_hint=grad_year_hint,
    )

    resolution = resolve_policy_authority(
        company_name=company,
        company_docs=retrieval.company_docs,
        student_docs=retrieval.student_docs,
    )

    documents_context = format_chunks_for_prompt(retrieval.retrieved_chunks, store.registry)
    policy_summary = resolution.to_summary_text()

    # Run LLM decision engine
    raw_result = evaluate_eligibility(
        student_id=sid,
        company_name=company,
        policy_summary=policy_summary,
        documents_context=documents_context,
        branch_hint=branch_hint,
        grad_year_hint=grad_year_hint,
        api_key=api_key,
        model=model,
    )

    # Hard guardrail: unresolved policy conflict cannot yield eligible/ineligible
    if resolution.has_unresolved_policy_conflict and raw_result.decision in ("eligible", "ineligible"):
        raw_result.decision = "insufficient_info"
        raw_result.reason = (
            "Authoritative company policy could not be uniquely determined. "
            + " ".join(resolution.conflict_details)
        )

    # Hard guardrail: missing student record cannot yield eligible/ineligible
    if not retrieval.student_record_found and raw_result.decision in ("eligible", "ineligible"):
        raw_result.decision = "insufficient_info"
        raw_result.reason = f"No academic record found for student {sid} in the uploaded documents."

    # Separate post-decision evidence selection stage
    final_result, evidence_notes = select_minimal_evidence(
        result=raw_result,
        resolution=resolution,
        allowed_doc_ids=retrieval.retrieved_doc_ids,
        registry=store.registry,
        documents_context=documents_context,
        api_key=api_key,
        model=model,
    )

    return VerificationRun(
        result=final_result,
        evidence_notes=evidence_notes,
        resolution=resolution,
        retrieval=retrieval,
    )
