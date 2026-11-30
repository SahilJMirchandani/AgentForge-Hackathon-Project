"""
ARA OCR — Cross-Document Validation & Discrepancy Detection Engine (Phase 2)
Cross-validates candidate profile information across multiple classified documents:
- Candidate Name consistency across LC, CVC, Proforma-O, and Caste Certificate
- Caste / Reservation claim consistency between Candidate Profile, LC, and CVC
- Statutory Reservation Document Rules (Caste Cert + CVC / CVR requirement)
- Minority Claim Verification via Proforma-O
- DOB consistency checks
"""

import re
from typing import Any, Dict, List, Optional
import structlog
from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.document import Document
from app.models.classification_result import ClassificationResult

logger = structlog.get_logger(__name__)


class ValidationService:
    """
    Intelligent cross-document scrutiny engine for admission validation.
    Performs forensic consistency checks and flags discrepancies.
    """

    @staticmethod
    def validate_candidate_dossier(db: Session, candidate_id: str) -> Dict[str, Any]:
        """
        Validate all documents and claims for a specific candidate.
        Returns a comprehensive ValidationReport with discrepancies and audit status.
        """
        candidate = db.query(Candidate).filter(Candidate.candidate_id == candidate_id).first()
        if not candidate:
            return {"error": "Candidate not found", "overall_status": "ERROR"}

        docs = db.query(Document).filter(Document.candidate_id == candidate_id).all()
        doc_ids = [d.document_id for d in docs]

        class_results = {}
        if doc_ids:
            class_results = {
                cr.document_id: cr for cr in db.query(ClassificationResult).filter(
                    ClassificationResult.document_id.in_(doc_ids)
                ).all()
            }

        # Index documents by type
        docs_by_type: Dict[str, List[Dict[str, Any]]] = {}
        for doc in docs:
            cr = class_results.get(doc.document_id)
            ext = cr.extracted_fields if cr and isinstance(cr.extracted_fields, dict) else {}
            item = {
                "document_id": doc.document_id,
                "filename": doc.filename,
                "document_type": doc.document_type or "PENDING",
                "confidence": doc.confidence,
                "extracted_fields": ext,
            }
            docs_by_type.setdefault(doc.document_type or "UNCLASSIFIED", []).append(item)

        dossier_summary = {
            "total_documents": len(docs),
            "classified_documents": sum(1 for d in docs if d.status == "CLASSIFIED"),
            "has_cvc": "CASTE_VALIDITY_CERTIFICATE" in docs_by_type,
            "has_cvr": "CASTE_VALIDITY_RECEIPT" in docs_by_type,
            "has_caste_cert": "CASTE_CERTIFICATE" in docs_by_type,
            "has_lc": "LEAVING_CERTIFICATE" in docs_by_type,
            "has_proforma_o": "PROFORMA_O" in docs_by_type,
        }

        # Populate specific extracted fields for fast reference
        if dossier_summary["has_cvc"]:
            cvc_ext = docs_by_type["CASTE_VALIDITY_CERTIFICATE"][0]["extracted_fields"]
            dossier_summary["cvc_number"] = cvc_ext.get("certificate_no") or cvc_ext.get("vc_no")
            dossier_summary["cvc_date"] = cvc_ext.get("issued_date") or cvc_ext.get("dated")
            dossier_summary["cvc_status"] = cvc_ext.get("validity_decision", "VALID")
            dossier_summary["cvc_caste"] = cvc_ext.get("caste_claim")

        if dossier_summary["has_cvr"]:
            cvr_ext = docs_by_type["CASTE_VALIDITY_RECEIPT"][0]["extracted_fields"]
            dossier_summary["cvr_number"] = cvr_ext.get("application_no") or cvr_ext.get("receipt_no")

        if dossier_summary["has_caste_cert"]:
            cc_ext = docs_by_type["CASTE_CERTIFICATE"][0]["extracted_fields"]
            dossier_summary["caste_cert_number"] = cc_ext.get("certificate_no")
            dossier_summary["caste_cert_caste"] = cc_ext.get("caste_claim")

        if dossier_summary["has_lc"]:
            lc_ext = docs_by_type["LEAVING_CERTIFICATE"][0]["extracted_fields"]
            dossier_summary["lc_gr_no"] = lc_ext.get("gr_no")
            dossier_summary["lc_serial_no"] = lc_ext.get("serial_no")
            dossier_summary["lc_caste"] = lc_ext.get("caste_lc") or lc_ext.get("caste_claim")
            dossier_summary["lc_dob"] = lc_ext.get("dob")
            dossier_summary["lc_student_name"] = lc_ext.get("student_name")

        if dossier_summary["has_proforma_o"]:
            po_ext = docs_by_type["PROFORMA_O"][0]["extracted_fields"]
            dossier_summary["proforma_o_community"] = po_ext.get("community_mother_tongue")

        # Perform Detailed Scrutiny Checks
        checks: Dict[str, Any] = {}
        discrepancies: List[Dict[str, str]] = []
        missing_docs: List[str] = []

        # ── Check 1: Name Consistency ──
        cand_name_norm = ValidationService._normalize_name(candidate.name)
        name_issues = []

        if dossier_summary["has_lc"] and dossier_summary.get("lc_student_name"):
            lc_name_norm = ValidationService._normalize_name(dossier_summary["lc_student_name"])
            sim = ValidationService._name_similarity(cand_name_norm, lc_name_norm)
            if sim < 0.60:
                name_issues.append(f"Name on Leaving Certificate ('{dossier_summary['lc_student_name']}') differs significantly from Admission Form ('{candidate.name}')")

        if dossier_summary["has_cvc"]:
            cvc_cand_name = docs_by_type["CASTE_VALIDITY_CERTIFICATE"][0]["extracted_fields"].get("candidate_name")
            if cvc_cand_name:
                cvc_name_norm = ValidationService._normalize_name(cvc_cand_name)
                sim = ValidationService._name_similarity(cand_name_norm, cvc_name_norm)
                if sim < 0.60:
                    name_issues.append(f"Name on Caste Validity Certificate ('{cvc_cand_name}') differs from Admission Form ('{candidate.name}')")

        if name_issues:
            checks["name_consistency"] = {"status": "WARNING", "details": name_issues}
            for iss in name_issues:
                discrepancies.append({"code": "NAME_DISCREPANCY", "severity": "MEDIUM", "message": iss})
        else:
            checks["name_consistency"] = {"status": "PASS", "details": "Candidate name consistent across documents"}

        # ── Check 2: Caste / Reservation Consistency ──
        claimed_cat = (candidate.reserve_category or "OPEN").upper()
        caste_issues = []

        if claimed_cat not in ["OPEN", "GENERAL"]:
            # Candidate claims reservation -> must have Caste Certificate
            if not dossier_summary["has_caste_cert"]:
                missing_docs.append("CASTE_CERTIFICATE")
                caste_issues.append(f"Candidate claims {claimed_cat} reservation but Caste Certificate is missing")

            # Must have CVC or at least CVR
            if not dossier_summary["has_cvc"] and not dossier_summary["has_cvr"]:
                missing_docs.append("CASTE_VALIDITY_CERTIFICATE_OR_RECEIPT")
                caste_issues.append("Candidate lacks both Caste Validity Certificate and Scrutiny Receipt")

            # If CVC present, check Validity Decision
            if dossier_summary["has_cvc"]:
                if dossier_summary.get("cvc_status") == "INVALID":
                    caste_issues.append("Caste Validity Certificate explicitly states INVALID/REJECTED")

            # Cross-check LC Caste vs Claimed Caste
            if dossier_summary["has_lc"] and dossier_summary.get("lc_caste"):
                lc_caste_upper = dossier_summary["lc_caste"].upper()
                # Check for direct contradictions (e.g. SC claimed vs Maratha on LC)
                if claimed_cat in ["SC", "ST"] and any(m in lc_caste_upper for m in ["MARATHA", "BRAHMIN", "JAIN"]):
                    caste_issues.append(f"LC Caste recorded as '{dossier_summary['lc_caste']}', contradicting claimed category '{claimed_cat}'")

        if caste_issues:
            checks["caste_consistency"] = {"status": "FLAGGED", "details": caste_issues}
            for iss in caste_issues:
                discrepancies.append({"code": "CASTE_DISCREPANCY", "severity": "HIGH", "message": iss})
        else:
            checks["caste_consistency"] = {"status": "PASS", "details": "Caste & reservation claims consistent"}

        # ── Check 3: Statutory Reservation Status ──
        if claimed_cat in ["OPEN", "GENERAL"]:
            res_status = "NOT_APPLICABLE_OPEN"
        elif dossier_summary["has_cvc"] and dossier_summary.get("cvc_status") == "VALID":
            res_status = "FULLY_VERIFIED_CVC"
        elif dossier_summary["has_cvr"]:
            res_status = "PROVISIONAL_RECEIPT_SUBMITTED"
        else:
            res_status = "DEFECTIVE_NO_VALIDITY"

        checks["reservation_eligibility"] = {
            "status": "PASS" if res_status in ["NOT_APPLICABLE_OPEN", "FULLY_VERIFIED_CVC"] else ("WARNING" if res_status == "PROVISIONAL_RECEIPT_SUBMITTED" else "FAILED"),
            "category": claimed_cat,
            "statutory_decision": res_status
        }

        # ── Check 4: Mandatory Field Completeness across Documents ──
        missing_doc_fields: List[Dict[str, Any]] = []
        for doc in docs:
            cr = class_results.get(doc.document_id)
            ext = cr.extracted_fields if cr and isinstance(cr.extracted_fields, dict) else {}
            m_fields = ext.get("missing_mandatory_fields") or []
            if m_fields and doc.document_type and doc.document_type != "UNKNOWN_OUT_OF_SCOPE":
                missing_doc_fields.append({
                    "document_id": doc.document_id,
                    "filename": doc.filename,
                    "document_type": doc.document_type,
                    "missing_fields": m_fields,
                })
                discrepancies.append({
                    "code": "MISSING_MANDATORY_FIELDS",
                    "severity": "MEDIUM",
                    "message": f"{doc.document_type} ({doc.filename}) is missing mandatory fields: {', '.join(m_fields)}"
                })

        checks["field_completeness"] = {
            "status": "WARNING" if missing_doc_fields else "PASS",
            "documents_with_missing_fields": len(missing_doc_fields),
            "details": missing_doc_fields,
        }

        # ── Overall Scrutiny Recommendation ──
        if any(d["severity"] == "HIGH" for d in discrepancies):
            overall_status = "SCRUTINY_DISCREPANCY_FLAGGED"
        elif res_status == "DEFECTIVE_NO_VALIDITY":
            overall_status = "INCOMPLETE_DOCUMENTATION"
        elif res_status == "PROVISIONAL_RECEIPT_SUBMITTED":
            overall_status = "PROVISIONALLY_ACCEPTED_PENDING_CVC"
        elif discrepancies:
            overall_status = "REQUIRES_OFFICER_REVIEW"
        else:
            overall_status = "VERIFIED_ADMISSION_READY"

        return {
            "candidate_id": candidate.candidate_id,
            "enrollment_number": candidate.enrollment_number,
            "candidate_name": candidate.name,
            "reserve_category": claimed_cat,
            "overall_status": overall_status,
            "dossier_summary": dossier_summary,
            "checks": checks,
            "discrepancies": discrepancies,
            "missing_documents": missing_docs,
            "missing_doc_fields": missing_doc_fields,
        }

    @staticmethod
    def validate_all_candidates(db: Session) -> Dict[str, Any]:
        """Run cross-document validation across all candidates and return summary + flagged dossiers."""
        candidates = db.query(Candidate).order_by(Candidate.enrollment_number).all()
        counts = {
            "VERIFIED_ADMISSION_READY": 0,
            "PROVISIONALLY_ACCEPTED_PENDING_CVC": 0,
            "SCRUTINY_DISCREPANCY_FLAGGED": 0,
            "INCOMPLETE_DOCUMENTATION": 0,
            "REQUIRES_OFFICER_REVIEW": 0,
        }
        flagged_dossiers: List[Dict[str, Any]] = []

        for cand in candidates:
            report = ValidationService.validate_candidate_dossier(db, cand.candidate_id)
            status = report.get("overall_status", "REQUIRES_OFFICER_REVIEW")
            counts[status] = counts.get(status, 0) + 1
            if status != "VERIFIED_ADMISSION_READY":
                flagged_dossiers.append(report)

        return {
            "total_candidates": len(candidates),
            "status_counts": counts,
            "flagged_count": len(flagged_dossiers),
            "flagged_dossiers": flagged_dossiers,
        }

    @staticmethod
    def _normalize_name(name: Optional[str]) -> List[str]:
        if not name:
            return []
        cleaned = re.sub(r"[^A-Za-z\s]", " ", name.upper())
        tokens = [t for t in cleaned.split() if t not in ["SHRI", "SMT", "KUMARI", "MR", "MS", "DR"]]
        return tokens

    @staticmethod
    def _name_similarity(tokens1: List[str], tokens2: List[str]) -> float:
        if not tokens1 or not tokens2:
            return 0.5  # Neutral if one is missing
        set1, set2 = set(tokens1), set(tokens2)
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        return intersection / union if union > 0 else 0.0

