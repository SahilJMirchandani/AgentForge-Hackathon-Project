"""
ARA OCR — Structured CSV Generation & Export Engine (Phase 2)
Implements per-document and master dossier CSV generation
strictly complying with ARA Scrutiny & Statutory requirements.
"""

import csv
import io
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.document import Document
from app.models.classification_result import ClassificationResult

OFFICIAL_INSTITUTE_NAMES = {
    "06122": "Government College of Engineering, Amravati",
    "06006": "COEP Technological University, Pune",
    "03012": "Veermata Jijabai Technological Institute (VJTI), Mumbai",
    "03014": "Sardar Patel College of Engineering, Andheri, Mumbai",
    "03199": "Shri Vile Parle Kelavani Mandal's Dwarkadas J. Sanghvi College of Engineering",
    "03185": "Vivekanand Education Society's Institute of Technology (VESIT), Chembur",
    "04115": "Government College of Engineering, Karad",
    "06175": "Government College of Engineering, Jalgaon",
    "01002": "Government Medical College, Mumbai (GMC)",
    "01005": "Grant Government Medical College, Mumbai",
    "02001": "B.J. Government Medical College, Pune",
}


class CsvExportService:
    """
    Dedicated CSV export service providing per-document-type schemas
    and candidate master scrutiny dossiers for ARA authorities.
    """

    @staticmethod
    def _inst_name(cand: Optional[Candidate]) -> str:
        if not cand:
            return ""
        return cand.institute_name or OFFICIAL_INSTITUTE_NAMES.get(cand.institute_code, "")

    @staticmethod
    def export_cvc_csv(db: Session, stream: Optional[str] = None, institute_code: Optional[str] = None) -> Tuple[str, str]:
        """Generate structured CSV for Caste Validity Certificates (CVC)."""
        docs, class_results = CsvExportService._fetch_classified_docs(
            db, target_class="CASTE_VALIDITY_CERTIFICATE", stream=stream, institute_code=institute_code
        )

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        headers = [
            "Document ID",
            "Enrollment Number (EN)",
            "Candidate Name (Claimed)",
            "Candidate Name (Extracted from CVC)",
            "Course / Stream",
            "Institute Code",
            "Institute Name",
            "Reserve Category (Claimed)",
            "Certificate / VC Number",
            "Decision / Bearing Number",
            "Decision / Issued Date",
            "Validity Decision (Valid / Invalid)",
            "Caste / Tribe (Extracted)",
            "Statutory Category (Extracted)",
            "Scrutiny Committee District",
            "AI Confidence Score",
            "Missing Mandatory Fields",
            "Extraction Completeness",
            "Original Filename",
            "Scrutiny Timestamp"
        ]
        writer.writerow(headers)

        for doc in docs:
            cand = doc.candidate
            cr = class_results.get(doc.document_id)
            ext = cr.extracted_fields if cr and isinstance(cr.extracted_fields, dict) else {}

            missing_str = ", ".join(ext.get("missing_mandatory_fields", [])) if ext.get("missing_mandatory_fields") else "NONE"
            completeness = f"{ext.get('extraction_completeness', 1.0) * 100:.0f}%" if "extraction_completeness" in ext else "100%"

            writer.writerow([
                doc.document_id,
                cand.enrollment_number if cand else "—",
                cand.name if cand else "—",
                ext.get("candidate_name") or (cand.name if cand else "—"),
                cand.stream if cand else "—",
                cand.institute_code if cand else "—",
                CsvExportService._inst_name(cand),
                (cand.reserve_category or "—") if cand else "—",
                ext.get("certificate_no") or ext.get("vc_no") or "MISSING",
                ext.get("decision_no") or ext.get("bearing_no") or "MISSING",
                ext.get("issued_date") or ext.get("dated") or "MISSING",
                ext.get("validity_decision") or "MISSING",
                ext.get("caste_claim") or "—",
                ext.get("category") or (cand.reserve_category if cand else None) or "—",
                ext.get("district") or "MISSING",
                cr.confidence_label if cr else (f"{doc.confidence * 100:.1f}%" if doc.confidence else "N/A"),
                missing_str,
                completeness,
                doc.filename,
                doc.uploaded_at.strftime("%Y-%m-%d %H:%M:%S") if doc.uploaded_at else "",
            ])

        filename = f"ARA_CVC_Scrutiny_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue(), filename

    @staticmethod
    def export_lc_csv(db: Session, stream: Optional[str] = None, institute_code: Optional[str] = None) -> Tuple[str, str]:
        """Generate structured CSV for School / College Leaving Certificates (LC)."""
        docs, class_results = CsvExportService._fetch_classified_docs(
            db, target_class="LEAVING_CERTIFICATE", stream=stream, institute_code=institute_code
        )

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        headers = [
            "Document ID",
            "Enrollment Number (EN)",
            "Candidate Name (Claimed)",
            "Student Full Name (LC)",
            "Mother Name",
            "School / Junior College Name",
            "UDISE Number",
            "Serial / Dakhla Number",
            "General Register (G.R.) Number",
            "Date of Birth (Figures)",
            "Date of Birth (in Words)",
            "Place of Birth",
            "Religion",
            "Caste & Sub-Caste on LC",
            "Nationality",
            "Mother Tongue",
            "Date of Admission",
            "Date of Leaving",
            "Reason for Leaving",
            "Conduct / Progress",
            "AI Confidence Score",
            "Missing Mandatory Fields",
            "Original Filename"
        ]
        writer.writerow(headers)

        for doc in docs:
            cand = doc.candidate
            cr = class_results.get(doc.document_id)
            ext = cr.extracted_fields if cr and isinstance(cr.extracted_fields, dict) else {}

            missing_str = ", ".join(ext.get("missing_mandatory_fields", [])) if ext.get("missing_mandatory_fields") else "NONE"

            writer.writerow([
                doc.document_id,
                cand.enrollment_number if cand else "—",
                cand.name if cand else "—",
                ext.get("student_name") or (cand.name if cand else "—"),
                ext.get("mother_name") or "—",
                ext.get("school_college_name") or "—",
                ext.get("udise_no") or "—",
                ext.get("serial_no") or "MISSING",
                ext.get("gr_no") or "MISSING",
                ext.get("dob") or "MISSING",
                ext.get("dob_words") or "—",
                ext.get("place_of_birth") or "—",
                ext.get("religion") or "MISSING",
                ext.get("caste_lc") or ext.get("caste_claim") or "—",
                ext.get("nationality") or "—",
                ext.get("mother_tongue") or "—",
                ext.get("admission_date") or "—",
                ext.get("leaving_date") or "—",
                ext.get("reason_for_leaving") or "—",
                ext.get("conduct") or "—",
                cr.confidence_label if cr else (f"{doc.confidence * 100:.1f}%" if doc.confidence else "N/A"),
                missing_str,
                doc.filename,
            ])

        filename = f"ARA_Leaving_Certificate_Scrutiny_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue(), filename

    @staticmethod
    def export_proforma_o_csv(db: Session, stream: Optional[str] = None, institute_code: Optional[str] = None) -> Tuple[str, str]:
        """Generate structured CSV for Proforma-O Minority Self-Declarations."""
        docs, class_results = CsvExportService._fetch_classified_docs(
            db, target_class="PROFORMA_O", stream=stream, institute_code=institute_code
        )

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        headers = [
            "Document ID",
            "Enrollment Number (EN)",
            "Candidate Name (Claimed)",
            "Candidate Name (Extracted from Declaration)",
            "Minority Classification (Linguistic / Religious)",
            "Specified Community / Mother Tongue",
            "Declaration Date / Year",
            "Maharashtra Domicile Asserted",
            "Institute Code",
            "Institute Name",
            "Course / Stream",
            "AI Confidence Score",
            "Missing Mandatory Fields",
            "Original Filename"
        ]
        writer.writerow(headers)

        for doc in docs:
            cand = doc.candidate
            cr = class_results.get(doc.document_id)
            ext = cr.extracted_fields if cr and isinstance(cr.extracted_fields, dict) else {}

            missing_str = ", ".join(ext.get("missing_mandatory_fields", [])) if ext.get("missing_mandatory_fields") else "NONE"

            domicile_val = ext.get("domicile_declared")
            domicile_str = "YES" if domicile_val is True else ("NO" if domicile_val is False else "—")

            writer.writerow([
                doc.document_id,
                cand.enrollment_number if cand else "—",
                cand.name if cand else "—",
                ext.get("candidate_name") or (cand.name if cand else "—"),
                ext.get("minority_type") or "MISSING",
                ext.get("community_mother_tongue") or "MISSING",
                ext.get("declaration_date") or ext.get("dated") or "—",
                domicile_str,
                cand.institute_code if cand else "—",
                CsvExportService._inst_name(cand),
                cand.stream if cand else "—",
                cr.confidence_label if cr else (f"{doc.confidence * 100:.1f}%" if doc.confidence else "N/A"),
                missing_str,
                doc.filename,
            ])

        filename = f"ARA_ProformaO_Scrutiny_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue(), filename

    @staticmethod
    def export_caste_cert_csv(db: Session, stream: Optional[str] = None, institute_code: Optional[str] = None) -> Tuple[str, str]:
        """Generate structured CSV for Caste Certificates."""
        docs, class_results = CsvExportService._fetch_classified_docs(
            db, target_class="CASTE_CERTIFICATE", stream=stream, institute_code=institute_code
        )

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        headers = [
            "Document ID",
            "Enrollment Number (EN)",
            "Candidate Name (Claimed)",
            "Course / Stream",
            "Institute Code",
            "Institute Name",
            "Reserve Category (Claimed)",
            "Certificate / Outward Number",
            "Issuing Authority",
            "Caste / Sub-Caste (Extracted)",
            "Statutory Category (Extracted)",
            "Date of Issue",
            "AI Confidence Score",
            "Missing Mandatory Fields",
            "Original Filename",
            "Scrutiny Timestamp"
        ]
        writer.writerow(headers)

        for doc in docs:
            cand = doc.candidate
            cr = class_results.get(doc.document_id)
            ext = cr.extracted_fields if cr and isinstance(cr.extracted_fields, dict) else {}
            missing_str = ", ".join(ext.get("missing_mandatory_fields", [])) if ext.get("missing_mandatory_fields") else "NONE"

            writer.writerow([
                doc.document_id,
                cand.enrollment_number if cand else "—",
                cand.name if cand else "—",
                cand.stream if cand else "—",
                cand.institute_code if cand else "—",
                CsvExportService._inst_name(cand),
                (cand.reserve_category or "—") if cand else "—",
                ext.get("certificate_no") or "MISSING",
                ext.get("issuing_authority") or "MISSING",
                ext.get("caste_claim") or "MISSING",
                ext.get("category") or (cand.reserve_category if cand else None) or "—",
                ext.get("issued_date") or ext.get("dated") or "MISSING",
                cr.confidence_label if cr else (f"{doc.confidence * 100:.1f}%" if doc.confidence else "N/A"),
                missing_str,
                doc.filename,
                doc.uploaded_at.strftime("%Y-%m-%d %H:%M:%S") if doc.uploaded_at else "",
            ])

        filename = f"ARA_Caste_Certificate_Scrutiny_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue(), filename

    @staticmethod
    def export_cvr_csv(db: Session, stream: Optional[str] = None, institute_code: Optional[str] = None) -> Tuple[str, str]:
        """Generate structured CSV for Caste Validity Receipts (CVR)."""
        docs, class_results = CsvExportService._fetch_classified_docs(
            db, target_class="CASTE_VALIDITY_RECEIPT", stream=stream, institute_code=institute_code
        )

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        headers = [
            "Document ID",
            "Enrollment Number (EN)",
            "Candidate Name (Claimed)",
            "Course / Stream",
            "Institute Code",
            "Institute Name",
            "Reserve Category (Claimed)",
            "Application / Token Number",
            "Receipt Number",
            "Received Date",
            "Amount Paid (INR)",
            "Scrutiny Committee District",
            "AI Confidence Score",
            "Missing Mandatory Fields",
            "Original Filename"
        ]
        writer.writerow(headers)

        for doc in docs:
            cand = doc.candidate
            cr = class_results.get(doc.document_id)
            ext = cr.extracted_fields if cr and isinstance(cr.extracted_fields, dict) else {}
            missing_str = ", ".join(ext.get("missing_mandatory_fields", [])) if ext.get("missing_mandatory_fields") else "NONE"

            writer.writerow([
                doc.document_id,
                cand.enrollment_number if cand else "—",
                cand.name if cand else "—",
                cand.stream if cand else "—",
                cand.institute_code if cand else "—",
                CsvExportService._inst_name(cand),
                (cand.reserve_category or "—") if cand else "—",
                ext.get("application_no") or "MISSING",
                ext.get("receipt_no") or "MISSING",
                ext.get("received_date") or ext.get("dated") or "MISSING",
                ext.get("amount_paid") or "—",
                ext.get("district") or "MISSING",
                cr.confidence_label if cr else (f"{doc.confidence * 100:.1f}%" if doc.confidence else "N/A"),
                missing_str,
                doc.filename,
            ])

        filename = f"ARA_Caste_Validity_Receipt_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue(), filename

    @staticmethod
    def export_master_dossier_csv(db: Session, stream: Optional[str] = None, institute_code: Optional[str] = None) -> Tuple[str, str]:
        """
        Generate consolidated Candidate Master Dossier CSV with cross-document audit findings.
        One row per candidate aggregating candidate metadata, all linked documents, and audit checks.
        """
        from app.services.validation_service import ValidationService

        cand_query = db.query(Candidate)
        if stream:
            cand_query = cand_query.filter(Candidate.stream == stream)
        if institute_code:
            cand_query = cand_query.filter(Candidate.institute_code == institute_code)

        candidates = cand_query.order_by(Candidate.stream, Candidate.institute_code, Candidate.enrollment_number).all()

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        headers = [
            "Enrollment Number (EN)",
            "Candidate Full Name",
            "Stream / Course",
            "Institute Code",
            "Institute Name",
            "Claimed Reserve Category",
            "Total Documents",
            "Classified Documents",
            "Has Caste Validity Certificate (CVC)",
            "CVC Number",
            "CVC Decision Date",
            "CVC Status",
            "Has Caste Validity Receipt (CVR)",
            "CVR Application Number",
            "Has Caste Certificate",
            "Caste Certificate Number",
            "Has Leaving Certificate (LC)",
            "LC G.R. Number",
            "LC Caste & Sub-Caste",
            "LC Date of Birth",
            "Has Proforma-O",
            "Proforma-O Minority Community",
            "Audit Check: Name Consistency",
            "Audit Check: Caste Consistency",
            "Audit Check: Statutory Reservation Complete",
            "Missing Mandatory Documents",
            "Overall Dossier Scrutiny Status"
        ]
        writer.writerow(headers)

        for cand in candidates:
            val_report = ValidationService.validate_candidate_dossier(db, cand.candidate_id)
            dossier = val_report.get("dossier_summary", {})
            checks = val_report.get("checks", {})

            writer.writerow([
                cand.enrollment_number,
                cand.name,
                cand.stream,
                cand.institute_code,
                cand.institute_name or OFFICIAL_INSTITUTE_NAMES.get(cand.institute_code, f"Institute {cand.institute_code}"),
                cand.reserve_category or "OPEN",
                dossier.get("total_documents", 0),
                dossier.get("classified_documents", 0),
                "YES" if dossier.get("has_cvc") else "NO",
                dossier.get("cvc_number") or "—",
                dossier.get("cvc_date") or "—",
                dossier.get("cvc_status") or "—",
                "YES" if dossier.get("has_cvr") else "NO",
                dossier.get("cvr_number") or "—",
                "YES" if dossier.get("has_caste_cert") else "NO",
                dossier.get("caste_cert_number") or "—",
                "YES" if dossier.get("has_lc") else "NO",
                dossier.get("lc_gr_no") or "—",
                dossier.get("lc_caste") or "—",
                dossier.get("lc_dob") or "—",
                "YES" if dossier.get("has_proforma_o") else "NO",
                dossier.get("proforma_o_community") or "—",
                checks.get("name_consistency", {}).get("status", "PASS"),
                checks.get("caste_consistency", {}).get("status", "PASS"),
                checks.get("reservation_eligibility", {}).get("status", "PASS"),
                ", ".join(val_report.get("missing_documents", [])) if val_report.get("missing_documents") else "NONE",
                val_report.get("overall_status", "PENDING_SCRUTINY")
            ])

        filename = f"ARA_Candidate_Master_Dossier_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue(), filename

    @staticmethod
    def _fetch_classified_docs(
        db: Session,
        target_class: str,
        stream: Optional[str] = None,
        institute_code: Optional[str] = None
    ) -> Tuple[List[Document], Dict[str, ClassificationResult]]:
        query = db.query(Document).join(Candidate).filter(Document.document_type == target_class)
        if stream:
            query = query.filter(Candidate.stream == stream)
        if institute_code:
            query = query.filter(Candidate.institute_code == institute_code)

        docs = query.order_by(Candidate.stream, Candidate.institute_code, Candidate.enrollment_number).all()
        doc_ids = [d.document_id for d in docs]

        class_results = {}
        if doc_ids:
            class_results = {
                cr.document_id: cr for cr in db.query(ClassificationResult).filter(
                    ClassificationResult.document_id.in_(doc_ids)
                ).all()
            }

        return docs, class_results
