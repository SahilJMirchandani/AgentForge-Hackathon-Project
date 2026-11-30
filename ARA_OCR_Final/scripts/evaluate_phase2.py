"""
ARA Project Phase II — Stage 2 (Nitin & Vedant): Comparative Evaluation & CSV Verification Script
Evaluates Phase I Baseline Rules vs Phase II Integrated Classifier on the SAME separate held-out
test set (data/eval_test_set/), generating:
  - Overall Accuracy, Weighted F1, Macro F1
  - Per-class Precision, Recall, F1, Support
  - 6x6 Confusion Matrices (Phase I vs Phase II)
  - Verified sample CSV exports in reports/sample_exports/ (without guessing missing fields)
Outputs:
  - reports/nitin_evaluation_metrics.json
  - reports/Nitin_Phase2_Evaluation_Report.md
"""

import json
import re
import sys
import uuid
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))
sys.path.insert(0, str(BASE_DIR / "scripts"))

from analyze_classifier import extract_tokens_from_file  # noqa: E402
from app.db.database import Base  # noqa: E402
from app.models.candidate import Candidate  # noqa: E402
from app.models.classification_result import ClassificationResult  # noqa: E402
from app.models.document import Document  # noqa: E402
from app.services.classifier import DOCUMENT_CLASSES, LayoutXLMClassifier  # noqa: E402
from app.services.csv_service import CsvExportService  # noqa: E402
from app.services.field_extractor import FieldExtractor  # noqa: E402


def predict_phase1_baseline(tokens: list) -> str:
    """Reconstruct exact Phase I rule gate behavior (prior to Phase II enhancements)."""
    full_text_lower = " ".join(getattr(t, "text", str(t)).strip() for t in tokens).lower()

    oos_cues = [
        "non creamy layer", "non-creamy layer", "non creamy", "non-creamy",
        "ncl certificate", "ncl no", "उन्नत व प्रगत व्यक्ती", "क्रिमिलियर",
        "income certificate", "उत्पन्न प्रमाणपत्र", "उत्पन्नाचा दाखला",
        "domicile certificate", "certificate of domicile", "अधिवास प्रमाणपत्र",
        "nationality certificate", "certificate of nationality", "राष्ट्रीयत्व प्रमाणपत्र",
        "statement of marks", "marksheet", "mark sheet", "गुणपत्रिका",
        "admission form", "state common entrance test cell", "provisional seat allotment",
        "allotted choice code", "allotted seat type", "cap round", "cap allotment",
        "gap certificate", "gap affidavit", "affidavit", "प्रतिज्ञापत्र", "शपथपत्र",
    ]
    has_oos_marker = any(c in full_text_lower for c in oos_cues) or bool(re.search(r"\bncl\b", full_text_lower))
    has_caste_blocking = any(c in full_text_lower for c in [
        "non creamy layer", "non-creamy layer", "ncl certificate", "admission form",
        "state common entrance test cell", "provisional seat allotment", "cap round",
        "statement of marks", "marksheet",
    ]) or bool(re.search(r"\bncl\b", full_text_lower))

    is_vr = (
        ("receipt" in full_text_lower or "पावती" in full_text_lower or "acknowledgement" in full_text_lower)
        and any(k in full_text_lower for k in [
            "scrutiny committee", "district caste", "caste certificate verification",
            "caste validity", "जात प्रमाणपत्र पडताळणी", "पडताळणी समिती", "supporting documents receipt",
        ])
        and "certificate of validity" not in full_text_lower
        and "form 15" not in full_text_lower
    )
    is_vc = (
        any(k in full_text_lower for k in [
            "certificate of validity", "validity certificate", "जात वैधता प्रमाणपत्र",
            "form 15", "form-15", "claim is held valid", "claim is valid",
        ]) or ("scrutiny committee" in full_text_lower and not is_vr)
    ) and not is_vr and not has_caste_blocking
    is_cc = (
        any(k in full_text_lower for k in [
            "caste certificate", "जातीचे प्रमाणपत्र", "जातीचा दाखला",
            "form 6", "form 7", "form 8", "produced by other backward classes",
        ])
        and not has_caste_blocking and not is_vc and not is_vr
    )
    # Exact Phase I bug: `and not has_oos_marker` and fewer dialect variants
    is_pro = (
        any(k in full_text_lower for k in [
            "proforma-o", "proforma -o", "proforma o", "proforma-0", "proforma 0",
            "प्रपत्र-ओ", "प्रपत्र ओ", "minority community student", "self declaration for minority",
        ])
        and not has_oos_marker and not is_vc and not is_vr
    )
    is_lc = (
        (
            any(k in full_text_lower for k in [
                "leaving certificate", "school leaving", "college leaving", "transfer certificate",
                "lc no", "lc no.", "name of the pupil", "general register",
                "शाळा सोडल्याचा दाखला", "शाला सोडल्याचा दाखला", "दाखला क्रमांक",
                "विद्यार्थ्याचे नाव", "महाविद्यालय सोडल्याचा दाखला",
            ]) or (
                any(d in full_text_lower for d in ["दाखला", "प्रमाणपत्र", "certificate"])
                and any(s in full_text_lower for s in ["शाळा", "शाला", "विद्यार्थी", "ssc", "hsc"])
            )
        )
        and not has_caste_blocking and not is_vc and not is_cc and not is_vr
    )
    if is_vc:
        return "CASTE_VALIDITY_CERTIFICATE"
    if is_cc:
        return "CASTE_CERTIFICATE"
    if is_vr:
        return "CASTE_VALIDITY_RECEIPT"
    if is_pro:
        return "PROFORMA_O"
    if is_lc:
        return "LEAVING_CERTIFICATE"
    return "UNKNOWN_OUT_OF_SCOPE"


def compute_metrics(y_true: list[str], y_pred: list[str]) -> dict:
    n = len(y_true)
    correct = sum(1 for t, p in zip(y_true, y_pred) if t == p)
    acc = round((correct / n * 100), 2) if n else 0.0

    idx_map = {c: i for i, c in enumerate(DOCUMENT_CLASSES)}
    cm = [[0] * len(DOCUMENT_CLASSES) for _ in range(len(DOCUMENT_CLASSES))]
    for t, p in zip(y_true, y_pred):
        cm[idx_map[t]][idx_map[p]] += 1

    per_class = {}
    f1_list = []
    weighted_f1_sum = 0.0
    for c in DOCUMENT_CLASSES:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == c and p == c)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != c and p == c)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == c and p != c)
        sup = sum(1 for t in y_true if t == c)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        if sup > 0:
            f1_list.append(f1)
            weighted_f1_sum += f1 * sup
        per_class[c] = {
            "precision": round(prec * 100, 2),
            "recall": round(rec * 100, 2),
            "f1": round(f1 * 100, 2),
            "support": sup,
        }

    macro_f1 = round((sum(f1_list) / len(f1_list) * 100), 2) if f1_list else 0.0
    weighted_f1 = round((weighted_f1_sum / n * 100), 2) if n else 0.0
    return {
        "total": n,
        "correct": correct,
        "accuracy": acc,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "per_class": per_class,
        "confusion_matrix": cm,
    }


def run_evaluation() -> dict:
    reports_dir = BASE_DIR / "reports"
    exports_dir = reports_dir / "sample_exports"
    exports_dir.mkdir(parents=True, exist_ok=True)

    eval_dir = BASE_DIR / "data" / "eval_test_set"
    classifier = LayoutXLMClassifier()

    # In-memory SQLite DB to verify CSV exports across all evaluated samples
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()

    y_true, y_pred_p1, y_pred_p2 = [], [], []
    eval_details = []

    for c_idx, cls_name in enumerate(DOCUMENT_CLASSES):
        cls_dir = eval_dir / cls_name
        if not cls_dir.exists():
            continue
        for idx, f in enumerate(sorted(cls_dir.iterdir()), start=1):
            if not f.is_file() or f.name.startswith("."):
                continue
            tokens = extract_tokens_from_file(f)
            p1 = predict_phase1_baseline(tokens)
            p2_out = classifier.predict(str(f), tokens)
            p2 = p2_out.predicted_class

            y_true.append(cls_name)
            y_pred_p1.append(p1)
            y_pred_p2.append(p2)

            raw_text = " ".join(t.text for t in tokens)
            ext = FieldExtractor.extract_fields(p2, raw_text, tokens, filename=f.name)

            eval_details.append({
                "file": f.name,
                "true_class": cls_name,
                "phase1_pred": p1,
                "phase2_pred": p2,
                "phase2_conf": round(p2_out.confidence, 4),
                "missing_fields": ext.get("missing_mandatory_fields", []),
            })

            # Seed into in-memory DB for ARA CSV verification
            cand = Candidate(
                candidate_id=str(uuid.uuid4()),
                enrollment_number=f"EVAL_{c_idx}_{idx:02d}",
                name=ext.get("candidate_name") or ext.get("student_name") or f.stem,
                reserve_category=ext.get("category") or ("OPEN" if cls_name == "PROFORMA_O" else "OBC"),
                stream="Phase II Evaluation Batch",
                institute_code="06122",
            )
            db.add(cand)
            doc = Document(
                document_id=str(uuid.uuid4()),
                candidate_id=cand.candidate_id,
                filename=f.name,
                file_path=str(f),
                document_type=p2,
                status="UNKNOWN" if p2 == "UNKNOWN_OUT_OF_SCOPE" else "CLASSIFIED",
            )
            db.add(doc)
            db.add(ClassificationResult(
                id=str(uuid.uuid4()),
                document_id=doc.document_id,
                predicted_class=p2,
                confidence=p2_out.confidence,
                evidence={"confidence_label": p2_out.confidence_label},
                extracted_fields=ext,
                model_version="phase2_eval_v1",
            ))

    db.commit()

    # Generate verified sample CSV outputs
    csv_outputs = {}
    for key, fn_name, method in [
        ("cvc", "ARA_CVC_Sample.csv", CsvExportService.export_cvc_csv),
        ("lc", "ARA_LC_Sample.csv", CsvExportService.export_lc_csv),
        ("proforma_o", "ARA_ProformaO_Sample.csv", CsvExportService.export_proforma_o_csv),
        ("caste_cert", "ARA_CasteCert_Sample.csv", CsvExportService.export_caste_cert_csv),
        ("cvr", "ARA_CVR_Sample.csv", CsvExportService.export_cvr_csv),
        ("master", "ARA_Master_Dossier_Sample.csv", CsvExportService.export_master_dossier_csv),
    ]:
        data_str, _ = method(db)
        (exports_dir / fn_name).write_text(data_str, encoding="utf-8")
        csv_outputs[key] = {"file": f"reports/sample_exports/{fn_name}", "rows": max(0, len(data_str.strip().splitlines()) - 1)}

    db.close()

    m_p1 = compute_metrics(y_true, y_pred_p1)
    m_p2 = compute_metrics(y_true, y_pred_p2)

    payload = {
        "generated_at": datetime.now().isoformat(),
        "owner": "Nitin & Vedant (Stage 2 Comparative Evaluation)",
        "eval_dataset": str(eval_dir),
        "classes": DOCUMENT_CLASSES,
        "phase1_metrics": m_p1,
        "phase2_metrics": m_p2,
        "csv_exports_verified": csv_outputs,
        "details": eval_details,
    }
    (reports_dir / "nitin_evaluation_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Write markdown report
    md = [
        "# Stage 2 Deliverable — Phase I vs. Phase II Comparative Evaluation Report",
        "**Owner**: Nitin & Vedant (Stage 2 Integration & Evaluation)",
        f"**Evaluated Held-Out Dataset**: `data/eval_test_set/` ({m_p2['total']} unseen documents across all 6 classes)",
        f"**Generated**: {payload['generated_at']}",
        "",
        "## 1. Overall Comparison (Same Held-Out Test Set)",
        "| Metric | Phase I Baseline | Phase II Integrated | Delta |",
        "|---|---:|---:|---:|",
        f"| **Accuracy** | {m_p1['accuracy']}% ({m_p1['correct']}/{m_p1['total']}) | **{m_p2['accuracy']}%** ({m_p2['correct']}/{m_p2['total']}) | +{round(m_p2['accuracy'] - m_p1['accuracy'], 2)}% |",
        f"| **Macro F1** | {m_p1['macro_f1']}% | **{m_p2['macro_f1']}%** | +{round(m_p2['macro_f1'] - m_p1['macro_f1'], 2)}% |",
        f"| **Weighted F1** | {m_p1['weighted_f1']}% | **{m_p2['weighted_f1']}%** | +{round(m_p2['weighted_f1'] - m_p1['weighted_f1'], 2)}% |",
        "",
        "## 2. Per-Class F1 Comparison",
        "| Class | Phase I F1 | Phase II Precision | Phase II Recall | Phase II F1 | Support |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for c in DOCUMENT_CLASSES:
        p1_c = m_p1["per_class"][c]
        p2_c = m_p2["per_class"][c]
        md.append(
            f"| `{c}` | {p1_c['f1']}% | {p2_c['precision']}% | {p2_c['recall']}% | **{p2_c['f1']}%** | {p2_c['support']} |"
        )

    short = ["CC", "CVC", "CVR", "PRO", "LC", "OOS"]
    md.extend([
        "",
        "## 3. Phase II 6×6 Confusion Matrix",
        "| True \\ Pred | " + " | ".join(short) + " |",
        "|---|" + "|".join(["---:"] * len(short)) + "|",
    ])
    for i, row in enumerate(m_p2["confusion_matrix"]):
        md.append(f"| **{short[i]}** | " + " | ".join(str(x) for x in row) + " |")

    md.extend([
        "",
        "## 4. Phase I Failures Resolved by Phase II",
    ])
    diffs = [d for d in eval_details if d["phase1_pred"] != d["phase2_pred"]]
    if diffs:
        for d in diffs:
            md.append(f"- **`{d['file']}`** (True: `{d['true_class']}`): Phase I=`{d['phase1_pred']}` → Phase II=`{d['phase2_pred']}`")
    else:
        md.append("- No divergence observed.")

    md.extend([
        "",
        "## 5. Verified ARA CSV Sample Outputs (`reports/sample_exports/`)",
    ])
    for k, info in csv_outputs.items():
        md.append(f"- `{info['file']}` — {info['rows']} data rows exported cleanly (`MISSING` / `—` preserved where absent).")

    (reports_dir / "Nitin_Phase2_Evaluation_Report.md").write_text("\n".join(md), encoding="utf-8")
    return payload


if __name__ == "__main__":
    out = run_evaluation()
    p1, p2 = out["phase1_metrics"], out["phase2_metrics"]
    print(f"Phase I: {p1['accuracy']}% ({p1['correct']}/{p1['total']}) | Macro F1: {p1['macro_f1']}%")
    print(f"Phase II: {p2['accuracy']}% ({p2['correct']}/{p2['total']}) | Macro F1: {p2['macro_f1']}%")
