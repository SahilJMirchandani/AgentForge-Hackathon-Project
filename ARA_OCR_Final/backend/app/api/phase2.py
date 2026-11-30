"""
ARA OCR — Phase 2 Extended Scrutiny & CSV Export API
Provides endpoints for:
- Per-document CSV exports (CVC, LC, Proforma-O, Caste Cert, CVR, Master Dossier)
- Candidate & batch cross-document validation reports
- Human-in-the-loop (HITL) officer field verification & correction
- Cache-only field re-extraction (OCR Once, Reuse Everywhere)
"""

from typing import Any, Dict, Optional
import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.classification_result import ClassificationResult
from app.models.document import Document
from app.models.ocr_result import OcrResult
from app.services.csv_service import CsvExportService
from app.services.field_extractor import FieldExtractor
from app.services.validation_service import ValidationService

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/api/phase2", tags=["Phase 2 Scrutiny & Exports"])


class FieldUpdateRequest(BaseModel):
    fields: Dict[str, Any]
    mark_verified: bool = True
    officer_note: Optional[str] = None


@router.get("/export/csv/{doc_type}")
def export_document_csv(
    doc_type: str,
    stream: Optional[str] = Query(None, description="Filter by admission stream/course"),
    institute_code: Optional[str] = Query(None, description="Filter by institute code"),
    db: Session = Depends(get_db)
):
    """
    Export structured CSV strictly following ARA specifications for:
    - cvc: Caste Validity Certificate
    - lc: School / Junior College Leaving Certificate
    - proforma_o: Minority Community Self-Declaration
    - caste_cert: Caste Certificate
    - cvr: Caste Validity Receipt
    - master: Consolidated Candidate Scrutiny Master Dossier
    """
    clean_type = doc_type.lower().strip()

    if clean_type in ["cvc", "caste_validity", "caste_validity_certificate"]:
        csv_data, filename = CsvExportService.export_cvc_csv(db, stream=stream, institute_code=institute_code)
    elif clean_type in ["lc", "leaving_certificate", "leaving"]:
        csv_data, filename = CsvExportService.export_lc_csv(db, stream=stream, institute_code=institute_code)
    elif clean_type in ["proforma_o", "proforma-o", "proformao"]:
        csv_data, filename = CsvExportService.export_proforma_o_csv(db, stream=stream, institute_code=institute_code)
    elif clean_type in ["caste_cert", "caste_certificate", "cc"]:
        csv_data, filename = CsvExportService.export_caste_cert_csv(db, stream=stream, institute_code=institute_code)
    elif clean_type in ["cvr", "caste_validity_receipt", "receipt"]:
        csv_data, filename = CsvExportService.export_cvr_csv(db, stream=stream, institute_code=institute_code)
    elif clean_type in ["master", "dossier", "all"]:
        csv_data, filename = CsvExportService.export_master_dossier_csv(db, stream=stream, institute_code=institute_code)
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported export type '{doc_type}'. Supported types: 'cvc', 'lc', 'proforma_o', 'caste_cert', 'cvr', 'master'"
        )

    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/export/master-dossier-csv")
def export_master_dossier_csv(
    stream: Optional[str] = Query(None, description="Filter by stream"),
    institute_code: Optional[str] = Query(None, description="Filter by institute code"),
    db: Session = Depends(get_db)
):
    """Download consolidated candidate scrutiny master dossier with cross-document audit flags."""
    csv_data, filename = CsvExportService.export_master_dossier_csv(db, stream=stream, institute_code=institute_code)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/validation/summary")
def get_batch_validation_summary(db: Session = Depends(get_db)):
    """Run cross-document validation across all registered candidates and return summary + flagged dossiers."""
    return ValidationService.validate_all_candidates(db)


@router.get("/candidates/{candidate_id}/validation")
def get_candidate_validation_report(
    candidate_id: str,
    db: Session = Depends(get_db)
):
    """
    Execute cross-document validation on all documents submitted by a candidate.
    Detects discrepancies in name spelling, caste/category, and statutory validity.
    """
    report = ValidationService.validate_candidate_dossier(db, candidate_id)
    if "error" in report:
        raise HTTPException(status_code=404, detail=report["error"])
    return report


@router.patch("/documents/{document_id}/fields")
def update_document_fields(
    document_id: str,
    payload: FieldUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Human-in-the-Loop (HITL) officer field verification & correction.
    Updates extracted_fields on the latest ClassificationResult and recalculates missing fields.
    """
    doc = db.query(Document).filter(Document.document_id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    cr = (
        db.query(ClassificationResult)
        .filter(ClassificationResult.document_id == document_id)
        .order_by(ClassificationResult.created_at.desc())
        .first()
    )
    if not cr:
        raise HTTPException(status_code=400, detail="Document has not been classified yet")

    updated = dict(cr.extracted_fields or {})
    for k, v in payload.fields.items():
        if v is not None and str(v).strip() != "":
            updated[k] = str(v).strip()
        elif k in updated:
            del updated[k]

    # Recompute missing mandatory fields
    mandatory_map = {
        "CASTE_VALIDITY_CERTIFICATE": ["certificate_no", "decision_no", "issued_date", "validity_decision", "district"],
        "CASTE_VALIDITY_RECEIPT": ["application_no", "receipt_no", "received_date", "district"],
        "CASTE_CERTIFICATE": ["certificate_no", "issued_date", "issuing_authority", "caste_claim"],
        "LEAVING_CERTIFICATE": ["serial_no", "gr_no", "dob", "religion"],
        "PROFORMA_O": ["minority_type", "community_mother_tongue", "candidate_name"],
    }
    mandatory = mandatory_map.get(cr.predicted_class, [])
    missing = [f for f in mandatory if not updated.get(f)]
    updated["missing_mandatory_fields"] = missing
    updated["has_missing_fields"] = len(missing) > 0
    if mandatory:
        updated["extraction_completeness"] = round((len(mandatory) - len(missing)) / len(mandatory), 2)
    updated["officer_verified"] = payload.mark_verified
    if payload.officer_note:
        updated["officer_note"] = payload.officer_note

    cr.extracted_fields = updated
    if payload.mark_verified and doc.status in ["CLASSIFIED", "UNKNOWN", "LOW_CONFIDENCE"]:
        doc.status = "CLASSIFIED"

    db.commit()
    db.refresh(cr)

    logger.info("officer_fields_updated", document_id=document_id, missing_count=len(missing))
    return {
        "document_id": document_id,
        "status": doc.status,
        "extracted_fields": cr.extracted_fields,
    }


@router.post("/documents/{document_id}/re-extract")
def re_extract_document_fields(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    Re-run Phase 2 FieldExtractor on cached OCR_RESULT + OCR_TOKEN without re-running OCR.
    Honors OCR-ONCE-REUSE-EVERYWHERE.
    """
    doc = db.query(Document).filter(Document.document_id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    cr = (
        db.query(ClassificationResult)
        .filter(ClassificationResult.document_id == document_id)
        .order_by(ClassificationResult.created_at.desc())
        .first()
    )
    if not cr:
        raise HTTPException(status_code=400, detail="Document has not been classified yet")

    ocr_res = (
        db.query(OcrResult)
        .filter(OcrResult.document_id == document_id)
        .order_by(OcrResult.created_at.desc())
        .first()
    )
    if not ocr_res:
        raise HTTPException(status_code=400, detail="No cached OCR result found for this document")

    extracted = FieldExtractor.extract_fields(
        predicted_class=cr.predicted_class,
        full_text=ocr_res.raw_text or "",
        ocr_tokens=ocr_res.tokens,
        filename=doc.filename,
    )
    cr.extracted_fields = extracted
    db.commit()
    db.refresh(cr)

    return {
        "document_id": document_id,
        "predicted_class": cr.predicted_class,
        "extracted_fields": cr.extracted_fields,
    }
