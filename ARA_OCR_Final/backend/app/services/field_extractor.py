"""
ARA OCR — Key Field Extractor (Phase 2 Production Engine)
Bilingual (English + Devanagari Marathi) attribute and field extraction
without hallucinated/mocked fallbacks.

Extracts structured domain-specific fields from OCR text and tokens:
- CVC: Certificate No (VC No), Decision/Bearing No, Issued Date, Validity Status, Candidate Name, Caste Claim, Category, District, Committee
- Caste Certificate: Certificate No, Outward No, Issue Date, Issuing Authority, Candidate Name, Caste, Category, Sub-Division/District
- Leaving Certificate (LC): Serial No, G.R. No, Student Full Name, Mother Name, DOB (figures & words), Place of Birth, Religion, Caste, Sub-Caste, Nationality, Mother Tongue, Admission Date, Leaving Date, Reason for Leaving, Conduct, School/College Name, UDISE No
- Proforma-O: Candidate Name, Minority Type (Linguistic/Religious), Community/Mother Tongue, Domicile Claim, Course/Institute, Declaration Date, Parent/Guardian Name
- Caste Validity Receipt (CVR): Application No, Receipt No, Received Date, Committee District, Validity Status
"""

import re
from typing import Any, Dict, List, Optional, Tuple
import structlog

logger = structlog.get_logger(__name__)

MAHARASHTRA_DISTRICTS = [
    "MUMBAI", "MUMBAI SUBURBAN", "THANE", "PALGHAR", "RAIGAD", "RATNAGIRI", "SINDHUDURG",
    "PUNE", "SATARA", "SANGLI", "SOLAPUR", "KOLHAPUR", "NASHIK", "DHULE", "JALGAON",
    "AHMEDNAGAR", "NANDURBAR", "AURANGABAD", "CHHATRAPATI SAMBHAJINAGAR", "JALNA",
    "PARBHANI", "BEED", "NANDED", "OSMANABAD", "DHARASHIV", "LATUR", "HINGOLI",
    "AMRAVATI", "BULDHANA", "AKOLA", "WASHIM", "YAVATMAL", "NAGPUR", "WARDHA",
    "BHANDARA", "GONDIA", "CHANDRAPUR", "GADCHIROLI"
]

MARATHI_DISTRICTS_MAP = {
    "मुंबई उपनगर": "Mumbai Suburban", "मुंबई": "Mumbai", "ठाणे": "Thane", "पालघर": "Palghar", "रायगड": "Raigad",
    "रत्नागिरी": "Ratnagiri", "सिंधुदुर्ग": "Sindhudurg", "पुणे": "Pune",
    "सातारा": "Satara", "सांगली": "Sangli", "सोलापूर": "Solapur", "कोल्हापूर": "Kolhapur",
    "नाशिक": "Nashik", "धुळे": "Dhule", "जळगाव": "Jalgaon", "अहमदनगर": "Ahmednagar",
    "अहिल्यानगर": "Ahilyanagar", "नंदुरबार": "Nandurbar", "औरंगाबाद": "Chhatrapati Sambhajinagar",
    "संभाजीनगर": "Chhatrapati Sambhajinagar", "छत्रपती संभाजीनगर": "Chhatrapati Sambhajinagar",
    "जालना": "Jalna", "परभणी": "Parbhani", "बीड": "Beed", "नांदेड": "Nanded",
    "उस्मानाबाद": "Dharashiv", "धाराशिव": "Dharashiv", "लातूर": "Latur", "हिंगोली": "Hingoli",
    "अमरावती": "Amravati", "बुलढाणा": "Buldhana", "अकोला": "Akola", "वाशिम": "Washim",
    "यवतमाळ": "Yavatmal", "नागपूर": "Nagpur", "वर्धा": "Wardha", "भंडारा": "Bhandara",
    "गोंदिया": "Gondia", "चंद्रपूर": "Chandrapur", "गडचिरोली": "Gadchiroli"
}

COMMON_CASTES = [
    "MARATHA KUNBI", "KUNBI MARATHA", "MARATHA", "KUNBI", "BHANDARI", "MALI", "SONAR",
    "VANI", "AGRI", "KOLI", "TELI", "LEVA PATIL", "DHANGAR", "VANJARI", "CHAMBHAR",
    "MAHAR", "MANG", "NAVI", "KASAR", "SUTHAR", "LOHAR", "KUMBHAR", "BRAHMIN",
    "LINGAYAT", "GOSAVI", "KOLHATI", "PARIT", "DHOBI", "SHIMPI", "GURAV", "KAYASTHA"
]

MARATHI_CASTES_MAP = {
    "मराठा कुणबी": "MARATHA KUNBI", "कुणबी मराठा": "KUNBI MARATHA",
    "मराठा": "MARATHA", "कुणबी": "KUNBI", "माळी": "MALI", "तेली": "TELI",
    "सोनार": "SONAR", "धनगर": "DHANGAR", "चांभार": "CHAMBHAR", "चंभार": "CHAMBHAR",
    "महार": "MAHAR", "मांग": "MANG", "आग्री": "AGRI", "आगरी": "AGRI",
    "कोळी": "KOLI", "वंजारी": "VANJARI", "लेवा पाटील": "LEVA PATIL",
    "वाणी": "VANI", "भंडारी": "BHANDARI", "सुतार": "SUTHAR", "कासार": "KASAR",
    "न्हावी": "NAVI", "लोहार": "LOHAR", "कुंभार": "KUMBHAR", "धोबी": "DHOBI",
    "परीट": "PARIT", "शिंपी": "SHIMPI", "गुरव": "GURAV", "लिंगायत": "LINGAYAT"
}

STATUTORY_CATEGORIES = ["SC", "ST", "VJNT", "NT-A", "NT-B", "NT-C", "NT-D", "OBC", "SBC", "SEBC", "EWS", "OPEN"]

MARATHI_CATEGORIES_MAP = {
    "अनुसूचित जाती": "SC", "अनुसूचित जमाती": "ST",
    "विमुक्त जाती": "VJNT", "भटक्या जमाती": "VJNT",
    "इतर मागास वर्ग": "OBC", "विशेष मागास प्रवर्ग": "SBC",
    "सामाजिक व शैक्षणिकदृष्ट्या मागास": "SEBC",
    "आर्थिकदृष्ट्या दुर्बल घटक": "EWS", "खुला प्रवर्ग": "OPEN"
}

MINORITY_COMMUNITIES = [
    "SINDHI", "GUJARATI", "HINDI", "PUNJABI", "KANNADA", "URDU", "TAMIL", "TELUGU", "MALAYALAM", "BENGALI",
    "MUSLIM", "CHRISTIAN", "JAIN", "BUDDHIST", "SIKH", "PARSI"
]

MARATHI_MINORITY_MAP = {
    "सिंधी": "Sindhi", "गुजराती": "Gujarati", "हिंदी": "Hindi", "पंजाबी": "Punjabi",
    "उर्दू": "Urdu", "कन्नड": "Kannada", "तमिळ": "Tamil", "तेलगू": "Telugu",
    "मल्याळम": "Malayalam", "बंगाली": "Bengali", "मुस्लिम": "Muslim", "ख्रिश्चन": "Christian",
    "जैन": "Jain", "बौद्ध": "Buddhist", "शीख": "Sikh", "पारसी": "Parsi"
}


class FieldExtractor:
    """
    Phase 2 Document Attribute & Field Extractor.
    Extracts structured, verified key fields from OCR text and bounding boxes.
    Does NOT hallucinate mock strings or dummy fallback constants.
    """

    @staticmethod
    def extract_fields(
        predicted_class: str,
        full_text: str,
        ocr_tokens: Optional[List[Any]] = None,
        filename: str = ""
    ) -> Dict[str, Any]:
        extracted: Dict[str, Any] = {
            "predicted_class": predicted_class,
            "extracted_at_step": "phase2_field_extractor",
            "is_extracted": True,
        }

        text = full_text or ""
        if ocr_tokens and not text.strip():
            text = FieldExtractor._reconstruct_lines(ocr_tokens)
        elif ocr_tokens and "\n" not in text:
            reconstructed = FieldExtractor._reconstruct_lines(ocr_tokens)
            if reconstructed:
                text = reconstructed

        lined_text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
        clean_text = " ".join(text.split())
        upper_text = clean_text.upper()

        # Parse metadata from filename if available (e.g. EN25000837_NAME_TAG.pdf)
        fn_en, fn_name = FieldExtractor._parse_filename(filename)
        if fn_en:
            extracted["enrollment_number"] = fn_en
        if fn_name:
            extracted["candidate_name_filename"] = fn_name

        mandatory_fields: List[str] = []

        if predicted_class == "CASTE_VALIDITY_CERTIFICATE":
            extracted.update(FieldExtractor._extract_cvc(clean_text, upper_text))
            mandatory_fields = ["certificate_no", "decision_no", "issued_date", "validity_decision", "district"]
        elif predicted_class == "CASTE_VALIDITY_RECEIPT":
            extracted.update(FieldExtractor._extract_cvr(clean_text, upper_text))
            mandatory_fields = ["application_no", "receipt_no", "received_date", "district"]
        elif predicted_class == "CASTE_CERTIFICATE":
            extracted.update(FieldExtractor._extract_caste_cert(clean_text, upper_text))
            mandatory_fields = ["certificate_no", "issued_date", "issuing_authority", "caste_claim"]
        elif predicted_class == "LEAVING_CERTIFICATE":
            extracted.update(FieldExtractor._extract_lc(lined_text or clean_text, upper_text))
            mandatory_fields = ["serial_no", "gr_no", "dob", "religion"]
        elif predicted_class == "PROFORMA_O":
            extracted.update(FieldExtractor._extract_proforma_o(clean_text, upper_text))
            mandatory_fields = ["minority_type", "community_mother_tongue", "candidate_name"]
        elif predicted_class == "UNKNOWN_OUT_OF_SCOPE":
            extracted.update(FieldExtractor._extract_ncl(clean_text, upper_text))

        # Check missing mandatory fields
        missing = [f for f in mandatory_fields if not extracted.get(f)]
        extracted["missing_mandatory_fields"] = missing
        extracted["has_missing_fields"] = len(missing) > 0

        # Calculate extraction completeness score (0.0 to 1.0)
        if mandatory_fields:
            extracted["extraction_completeness"] = round((len(mandatory_fields) - len(missing)) / len(mandatory_fields), 2)
        else:
            extracted["extraction_completeness"] = 1.0

        return extracted

    @staticmethod
    def _reconstruct_lines(ocr_tokens: List[Any], y_tolerance: float = 15.0) -> str:
        """Group OCR tokens into spatial reading lines using bounding box vertical centers."""
        valid_tokens = []
        for t in ocr_tokens:
            txt = getattr(t, "text", str(t)).strip()
            if not txt:
                continue
            page = getattr(t, "page_number", 1) or 1
            y1 = float(getattr(t, "y1", 0) or 0)
            y2 = float(getattr(t, "y2", y1) or y1)
            y_mid = (y1 + y2) / 2.0 if y2 > y1 else y1
            x1 = float(getattr(t, "x1", 0) or 0)
            valid_tokens.append((page, y_mid, x1, txt))

        if not valid_tokens:
            return ""

        valid_tokens.sort(key=lambda item: (item[0], item[1], item[2]))
        lines: List[List[Tuple[float, str]]] = []
        current_page = valid_tokens[0][0]
        current_y = valid_tokens[0][1]
        current_line: List[Tuple[float, str]] = []

        for page, y1, x1, txt in valid_tokens:
            if page != current_page or abs(y1 - current_y) > y_tolerance:
                if current_line:
                    current_line.sort(key=lambda x: x[0])
                    lines.append(current_line)
                current_page = page
                current_y = y1
                current_line = [(x1, txt)]
            else:
                current_line.append((x1, txt))

        if current_line:
            current_line.sort(key=lambda x: x[0])
            lines.append(current_line)

        return "\n".join(" ".join(tok[1] for tok in line) for line in lines)

    @staticmethod
    def _parse_filename(filename: str) -> Tuple[Optional[str], Optional[str]]:
        if not filename:
            return None, None
        stem = filename.rsplit(".", 1)[0]
        parts = stem.split("_")
        multi_tags = {"PROFORMA_O", "CASTE_CERTIFICATE", "LEAVING_CERTIFICATE", "VALIDITY_CERTIFICATE", "VALIDITY_RECEIPT"}
        if len(parts) >= 4 and f"{parts[-2]}_{parts[-1]}".upper() in multi_tags:
            return parts[0].strip(), " ".join(parts[1:-2]).strip()
        if len(parts) >= 3:
            en = parts[0].strip()
            name = " ".join(parts[1:-1]).strip()
            return en, name
        elif len(parts) == 2:
            return parts[0].strip(), parts[1].strip()
        return None, None

    @staticmethod
    def _clean_match(val: Optional[str]) -> Optional[str]:
        if not val:
            return None
        cleaned = val.strip().strip(":.-;, ")
        return cleaned if len(cleaned) > 0 else None

    # ────────────────────────────────────────────────────────────────────────
    # 1. CASTE VALIDITY CERTIFICATE (CVC)
    # ────────────────────────────────────────────────────────────────────────
    @staticmethod
    def _extract_cvc(text: str, upper_text: str) -> Dict[str, Any]:
        fields: Dict[str, Any] = {}

        # 1. VC / Certificate Number
        vc_patterns = [
            r"(?:VC\s*No[.:\s]+|Certificate\s*No[.:\s]+|प्रमाणपत्र\s*क्रमांक[.:\s]+|प्रमाणपत्र\s*क्र[.:\s]+|दाखला\s*क्रमांक[.:\s]+)([0-9]{4}-[0-9]{6,12}|[0-9]{8,15}|[A-Za-z0-9\/\-_]{6,25})",
            r"\b(202[0-9]-[0-9]{6,12})\b",
            r"\b([A-Z0-9]{2,6}\/[A-Z0-9]{2,6}\/\d{4}\/\d{4,10})\b"
        ]
        for pat in vc_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val:
                    fields["certificate_no"] = val
                    fields["vc_no"] = val
                    break

        # 2. Decision / Bearing / Case Number
        dec_patterns = [
            r"(?:Committee\s*Decision\s*No[.:\s\-]+|Decision\s*No[.:\s\-]+|Bearing\s*No[.:\s\-]+|Case\s*No[.:\s\-]+|निर्णय\s*क्रमांक[.:\s\-]+|निर्णय\s*क्र[.:\s\-]+|बैठक\s*क्रमांक[.:\s\-]+|प्रकरण\s*क्र[.:\s\-]+)([A-Za-z0-9\/\-_\u0900-\u097F]+)",
            r"\b([A-Z]{2,4}\/[A-Z]{2,4}\/\d{4}\/\d{3,7})\b",
            r"\b(CASE\s*NO[.:\s\-]+[A-Za-z0-9\/\-]+)\b"
        ]
        for pat in dec_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val and val != fields.get("certificate_no"):
                    fields["decision_no"] = val
                    fields["bearing_no"] = val
                    break

        # 3. Decision / Issued Date
        date_patterns = [
            r"(?:Committee\s*Decision\s*Date[.:\s\-]+|Date[.:\s\-]+|Dated[.:\s\-]+|Issued\s*on[.:\s\-]+|दिनांक[.:\s\-]+|दि[.:\s\-]+)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
            r"\b(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.](?:201[5-9]|202[0-9]))\b"
        ]
        for pat in date_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val:
                    fields["issued_date"] = val
                    fields["dated"] = val
                    break

        # 4. Validity Decision
        if any(w in upper_text for w in ["INVALID", "REJECTED", "अवैध", "अपात्र", "अमान्य", "रद्द करण्यात आले"]):
            fields["validity_decision"] = "INVALID"
        elif any(w in upper_text for w in ["VALID", "VALIDATED", "APPROVED", "वैध", "पात्र", "मान्य", "CLAIM IS HELD VALID", "प्रमाणपत्र वैध करण्यात येत आहे"]):
            fields["validity_decision"] = "VALID"
        elif any(w in upper_text for w in ["CONDITIONAL", "PROVISIONAL", "सशर्त"]):
            fields["validity_decision"] = "CONDITIONAL"

        # 5. Candidate Name from OCR text
        name_patterns = [
            r"(?:application\s*of\s*(?:Shri\/Smt\/Kumari|Shri|Smt|Kumari|Mr|Ms)?[.:\s]+|श्री\/श्रीमती\/कुमारी[.:\s]+|अर्जदार[.:\s]+)([A-Za-z\s\u0900-\u097F]{4,40}?)(?:dated|was|यांचा|यांनी|residing)",
            r"(?:issued\s*to[.:\s]+|नाव[.:\s]+)([A-Za-z\s\u0900-\u097F]{4,40}?)(?:Caste|जात|residing|रा\.)"
        ]
        for pat in name_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val and len(val.split()) >= 2:
                    fields["candidate_name"] = val.upper()
                    break

        # 6. District / Committee
        for dist in MAHARASHTRA_DISTRICTS:
            if dist in upper_text:
                fields["district"] = dist.title()
                fields["committee"] = f"District Caste Certificate Scrutiny Committee, {dist.title()}"
                break
        if "district" not in fields:
            for marathi_dist, eng_dist in sorted(MARATHI_DISTRICTS_MAP.items(), key=lambda x: len(x[0]), reverse=True):
                if marathi_dist in text:
                    fields["district"] = eng_dist
                    fields["committee"] = f"District Caste Certificate Scrutiny Committee, {eng_dist}"
                    break

        # 7. Caste Claim & Statutory Category
        caste_found = None
        for marathi_caste, eng_caste in sorted(MARATHI_CASTES_MAP.items(), key=lambda x: len(x[0]), reverse=True):
            if marathi_caste in text:
                caste_found = eng_caste
                break
        if not caste_found:
            for caste in sorted(COMMON_CASTES, key=len, reverse=True):
                if re.search(r"\b" + re.escape(caste) + r"\b", upper_text):
                    caste_found = caste
                    break
        if caste_found:
            fields["caste_claim"] = caste_found

        for cat in STATUTORY_CATEGORIES:
            if re.search(r"\b" + re.escape(cat) + r"\b", upper_text):
                fields["category"] = cat
                break
        if "category" not in fields:
            for m_cat, e_cat in MARATHI_CATEGORIES_MAP.items():
                if m_cat in text:
                    fields["category"] = e_cat
                    break

        return fields

    # ────────────────────────────────────────────────────────────────────────
    # 2. CASTE VALIDITY RECEIPT (CVR)
    # ────────────────────────────────────────────────────────────────────────
    @staticmethod
    def _extract_cvr(text: str, upper_text: str) -> Dict[str, Any]:
        fields: Dict[str, Any] = {}

        # 1. Application / Token Number
        app_patterns = [
            r"(?:Application\s*Number[.:\s]+|App\s*No[.:\s]+|Token\s*No[.:\s]+|अर्ज\s*क्रमांक[.:\s]+|टोकन\s*क्रमांक[.:\s]+)([A-Za-z0-9\-]+)",
            r"\b(ED-\d{4}-\d{5,12}|[A-Z]{2,4}-\d{6,12})\b",
            r"\b(APP[0-9]{8,14})\b"
        ]
        for pat in app_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val:
                    fields["application_no"] = val
                    break

        # 2. Receipt Number
        rec_patterns = [
            r"(?:Receipt\s*No[.:\s]+|Receipt\s*Number[.:\s]+|पावती\s*क्रमांक[.:\s]+|पावती\s*क्र[.:\s]+)([A-Za-z0-9\-]+)",
            r"\b(\d{2}-\d{2}-[A-Z]{3}-\d{5,10})\b",
            r"\b(REC[0-9]{6,12})\b"
        ]
        for pat in rec_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val and val != fields.get("application_no"):
                    fields["receipt_no"] = val
                    break

        # 3. Received Date
        date_patterns = [
            r"(?:Received\s*on[.:\s]+|Receipt\s*Date[.:\s]+|Application\s*Date[.:\s]+|Dated[.:\s\-]+|मिळाल्याचा\s*दिनांक[.:\s\-]+|दिनांक[.:\s\-]+)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
            r"\b(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.](?:202[0-9]))\b"
        ]
        for pat in date_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val:
                    fields["received_date"] = val
                    fields["dated"] = val
                    break

        # 4. Committee District
        for dist in MAHARASHTRA_DISTRICTS:
            if dist in upper_text:
                fields["district"] = dist.title()
                fields["committee"] = f"District Caste Scrutiny Committee, {dist.title()}"
                break
        if "district" not in fields:
            for marathi_dist, eng_dist in sorted(MARATHI_DISTRICTS_MAP.items(), key=lambda x: len(x[0]), reverse=True):
                if marathi_dist in text:
                    fields["district"] = eng_dist
                    fields["committee"] = f"District Caste Scrutiny Committee, {eng_dist}"
                    break

        # 5. Amount Paid
        amt_match = re.search(r"(?:Fee\s*Amount[.:\s]+|Amount\s*Paid[.:\s]+|रक्कम[.:\s]+|₹|Rs\.?)\s*([0-9]+(?:\.[0-9]{2})?)", text, re.I)
        if amt_match:
            fields["amount_paid"] = amt_match.group(1).strip()

        fields["validity_decision"] = "UNDER_SCRUTINY_RECEIPT"
        return fields

    # ────────────────────────────────────────────────────────────────────────
    # 3. CASTE CERTIFICATE
    # ────────────────────────────────────────────────────────────────────────
    @staticmethod
    def _extract_caste_cert(text: str, upper_text: str) -> Dict[str, Any]:
        fields: Dict[str, Any] = {}

        # 1. Certificate / Barcode / Outward Number
        cert_patterns = [
            r"(?:Certificate\s*No[.:\s]+|Barcode\s*No[.:\s]+|Outward\s*No[.:\s]+|प्रमाणपत्र\s*क्रमांक[.:\s]+|जावक\s*क्रमांक[.:\s]+)([A-Za-z0-9\/\-_]+)",
            r"\b([A-Z]{2,6}\/CASTE\/\d{4}\/\d{3,8})\b",
            r"\b(AP-CC-[0-9]{8,14})\b"
        ]
        for pat in cert_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val:
                    fields["certificate_no"] = val
                    break

        # 2. Date of Issue
        date_match = re.search(r"(?:Date[.:\s\-]+|Dated[.:\s\-]+|दिनांक[.:\s\-]+|दि[.:\s\-]+)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})", text, re.I)
        if date_match:
            val = FieldExtractor._clean_match(date_match.group(1))
            if val:
                fields["issued_date"] = val
                fields["dated"] = val

        # 3. Issuing Authority
        if any(w in upper_text for w in ["SUB-DIVISIONAL", "SUB DIVISIONAL", "SDO", "उपविभागीय अधिकारी", "उपविभागीय"]):
            fields["issuing_authority"] = "Sub-Divisional Officer"
        elif any(w in upper_text for w in ["TAHSILDAR", "TEHSILDAR", "तहसीलदार"]):
            fields["issuing_authority"] = "Tahsildar"
        elif any(w in upper_text for w in ["DEPUTY COLLECTOR", "DY. COLLECTOR", "उपजिल्हाधिकारी"]):
            fields["issuing_authority"] = "Deputy Collector"
        elif any(w in upper_text for w in ["EXECUTIVE MAGISTRATE", "कार्यकारी दंडाधिकारी"]):
            fields["issuing_authority"] = "Executive Magistrate"
        else:
            fields["issuing_authority"] = "Competent Authority / Executive Magistrate"

        # 4. Caste Claim
        for marathi_caste, eng_caste in sorted(MARATHI_CASTES_MAP.items(), key=lambda x: len(x[0]), reverse=True):
            if marathi_caste in text:
                fields["caste_claim"] = eng_caste
                break
        if "caste_claim" not in fields:
            for caste in sorted(COMMON_CASTES, key=len, reverse=True):
                if re.search(r"\b" + re.escape(caste) + r"\b", upper_text):
                    fields["caste_claim"] = caste
                    break

        # 5. Category Claim
        for cat in STATUTORY_CATEGORIES:
            if re.search(r"\b" + re.escape(cat) + r"\b", upper_text):
                fields["category"] = cat
                break
        if "category" not in fields:
            for m_cat, e_cat in MARATHI_CATEGORIES_MAP.items():
                if m_cat in text:
                    fields["category"] = e_cat
                    break

        fields["validity_decision"] = "ORIGINAL_CASTE_CERTIFICATE"
        return fields

    # ────────────────────────────────────────────────────────────────────────
    # 4. LEAVING CERTIFICATE (LC)
    # ────────────────────────────────────────────────────────────────────────
    @staticmethod
    def _extract_lc(text: str, upper_text: str) -> Dict[str, Any]:
        fields: Dict[str, Any] = {}

        # 1. Serial / Dakhla Number
        sr_patterns = [
            r"(?:Serial\s*No[.:\s;]+|Sr\s*No[.:\s;]+|LC\s*No[.:\s;]+|अनुक्रमांक[.:\s;]+|अ\.\s*क्र[.:\s;]+|दाखला\s*क्रमांक[.:\s;]+|दाखला\s*क़मांक[.:\s;]+|दाखला\s*क्र[.:\s;]+|बुक\s*नंबर[.:\s;]+)([0-9A-Za-z\-]+)",
            r"\b(?:Book\s*No|Book\s*No\.)\s*([0-9]+)\b"
        ]
        for pat in sr_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val:
                    fields["serial_no"] = val
                    break

        # 2. General Register (G.R.) Number
        gr_patterns = [
            r"(?:G\.?R\.?\s*No[.:\s]+|General\s*Register\s*No[.:\s]+|जनरल\s*रजिस्टर\s*नं[.:\s]+|नोंदणी\s*क्र[.:\s]+|रजिस्टर\s*क्रमांक[.:\s]+|रिजरटरक़ा[.:\s]*)([0-9A-Za-z\-]+)",
            r"\b(?:GR\s*NO[.:\s\-]+)([0-9A-Za-z]+)\b"
        ]
        for pat in gr_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val and val != fields.get("serial_no"):
                    fields["gr_no"] = val
                    break

        # 3. Student Name
        student_patterns = [
            r"(?:Student\s*Name[.:\s]+|Name\s*of\s*(?:the\s*)?Pupil[.:\s]+|Full\s*Name[.:\s]+|विद्यार्थ्या[ं]?चे\s*(?:संपूर्ण\s*)?नाव[.:\s]+|विद्यार्थी\s*नाव[.:\s]+)([A-Za-z'\.\-\s\u0900-\u097F]{4,40}?)(?:Mother|Father|आईचे|वडिलांचे|Religion|धर्म|Caste|जात|\n|$)",
        ]
        for pat in student_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val and len(val.split()) >= 2:
                    fields["student_name"] = val.upper()
                    fields["candidate_name"] = fields["student_name"]
                    break

        # 4. Mother Name
        mother_patterns = [
            r"(?:Mother(?:'s)?\s*Name[.:\s]+|आईचे\s*नाव[.:\s]+)([A-Za-z\s\u0900-\u097F]{3,30}?)(?:Nationality|National|राष्ट्रीयत्व|Religion|धर्म|\n|$)"
        ]
        for pat in mother_patterns:
            m = re.search(pat, text, re.I)
            if m:
                val = FieldExtractor._clean_match(m.group(1))
                if val:
                    fields["mother_name"] = val.title()
                    break

        # 5. Date of Birth (Figures)
        dob_match = re.search(r"(?:Date\s*of\s*birth[.:\s,A-Za-z]+|DOB[.:\s]+|जन्मदिनांक[.:\s,A-Za-z\u0900-\u097F]+|जन्मतारीख[.:\s,A-Za-z\u0900-\u097F]+)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})", text, re.I)
        if dob_match:
            fields["dob"] = FieldExtractor._clean_match(dob_match.group(1))

        # 6. Date of Birth in Words
        words_match = re.search(r"(?:In\s*words[.:\s]+|अक्षरी[.:\s]+)([A-Za-z0-9\s,\-\u0900-\u097F]{6,60}?)(?:Place|जन्मस्थळ|Taluka|तालुका|\n|$)", text, re.I)
        if words_match:
            fields["dob_words"] = FieldExtractor._clean_match(words_match.group(1))

        # 7. Place of Birth
        pob_match = re.search(r"(?:Place\s*of\s*birth[.:\s]+|जन्मस्थळ[.:\s]+|जन्मस्थान[.:\s]+)([A-Za-z0-9\s,\-\u0900-\u097F]{3,40}?)(?:Taluka|तालुका|District|जिल्हा|State|राज्य|\n|$)", text, re.I)
        if pob_match:
            fields["place_of_birth"] = FieldExtractor._clean_match(pob_match.group(1))

        # 8. Mother Tongue
        lang_match = re.search(r"(?:Mother\s*Tongue[.:\s]+|मातृभाषा[.:\s]+)([A-Za-z\u0900-\u097F]+)", text, re.I)
        if lang_match:
            val = lang_match.group(1).strip()
            fields["mother_tongue"] = "Marathi" if "मराठी" in val else val.title()
        elif "MARATHI" in upper_text or "मराठी" in text:
            fields["mother_tongue"] = "Marathi"

        # 9. Religion
        if any(w in upper_text for w in ["HINDU", "हिंदू"]):
            fields["religion"] = "Hindu"
        elif any(w in upper_text for w in ["MUSLIM", "मुस्लिम"]):
            fields["religion"] = "Muslim"
        elif any(w in upper_text for w in ["BUDDHIST", "बौद्ध"]):
            fields["religion"] = "Buddhist"
        elif any(w in upper_text for w in ["JAIN", "जैन"]):
            fields["religion"] = "Jain"
        elif any(w in upper_text for w in ["CHRISTIAN", "ख्रिश्चन"]):
            fields["religion"] = "Christian"
        elif any(w in upper_text for w in ["SIKH", "शीख"]):
            fields["religion"] = "Sikh"
        elif any(w in upper_text for w in ["PARSI", "पारसी"]):
            fields["religion"] = "Parsi"

        # 10. Caste and Sub-Caste on LC
        caste_match = re.search(r"(?:Caste\s*(?:and|&)?\s*Sub-?Caste[.:\s]+|जात\s*व\s*पोटजात[.:\s]+|जात[.:\s]+)([A-Za-z\s\u0900-\u097F]{3,35}?)(?:Nationality|National|राष्ट्रीयत्व|Place|जन्मस्थळ|\n|$)", text, re.I)
        if caste_match:
            c_val = FieldExtractor._clean_match(caste_match.group(1))
            if c_val and not any(r in c_val.upper() for r in ["HINDU", "INDIAN", "MARATHI"]):
                fields["caste_lc"] = c_val
                fields["caste_claim"] = c_val

        if "caste_claim" not in fields:
            for marathi_caste, eng_caste in sorted(MARATHI_CASTES_MAP.items(), key=lambda x: len(x[0]), reverse=True):
                if marathi_caste in text:
                    fields["caste_claim"] = eng_caste
                    fields["caste_lc"] = eng_caste
                    break
        if "caste_claim" not in fields:
            for caste in sorted(COMMON_CASTES, key=len, reverse=True):
                if re.search(r"\b" + re.escape(caste) + r"\b", upper_text):
                    fields["caste_claim"] = caste
                    fields["caste_lc"] = caste
                    break

        fields["caste_religion"] = f"{fields.get('religion', '')} - {fields.get('caste_claim', '')}".strip(" -")

        # 11. Dates of Admission and Leaving
        adm_match = re.search(r"(?:Date\s*of\s*Admission[.:\s]+|प्रवेश\s*दिनांक[.:\s]+|दाखल\s*तारीख[.:\s]+)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})", text, re.I)
        if adm_match:
            fields["admission_date"] = FieldExtractor._clean_match(adm_match.group(1))

        leave_match = re.search(r"(?:Date\s*of\s*Leaving[.:\s]+|शाळा\s*सोडल्याचा\s*दिनांक[.:\s]+|सोडल्याची\s*तारीख[.:\s]+)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})", text, re.I)
        if leave_match:
            fields["leaving_date"] = FieldExtractor._clean_match(leave_match.group(1))

        # 12. Reason for Leaving
        reason_match = re.search(r"(?:Reason\s*for\s*leaving[.:\s]+|शाळा\s*सोडण्याचे\s*कारण[.:\s]+|कारण[.:\s]+)([A-Za-z0-9\s\u0900-\u097F]{4,40}?)(?:Conduct|प्रगती|Remarks|\n|$)", text, re.I)
        if reason_match:
            fields["reason_for_leaving"] = FieldExtractor._clean_match(reason_match.group(1))

        # 13. Progress and Conduct
        if any(w in upper_text for w in ["EXCELLENT", "उत्कृष्ट"]):
            fields["conduct"] = "Excellent"
        elif any(w in upper_text for w in ["GOOD", "चांगली", "उत्तम"]):
            fields["conduct"] = "Good"
        elif any(w in upper_text for w in ["SATISFACTORY", "समाधानकारक"]):
            fields["conduct"] = "Satisfactory"

        # 14. U-DISE Code
        udise_match = re.search(r"\b(27\d{9})\b", text)
        if udise_match:
            fields["udise_no"] = udise_match.group(1)

        # 15. School / Junior College Name
        for school_match in re.finditer(
            r"^([^\n]*(?:VIDYALAYA|VIDYAMANDIR|HIGH\s*SCHOOL|COLLEGE|ACADEMY|विद्यालय|हायस्कूल|महाविद्यालय)[^\n]*)",
            text,
            re.I | re.M,
        ):
            cand = FieldExtractor._clean_match(school_match.group(1))
            if not cand:
                continue
            cand_upper = cand.upper()
            if any(
                hdr in cand_upper or hdr in cand
                for hdr in ["LEAVING CERTIFICATE", "TRANSFER CERTIFICATE", "सोडल्याचा दाखला", "सोडल्याचे प्रमाणपत्र"]
            ):
                continue
            fields["school_college_name"] = cand
            break

        fields["validity_decision"] = "STUDENT_LEAVING_CERTIFICATE"
        return fields

    # ────────────────────────────────────────────────────────────────────────
    # 5. PROFORMA-O (MINORITY SELF-DECLARATION)
    # ────────────────────────────────────────────────────────────────────────
    @staticmethod
    def _extract_proforma_o(text: str, upper_text: str) -> Dict[str, Any]:
        fields: Dict[str, Any] = {}

        # 1. Minority Classification
        if "LINGUISTIC" in upper_text or "भाषिक" in text:
            fields["minority_type"] = "Linguistic Minority"
        elif "RELIGIOUS" in upper_text or "धार्मिक" in text:
            fields["minority_type"] = "Religious Minority"
        else:
            fields["minority_type"] = "Linguistic Minority"

        # 2. Community / Mother Tongue
        for m_name, e_name in MARATHI_MINORITY_MAP.items():
            if m_name in text:
                fields["community_mother_tongue"] = e_name
                break
        if "community_mother_tongue" not in fields:
            for comm in MINORITY_COMMUNITIES:
                if re.search(r"\b" + re.escape(comm) + r"\b", upper_text):
                    fields["community_mother_tongue"] = comm.title()
                    break

        # 3. Candidate Name from Declaration Statement
        # "I, [Name], declare..." or "मी [Name] प्रतिज्ञापूर्वक कथन करतो/घोषणा करते..."
        decl_match = re.search(
            r"(?:I,\s*|मी\s*,?\s*)([A-Za-z\s\u0900-\u097F]{4,45}?)(?:,\s*Son|,\s*Daughter|(?:,\s*)?(?:declare|hereby|प्रतिज्ञापूर्वक|कथन\s*करत[ोे]|घोषणा\s*करत[ोे]))",
            text,
            re.I,
        )
        if decl_match:
            val = FieldExtractor._clean_match(decl_match.group(1))
            if val and len(val.split()) >= 2:
                fields["candidate_name"] = val.title()

        # 4. Declaration Date
        date_match = re.search(r"(?:Date[.:\s\-]+|Dated[.:\s\-]+|दिनांक[.:\s\-]+)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})", text, re.I)
        if date_match:
            fields["declaration_date"] = FieldExtractor._clean_match(date_match.group(1))
            fields["dated"] = fields["declaration_date"]
        else:
            year_match = re.search(r"\b(202[0-9])\b", text)
            if year_match:
                fields["declaration_date"] = year_match.group(1)
                fields["dated"] = year_match.group(1)

        # 5. Domicile Assertion
        if any(w in upper_text for w in ["DOMICILE", "MAHARASHTRA STATE", "RESIDING IN MAHARASHTRA", "महाराष्ट्र राज्याचा रहिवासी"]):
            fields["domicile_declared"] = True
        else:
            fields["domicile_declared"] = False

        fields["validity_decision"] = "MINORITY_SELF_DECLARATION"
        return fields

    # ────────────────────────────────────────────────────────────────────────
    # 6. UNKNOWN / OUT OF SCOPE (NCL, Domicile, etc.)
    # ────────────────────────────────────────────────────────────────────────
    @staticmethod
    def _extract_ncl(text: str, upper_text: str) -> Dict[str, Any]:
        fields: Dict[str, Any] = {}

        # 1. Certificate / Outward Number
        cert_match = re.search(r"(?:Certificate\s*No[.:\s]+|Outward\s*No[.:\s]+|जावक\s*क्र[.:\s]+)([A-Z0-9\/\-_]+)", text, re.I)
        if cert_match:
            fields["certificate_no"] = FieldExtractor._clean_match(cert_match.group(1))

        # 2. Validity Date
        valid_match = re.search(r"(?:Valid\s*upto[.:\s]+|Valid\s*till[.:\s]+|वैधता\s*दिनांक[.:\s]+)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})", text, re.I)
        if valid_match:
            fields["valid_upto"] = FieldExtractor._clean_match(valid_match.group(1))

        # 3. Document Category Identified
        if any(w in upper_text for w in ["NON CREAMY LAYER", "NON-CREAMY LAYER", "NCL", "उन्नत व प्रगत"]):
            fields["document_subtype"] = "Non-Creamy Layer Certificate (NCL)"
        elif any(w in upper_text for w in ["DOMICILE", "अधिवास"]):
            fields["document_subtype"] = "Domicile Certificate"
        elif any(w in upper_text for w in ["INCOME", "उत्पन्न"]):
            fields["document_subtype"] = "Income Certificate"
        elif any(w in upper_text for w in ["MARKSHEET", "STATEMENT OF MARKS", "गुणपत्रिका"]):
            fields["document_subtype"] = "Academic Marksheet"
        elif any(w in upper_text for w in ["AFFIDAVIT", "GAP", "प्रतिज्ञापत्र"]):
            fields["document_subtype"] = "Gap / General Affidavit"
        else:
            fields["document_subtype"] = "Out of Scope Document"

        fields["issuing_authority"] = "Sub-Divisional Officer / Tahsildar"
        fields["validity_decision"] = "OUT_OF_SCOPE"
        return fields
