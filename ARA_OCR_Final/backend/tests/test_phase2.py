"""
Tests for ARA OCR Phase 2 Core Modules:
- FieldExtractor (real extraction without mocked fallbacks)
- ValidationService (cross-document consistency checks)
- CsvExportService (per-document and master dossier CSV generation)
"""

import pytest
from app.services.field_extractor import FieldExtractor
from app.services.validation_service import ValidationService
from app.services.csv_service import CsvExportService
from app.models.candidate import Candidate
from app.models.document import Document
from app.models.classification_result import ClassificationResult
import uuid
from datetime import datetime


def test_phase2_cvc_extraction_genuine():
    cvc_text = """
    GOVERNMENT OF MAHARASHTRA
    Social Justice and Special Assistance Department
    CERTIFICATE OF VALIDITY
    DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, PUNE DISTRICT
    Committee Decision No. - PNE/EDU/2026/49182
    Date - 22/08/2026
    VC No.: 2026-009182741
    WHEREAS, an application of Shri Rohan Vilas Patil dated - 10/08/2026 was placed before Committee.
    The Committee has decided that the Caste Certificate is VALID.
    Caste: Maratha Kunbi (OBC)
    """
    fields = FieldExtractor.extract_fields(
        predicted_class="CASTE_VALIDITY_CERTIFICATE",
        full_text=cvc_text,
        filename="EN26100999_ROHAN VILAS PATIL_CVC.pdf"
    )

    assert fields["certificate_no"] == "2026-009182741"
    assert fields["decision_no"] == "PNE/EDU/2026/49182"
    assert fields["issued_date"] == "22/08/2026"
    assert fields["validity_decision"] == "VALID"
    assert fields["caste_claim"] == "MARATHA KUNBI"
    assert fields["district"] == "Pune"
    assert fields["has_missing_fields"] is False
    assert fields["extraction_completeness"] == 1.0


def test_phase2_cvc_extraction_missing_fields_no_hallucination():
    # Incomplete text with missing VC number and missing date
    sparse_text = """
    GOVERNMENT OF MAHARASHTRA
    DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, THANE DISTRICT
    The Committee has decided that the Caste Certificate is VALID.
    """
    fields = FieldExtractor.extract_fields(
        predicted_class="CASTE_VALIDITY_CERTIFICATE",
        full_text=sparse_text,
        filename="sparse_cvc.pdf"
    )

    # Must NOT hallucinate dummy "VC-2025-VERIFIED"
    assert "certificate_no" not in fields or fields.get("certificate_no") is None
    assert fields["district"] == "Thane"
    assert fields["validity_decision"] == "VALID"
    assert fields["has_missing_fields"] is True
    assert "certificate_no" in fields["missing_mandatory_fields"]


def test_phase2_leaving_certificate_extraction():
    lc_text = """
    K.J. SOMAIYA JR. COLLEGE OF ARTS & COMMERCE
    HIGHER SECONDARY SCHOOL LEAVING CERTIFICATE
    Serial No.: 4819
    General Register No.: 10492
    UDISE No: 27230100412
    Name of the Pupil: Kadam Aditya Pradeep
    Mother's Name: Sunita
    Nationality: Indian
    Mother Tongue: Marathi
    Religion: Hindu
    Caste and Sub-Caste: Kunbi (OBC)
    Place of birth: Mumbai
    Date of birth: 14/11/2007
    In words: Fourteenth November Two Thousand Seven
    Date of Admission: 15/06/2023
    Date of Leaving: 31/05/2025
    Reason for leaving: Passed HSC Examination
    Conduct: Excellent
    """
    fields = FieldExtractor.extract_fields(
        predicted_class="LEAVING_CERTIFICATE",
        full_text=lc_text,
        filename="EN26100999_KADAM ADITYA PRADEEP_LC.pdf"
    )

    assert fields["serial_no"] == "4819"
    assert fields["gr_no"] == "10492"
    assert fields["dob"] == "14/11/2007"
    assert fields["religion"] == "Hindu"
    assert "Kunbi" in fields["caste_claim"] or "KUNBI" in fields["caste_claim"]
    assert fields["mother_tongue"] == "Marathi"
    assert fields["conduct"] == "Excellent"
    assert fields["udise_no"] == "27230100412"
    assert fields["has_missing_fields"] is False


def test_phase2_proforma_o_extraction():
    proforma_text = """
    PROFORMA - O
    Format of Minority Community Student's Self Declaration for Admission to Direct Second Year Engineering
    I, Priya Ramesh Shah, Son/Daughter of Ramesh Shah,
    hereby declare that I belong to the Linguistic Minority Community (Gujarati).
    I am a resident of Maharashtra State.
    Date: 12/07/2026
    Place: Mumbai
    """
    fields = FieldExtractor.extract_fields(
        predicted_class="PROFORMA_O",
        full_text=proforma_text,
        filename="EN26100888_Priya Ramesh Shah_Proforma-O.pdf"
    )

    assert fields["minority_type"] == "Linguistic Minority"
    assert fields["community_mother_tongue"] == "Gujarati"
    assert "Priya" in fields["candidate_name"]
    assert fields["declaration_date"] == "12/07/2026"
    assert fields["domicile_declared"] is True
    assert fields["has_missing_fields"] is False


def test_phase2_cross_document_validation(db_session):
    # Setup candidate
    cand = Candidate(
        candidate_id=str(uuid.uuid4()),
        enrollment_number="EN26999001",
        name="Vikram Suresh Patil",
        reserve_category="OBC",
        stream="Engineering CET",
        institute_code="06122"
    )
    db_session.add(cand)
    db_session.commit()

    # Add Caste Certificate
    doc_cc = Document(
        document_id=str(uuid.uuid4()),
        candidate_id=cand.candidate_id,
        filename="cc.pdf",
        file_path="dummy/cc.pdf",
        document_type="CASTE_CERTIFICATE",
        status="CLASSIFIED"
    )
    db_session.add(doc_cc)
    cr_cc = ClassificationResult(
        id=str(uuid.uuid4()),
        document_id=doc_cc.document_id,
        predicted_class="CASTE_CERTIFICATE",
        confidence=0.98,
        evidence={},
        extracted_fields={"certificate_no": "CC/2025/119", "caste_claim": "KUNBI", "category": "OBC"},
        model_version="test_v1"
    )
    db_session.add(cr_cc)

    # Add Leaving Certificate with matching caste
    doc_lc = Document(
        document_id=str(uuid.uuid4()),
        candidate_id=cand.candidate_id,
        filename="lc.pdf",
        file_path="dummy/lc.pdf",
        document_type="LEAVING_CERTIFICATE",
        status="CLASSIFIED"
    )
    db_session.add(doc_lc)
    cr_lc = ClassificationResult(
        id=str(uuid.uuid4()),
        document_id=doc_lc.document_id,
        predicted_class="LEAVING_CERTIFICATE",
        confidence=0.97,
        evidence={},
        extracted_fields={"gr_no": "9921", "serial_no": "104", "caste_lc": "KUNBI", "student_name": "Vikram Suresh Patil", "dob": "10/05/2006"},
        model_version="test_v1"
    )
    db_session.add(cr_lc)
    db_session.commit()

    report = ValidationService.validate_candidate_dossier(db_session, cand.candidate_id)
    assert report["candidate_id"] == cand.candidate_id
    assert report["checks"]["name_consistency"]["status"] == "PASS"
    # Should flag missing CVC/CVR because candidate is OBC
    assert "CASTE_VALIDITY_CERTIFICATE_OR_RECEIPT" in report["missing_documents"]


def test_phase2_csv_exports(db_session):
    # Test CSV export generators execute and return valid string data with headers
    cvc_csv, cvc_fn = CsvExportService.export_cvc_csv(db_session)
    assert "Document ID" in cvc_csv
    assert "Certificate / VC Number" in cvc_csv
    assert cvc_fn.startswith("ARA_CVC_Scrutiny_Export_")

    lc_csv, lc_fn = CsvExportService.export_lc_csv(db_session)
    assert "General Register (G.R.) Number" in lc_csv
    assert "Date of Birth" in lc_csv
    assert lc_fn.startswith("ARA_Leaving_Certificate_Scrutiny_Export_")

    dossier_csv, dossier_fn = CsvExportService.export_master_dossier_csv(db_session)
    assert "Enrollment Number (EN)" in dossier_csv
    assert "Audit Check: Caste Consistency" in dossier_csv
    assert dossier_fn.startswith("ARA_Candidate_Master_Dossier_Export_")

    cc_csv, cc_fn = CsvExportService.export_caste_cert_csv(db_session)
    assert "Certificate / Outward Number" in cc_csv
    assert cc_fn.startswith("ARA_Caste_Certificate_Scrutiny_Export_")

    cvr_csv, cvr_fn = CsvExportService.export_cvr_csv(db_session)
    assert "Application / Token Number" in cvr_csv
    assert cvr_fn.startswith("ARA_Caste_Validity_Receipt_Export_")


def test_phase2_spatial_token_reconstruction():
    from types import SimpleNamespace
    tokens = [
        SimpleNamespace(page_number=1, x1=10, y1=10, text="Serial"),
        SimpleNamespace(page_number=1, x1=60, y1=12, text="No.:"),
        SimpleNamespace(page_number=1, x1=110, y1=11, text="7741"),
        SimpleNamespace(page_number=1, x1=10, y1=50, text="G.R."),
        SimpleNamespace(page_number=1, x1=50, y1=51, text="No.:"),
        SimpleNamespace(page_number=1, x1=90, y1=50, text="3319"),
        SimpleNamespace(page_number=1, x1=10, y1=90, text="Religion:"),
        SimpleNamespace(page_number=1, x1=80, y1=90, text="Hindu"),
        SimpleNamespace(page_number=1, x1=10, y1=130, text="Date"),
        SimpleNamespace(page_number=1, x1=50, y1=130, text="of"),
        SimpleNamespace(page_number=1, x1=75, y1=131, text="birth:"),
        SimpleNamespace(page_number=1, x1=120, y1=130, text="05/04/2007"),
    ]
    fields = FieldExtractor.extract_fields(
        predicted_class="LEAVING_CERTIFICATE",
        full_text="",
        ocr_tokens=tokens,
        filename="EN26100111_TEST_LC.pdf"
    )
    assert fields["serial_no"] == "7741"
    assert fields["gr_no"] == "3319"
    assert fields["religion"] == "Hindu"
    assert fields["dob"] == "05/04/2007"
    assert fields["has_missing_fields"] is False


def test_phase2_batch_validation_and_hitl_update(db_session):
    from app.api.phase2 import update_document_fields, FieldUpdateRequest, get_batch_validation_summary

    cand = Candidate(
        candidate_id=str(uuid.uuid4()),
        enrollment_number="EN26888001",
        name="Sneha Ajay Deshmukh",
        reserve_category="SC",
        stream="Engineering CET",
        institute_code="06122"
    )
    db_session.add(cand)
    doc = Document(
        document_id=str(uuid.uuid4()),
        candidate_id=cand.candidate_id,
        filename="cvc.pdf",
        file_path="dummy/cvc.pdf",
        document_type="CASTE_VALIDITY_CERTIFICATE",
        status="CLASSIFIED"
    )
    db_session.add(doc)
    cr = ClassificationResult(
        id=str(uuid.uuid4()),
        document_id=doc.document_id,
        predicted_class="CASTE_VALIDITY_CERTIFICATE",
        confidence=0.96,
        evidence={},
        extracted_fields={"district": "Pune", "validity_decision": "VALID", "missing_mandatory_fields": ["certificate_no", "decision_no", "issued_date"]},
        model_version="test_v1"
    )
    db_session.add(cr)
    db_session.commit()

    # Batch validation summary should flag this candidate
    summary = get_batch_validation_summary(db=db_session)
    assert summary["total_candidates"] >= 1
    assert summary["flagged_count"] >= 1

    # HITL Officer fills missing fields
    res = update_document_fields(
        document_id=doc.document_id,
        payload=FieldUpdateRequest(
            fields={"certificate_no": "2026-00112233", "decision_no": "PNE/2026/991", "issued_date": "15/08/2026"},
            mark_verified=True,
            officer_note="Verified from physical scan"
        ),
        db=db_session,
    )
    assert res["extracted_fields"]["has_missing_fields"] is False
    assert res["extracted_fields"]["extraction_completeness"] == 1.0
    assert res["extracted_fields"]["officer_verified"] is True


def test_phase2_http_endpoints_and_re_extract(db_session):
    from fastapi import FastAPI, HTTPException
    from app.api.phase2 import (
        router as phase2_router,
        re_extract_document_fields,
        get_candidate_validation_report,
        get_batch_validation_summary,
        export_document_csv,
        export_master_dossier_csv,
    )
    from app.models.ocr_result import OcrResult
    from app.models.ocr_token import OcrToken

    test_app = FastAPI()
    test_app.include_router(phase2_router)
    route_paths = set(test_app.openapi()["paths"].keys())
    assert "/api/phase2/export/csv/{doc_type}" in route_paths
    assert "/api/phase2/export/master-dossier-csv" in route_paths
    assert "/api/phase2/validation/summary" in route_paths
    assert "/api/phase2/candidates/{candidate_id}/validation" in route_paths
    assert "/api/phase2/documents/{document_id}/fields" in route_paths
    assert "/api/phase2/documents/{document_id}/re-extract" in route_paths

    cand = Candidate(
        candidate_id=str(uuid.uuid4()),
        enrollment_number="EN26777001",
        name="Rohan Ramesh Joshi",
        reserve_category="OBC",
        stream="Engineering CET",
        institute_code="06122"
    )
    db_session.add(cand)
    doc = Document(
        document_id=str(uuid.uuid4()),
        candidate_id=cand.candidate_id,
        filename="EN26777001_ROHAN RAMESH JOSHI_LC.pdf",
        file_path="dummy/lc.pdf",
        document_type="LEAVING_CERTIFICATE",
        status="CLASSIFIED"
    )
    db_session.add(doc)
    cr = ClassificationResult(
        id=str(uuid.uuid4()),
        document_id=doc.document_id,
        predicted_class="LEAVING_CERTIFICATE",
        confidence=0.95,
        evidence={},
        extracted_fields={},
        model_version="test_v1"
    )
    db_session.add(cr)
    ocr_res = OcrResult(
        ocr_id=str(uuid.uuid4()),
        document_id=doc.document_id,
        model_version="paddleocr_v1",
        language="English",
        raw_text="Serial No.: 1204\nG.R. No.: 8842\nReligion: Hindu\nCaste and Sub-Caste: Kunbi\nDate of birth: 12/03/2007",
        overall_confidence=0.92,
    )
    db_session.add(ocr_res)
    db_session.flush()
    db_session.add(OcrToken(
        token_id=str(uuid.uuid4()),
        ocr_id=ocr_res.ocr_id,
        page_number=1,
        text="Serial No.: 1204",
        confidence=0.95,
        x1=10, y1=10, x2=100, y2=20,
    ))
    db_session.commit()

    # 1. Re-extract from OCR cache
    re_ext = re_extract_document_fields(doc.document_id, db=db_session)
    re_data = re_ext["extracted_fields"]
    assert re_data["serial_no"] == "1204"
    assert re_data["gr_no"] == "8842"
    assert re_data["dob"] == "12/03/2007"
    assert re_data["religion"] == "Hindu"

    # 2. Candidate validation endpoint
    val_res = get_candidate_validation_report(cand.candidate_id, db=db_session)
    assert val_res["enrollment_number"] == "EN26777001"

    # 3. Validation summary endpoint
    sum_res = get_batch_validation_summary(db=db_session)
    assert sum_res["total_candidates"] >= 1

    # 4. CSV exports (LC + Master + invalid 400 check)
    lc_csv_res = export_document_csv("lc", stream=None, institute_code=None, db=db_session)
    assert lc_csv_res.media_type == "text/csv"
    assert "8842" in lc_csv_res.body.decode("utf-8")

    master_res = export_master_dossier_csv(stream=None, institute_code=None, db=db_session)
    assert master_res.media_type == "text/csv"
    assert "EN26777001" in master_res.body.decode("utf-8")

    with pytest.raises(HTTPException) as exc_info:
        export_document_csv("unknown_type", stream=None, institute_code=None, db=db_session)
    assert exc_info.value.status_code == 400


def test_phase2_full_pdf_pipeline_e2e(tmp_path, db_session):
    from app.db.init_db import _write_demo_pdf
    from app.services.file_handler import FileHandler
    from app.services.pdf_service import PdfService
    from app.services.preprocessing import PreprocessingService
    from app.services.ocr_cache import OcrCache
    from app.services.classifier import classify_document

    pdf_path = tmp_path / "EN26999888_ROHAN VILAS PATIL_CVC.pdf"
    _write_demo_pdf(
        pdf_path,
        "CERTIFICATE OF VALIDITY",
        [
            "DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, PUNE DISTRICT",
            "Committee Decision No. - PNE/EDU/2026/49182",
            "Date - 22/08/2026",
            "VC No.: 2026-009182741",
            "The Committee has decided that the Caste Certificate is VALID.",
            "Caste: Kunbi (OBC)",
        ],
    )

    cand = Candidate(
        candidate_id=str(uuid.uuid4()),
        enrollment_number="EN26999888",
        name="ROHAN VILAS PATIL",
        reserve_category="OBC",
        stream="MHT-CET Engineering",
        institute_code="06122",
    )
    db_session.add(cand)
    doc = Document(
        document_id=str(uuid.uuid4()),
        candidate_id=cand.candidate_id,
        filename=pdf_path.name,
        file_path=str(pdf_path),
        status="PENDING",
    )
    db_session.add(doc)
    db_session.commit()

    val = FileHandler.validate_file(str(pdf_path))
    assert val.status == "VALID"

    images = PdfService.extract_images(str(pdf_path), dpi=150)
    assert len(images) == 1

    processed_paths, _ = PreprocessingService.process_images(doc.document_id, images)
    assert len(processed_paths) == 1

    ocr_res = OcrCache.get_or_create_ocr(
        db=db_session,
        document_id=doc.document_id,
        model_version="test_fallback_v1",
        image_paths=processed_paths,
        original_file_path=str(pdf_path),
    )
    assert ocr_res is not None
    assert len(ocr_res.tokens) > 10

    cls_out = classify_document(processed_paths[0], ocr_res.tokens)
    assert cls_out.predicted_class == "CASTE_VALIDITY_CERTIFICATE"

    ext = FieldExtractor.extract_fields(
        predicted_class=cls_out.predicted_class,
        full_text=ocr_res.raw_text,
        ocr_tokens=ocr_res.tokens,
        filename=doc.filename,
    )
    assert ext["certificate_no"] == "2026-009182741"
    assert ext["decision_no"] == "PNE/EDU/2026/49182"
    assert ext["district"] == "Pune"
    assert ext["has_missing_fields"] is False


def test_unicode_hyphen_proforma_o_and_marathi_lc_extraction():
    from app.services.language import LanguageService
    from app.services.classifier import LayoutXLMClassifier
    from types import SimpleNamespace

    # Unicode hyphens from Devanagari fonts should normalize to ASCII '-'
    assert LanguageService.normalize_text("प्रपत्र\u2010ओ") == "प्रपत्र-ओ"

    clf = LayoutXLMClassifier()
    pro_text = (
        "STATE COMMON ENTRANCE TEST CELL - CAP ROUND ADMISSION\n"
        "प्रपत्र\u2010ओ अल्पसंख्याक विद्यार्थी स्वयंघोषणा पत्र\n"
        "मी झोया इम्रान शेख घोषणा करते की मी धार्मिक अल्पसंख्यांक (मुस्लिम) प्रवर्गातील आहे.\n"
        "Date: 22/07/2026"
    )
    pro_tokens = [SimpleNamespace(page_number=1, x1=10, y1=10 * i, x2=100, y2=10 * i + 8, text=t) for i, t in enumerate(pro_text.split(), 1)]
    cls_res = clf.predict(image_path="", ocr_tokens=pro_tokens)
    assert cls_res.predicted_class == "PROFORMA_O"

    pro_fields = FieldExtractor.extract_fields("PROFORMA_O", pro_text, [], "test_pro.pdf")
    assert pro_fields["candidate_name"] == "झोया इम्रान शेख"
    assert pro_fields["minority_type"] == "Religious Minority"
    assert pro_fields["community_mother_tongue"] == "Muslim"

    # LC Marathi possessive, apostrophe names, and header skip for school name
    lc_text_mar = (
        "शाळा सोडल्याचे प्रमाणपत्र\n"
        "सरस्वती हायस्कूल व कनिष्ठ महाविद्यालय, पुणे\n"
        "दाखला क्रमांक: 2291\n"
        "जनरल रजिस्टर नं.: 6712\n"
        "विद्यार्थ्याचे नाव: कुलकर्णी अभिषेक अमोल\n"
        "जन्मदिनांक: 09/10/2006\n"
        "जात व पोटजात: कुणबी\n"
    )
    lc_mar = FieldExtractor.extract_fields("LEAVING_CERTIFICATE", lc_text_mar, [], "mar_lc.pdf")
    assert lc_mar["student_name"] == "कुलकर्णी अभिषेक अमोल"
    assert lc_mar["school_college_name"] == "सरस्वती हायस्कूल व कनिष्ठ महाविद्यालय, पुणे"

    lc_text_eng = (
        "COLLEGE LEAVING CERTIFICATE\n"
        "MIT JUNIOR COLLEGE, PUNE\n"
        "LC No.: 7102\n"
        "General Register No.: 88210\n"
        "Name of the Pupil: D'Souza Ethan Michael\n"
        "Date of birth: 13/12/2006\n"
    )
    lc_eng = FieldExtractor.extract_fields("LEAVING_CERTIFICATE", lc_text_eng, [], "eng_lc.pdf")
    assert lc_eng["student_name"] == "D'SOUZA ETHAN MICHAEL"
    assert lc_eng["school_college_name"] == "MIT JUNIOR COLLEGE, PUNE"
    assert lc_eng["serial_no"] == "7102"
    assert lc_eng["gr_no"] == "88210"


def test_phase2_image_quality_dpi_and_orientation_variations(tmp_path, monkeypatch):
    import fitz
    from PIL import Image, ImageDraw, ImageFilter
    from app.config import settings
    from app.db.init_db import _write_demo_pdf
    from app.services.file_handler import FileHandler
    from app.services.pdf_service import PdfService
    from app.services.preprocessing import PreprocessingService
    from app.services.ocr_service import OcrService
    from app.services.classifier import classify_document

    monkeypatch.setattr(settings, "DATA_DIR", tmp_path)

    # 1. Orientation (0, 90, 180, 270) & DPI (72 vs 200) stress check on PDF
    base_pdf = tmp_path / "EN26000777_ORIENTATION_PROFORMA_O.pdf"
    _write_demo_pdf(
        base_pdf,
        "PROFORMA - O",
        [
            "STATE COMMON ENTRANCE TEST CELL - CAP ROUND",
            "I, Aarav Kiran Joshi, hereby declare that I belong to",
            "Linguistic Minority Community (Gujarati).",
            "Resident of Maharashtra State.",
            "Date: 19/07/2026",
        ],
    )

    ocr_svc = OcrService()
    for rot, dpi in [(0, 200), (90, 150), (180, 100), (270, 72)]:
        rot_pdf = tmp_path / f"rot_{rot}.pdf"
        doc = fitz.open(str(base_pdf))
        doc[0].set_rotation(rot)
        doc.save(str(rot_pdf))
        doc.close()

        assert FileHandler.validate_file(str(rot_pdf)).status == "VALID"
        imgs = PdfService.extract_images(str(rot_pdf), dpi=dpi)
        assert len(imgs) == 1
        proc_paths, metrics = PreprocessingService.process_images(f"test_rot_{rot}", imgs)
        assert len(proc_paths) == 1
        assert metrics["blur_scores"][1] > 0

        ocr_out = ocr_svc.process_images(proc_paths, original_file_path=str(rot_pdf))
        assert len(ocr_out.tokens) > 10
        assert all(0.0 <= c <= 1000.0 for t in ocr_out.tokens for c in t.bbox)
        cls_out = classify_document(proc_paths[0], ocr_out.tokens)
        assert cls_out.predicted_class == "PROFORMA_O"
        ext = FieldExtractor.extract_fields(cls_out.predicted_class, ocr_out.raw_text, ocr_out.tokens, rot_pdf.name)
        assert ext["community_mother_tongue"] == "Gujarati"
        assert ext["candidate_name"] == "Aarav Kiran Joshi"

    # 2. Raster image quality variations (oversized PNG vs blurry low-quality JPG)
    hq_png = tmp_path / "hq_scan.png"
    lq_jpg = tmp_path / "lq_blurry_scan.jpg"
    canvas = Image.new("RGB", (2800, 1200), color=(250, 250, 250))
    draw = ImageDraw.Draw(canvas)
    draw.text((80, 80), "CERTIFICATE OF VALIDITY - PUNE", fill=(10, 10, 10))
    canvas.save(hq_png)
    canvas.resize((600, 300)).filter(ImageFilter.GaussianBlur(1.5)).save(lq_jpg, quality=25)

    for tag, img_path in [("hq", hq_png), ("lq", lq_jpg)]:
        assert FileHandler.validate_file(str(img_path)).status == "VALID"
        imgs = PdfService.extract_images(str(img_path))
        assert len(imgs) == 1
        proc_paths, _ = PreprocessingService.process_images(f"test_img_{tag}", imgs)
        assert len(proc_paths) == 1
        # Must degrade gracefully without throwing if GPU OCR libraries are absent
        ocr_out = ocr_svc.process_images(proc_paths, original_file_path=str(img_path))
        assert ocr_out is not None



