import os
import structlog
from pathlib import Path
from sqlalchemy.orm import Session

from app.db.database import Base, engine
from app.config import settings
from app.models.candidate import Candidate
from app.services.sync_service import sync_disk_storage

logger = structlog.get_logger(__name__)


def _write_demo_pdf(path: Path, title: str, lines: list[str]) -> None:
    """Generate a clean, searchable demo certificate PDF using PyMuPDF."""
    import fitz

    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.draw_rect(fitz.Rect(30, 30, 565, 812), color=(0.06, 0.16, 0.26), width=1.5)
    page.insert_text((50, 72), "GOVERNMENT OF MAHARASHTRA - ARA SAMPLE RECORD", fontsize=10, color=(0.35, 0.35, 0.35))
    page.insert_text((50, 102), title, fontsize=16, color=(0.06, 0.16, 0.26))
    page.draw_line(fitz.Point(50, 114), fitz.Point(545, 114), color=(0.85, 0.60, 0.10), width=1.2)

    y = 148
    for line in lines:
        page.insert_text((50, y), line, fontsize=11, color=(0.1, 0.1, 0.1))
        y += 24
    doc.save(str(path))
    doc.close()


def _ensure_demo_pdfs() -> None:
    """Ensure sample admission PDFs exist in data/originals/ when starting from a fresh vault."""
    originals_dir = Path(settings.originals_dir)
    originals_dir.mkdir(parents=True, exist_ok=True)

    supported = {".pdf", ".jpg", ".jpeg", ".png"}
    has_files = any(
        Path(root, f).suffix.lower() in supported
        for root, _, files in os.walk(originals_dir)
        for f in files
    )
    if has_files:
        return

    logger.info("creating_initial_demo_pdfs", originals_dir=str(originals_dir))

    samples = [
        (
            originals_dir / "MHT-CET Engineering" / "06122" / "EN20260001_TAWARE TANMAY SAHADEO_CVC.pdf",
            "CERTIFICATE OF VALIDITY",
            [
                "Social Justice and Special Assistance Department",
                "DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, PUNE DISTRICT",
                "Committee Decision No. - PNE/EDU/2026/49182",
                "Date - 22/08/2026",
                "VC No.: 2026-009182741",
                "WHEREAS, an application of Taware Tanmay Sahadeo dated - 10/08/2026 was placed before Committee.",
                "The Committee has decided that the Caste Certificate is VALID.",
                "Caste: Kunbi (OBC)",
            ],
        ),
        (
            originals_dir / "MHT-CET Engineering" / "06122" / "EN20260001_TAWARE TANMAY SAHADEO_CC.pdf",
            "CASTE CERTIFICATE (FORM 6)",
            [
                "OFFICE OF THE SUB-DIVISIONAL OFFICER, PUNE",
                "Certificate No: MRC/CASTE/2024/78219",
                "Date: 15/06/2024",
                "This is to certify that Shri Taware Tanmay Sahadeo belongs to Kunbi (OBC).",
            ],
        ),
        (
            originals_dir / "MHT-CET Engineering" / "06122" / "EN20260001_TAWARE TANMAY SAHADEO_LC.pdf",
            "SCHOOL LEAVING CERTIFICATE",
            [
                "D.G. RUPAREL JR. COLLEGE OF ARTS, SCIENCE & COMMERCE",
                "UDISE No: 27230100412",
                "Serial No.: 1042",
                "General Register No.: 4418",
                "Name of the Pupil: Taware Tanmay Sahadeo",
                "Mother's Name: Sunita",
                "Nationality: Indian",
                "Mother Tongue: Marathi",
                "Religion: Hindu",
                "Caste and Sub-Caste: Kunbi",
                "Place of birth: Pune",
                "Date of birth: 14/08/2007",
                "In words: Fourteenth August Two Thousand Seven",
                "Date of Admission: 15/06/2024",
                "Date of Leaving: 31/05/2026",
                "Reason for leaving: Passed HSC Examination",
                "Conduct: Excellent",
            ],
        ),
        (
            originals_dir / "MHT-CET Engineering" / "06122" / "EN20260002_ARYAN VIJAY JADHAV_PROFORMA-O.pdf",
            "PROFORMA - O",
            [
                "Minority Community Student's Self Declaration",
                "I, Aryan Vijay Jadhav, Son/Daughter of Vijay Jadhav,",
                "hereby declare that I belong to the Linguistic Minority Community (Sindhi).",
                "I am a resident of Maharashtra State.",
                "Date: 12/07/2026",
            ],
        ),
        (
            originals_dir / "MHT-CET Engineering" / "06122" / "EN20260003_MAITREYEE MAHENDRA DAHIWALE_CC.pdf",
            "CASTE CERTIFICATE",
            [
                "OFFICE OF THE TAHSILDAR, MUMBAI SUBURBAN",
                "Certificate No: MUM/CASTE/2025/33410",
                "Date: 10/04/2025",
                "This is to certify that Kumari Maitreyee Mahendra Dahiwale belongs to Mahar (SC).",
            ],
        ),
        (
            originals_dir / "MHT-CET Engineering" / "06122" / "EN20260003_MAITREYEE MAHENDRA DAHIWALE_LC.pdf",
            "COLLEGE LEAVING CERTIFICATE",
            [
                "BALMOHAN VIDYAMANDIR & JR. COLLEGE",
                "Serial No.: 0859",
                "G.R. No.: 527",
                "Student Name: Maitreyee Mahendra Dahiwale",
                "Mother's Name: Meera",
                "Nationality: Indian",
                "Mother Tongue: Marathi",
                "Religion: Buddhist",
                "Caste and Sub-Caste: Mahar",
                "Date of birth: 23/09/2006",
                "Conduct: Good",
            ],
        ),
        (
            originals_dir / "NEET(UG) MBBS" / "01105" / "EN25272514_RAHUL SHARMA_CVR.pdf",
            "CASTE VALIDITY RECEIPT",
            [
                "District Caste Certificate Scrutiny Committee Kolhapur",
                "Application Number: ED-2026-01993874",
                "Receipt No: 25-26-KOL-2197570",
                "Applicant's Name: Rahul Sharma",
                "Received on: 30/07/2026",
                "Fee Amount: Rs. 150.00",
                "Payment Status: Receipt Issued - Under Scrutiny",
            ],
        ),
        (
            originals_dir / "NEET(UG) MBBS" / "01105" / "EN25272515_PRIYA DESHMUKH_NCL.pdf",
            "NON-CREAMY LAYER CERTIFICATE",
            [
                "GOVERNMENT OF MAHARASHTRA",
                "OFFICE OF THE SUB-DIVISIONAL OFFICER, THANE",
                "Non-Creamy Layer Certificate (Form B-2)",
                "Certificate No: NCL/2025/40112389",
                "Valid upto: 31/03/2027",
                "This is to certify that Priya Deshmukh does not belong to Creamy Layer.",
            ],
        ),
    ]

    for pdf_path, title, lines in samples:
        _write_demo_pdf(pdf_path, title, lines)


def init_database():
    logger.info("initializing_database")
    Base.metadata.create_all(bind=engine)
    logger.info("database_initialized")


def seed_demo_data(db: Session):
    logger.info("seeding_demo_data")
    _ensure_demo_pdfs()
    sync_disk_storage(db)

    category_overrides = {
        "EN20260001": "OBC",
        "EN20260002": "OPEN",
        "EN20260003": "SC",
        "EN25272514": "OBC",
        "EN25272515": "OBC",
    }
    for en, cat in category_overrides.items():
        cand = db.query(Candidate).filter(Candidate.enrollment_number == en).first()
        if cand and cand.reserve_category != cat:
            cand.reserve_category = cat
    db.commit()
    logger.info("demo_data_seeded")
