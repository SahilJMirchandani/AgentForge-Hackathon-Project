"""
ARA Project Phase II — Sample & Separate Held-Out Evaluation Dataset Generator
Creates:
1. data/demo/{CLASS}/         : 18 multi-format sample PDFs (3 per class)
2. data/eval_test_set/{CLASS}/: 36 strictly separate unseen evaluation PDFs (6 per class)
   covering English, Marathi (Nirmala Devanagari font), Bilingual, varied layouts,
   CAP-embedded Proforma-O, HSC/Marathi LCs, Form 6/7/8, Receipts, and OOS edge cases.
"""

import os
from pathlib import Path
import fitz  # PyMuPDF

BASE_DIR = Path(__file__).resolve().parent.parent
DEMO_DIR = BASE_DIR / "data" / "demo"
EVAL_DIR = BASE_DIR / "data" / "eval_test_set"
DEVANAGARI_FONT = Path(r"C:\Windows\Fonts\Nirmala.ttc")

CLASSES = [
    "CASTE_CERTIFICATE",
    "CASTE_VALIDITY_CERTIFICATE",
    "CASTE_VALIDITY_RECEIPT",
    "PROFORMA_O",
    "LEAVING_CERTIFICATE",
    "UNKNOWN_OUT_OF_SCOPE",
]


def _render_pdf(path: Path, title: str, lines: list[str], header_note: str = "GOVERNMENT OF MAHARASHTRA - DOCUMENT RECORD") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.draw_rect(fitz.Rect(28, 28, 567, 814), color=(0.08, 0.18, 0.30), width=1.2)

    use_nirmala = DEVANAGARI_FONT.exists()
    if use_nirmala:
        page.insert_font(fontname="nirmala", fontfile=str(DEVANAGARI_FONT))
        fname = "nirmala"
    else:
        fname = "helv"

    page.insert_text((45, 62), header_note, fontname=fname, fontsize=9, color=(0.35, 0.35, 0.35))
    page.insert_text((45, 92), title, fontname=fname, fontsize=15, color=(0.06, 0.16, 0.28))
    page.draw_line(fitz.Point(45, 104), fitz.Point(550, 104), color=(0.8, 0.55, 0.1), width=1.0)

    y = 136
    for line in lines:
        page.insert_text((45, y), line, fontname=fname, fontsize=11, color=(0.1, 0.1, 0.1))
        y += 24
        if y > 790:
            break
    doc.subset_fonts()
    doc.save(str(path), garbage=4, deflate=True)
    doc.close()


def build_demo_dataset() -> int:
    samples = {
        "CASTE_CERTIFICATE": [
            ("DEMO_CC_01_Form6.pdf", "CASTE CERTIFICATE (FORM 6)", [
                "OFFICE OF THE SUB-DIVISIONAL OFFICER, HAVELI, PUNE",
                "Certificate No: MRC/CASTE/2024/11204",
                "Date: 11/04/2024",
                "This is to certify that Shri Pranav Mahesh Kulkarni belongs to Kunbi (OBC).",
            ]),
            ("DEMO_CC_02_Marathi.pdf", "जातीचा दाखला / CASTE CERTIFICATE", [
                "उपविभागीय अधिकारी कार्यालय, सातारा",
                "प्रमाणपत्र क्रमांक: SAT/CC/2023/99812",
                "दिनांक: 18/05/2023",
                "अर्जदार: कुमारी साक्षी संदीप पाटील — जात: मराठा कुणबी (इतर मागास वर्ग)",
            ]),
            ("DEMO_CC_03_DyCollector.pdf", "CASTE CERTIFICATE (DY. COLLECTOR)", [
                "OFFICE OF THE DEPUTY COLLECTOR, NASHIK",
                "Outward No: NSK/CASTE/2025/4421",
                "Date: 20/01/2025",
                "Belongs to Mahar (Scheduled Caste / SC) community.",
            ]),
        ],
        "CASTE_VALIDITY_CERTIFICATE": [
            ("DEMO_CVC_01_Pune.pdf", "CERTIFICATE OF VALIDITY", [
                "DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, PUNE",
                "Committee Decision No. - PNE/EDU/2025/19204",
                "Date - 14/07/2025",
                "VC No.: 2025-004411220",
                "The Committee has decided that the Caste Certificate is VALID.",
                "Caste: Mali (OBC)",
            ]),
            ("DEMO_CVC_02_Marathi.pdf", "जात वैधता प्रमाणपत्र (FORM 15)", [
                "जिल्हा जात प्रमाणपत्र पडताळणी समिती, कोल्हापूर",
                "प्रमाणपत्र क्रमांक: 2025-008877661",
                "निर्णय क्रमांक: KOL/EDU/2025/7721",
                "दिनांक: 19/08/2025",
                "अर्जदाराचे जात प्रमाणपत्र वैध करण्यात येत आहे.",
                "जात प्रवर्ग: मराठा कुणबी",
            ]),
            ("DEMO_CVC_03_Sangli.pdf", "CERTIFICATE OF VALIDITY (FORM 15)", [
                "DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, SANGLI",
                "Bearing No: SNG/SCR/2024/5510",
                "VC No.: 2024-009911002",
                "Dated: 02/09/2024",
                "Claim is held VALID for Kunbi (OBC).",
            ]),
        ],
        "CASTE_VALIDITY_RECEIPT": [
            ("DEMO_CVR_01_Kolhapur.pdf", "CASTE VALIDITY ACKNOWLEDGEMENT RECEIPT", [
                "District Caste Certificate Scrutiny Committee Kolhapur",
                "Application Number: ED-2025-01993874",
                "Receipt No: 25-26-KOL-2197570",
                "Received on: 30/07/2025",
                "Fee Amount: Rs. 150.00",
            ]),
            ("DEMO_CVR_02_Marathi.pdf", "जात प्रमाणपत्र पडताळणी समिती पावती", [
                "जिल्हा जात प्रमाणपत्र पडताळणी समिती, नागपूर",
                "अर्ज क्रमांक: ED-2026-00441928",
                "पावती क्रमांक: 26-27-NGP-110293",
                "दिनांक: 12/06/2026",
            ]),
            ("DEMO_CVR_03_Thane.pdf", "ONLINE PAYMENT RECEIPT - CASTE VALIDITY", [
                "District Caste Certificate Scrutiny Committee, Thane",
                "Token No: APP202600817263",
                "Receipt Number: REC99102938",
                "Receipt Date: 21/07/2026",
            ]),
        ],
        "PROFORMA_O": [
            ("DEMO_PRO_01_Sindhi.pdf", "PROFORMA - O", [
                "Minority Community Student's Self Declaration",
                "I, Mansha Kumar Kithani, hereby declare that I belong to",
                "Linguistic Minority Community (Sindhi).",
                "I am domiciled in Maharashtra State.",
                "Date: 10/07/2026",
            ]),
            ("DEMO_PRO_02_Marathi.pdf", "प्रपत्र - ओ (PROFORMA-O)", [
                "अल्पसंख्यांक विद्यार्थी स्वयंघोषणा पत्र",
                "मी अरमान फरीद खान प्रतिज्ञापूर्वक घोषणा करतो की मी धार्मिक अल्पसंख्यांक (मुस्लिम) प्रवर्गातील आहे.",
                "महाराष्ट्र राज्याचा रहिवासी आहे.",
                "दिनांक: 15/07/2026",
            ]),
            ("DEMO_PRO_03_Gujarati.pdf", "PROFORMA O - MINORITY SELF DECLARATION", [
                "Format of Minority Community Student's Self Declaration",
                "I, Hetvi Nitin Shah, declare that I belong to Linguistic Minority (Gujarati).",
                "Resident of Maharashtra State.",
                "Dated: 18/07/2026",
            ]),
        ],
        "LEAVING_CERTIFICATE": [
            ("DEMO_LC_01_English.pdf", "SCHOOL LEAVING CERTIFICATE", [
                "SHUBHAMRAJE JR. COLLEGE",
                "Serial No.: 0859",
                "G.R. No.: 527",
                "UDISE No: 27210100112",
                "Name of the Pupil: Jadhav Samruddh Sagar",
                "Mother's Name: Kavita",
                "Mother Tongue: Marathi",
                "Religion: Hindu",
                "Caste and Sub-Caste: Maratha",
                "Date of birth: 23/09/2006",
                "Conduct: Good",
            ]),
            ("DEMO_LC_02_Marathi.pdf", "शाळा सोडल्याचा दाखला", [
                "बालमोहन विद्यामंदिर, मुंबई",
                "दाखला क्रमांक: 1412",
                "जनरल रजिस्टर नं.: 8901",
                "विद्यार्थ्याचे नाव: देशमुख ओजस विवेक",
                "आईचे नाव: अंजली",
                "मातृभाषा: मराठी",
                "धर्म: हिंदू",
                "जात व पोटजात: कुणबी",
                "जन्मदिनांक: 11/02/2007",
                "प्रगती व वर्तणूक: उत्तम",
            ]),
            ("DEMO_LC_03_College.pdf", "JUNIOR COLLEGE LEAVING CERTIFICATE", [
                "D.G. RUPAREL COLLEGE OF ARTS, SCIENCE & COMMERCE",
                "Serial No.: 3391",
                "General Register No.: 044246",
                "Student Name: Patil Vedant Rajesh",
                "Religion: Hindu",
                "Caste: Kunbi",
                "Date of birth: 05/08/2006",
                "Reason for leaving: Passed HSC Exam",
                "Conduct: Excellent",
            ]),
        ],
        "UNKNOWN_OUT_OF_SCOPE": [
            ("DEMO_OOS_01_NCL.pdf", "NON-CREAMY LAYER CERTIFICATE", [
                "GOVERNMENT OF MAHARASHTRA",
                "Certificate No: NCL/2025/77123",
                "Valid upto: 31/03/2027",
                "This is to certify that candidate does not belong to Creamy Layer.",
            ]),
            ("DEMO_OOS_02_Domicile.pdf", "CERTIFICATE OF DOMICILE", [
                "GOVERNMENT OF MAHARASHTRA",
                "Certificate of Age, Nationality and Domicile",
                "Outward No: DOM/2024/1290",
                "Resident of Maharashtra State since birth.",
            ]),
            ("DEMO_OOS_03_Marksheet.pdf", "STATEMENT OF MARKS (HSC)", [
                "MAHARASHTRA STATE BOARD OF SECONDARY AND HIGHER SECONDARY EDUCATION",
                "HIGHER SECONDARY CERTIFICATE EXAMINATION - MARKSHEET",
                "Total Marks: 540 / 600 | Result: PASS",
            ]),
        ],
    }

    count = 0
    for cls, items in samples.items():
        for fname, title, lines in items:
            _render_pdf(DEMO_DIR / cls / fname, title, lines)
            count += 1
    return count


def build_eval_test_set() -> int:
    """Create 36 strictly unseen held-out test PDFs (6 per class) with hard edge cases."""
    eval_samples = {
        "CASTE_CERTIFICATE": [
            ("EVAL_CC_01_Form7.pdf", "FORM 7 - CASTE CERTIFICATE", [
                "OFFICE OF THE SUB-DIVISIONAL OFFICER, SATARA",
                "Certificate No: SAT/CC/2025/88412",
                "Date: 09/03/2025",
                "Produced by Other Backward Classes candidate: Shri Sanket Anil Pawar",
                "Caste: Dhangar (VJNT / NT-C)",
            ]),
            ("EVAL_CC_02_Marathi.pdf", "जातीचा दाखला (प्रपत्र ६)", [
                "तहसीलदार कार्यालय, अकोला",
                "जावक क्रमांक: AKL/CC/2024/3109",
                "दिनांक: 24/06/2024",
                "कुमारी स्नेहल प्रवीण बोरकर या अनुसूचित जाती (महार) प्रवर्गातील आहेत.",
            ]),
            ("EVAL_CC_03_Form8.pdf", "CASTE CERTIFICATE - FORM 8", [
                "OFFICE OF THE EXECUTIVE MAGISTRATE, NAGPUR",
                "Barcode No: NGP/CASTE/2023/66102",
                "Date: 19/11/2023",
                "Certifies that Shri Omkar Sanjay Meshram belongs to Mahar (SC).",
            ]),
            ("EVAL_CC_04_Bilingual.pdf", "CASTE CERTIFICATE / जातीचे प्रमाणपत्र", [
                "SUB-DIVISIONAL OFFICER, THANE",
                "Certificate No: THN/CC/2025/10291",
                "Date: 05/02/2025",
                "Caste: Agri (OBC) | जात: आगरी",
            ]),
            ("EVAL_CC_05_Tahsildar.pdf", "CASTE CERTIFICATE (SCHEDULED TRIBE)", [
                "OFFICE OF THE TAHSILDAR, PALGHAR",
                "Certificate No: PLG/ST/2024/44910",
                "Date: 14/08/2024",
                "Candidate belongs to Koli Mahadev (ST).",
            ]),
            ("EVAL_CC_06_DyCollector.pdf", "CASTE CERTIFICATE - DY. COLLECTOR", [
                "DEPUTY COLLECTOR, CHHATRAPATI SAMBHAJINAGAR",
                "Certificate No: CSN/CC/2025/71200",
                "Date: 28/01/2025",
                "Caste: Vanjari (VJNT)",
            ]),
        ],
        "CASTE_VALIDITY_CERTIFICATE": [
            ("EVAL_CVC_01_Pune.pdf", "CERTIFICATE OF VALIDITY", [
                "DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, PUNE",
                "Committee Decision No. - PNE/EDU/2026/77120",
                "Date - 11/08/2026",
                "VC No.: 2026-007712011",
                "The Committee has decided that the Caste Certificate is VALID.",
                "Caste: Kunbi (OBC)",
            ]),
            ("EVAL_CVC_02_Marathi.pdf", "जात वैधता प्रमाणपत्र", [
                "जिल्हा जात प्रमाणपत्र पडताळणी समिती, नाशिक",
                "प्रमाणपत्र क्रमांक: 2026-005544332",
                "निर्णय क्रमांक: NSK/EDU/2026/3019",
                "दिनांक: 21/07/2026",
                "जात प्रमाणपत्र वैध करण्यात येत आहे.",
                "जात: माळी (इतर मागास वर्ग)",
            ]),
            ("EVAL_CVC_03_Form15.pdf", "FORM 15 - VALIDITY CERTIFICATE", [
                "DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, NAGPUR",
                "Bearing No: NGP/VC/2025/8910",
                "VC No.: 2025-001199882",
                "Dated: 16/09/2025",
                "Claim is held VALID for Mahar (SC).",
            ]),
            ("EVAL_CVC_04_Amravati.pdf", "CERTIFICATE OF VALIDITY OF CASTE", [
                "DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, AMRAVATI",
                "Decision No: AMT/EDU/2026/4412",
                "Certificate No: 2026-003322119",
                "Date: 04/08/2026",
                "Validated for Kunbi (OBC).",
            ]),
            ("EVAL_CVC_05_Solapur.pdf", "SCRUTINY COMMITTEE VALIDITY ORDER", [
                "DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, SOLAPUR",
                "Case No: SLP/2026/9182",
                "VC No.: 2026-006655441",
                "Date: 18/08/2026",
                "Approved and VALID for Dhangar (VJNT).",
            ]),
            ("EVAL_CVC_06_Bilingual.pdf", "जात वैधता प्रमाणपत्र / CERTIFICATE OF VALIDITY", [
                "DISTRICT CASTE CERTIFICATE SCRUTINY COMMITTEE, RAIGAD",
                "VC No.: 2026-001234567",
                "Decision No: RGD/EDU/2026/8821",
                "Date: 29/07/2026",
                "Validity: VALID | Caste: Agri (OBC)",
            ]),
        ],
        "CASTE_VALIDITY_RECEIPT": [
            ("EVAL_CVR_01_Pune.pdf", "CASTE VALIDITY APPLICATION RECEIPT", [
                "District Caste Certificate Scrutiny Committee, Pune",
                "Application Number: ED-2026-02114590",
                "Receipt No: 26-27-PNE-8891204",
                "Received on: 24/07/2026",
                "Fee Amount: Rs. 150.00",
            ]),
            ("EVAL_CVR_02_Marathi.pdf", "पावती - जात प्रमाणपत्र पडताळणी", [
                "जिल्हा जात प्रमाणपत्र पडताळणी समिती, सातारा",
                "अर्ज क्रमांक: ED-2026-09911223",
                "पावती क्रमांक: 26-27-SAT-4455661",
                "मिळाल्याचा दिनांक: 28/07/2026",
            ]),
            ("EVAL_CVR_03_Acknowledgement.pdf", "SUPPORTING DOCUMENTS RECEIPT & ACKNOWLEDGEMENT", [
                "District Caste Certificate Scrutiny Committee, Jalgaon",
                "Token No: APP202600991122",
                "Receipt No: REC77889911",
                "Receipt Date: 03/08/2026",
            ]),
            ("EVAL_CVR_04_Nashik.pdf", "ONLINE FEE RECEIPT - CASTE VALIDITY", [
                "District Caste Certificate Scrutiny Committee, Nashik",
                "Application Number: ED-2026-07766554",
                "Receipt Number: 26-27-NSK-1122334",
                "Dated: 19/07/2026",
            ]),
            ("EVAL_CVR_05_Thane.pdf", "SCRUTINY COMMITTEE RECEIPT", [
                "District Caste Certificate Verification Committee, Thane",
                "App No: ED-2026-05544332",
                "Receipt No: 26-27-THN-9988776",
                "Received on: 01/08/2026",
            ]),
            ("EVAL_CVR_06_Latur.pdf", "ACKNOWLEDGEMENT RECEIPT (CASTE VALIDITY)", [
                "District Caste Scrutiny Committee, Latur",
                "Application Number: ED-2026-03344556",
                "Receipt No: 26-27-LTR-6655443",
                "Date: 08/08/2026",
            ]),
        ],
        "PROFORMA_O": [
            ("EVAL_PRO_01_Sindhi_CAP.pdf", "PROFORMA - O", [
                "STATE COMMON ENTRANCE TEST CELL - CAP ROUND ADMISSION",
                "Minority Community Student's Self Declaration",
                "I, Karan Kailash Chandwani, declare that I belong to",
                "Linguistic Minority Community (Sindhi).",
                "Resident of Maharashtra State.",
                "Date: 20/07/2026",
            ]),
            ("EVAL_PRO_02_Marathi_Dashes.pdf", "प्रपत्र‐ओ (अल्पसंख्याक स्वयंघोषणा)", [
                "अल्पसंख्याक विद्यार्थी स्वयंघोषणा पत्र",
                "मी झोया इम्रान शेख घोषणा करते की मी धार्मिक अल्पसंख्यांक (मुस्लिम) प्रवर्गातील आहे.",
                "महाराष्ट्र राज्याचा रहिवासी आहे.",
                "दिनांक: 22/07/2026",
            ]),
            ("EVAL_PRO_03_Hindi.pdf", "PROFORMA – O", [
                "Format of Minority Community Student's Self Declaration",
                "I, Ananya Rajesh Verma, Son/Daughter of Rajesh Verma,",
                "hereby declare that I belong to the Linguistic Minority Community (Hindi).",
                "Domicile of Maharashtra State.",
                "Date: 25/07/2026",
            ]),
            ("EVAL_PRO_04_Punjabi.pdf", "PROFORMA 'O' — MINORITY SELF DECLARATION", [
                "Minority Candidate Declaration for Admission",
                "I, Gurpreet Singh Gill, declare that I belong to Linguistic Minority (Punjabi).",
                "Maharashtra State resident.",
                "Date: 19/07/2026",
            ]),
            ("EVAL_PRO_05_Jain_Religious.pdf", "PROFORMA O (RELIGIOUS MINORITY)", [
                "Self Declaration for Minority Community Student",
                "I, Yashvardhan Sanjay Jain, declare that I belong to Religious Minority (Jain).",
                "Residing in Maharashtra State.",
                "Dated: 14/07/2026",
            ]),
            ("EVAL_PRO_06_Marathi_Linguistic.pdf", "प्रपत्र - 'ओ'", [
                "भाषिक अल्पसंख्यांक विद्यार्थी स्वयंघोषणा",
                "मी रोहन मोहन पटेल घोषणा करतो की मातृभाषा गुजराती (Linguistic Minority) आहे.",
                "दिनांक: 27/07/2026",
            ]),
        ],
        "LEAVING_CERTIFICATE": [
            ("EVAL_LC_01_HSC.pdf", "HIGHER SECONDARY SCHOOL LEAVING CERTIFICATE", [
                "K.J. SOMAIYA JR. COLLEGE OF SCIENCE & COMMERCE",
                "UDISE No: 27230100991",
                "Serial No.: 5512",
                "General Register No.: 19204",
                "Name of the Pupil: Shinde Atharva Prakash",
                "Mother's Name: Madhuri",
                "Nationality: Indian",
                "Mother Tongue: Marathi",
                "Religion: Hindu",
                "Caste and Sub-Caste: Maratha",
                "Date of birth: 17/04/2007",
                "Date of Leaving: 31/05/2026",
                "Reason for leaving: Passed HSC Examination",
                "Conduct: Excellent",
            ]),
            ("EVAL_LC_02_Marathi_Pramanpatra.pdf", "शाळा सोडल्याचे प्रमाणपत्र", [
                "सरस्वती हायस्कूल व कनिष्ठ महाविद्यालय, पुणे",
                "दाखला क्रमांक: 2291",
                "जनरल रजिस्टर नं.: 6712",
                "विद्यार्थ्याचे नाव: कुलकर्णी अभिषेक अमोल",
                "आईचे नाव: सुप्रिया",
                "मातृभाषा: मराठी",
                "धर्म: हिंदू",
                "जात व पोटजात: कुणबी",
                "जन्मदिनांक: 09/10/2006",
                "प्रगती व वर्तणूक: चांगली",
            ]),
            ("EVAL_LC_03_Marathi_JrCollege.pdf", "कनिष्ठ महाविद्यालय सोडल्याचा दाखला", [
                "फर्ग्युसन कनिष्ठ महाविद्यालय, पुणे",
                "दाखला क्र.: 4109",
                "नोंदणी क्र.: 99812",
                "विद्यार्थी नाव: गायकवाड प्रांजल संतोष",
                "धर्म: बौद्ध",
                "जात: महार",
                "जन्मतारीख: 22/01/2007",
                "शाळा सोडल्याची तारीख: 30/05/2026",
                "प्रगती व वर्तणूक: उत्तम",
            ]),
            ("EVAL_LC_04_TransferCert.pdf", "TRANSFER CERTIFICATE", [
                "ST. XAVIER'S JUNIOR COLLEGE, MUMBAI",
                "Serial No.: 8810",
                "G.R. No.: 44102",
                "Student Name: D'Souza Ethan Michael",
                "Mother's Name: Clara",
                "Religion: Christian",
                "Mother Tongue: English",
                "Date of birth: 13/12/2006",
                "Reason for leaving: Higher Studies",
                "Conduct: Good",
            ]),
            ("EVAL_LC_05_Bilingual.pdf", "शाळा सोडल्याचा दाखला / LEAVING CERTIFICATE", [
                "VIDYA MANDIR HIGH SCHOOL, THANE",
                "UDISE No: 27210800211",
                "Serial No.: 1904",
                "G.R. No.: 3102",
                "Student Name: Bane Tanvi Milind",
                "Religion: Hindu",
                "Caste: Bhandari",
                "Date of birth: 28/05/2007",
                "Conduct: Good",
            ]),
            ("EVAL_LC_06_CollegeLeaving.pdf", "COLLEGE LEAVING CERTIFICATE", [
                "MIT JUNIOR COLLEGE, PUNE",
                "LC No.: 7102",
                "General Register No.: 88210",
                "Name of the Pupil: Chavan Siddharth Kiran",
                "Religion: Hindu",
                "Caste and Sub-Caste: Maratha",
                "Date of birth: 03/07/2007",
                "Conduct: Satisfactory",
            ]),
        ],
        "UNKNOWN_OUT_OF_SCOPE": [
            ("EVAL_OOS_01_NCL.pdf", "FORM B-2 NON-CREAMY LAYER CERTIFICATE", [
                "GOVERNMENT OF MAHARASHTRA",
                "Certificate No: 40112389156",
                "Valid upto: 31/03/2027",
                "Non-Creamy Layer Certificate issued to OBC applicant.",
            ]),
            ("EVAL_OOS_02_GapAffidavit.pdf", "EDUCATIONAL GAP AFFIDAVIT", [
                "RS. 100 NON-JUDICIAL STAMP PAPER",
                "GAP CERTIFICATE / AFFIDAVIT",
                "I hereby declare on oath that there was an educational gap during 2025-2026.",
            ]),
            ("EVAL_OOS_03_Income.pdf", "INCOME CERTIFICATE", [
                "TAHSILDAR OFFICE, PUNE",
                "उत्पन्नाचा दाखला / INCOME CERTIFICATE",
                "Annual family income from all sources is Rs. 3,80,000/-",
            ]),
            ("EVAL_OOS_04_Domicile.pdf", "CERTIFICATE OF NATIONALITY AND DOMICILE", [
                "SUB-DIVISIONAL OFFICER, MUMBAI",
                "अधिवास प्रमाणपत्र / DOMICILE CERTIFICATE",
                "Certifies domicile in State of Maharashtra.",
            ]),
            ("EVAL_OOS_05_CAP_Allotment.pdf", "PROVISIONAL SEAT ALLOTMENT LETTER", [
                "STATE COMMON ENTRANCE TEST CELL, MAHARASHTRA",
                "CAP ROUND 1 PROVISIONAL ALLOTMENT",
                "Allotted Choice Code: 0612224510 | Allotted Seat Type: GOPENH",
            ]),
            ("EVAL_OOS_06_Marksheet.pdf", "STATEMENT OF MARKS - MHT-CET SCORE CARD", [
                "STATE COMMON ENTRANCE TEST CELL",
                "MHT-CET SCORE CARD 2026",
                "Percentile Score: 98.42",
            ]),
        ],
    }

    count = 0
    for cls, items in eval_samples.items():
        for fname, title, lines in items:
            _render_pdf(EVAL_DIR / cls / fname, title, lines)
            count += 1
    return count


if __name__ == "__main__":
    d_cnt = build_demo_dataset()
    e_cnt = build_eval_test_set()
    print(f"Generated {d_cnt} demo samples in {DEMO_DIR}")
    print(f"Generated {e_cnt} separate held-out evaluation samples in {EVAL_DIR}")
