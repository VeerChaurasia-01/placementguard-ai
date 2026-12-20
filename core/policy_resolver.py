"""Policy authority hierarchy and conflict resolution engine."""

from dataclasses import dataclass, field
from datetime import datetime
import re
from typing import List, Optional, Tuple

from core.schemas import DocumentMetadata


def _parse_date(date_str: str) -> datetime:
    if not date_str:
        return datetime.min
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%Y", "%Y.%m.%d"):
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    return datetime.min


def _parse_version(version_str: str) -> Tuple[int, ...]:
    if not version_str:
        return (0,)
    nums = re.findall(r"\d+", version_str)
    if not nums:
        return (0,)
    return tuple(int(n) for n in nums[:4])


@dataclass
class PolicyResolution:
    company_name: str
    authoritative_policy: Optional[DocumentMetadata] = None
    applied_corrections: List[DocumentMetadata] = field(default_factory=list)
    ignored_drafts: List[DocumentMetadata] = field(default_factory=list)
    ignored_superseded: List[DocumentMetadata] = field(default_factory=list)
    unverified_policies: List[DocumentMetadata] = field(default_factory=list)
    student_official_docs: List[DocumentMetadata] = field(default_factory=list)
    student_unverified_docs: List[DocumentMetadata] = field(default_factory=list)
    has_unresolved_policy_conflict: bool = False
    has_student_record_conflict: bool = False
    conflict_details: List[str] = field(default_factory=list)

    @property
    def authoritative_doc_ids(self) -> List[str]:
        ids: List[str] = []
        if self.authoritative_policy:
            ids.append(self.authoritative_policy.document_id)
        for corr in self.applied_corrections:
            if corr.document_id not in ids:
                ids.append(corr.document_id)
        return ids

    @property
    def non_authoritative_doc_ids(self) -> List[str]:
        ids = [d.document_id for d in self.ignored_drafts]
        ids.extend(d.document_id for d in self.ignored_superseded)
        return ids

    def to_summary_text(self) -> str:
        lines: List[str] = [f"Target Company: {self.company_name}"]
        if self.authoritative_policy:
            p = self.authoritative_policy
            lines.append(
                f"- Primary Authoritative Policy: {p.document_id} ({p.document_name}, "
                f"v{p.version}, {p.document_date}, Status: {p.document_status})"
            )
        else:
            lines.append("- Primary Authoritative Policy: NONE FOUND")

        if self.applied_corrections:
            for c in self.applied_corrections:
                ref = f", references {c.references_doc_id}" if c.references_doc_id else ""
                lines.append(
                    f"- Applied Official Correction: {c.document_id} ({c.document_name}, "
                    f"v{c.version}, {c.document_date}{ref})"
                )

        if self.ignored_superseded:
            sup_str = ", ".join(f"{d.document_id} (v{d.version})" for d in self.ignored_superseded)
            lines.append(f"- Ignored Superseded Policies: {sup_str}")

        if self.ignored_drafts:
            dr_str = ", ".join(f"{d.document_id} (v{d.version})" for d in self.ignored_drafts)
            lines.append(f"- Ignored Draft Policies (NOT authoritative): {dr_str}")

        if self.unverified_policies:
            unv_str = ", ".join(d.document_id for d in self.unverified_policies)
            lines.append(f"- Unverified Company Notes/Docs: {unv_str}")

        if self.student_official_docs:
            lines.append(
                "- Official Student Record Docs: "
                + ", ".join(f"{d.document_id} ({d.document_date})" for d in self.student_official_docs)
            )
        if self.student_unverified_docs:
            lines.append(
                "- Unverified/Additional Student Record Docs (check carefully for contradictions!): "
                + ", ".join(f"{d.document_id} ({d.document_date}, {d.document_status})" for d in self.student_unverified_docs)
            )

        if self.has_unresolved_policy_conflict:
            lines.append("- WARNING: UNRESOLVED POLICY CONFLICT DETECTED.")
        if self.has_student_record_conflict:
            lines.append("- WARNING: POTENTIAL STUDENT RECORD CONFLICT DETECTED.")
        for detail in self.conflict_details:
            lines.append(f"  * {detail}")

        return "\n".join(lines)


def resolve_policy_authority(
    company_name: str,
    company_docs: List[DocumentMetadata],
    student_docs: List[DocumentMetadata],
) -> PolicyResolution:
    """Resolve authoritative company policy, corrections, drafts, and superseded versions."""
    resolution = PolicyResolution(company_name=company_name)

    officials: List[DocumentMetadata] = []
    corrections: List[DocumentMetadata] = []
    drafts: List[DocumentMetadata] = []
    superseded: List[DocumentMetadata] = []
    unknowns: List[DocumentMetadata] = []

    for doc in company_docs:
        status = doc.document_status
        if status == "Official":
            officials.append(doc)
        elif status == "Correction":
            corrections.append(doc)
        elif status == "Draft":
            drafts.append(doc)
        elif status == "Superseded":
            superseded.append(doc)
        else:
            unknowns.append(doc)

    # Identify documents explicitly superseded by another Official/Correction document
    explicitly_superseded_ids = {
        d.supersedes_doc_id for d in (officials + corrections) if d.supersedes_doc_id
    }
    active_officials: List[DocumentMetadata] = []
    for doc in officials:
        if doc.document_id in explicitly_superseded_ids:
            superseded.append(doc)
        else:
            active_officials.append(doc)

    resolution.ignored_drafts = drafts
    resolution.ignored_superseded = superseded
    resolution.unverified_policies = unknowns

    # Select authoritative policy from active Official documents
    if len(active_officials) == 1:
        resolution.authoritative_policy = active_officials[0]
    elif len(active_officials) > 1:
        # Sort by (date, version) descending
        ranked = sorted(
            active_officials,
            key=lambda d: (_parse_date(d.document_date), _parse_version(d.version)),
            reverse=True,
        )
        top, second = ranked[0], ranked[1]
        same_date = _parse_date(top.document_date) == _parse_date(second.document_date)
        same_version = _parse_version(top.version) == _parse_version(second.version)
        if same_date and same_version:
            resolution.has_unresolved_policy_conflict = True
            resolution.conflict_details.append(
                f"Multiple Official policies ({top.document_id} and {second.document_id}) share the same date/version with no superseding link."
            )
        else:
            # Prefer the newer/higher-version official policy and note older as superseded
            resolution.authoritative_policy = top
            for older in ranked[1:]:
                if older.supersedes_doc_id != top.document_id:
                    resolution.ignored_superseded.append(older)
    else:
        resolution.has_unresolved_policy_conflict = True
        if drafts:
            resolution.conflict_details.append(
                "Only Draft policy documents exist; no finalized Official policy was found."
            )
        else:
            resolution.conflict_details.append(
                f"No Official placement policy found for '{company_name}'."
            )

    # Attach applicable Official Corrections
    if resolution.authoritative_policy:
        auth_id = resolution.authoritative_policy.document_id
        auth_date = _parse_date(resolution.authoritative_policy.document_date)
        applicable: List[DocumentMetadata] = []
        for corr in corrections:
            if corr.references_doc_id:
                if corr.references_doc_id == auth_id:
                    applicable.append(corr)
            else:
                # If no explicit reference, apply only if dated on or after authoritative policy
                if _parse_date(corr.document_date) >= auth_date:
                    applicable.append(corr)
        resolution.applied_corrections = sorted(
            applicable,
            key=lambda d: (_parse_date(d.document_date), _parse_version(d.version)),
        )
    elif corrections:
        # Corrections exist without base official policy
        resolution.applied_corrections = corrections

    # Classify student docs (official vs unverified/additional)
    for sdoc in student_docs:
        if sdoc.document_status in ("Official", "Correction"):
            resolution.student_official_docs.append(sdoc)
        elif sdoc.document_status in ("Unknown", "Draft"):
            resolution.student_unverified_docs.append(sdoc)

    if resolution.student_official_docs and resolution.student_unverified_docs:
        resolution.has_student_record_conflict = True
        resolution.conflict_details.append(
            "Both official and unverified student record documents mention this student. "
            "Verify whether they contradict each other; if contradictory without an official correction, return insufficient_info."
        )

    return resolution
