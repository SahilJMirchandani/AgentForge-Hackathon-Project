# Stage 2 Deliverable — Phase I vs. Phase II Comparative Evaluation Report
**Owner**: Nitin & Vedant (Stage 2 Integration & Evaluation)
**Evaluated Held-Out Dataset**: `data/eval_test_set/` (36 unseen documents across all 6 classes)
**Generated**: 2026-11-30T16:24:32.141460

## 1. Overall Comparison (Same Held-Out Test Set)
| Metric | Phase I Baseline | Phase II Integrated | Delta |
|---|---:|---:|---:|
| **Accuracy** | 91.67% (33/36) | **100.0%** (36/36) | +8.33% |
| **Macro F1** | 91.11% | **100.0%** | +8.89% |
| **Weighted F1** | 91.11% | **100.0%** | +8.89% |

## 2. Per-Class F1 Comparison
| Class | Phase I F1 | Phase II Precision | Phase II Recall | Phase II F1 | Support |
|---|---:|---:|---:|---:|---:|
| `CASTE_CERTIFICATE` | 100.0% | 100.0% | 100.0% | **100.0%** | 6 |
| `CASTE_VALIDITY_CERTIFICATE` | 100.0% | 100.0% | 100.0% | **100.0%** | 6 |
| `CASTE_VALIDITY_RECEIPT` | 100.0% | 100.0% | 100.0% | **100.0%** | 6 |
| `PROFORMA_O` | 66.67% | 100.0% | 100.0% | **100.0%** | 6 |
| `LEAVING_CERTIFICATE` | 100.0% | 100.0% | 100.0% | **100.0%** | 6 |
| `UNKNOWN_OUT_OF_SCOPE` | 80.0% | 100.0% | 100.0% | **100.0%** | 6 |

## 3. Phase II 6×6 Confusion Matrix
| True \ Pred | CC | CVC | CVR | PRO | LC | OOS |
|---|---:|---:|---:|---:|---:|---:|
| **CC** | 6 | 0 | 0 | 0 | 0 | 0 |
| **CVC** | 0 | 6 | 0 | 0 | 0 | 0 |
| **CVR** | 0 | 0 | 6 | 0 | 0 | 0 |
| **PRO** | 0 | 0 | 0 | 6 | 0 | 0 |
| **LC** | 0 | 0 | 0 | 0 | 6 | 0 |
| **OOS** | 0 | 0 | 0 | 0 | 0 | 6 |

## 4. Phase I Failures Resolved by Phase II
- **`EVAL_PRO_01_Sindhi_CAP.pdf`** (True: `PROFORMA_O`): Phase I=`UNKNOWN_OUT_OF_SCOPE` → Phase II=`PROFORMA_O`
- **`EVAL_PRO_04_Punjabi.pdf`** (True: `PROFORMA_O`): Phase I=`UNKNOWN_OUT_OF_SCOPE` → Phase II=`PROFORMA_O`
- **`EVAL_PRO_06_Marathi_Linguistic.pdf`** (True: `PROFORMA_O`): Phase I=`UNKNOWN_OUT_OF_SCOPE` → Phase II=`PROFORMA_O`

## 5. Verified ARA CSV Sample Outputs (`reports/sample_exports/`)
- `reports/sample_exports/ARA_CVC_Sample.csv` — 6 data rows exported cleanly (`MISSING` / `—` preserved where absent).
- `reports/sample_exports/ARA_LC_Sample.csv` — 6 data rows exported cleanly (`MISSING` / `—` preserved where absent).
- `reports/sample_exports/ARA_ProformaO_Sample.csv` — 6 data rows exported cleanly (`MISSING` / `—` preserved where absent).
- `reports/sample_exports/ARA_CasteCert_Sample.csv` — 6 data rows exported cleanly (`MISSING` / `—` preserved where absent).
- `reports/sample_exports/ARA_CVR_Sample.csv` — 6 data rows exported cleanly (`MISSING` / `—` preserved where absent).
- `reports/sample_exports/ARA_Master_Dossier_Sample.csv` — 36 data rows exported cleanly (`MISSING` / `—` preserved where absent).