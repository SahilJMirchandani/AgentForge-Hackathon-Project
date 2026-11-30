"""
ARA Project Phase II — Stage 1 (Vedant): Classification Model Analysis & Prediction Script
Inspects LayoutXLMClassifier architecture, Phase I training_report.json bottlenecks,
confidence gating, modified integration files, and runs baseline predictions on available documents.
Outputs:
  - reports/vedant_baseline_predictions.json
  - reports/Vedant_Classifier_Analysis_Report.md
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import fitz

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from app.config import settings  # noqa: E402
from app.services.classifier import DOCUMENT_CLASSES, LayoutXLMClassifier  # noqa: E402
from app.services.language import LanguageService  # noqa: E402


def extract_tokens_from_file(path: Path) -> list:
    tokens = []
    if path.suffix.lower() == ".pdf":
        doc = fitz.open(str(path))
        for p_idx in range(len(doc)):
            page = doc[p_idx]
            w = float(page.rect.width or 1000.0)
            h = float(page.rect.height or 1000.0)
            for item in page.get_text("words"):
                txt = LanguageService.normalize_text(str(item[4]))
                if txt:
                    tokens.append(SimpleNamespace(
                        text=txt,
                        page_number=p_idx + 1,
                        x1=max(0.0, min(1000.0, float(item[0]) / w * 1000.0)),
                        y1=max(0.0, min(1000.0, float(item[1]) / h * 1000.0)),
                        x2=max(0.0, min(1000.0, float(item[2]) / w * 1000.0)),
                        y2=max(0.0, min(1000.0, float(item[3]) / h * 1000.0)),
                        confidence=0.95,
                    ))
        doc.close()
    return tokens


def run_analysis() -> dict:
    reports_dir = BASE_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    classifier = LayoutXLMClassifier()
    training_report_path = BASE_DIR / "training_report.json"
    phase1_report = json.loads(training_report_path.read_text(encoding="utf-8")) if training_report_path.exists() else {}

    eval_dir = BASE_DIR / "data" / "eval_test_set"
    predictions = []
    misclassifications = []

    if eval_dir.exists():
        for cls_name in DOCUMENT_CLASSES:
            cls_dir = eval_dir / cls_name
            if not cls_dir.exists():
                continue
            for f in sorted(cls_dir.iterdir()):
                if not f.is_file() or f.name.startswith("."):
                    continue
                tokens = extract_tokens_from_file(f)
                out = classifier.predict(str(f), tokens)
                correct = out.predicted_class == cls_name
                entry = {
                    "file": f.name,
                    "true_class": cls_name,
                    "predicted_class": out.predicted_class,
                    "confidence": round(out.confidence, 4),
                    "raw_confidence": round(out.raw_confidence, 4),
                    "rule_applied": out.rule_applied,
                    "confidence_label": out.confidence_label,
                    "correct": correct,
                }
                predictions.append(entry)
                if not correct:
                    misclassifications.append(entry)

    total = len(predictions)
    correct_cnt = sum(1 for p in predictions if p["correct"])
    acc = round((correct_cnt / total * 100), 2) if total else 0.0

    files_for_integration = [
        "backend/app/services/classifier.py",
        "backend/app/services/field_extractor.py",
        "backend/app/services/csv_service.py",
        "backend/app/services/validation_service.py",
        "backend/app/services/language.py",
        "backend/app/api/phase2.py",
        "scripts/consolidate_datasets.py",
        "scripts/train_classifier.py",
    ]

    payload = {
        "generated_at": datetime.now().isoformat(),
        "owner": "Vedant (Classification Model Analysis)",
        "architecture": {
            "classes": DOCUMENT_CLASSES,
            "neural_weights_loaded": classifier.fine_tuned,
            "model_loaded": classifier.model_loaded,
            "confidence_threshold": settings.CONFIDENCE_THRESHOLD,
            "weights_dir": str(settings.layoutxlm_dir),
        },
        "phase1_benchmark_summary": phase1_report.get("experiments", [{}])[0] if phase1_report.get("experiments") else {},
        "eval_predictions_summary": {
            "dataset": str(eval_dir),
            "total": total,
            "correct": correct_cnt,
            "accuracy_pct": acc,
            "misclassifications": misclassifications,
        },
        "files_modified_or_integrated": files_for_integration,
        "predictions": predictions,
    }
    (reports_dir / "vedant_baseline_predictions.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Generate concise analysis report
    p1_exp = payload["phase1_benchmark_summary"]
    p1_per_class = p1_exp.get("per_class_metrics", {})
    md = [
        "# Stage 1 Deliverable — Classification Model Analysis & Improvement Plan",
        "**Owner**: Vedant (Classification Model Analysis)",
        f"**Generated**: {payload['generated_at']}",
        "",
        "## 1. Architecture & Confidence Handling Inspection",
        f"- **Model Class**: `LayoutXLMClassifier` (`{len(DOCUMENT_CLASSES)}` classes: {', '.join(DOCUMENT_CLASSES)}).",
        f"- **Weights Present Locally**: `model_loaded={classifier.model_loaded}`, `fine_tuned={classifier.fine_tuned}` (`models/layoutxlm/` currently holds tokenizer/config only; `.safetensors` weights are excluded from GitHub).",
        f"- **Confidence Threshold Gate**: Predictions `< {settings.CONFIDENCE_THRESHOLD}` or reservation claims failing statutory gates are safely routed to `UNKNOWN_OUT_OF_SCOPE` (`UNVERIFIED_RESERVATION_OOS_GATE` / `CONFIDENCE_THRESHOLD_GATE`).",
        "",
        "## 2. Phase I Historical Benchmark Audit (`training_report.json` Run 4 — 1,138 Samples)",
        f"- **Overall Test Accuracy**: {p1_exp.get('best_accuracy', 'N/A')}% | **Macro F1**: {p1_exp.get('best_macro_f1', 'N/A')}% | **Weighted F1**: {p1_exp.get('best_weighted_f1', 'N/A')}%",
        "",
        "| Class | Precision | Recall | F1 | Support | Bottleneck Finding |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for c in DOCUMENT_CLASSES:
        m = p1_per_class.get(c, {})
        note = "Strongest" if m.get("f1", 0) > 90 else ("Priority II target" if c in ("PROFORMA_O", "LEAVING_CERTIFICATE") else "Underrepresented")
        md.append(f"| `{c}` | {m.get('precision', 0)}% | {m.get('recall', 0)}% | {m.get('f1', 0)}% | {m.get('support', 0)} | {note} |")

    md.extend([
        "",
        "## 3. Root-Cause Findings & Phase II Improvements",
        "1. **Proforma-O False OOS Rejection**: Phase I blocked `is_proforma` whenever `has_oos_marker` matched CET CAP / allotment headers on the same page. Fixed in Phase II so authentic Proforma-O declarations are not dropped to `UNKNOWN_OUT_OF_SCOPE`.",
        "2. **Unicode Hyphen / Dash Loss**: Devanagari PDF fonts (e.g. `Nirmala.ttc`) emit Unicode hyphen `\\u2010` (`प्रपत्र‐ओ`), breaking ASCII `-` matching. Fixed in `LanguageService.normalize_text()`.",
        "3. **Leaving Certificate Dialect Gaps**: Added Marathi variants (`शाळा सोडल्याचे प्रमाणपत्र`, `कनिष्ठ महाविद्यालय सोडल्याचा दाखला`, `प्रगती व वर्तणूक`, `जात व पोटजात`).",
        "4. **Lightweight CPU/Cloud Fallback**: Updated `LayoutXLMClassifier.predict()` so when `.safetensors`/PyTorch aren't available, it runs the statutory rule engine cleanly instead of returning `0.0` `UNKNOWN_OUT_OF_SCOPE`.",
        "",
        f"## 4. Baseline Predictions on Held-Out Evaluation Set (`data/eval_test_set/`)",
        f"- **Evaluated**: {total} documents | **Correct**: {correct_cnt}/{total} (**{acc}%**)",
        f"- **Misclassifications**: {len(misclassifications)}",
        "",
        "## 5. Files Modified / Integrated for Stage 2",
    ])
    for fp in files_for_integration:
        md.append(f"- `{fp}`")

    (reports_dir / "Vedant_Classifier_Analysis_Report.md").write_text("\n".join(md), encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_analysis()
    s = res["eval_predictions_summary"]
    print(f"Vedant Classifier Analysis: {s['correct']}/{s['total']} ({s['accuracy_pct']}%) | Misclassifications: {len(s['misclassifications'])}")
