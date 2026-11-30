# Stage 1 Deliverable — Dataset Validation & Quality-Check Report
**Owner**: Nitin (Dataset Validation, CSV & Evaluation)
**Generated**: 2026-11-30T16:24:31.597290

## 1. Audited Dataset Roots
### `unified_training_data`
- **Total Non-Placeholder Files**: 0 | **Valid**: 0
- **Empty Files**: 0 | **Corrupt/Unreadable**: 0 | **Unsupported**: 0
- **Intra-Root SHA-256 Duplicates**: 0
- **Cross-Split Leakage (Overlaps)**: 0

| Class | Files | Valid | PDFs w/ Text | Scanned / Images |
|---|---:|---:|---:|---:|
| `CASTE_CERTIFICATE` | 0 | 0 | 0 | 0 |
| `CASTE_VALIDITY_CERTIFICATE` | 0 | 0 | 0 | 0 |
| `CASTE_VALIDITY_RECEIPT` | 0 | 0 | 0 | 0 |
| `PROFORMA_O` | 0 | 0 | 0 | 0 |
| `LEAVING_CERTIFICATE` | 0 | 0 | 0 | 0 |
| `UNKNOWN_OUT_OF_SCOPE` | 0 | 0 | 0 | 0 |

### `data/demo`
- **Total Non-Placeholder Files**: 18 | **Valid**: 18
- **Empty Files**: 0 | **Corrupt/Unreadable**: 0 | **Unsupported**: 0
- **Intra-Root SHA-256 Duplicates**: 0
- **Cross-Split Leakage (Overlaps)**: 0

| Class | Files | Valid | PDFs w/ Text | Scanned / Images |
|---|---:|---:|---:|---:|
| `CASTE_CERTIFICATE` | 3 | 3 | 3 | 0 |
| `CASTE_VALIDITY_CERTIFICATE` | 3 | 3 | 3 | 0 |
| `CASTE_VALIDITY_RECEIPT` | 3 | 3 | 3 | 0 |
| `PROFORMA_O` | 3 | 3 | 3 | 0 |
| `LEAVING_CERTIFICATE` | 3 | 3 | 3 | 0 |
| `UNKNOWN_OUT_OF_SCOPE` | 3 | 3 | 3 | 0 |

### `data/eval_test_set`
- **Total Non-Placeholder Files**: 36 | **Valid**: 36
- **Empty Files**: 0 | **Corrupt/Unreadable**: 0 | **Unsupported**: 0
- **Intra-Root SHA-256 Duplicates**: 0
- **Cross-Split Leakage (Overlaps)**: 0

| Class | Files | Valid | PDFs w/ Text | Scanned / Images |
|---|---:|---:|---:|---:|
| `CASTE_CERTIFICATE` | 6 | 6 | 6 | 0 |
| `CASTE_VALIDITY_CERTIFICATE` | 6 | 6 | 6 | 0 |
| `CASTE_VALIDITY_RECEIPT` | 6 | 6 | 6 | 0 |
| `PROFORMA_O` | 6 | 6 | 6 | 0 |
| `LEAVING_CERTIFICATE` | 6 | 6 | 6 | 0 |
| `UNKNOWN_OUT_OF_SCOPE` | 6 | 6 | 6 | 0 |

## 2. Key Findings & Label Hygiene
- `unified_training_data/` currently contains only `.gitkeep` placeholders (awaiting ARA's ~15,000 document dataset).
- `data/demo/` and `data/eval_test_set/` are verified with **0 corrupt/empty files** and **0 cross-split SHA-256 leakage**, ensuring strict train/test separation.
- All 6 directory names align with `DOCUMENT_CLASSES` (`CASTE_CERTIFICATE`, `CASTE_VALIDITY_CERTIFICATE`, `CASTE_VALIDITY_RECEIPT`, `PROFORMA_O`, `LEAVING_CERTIFICATE`, `UNKNOWN_OUT_OF_SCOPE`).