"""Post-decision evidence selection and auditing module.

Ensures the smallest set (1 to 5 unique valid IDs) of authoritative documents
that directly proves the eligibility decision.
"""

import json
from typing import Dict, List, Optional, Tuple

from config import settings
from core.decision_engine import _extract_json_object, get_groq_llm
from core.policy_resolver import PolicyResolution
from core.schemas import DocumentMetadata, EligibilityResult, EvidenceSelectionOutput


def _dedupe_valid(
    candidate_ids: List[str],
    allowed_set: set[str],
    non_auth_set: set[str],
    decision: str,
) -> List[str]:
    """Keep only unique valid IDs, excluding drafts/superseded when decision is definitive."""
    seen = set()
    cleaned: List[str] = []
    for raw in candidate_ids:
        doc_id = str(raw).strip().upper()
        if not doc_id or doc_id in seen or doc_id not in allowed_set:
            continue
        if decision in ("eligible", "ineligible") and doc_id in non_auth_set:
            continue
        seen.add(doc_id)
        cleaned.append(doc_id)
    return cleaned[: settings.MAX_EVIDENCE]


def select_minimal_evidence(
    result: EligibilityResult,
    resolution: PolicyResolution,
    allowed_doc_ids: List[str],
    registry: Dict[str, DocumentMetadata],
    documents_context: str,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Tuple[EligibilityResult, Dict[str, str]]:
    """Run a separate evidence-auditing pass and enforce strict evidence guardrails."""
    allowed_set = {d.strip().upper() for d in allowed_doc_ids if d in registry}
    non_auth_set = {d.strip().upper() for d in resolution.non_authoritative_doc_ids}
    notes: Dict[str, str] = {}

    if not allowed_set:
        result.decision = "insufficient_info"
        result.evidence = []
        result.reason = "No valid supporting documents were retrieved from the knowledge base."
        return result, notes

    # Step 1: Ask the Evidence Selection Auditor (Groq LLM) to prune to minimal evidence
    audit_output: Optional[EvidenceSelectionOutput] = None
    try:
        template = settings.EVIDENCE_PROMPT_PATH.read_text(encoding="utf-8")
        prompt = template.format(
            allowed_ids=", ".join(sorted(allowed_set)),
            student_id=result.student_id,
            company_name=result.company_name,
            decision=result.decision,
            reason=result.reason,
            criteria_json=json.dumps([c.model_dump() for c in result.criteria_analysis], indent=2),
            initial_evidence=json.dumps(result.evidence),
            documents_context=documents_context,
        )
        llm = get_groq_llm(api_key=api_key, model=model)
        resp = llm.invoke(prompt)
        raw_text = resp.content if hasattr(resp, "content") else str(resp)
        parsed = json.loads(_extract_json_object(str(raw_text)))
        audit_output = EvidenceSelectionOutput.model_validate(parsed)
    except Exception:
        audit_output = None

    # Step 2: Merge audited selection with deterministic authority guardrails
    if audit_output is not None:
        selected = _dedupe_valid(
            audit_output.selected_evidence, allowed_set, non_auth_set, result.decision
        )
        notes = {
            str(k).strip().upper(): str(v).strip()
            for k, v in audit_output.evidence_notes.items()
            if str(k).strip().upper() in selected
        }
        if not audit_output.sufficient and result.decision in ("eligible", "ineligible"):
            result.decision = "insufficient_info"
            if audit_output.adjusted_reason:
                result.reason = audit_output.adjusted_reason
    else:
        selected = _dedupe_valid(result.evidence, allowed_set, non_auth_set, result.decision)

    # Guarantee authoritative policy and applied corrections are included when they exist
    if result.decision in ("eligible", "ineligible"):
        for auth_id in resolution.authoritative_doc_ids:
            if auth_id in allowed_set and auth_id not in selected and len(selected) < settings.MAX_EVIDENCE:
                selected.insert(0, auth_id)
                meta = registry.get(auth_id)
                if meta and auth_id not in notes:
                    role = "Applied official policy correction" if meta.document_status == "Correction" else "Authoritative placement policy"
                    notes[auth_id] = f"{role}: {meta.document_name}."

    # Guarantee at least 1 valid evidence ID when documents exist
    if not selected:
        fallback_candidates = (
            resolution.authoritative_doc_ids
            + [d.document_id for d in resolution.student_official_docs]
            + [d.document_id for d in resolution.student_unverified_docs]
            + sorted(allowed_set)
        )
        selected = _dedupe_valid(fallback_candidates, allowed_set, set(), "insufficient_info")

    # Trim strictly to MAX_EVIDENCE (5)
    selected = selected[: settings.MAX_EVIDENCE]

    # Populate concise default notes for any selected ID missing an explanation
    for doc_id in selected:
        if doc_id not in notes:
            meta = registry.get(doc_id)
            if meta:
                notes[doc_id] = f"{meta.document_status} {meta.document_type}: {meta.document_name}"

    # Validate criteria source_document_id references
    for criterion in result.criteria_analysis:
        cid = criterion.source_document_id.strip().upper()
        if cid not in registry:
            criterion.source_document_id = selected[0] if selected else ""

    # If still no valid evidence, enforce insufficient_info
    if not selected:
        result.decision = "insufficient_info"
        result.reason = "Decision could not be supported by valid document evidence."

    result.evidence = selected
    return result, notes
