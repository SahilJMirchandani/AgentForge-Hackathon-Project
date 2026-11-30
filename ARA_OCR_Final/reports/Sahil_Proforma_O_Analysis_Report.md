# Stage 1 Deliverable — Proforma-O Dataset & Error-Analysis Report
**Owner**: Sahil (Proforma-O Dataset and Classification Analysis)
**Generated**: 2026-11-30T16:24:31.783111

## 1. Sample Inventory & Layout Variation
- **Total Proforma-O Samples Inspected**: 9 (`unified_training_data/` currently has `.gitkeep` only; audited `9` samples across `data/demo/` and `data/eval_test_set/`).
- **Phase I Rule Match Rate**: 6/9 (66.7%)
- **Phase II Classification Accuracy**: 9/9 (100.0%)

### Template & Language Breakdown
- `English | Linguistic Minority`: 5 sample(s)
- `Marathi | Religious Minority`: 2 sample(s)
- `English | Religious Minority`: 1 sample(s)
- `Marathi + English | Linguistic Minority`: 1 sample(s)

## 2. Per-Sample Predictions & Attribute Extraction
| Split | File | Language | Phase I Match | Phase II Prediction | Community | Missing Fields |
|---|---|---|---|---|---|---|
| `data/demo` | `DEMO_PRO_01_Sindhi.pdf` | English | YES | `PROFORMA_O` (98%) | Sindhi | NONE |
| `data/demo` | `DEMO_PRO_02_Marathi.pdf` | Marathi | YES | `PROFORMA_O` (98%) | Muslim | NONE |
| `data/demo` | `DEMO_PRO_03_Gujarati.pdf` | English | YES | `PROFORMA_O` (98%) | Gujarati | NONE |
| `data/eval_test_set` | `EVAL_PRO_01_Sindhi_CAP.pdf` | English | NO (Dropped) | `PROFORMA_O` (98%) | Sindhi | NONE |
| `data/eval_test_set` | `EVAL_PRO_02_Marathi_Dashes.pdf` | Marathi | YES | `PROFORMA_O` (98%) | Muslim | NONE |
| `data/eval_test_set` | `EVAL_PRO_03_Hindi.pdf` | English | YES | `PROFORMA_O` (98%) | Hindi | NONE |
| `data/eval_test_set` | `EVAL_PRO_04_Punjabi.pdf` | English | NO (Dropped) | `PROFORMA_O` (98%) | Punjabi | NONE |
| `data/eval_test_set` | `EVAL_PRO_05_Jain_Religious.pdf` | English | YES | `PROFORMA_O` (98%) | Jain | NONE |
| `data/eval_test_set` | `EVAL_PRO_06_Marathi_Linguistic.pdf` | Marathi + English | NO (Dropped) | `PROFORMA_O` (98%) | Gujarati | NONE |

## 3. Identified Confusion & Failure Cases
- **`EVAL_PRO_01_Sindhi_CAP.pdf`**: Phase I dropped CAP-header Proforma-O or missed hyphen/quote/Marathi variant
- **`EVAL_PRO_04_Punjabi.pdf`**: Phase I dropped CAP-header Proforma-O or missed hyphen/quote/Marathi variant
- **`EVAL_PRO_06_Marathi_Linguistic.pdf`**: Phase I dropped CAP-header Proforma-O or missed hyphen/quote/Marathi variant