# Stage 1 Deliverable — Leaving Certificate (LC) & OCR Error-Analysis Report
**Owner**: Vijay (Leaving Certificate and OCR Analysis)
**Generated**: 2026-11-30T16:24:31.832078

## 1. LC Coverage & Script Diversity
- **Total LC Samples Inspected**: 9 across English (`HSC`, `Junior College`, `Transfer Certificate`), Marathi (`शाळा सोडल्याचा दाखला`, `शाळा सोडल्याचे प्रमाणपत्र`, `कनिष्ठ महाविद्यालय सोडल्याचा दाखला`), and Bilingual variants.
- **Phase I Rule Match Rate**: 9/9 (100.0%)
- **Phase II Classification Accuracy**: 9/9 (100.0%)

## 2. Per-Sample OCR & Extraction Audit
| Split | File | Language | Tokens | Phase I | Phase II | Serial / GR / DOB / Caste | Missing |
|---|---|---|---:|---|---|---|---|
| `data/demo` | `DEMO_LC_01_English.pdf` | English | 46 | YES | `LEAVING_CERTIFICATE` | 0859 / 527 / 23/09/2006 / Maratha | NONE |
| `data/demo` | `DEMO_LC_02_Marathi.pdf` | Marathi | 41 | YES | `LEAVING_CERTIFICATE` | 1412 / 8901 / 11/02/2007 / कुणबी | NONE |
| `data/demo` | `DEMO_LC_03_College.pdf` | English | 46 | YES | `LEAVING_CERTIFICATE` | 3391 / 044246 / 05/08/2006 / KUNBI | NONE |
| `data/eval_test_set` | `EVAL_LC_01_HSC.pdf` | English | 66 | YES | `LEAVING_CERTIFICATE` | 5512 / 19204 / 17/04/2007 / Maratha | NONE |
| `data/eval_test_set` | `EVAL_LC_02_Marathi_Pramanpatra.pdf` | Marathi | 44 | YES | `LEAVING_CERTIFICATE` | 2291 / 6712 / 09/10/2006 / कुणबी | NONE |
| `data/eval_test_set` | `EVAL_LC_03_Marathi_JrCollege.pdf` | Marathi | 39 | YES | `LEAVING_CERTIFICATE` | 4109 / 99812 / 22/01/2007 / महार | NONE |
| `data/eval_test_set` | `EVAL_LC_04_TransferCert.pdf` | English | 43 | YES | `LEAVING_CERTIFICATE` | 8810 / 44102 / 13/12/2006 / - | NONE |
| `data/eval_test_set` | `EVAL_LC_05_Bilingual.pdf` | Marathi + English | 41 | YES | `LEAVING_CERTIFICATE` | 1904 / 3102 / 28/05/2007 / BHANDARI | NONE |
| `data/eval_test_set` | `EVAL_LC_06_CollegeLeaving.pdf` | English | 39 | YES | `LEAVING_CERTIFICATE` | 7102 / 88210 / 03/07/2007 / Maratha | NONE |

## 3. OCR & Extraction Observations
- Spatial line reconstruction (`FieldExtractor._reconstruct_lines`) isolates multi-line tabular LC fields accurately instead of bleeding across rows.
- Unicode hyphen/dash normalization in `LanguageService` preserves Marathi compound terms.
- Scanned image-only Marathi LCs require GPU PaddleOCR (`lang='mr'`) in full deployment; digital PDFs process cleanly via PyMuPDF fallback.