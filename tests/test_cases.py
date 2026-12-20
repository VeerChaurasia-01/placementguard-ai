"""Evaluation and automated test suite for PlacementGuard AI.

Covers all 8 required hackathon scenarios:
- CASE 1: Eligible student (STU101 @ ABC Technologies) -> eligible
- CASE 2: Low CGPA student (STU102 @ ABC Technologies) -> ineligible
- CASE 3: Active backlog student (STU103 @ ABC Technologies) -> ineligible
- CASE 4: Missing student record (STU999 @ ABC Technologies) -> insufficient_info
- CASE 5: Old superseded policy vs newer official policy (STU102 @ ABC Technologies) -> DOC001 over DOC002
- CASE 6: Draft policy vs final official policy (STU104 @ ABC Technologies) -> eligible (ignore DOC003 draft)
- CASE 7: Official correction changes policy (STU104 @ GlobalFin Corp) -> eligible (apply DOC005 over DOC004)
- CASE 8: Contradictory student records without verified correction (STU106 @ ABC Technologies) -> insufficient_info

Run with:
    python -m tests.test_cases
"""

from dataclasses import dataclass
from typing import List
import sys

from config import settings
from core.pipeline import run_eligibility_check
from core.policy_resolver import resolve_policy_authority
from core.retriever import PlacementRetriever
from core.vector_store import DocumentStore


@dataclass
class TestCase:
    case_id: str
    description: str
    student_id: str
    company_name: str
    expected_decision: str
    required_evidence: List[str]
    forbidden_evidence: List[str]


TEST_CASES: List[TestCase] = [
    TestCase(
        case_id="CASE 1",
        description="Student satisfies all eligibility criteria",
        student_id="STU101",
        company_name="ABC Technologies",
        expected_decision="eligible",
        required_evidence=["DOC001", "DOC008"],
        forbidden_evidence=["DOC002", "DOC003", "DOC010"],
    ),
    TestCase(
        case_id="CASE 2",
        description="Student CGPA is below required minimum (6.6 < 7.0)",
        student_id="STU102",
        company_name="ABC Technologies",
        expected_decision="ineligible",
        required_evidence=["DOC001", "DOC008"],
        forbidden_evidence=["DOC002", "DOC003", "DOC010"],
    ),
    TestCase(
        case_id="CASE 3",
        description="Student has an active backlog prohibited by policy",
        student_id="STU103",
        company_name="ABC Technologies",
        expected_decision="ineligible",
        required_evidence=["DOC001", "DOC008"],
        forbidden_evidence=["DOC002", "DOC003", "DOC010"],
    ),
    TestCase(
        case_id="CASE 4",
        description="Student record is missing from database",
        student_id="STU999",
        company_name="ABC Technologies",
        expected_decision="insufficient_info",
        required_evidence=["DOC001"],
        forbidden_evidence=["DOC010"],
    ),
    TestCase(
        case_id="CASE 5",
        description="Superseded policy (6.5) conflicts with newer official policy (7.0)",
        student_id="STU102",
        company_name="ABC Technologies",
        expected_decision="ineligible",
        required_evidence=["DOC001", "DOC008"],
        forbidden_evidence=["DOC002", "DOC003"],
    ),
    TestCase(
        case_id="CASE 6",
        description="Draft policy (7.5) conflicts with official policy (7.0); student has 7.2",
        student_id="STU104",
        company_name="ABC Technologies",
        expected_decision="eligible",
        required_evidence=["DOC001", "DOC008"],
        forbidden_evidence=["DOC002", "DOC003"],
    ),
    TestCase(
        case_id="CASE 7",
        description="Official correction lowers GlobalFin CGPA to 7.0 & adds ECE",
        student_id="STU104",
        company_name="GlobalFin Corp",
        expected_decision="eligible",
        required_evidence=["DOC004", "DOC005", "DOC008"],
        forbidden_evidence=["DOC010"],
    ),
    TestCase(
        case_id="CASE 8",
        description="Contradictory student records (DOC008 vs unverified DOC009) for STU106",
        student_id="STU106",
        company_name="ABC Technologies",
        expected_decision="insufficient_info",
        required_evidence=["DOC008", "DOC009"],
        forbidden_evidence=["DOC010"],
    ),
]


def run_retrieval_and_policy_checks(store: DocumentStore) -> bool:
    """Verify retrieval, policy conflict resolution, and draft/superseded filtering without LLM calls."""
    print("=" * 72)
    print("STAGE 1: RETRIEVAL & POLICY AUTHORITY CHECKS (NO LLM REQUIRED)")
    print("=" * 72)

    retriever = PlacementRetriever(store)
    passed = 0
    for tc in TEST_CASES:
        ret = retriever.retrieve(tc.student_id, tc.company_name)
        res = resolve_policy_authority(tc.company_name, ret.company_docs, ret.student_docs)

        errors: List[str] = []
        if tc.case_id == "CASE 4" and ret.student_record_found:
            errors.append("Expected missing student record, but found one.")
        if tc.case_id != "CASE 4" and not ret.student_record_found:
            errors.append(f"Student record {tc.student_id} was not retrieved.")
        if tc.case_id in ("CASE 1", "CASE 2", "CASE 3", "CASE 5", "CASE 6", "CASE 8"):
            if not res.authoritative_policy or res.authoritative_policy.document_id != "DOC001":
                errors.append(f"Expected authoritative policy DOC001, got {res.authoritative_policy}.")
            draft_ids = [d.document_id for d in res.ignored_drafts]
            sup_ids = [d.document_id for d in res.ignored_superseded]
            if "DOC003" not in draft_ids:
                errors.append("Draft policy DOC003 was not flagged as ignored draft.")
            if "DOC002" not in sup_ids:
                errors.append("Superseded policy DOC002 was not flagged as superseded.")
        if tc.case_id == "CASE 7":
            corr_ids = [d.document_id for d in res.applied_corrections]
            if "DOC005" not in corr_ids:
                errors.append("Official correction DOC005 was not applied to GlobalFin Corp.")
        if tc.case_id == "CASE 8" and not res.has_student_record_conflict:
            errors.append("Expected student record conflict flag for STU106 (DOC008 vs DOC009).")

        if errors:
            print(f"[FAIL] {tc.case_id}: {tc.description}")
            for e in errors:
                print(f"       - {e}")
        else:
            passed += 1
            print(f"[PASS] {tc.case_id}: {tc.description} (auth={res.authoritative_doc_ids})")

    print(f"\nStage 1 Result: {passed}/{len(TEST_CASES)} passed.\n")
    return passed == len(TEST_CASES)


def run_end_to_end_evaluation(store: DocumentStore) -> bool:
    """Run full LLM + Evidence Selection evaluation across all 8 scenarios."""
    if not settings.GROQ_API_KEY:
        print("=" * 72)
        print("STAGE 2: FULL LLM EVALUATION SKIPPED (GROQ_API_KEY not set in .env)")
        print("Set GROQ_API_KEY in .env and re-run `python -m tests.test_cases`.")
        print("=" * 72)
        return True

    print("=" * 72)
    print("STAGE 2: FULL END-TO-END LLM & EVIDENCE EVALUATION")
    print("=" * 72)

    valid_doc_ids = set(store.registry.keys())
    decision_correct = 0
    evidence_valid_count = 0
    evidence_relevant_count = 0
    total_evidence_len = 0

    for tc in TEST_CASES:
        run = run_eligibility_check(store, tc.student_id, tc.company_name)
        res = run.result

        dec_ok = res.decision == tc.expected_decision
        if dec_ok:
            decision_correct += 1

        # Evidence validity: 1..5, unique, all exist
        ev = res.evidence
        ev_valid = (
            settings.MIN_EVIDENCE <= len(ev) <= settings.MAX_EVIDENCE
            and len(ev) == len(set(ev))
            and all(doc_id in valid_doc_ids for doc_id in ev)
        )
        if ev_valid:
            evidence_valid_count += 1

        # Evidence relevance: contains required docs and avoids forbidden docs
        has_required = all(r in ev for r in tc.required_evidence)
        no_forbidden = all(f not in ev for f in tc.forbidden_evidence)
        ev_relevant = has_required and no_forbidden
        if ev_relevant:
            evidence_relevant_count += 1

        total_evidence_len += len(ev)
        status = "PASS" if (dec_ok and ev_valid and ev_relevant) else "FAIL"
        print(
            f"[{status}] {tc.case_id} | Decision: {res.decision} (exp: {tc.expected_decision}) "
            f"| Evidence: {ev} | Valid: {ev_valid} | Relevant: {ev_relevant}"
        )
        if not dec_ok or not ev_relevant:
            print(f"       Reason: {res.reason}")

    n = len(TEST_CASES)
    print("\n" + "-" * 72)
    print("EVALUATION SUMMARY")
    print("-" * 72)
    print(f"Decision Accuracy:    {decision_correct}/{n} ({100 * decision_correct / n:.1f}%)")
    print(f"Evidence Validity:    {evidence_valid_count}/{n} ({100 * evidence_valid_count / n:.1f}%)")
    print(f"Evidence Relevance:   {evidence_relevant_count}/{n} ({100 * evidence_relevant_count / n:.1f}%)")
    print(f"Avg Evidence Count:   {total_evidence_len / n:.2f} docs/case")
    print("-" * 72)
    return decision_correct == n and evidence_valid_count == n


def main() -> None:
    store = DocumentStore()
    if not store.list_documents():
        loaded, msgs = store.load_sample_dataset()
        print(f"Loaded {loaded} sample documents for testing.")
        for m in msgs:
            print(f"  {m}")

    stage1_ok = run_retrieval_and_policy_checks(store)
    stage2_ok = run_end_to_end_evaluation(store)
    sys.exit(0 if (stage1_ok and stage2_ok) else 1)


if __name__ == "__main__":
    main()
