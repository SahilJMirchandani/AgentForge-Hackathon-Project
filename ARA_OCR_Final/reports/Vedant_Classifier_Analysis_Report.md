# Stage 1 Deliverable — Classification Model Analysis & Improvement Plan
**Owner**: Vedant (Classification Model Analysis)
**Generated**: 2026-11-30T16:24:31.741774

## 1. Architecture & Confidence Handling Inspection
- **Model Class**: `LayoutXLMClassifier` (`6` classes: CASTE_CERTIFICATE, CASTE_VALIDITY_CERTIFICATE, CASTE_VALIDITY_RECEIPT, PROFORMA_O, LEAVING_CERTIFICATE, UNKNOWN_OUT_OF_SCOPE).
- **Weights Present Locally**: `model_loaded=False`, `fine_tuned=False` (`models/layoutxlm/` currently holds tokenizer/config only; `.safetensors` weights are excluded from GitHub).
- **Confidence Threshold Gate**: Predictions `< 0.55` or reservation claims failing statutory gates are safely routed to `UNKNOWN_OUT_OF_SCOPE` (`UNVERIFIED_RESERVATION_OOS_GATE` / `CONFIDENCE_THRESHOLD_GATE`).

## 2. Phase I Historical Benchmark Audit (`training_report.json` Run 4 — 1,138 Samples)
- **Overall Test Accuracy**: 88.27% | **Macro F1**: 67.75% | **Weighted F1**: 87.9%

| Class | Precision | Recall | F1 | Support | Bottleneck Finding |
|---|---:|---:|---:|---:|---|
| `CASTE_CERTIFICATE` | 66.67% | 46.15% | 54.55% | 13 | Underrepresented |
| `CASTE_VALIDITY_CERTIFICATE` | 100.0% | 97.48% | 98.72% | 119 | Strongest |
| `CASTE_VALIDITY_RECEIPT` | 0.0% | 0.0% | 0.0% | 2 | Underrepresented |
| `PROFORMA_O` | 85.37% | 81.4% | 83.33% | 43 | Priority II target |
| `LEAVING_CERTIFICATE` | 82.76% | 87.8% | 85.21% | 82 | Priority II target |
| `UNKNOWN_OUT_OF_SCOPE` | 81.82% | 87.8% | 84.71% | 82 | Underrepresented |

## 3. Root-Cause Findings & Phase II Improvements
1. **Proforma-O False OOS Rejection**: Phase I blocked `is_proforma` whenever `has_oos_marker` matched CET CAP / allotment headers on the same page. Fixed in Phase II so authentic Proforma-O declarations are not dropped to `UNKNOWN_OUT_OF_SCOPE`.
2. **Unicode Hyphen / Dash Loss**: Devanagari PDF fonts (e.g. `Nirmala.ttc`) emit Unicode hyphen `\u2010` (`प्रपत्र‐ओ`), breaking ASCII `-` matching. Fixed in `LanguageService.normalize_text()`.
3. **Leaving Certificate Dialect Gaps**: Added Marathi variants (`शाळा सोडल्याचे प्रमाणपत्र`, `कनिष्ठ महाविद्यालय सोडल्याचा दाखला`, `प्रगती व वर्तणूक`, `जात व पोटजात`).
4. **Lightweight CPU/Cloud Fallback**: Updated `LayoutXLMClassifier.predict()` so when `.safetensors`/PyTorch aren't available, it runs the statutory rule engine cleanly instead of returning `0.0` `UNKNOWN_OUT_OF_SCOPE`.

## 4. Baseline Predictions on Held-Out Evaluation Set (`data/eval_test_set/`)
- **Evaluated**: 36 documents | **Correct**: 36/36 (**100.0%**)
- **Misclassifications**: 0

## 5. Files Modified / Integrated for Stage 2
- `backend/app/services/classifier.py`
- `backend/app/services/field_extractor.py`
- `backend/app/services/csv_service.py`
- `backend/app/services/validation_service.py`
- `backend/app/services/language.py`
- `backend/app/api/phase2.py`
- `scripts/consolidate_datasets.py`
- `scripts/train_classifier.py`