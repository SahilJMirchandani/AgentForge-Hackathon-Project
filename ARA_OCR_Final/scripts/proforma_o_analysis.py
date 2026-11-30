"""
ARA Project Phase II — Stage 1 (Sahil): Proforma-O Dataset & Classification Analysis Script
Audits Proforma-O samples across dataset directories, checks layout/template variations,
language scripts, attribute extraction quality, and compares Phase I vs Phase II accuracy.
Outputs:
  - reports/sahil_proforma_o_results.json
  - reports/Sahil_Proforma_O_Analysis_Report.md
"""

import json
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))
sys.path.insert(0, str(BASE_DIR / "scripts"))

from analyze_classifier import extract_tokens_from_file  # noqa: E402
from app.services.classifier import LayoutXLMClassifier  # noqa: E402
from app.services.field_extractor import FieldExtractor  # noqa: E402
from app.services.language import LanguageService  # noqa: E402


def phase1_is_proforma_rule(full_text_lower: str) -> bool:
    """Exact Phase I Proforma-O rule before Phase II upgrades (for honest comparison)."""
    oos_cues = [
        "non creamy layer", "non-creamy layer", "admission form",
        "state common entrance test cell", "provisional seat allotment",
        "cap round", "statement of marks", "marksheet", "domicile certificate",
        "income certificate", "gap affidavit", "affidavit",
    ]
    has_oos = any(c in full_text_lower for c in oos_cues)
    is_prof = any(c in full_text_lower for c in [
        "proforma-o", "proforma -o", "proforma o", "proforma-0", "proforma 0",
        "प्रपत्र-ओ", "प्रपत्र ओ", "minority community student", "self declaration for minority",
    ])
    return is_prof and not has_oos


def run_proforma_o_analysis() -> dict:
    reports_dir = BASE_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    classifier = LayoutXLMClassifier()

    roots = [
        ("unified_training_data", BASE_DIR / "unified_training_data" / "PROFORMA_O"),
        ("data/demo", BASE_DIR / "data" / "demo" / "PROFORMA_O"),
        ("data/eval_test_set", BASE_DIR / "data" / "eval_test_set" / "PROFORMA_O"),
    ]

    records = []
    confusion_cases = []
    template_counts = {}

    for split_name, folder in roots:
        if not folder.exists():
            continue
        for f in sorted(folder.iterdir()):
            if not f.is_file() or f.name.startswith("."):
                continue
            tokens = extract_tokens_from_file(f)
            raw_text = " ".join(t.text for t in tokens)
            lang = LanguageService.detect_language([t.text for t in tokens])

            p1_match = phase1_is_proforma_rule(raw_text.lower())
            p2_out = classifier.predict(str(f), tokens)
            ext = FieldExtractor.extract_fields("PROFORMA_O", raw_text, tokens, filename=f.name)

            mtype = ext.get("minority_type", "Unclassified")
            template_counts[f"{lang} | {mtype}"] = template_counts.get(f"{lang} | {mtype}", 0) + 1

            rec = {
                "split": split_name,
                "file": f.name,
                "token_count": len(tokens),
                "language": lang,
                "phase1_rule_matched": p1_match,
                "phase2_predicted": p2_out.predicted_class,
                "phase2_confidence": round(p2_out.confidence, 4),
                "extracted_minority_type": ext.get("minority_type"),
                "extracted_community": ext.get("community_mother_tongue"),
                "extracted_candidate": ext.get("candidate_name"),
                "missing_fields": ext.get("missing_mandatory_fields", []),
            }
            records.append(rec)

            if not p1_match or p2_out.predicted_class != "PROFORMA_O":
                confusion_cases.append({
                    "file": f.name,
                    "phase1_matched": p1_match,
                    "phase2_predicted": p2_out.predicted_class,
                    "reason": "Phase I dropped CAP-header Proforma-O or missed hyphen/quote/Marathi variant"
                    if not p1_match and p2_out.predicted_class == "PROFORMA_O"
                    else f"Phase II predicted {p2_out.predicted_class}",
                })

    total = len(records)
    p1_pass = sum(1 for r in records if r["phase1_rule_matched"])
    p2_pass = sum(1 for r in records if r["phase2_predicted"] == "PROFORMA_O")

    payload = {
        "generated_at": datetime.now().isoformat(),
        "owner": "Sahil (Proforma-O Dataset & Classification Analysis)",
        "total_samples": total,
        "phase1_correct": p1_pass,
        "phase2_correct": p2_pass,
        "template_distribution": template_counts,
        "confusion_cases": confusion_cases,
        "samples": records,
    }
    (reports_dir / "sahil_proforma_o_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    md = [
        "# Stage 1 Deliverable — Proforma-O Dataset & Error-Analysis Report",
        "**Owner**: Sahil (Proforma-O Dataset and Classification Analysis)",
        f"**Generated**: {payload['generated_at']}",
        "",
        "## 1. Sample Inventory & Layout Variation",
        f"- **Total Proforma-O Samples Inspected**: {total} (`unified_training_data/` currently has `.gitkeep` only; audited `{total}` samples across `data/demo/` and `data/eval_test_set/`).",
        f"- **Phase I Rule Match Rate**: {p1_pass}/{total} ({round(p1_pass / total * 100, 1) if total else 0}%)",
        f"- **Phase II Classification Accuracy**: {p2_pass}/{total} ({round(p2_pass / total * 100, 1) if total else 0}%)",
        "",
        "### Template & Language Breakdown",
    ]
    for k, v in template_counts.items():
        md.append(f"- `{k}`: {v} sample(s)")

    md.extend([
        "",
        "## 2. Per-Sample Predictions & Attribute Extraction",
        "| Split | File | Language | Phase I Match | Phase II Prediction | Community | Missing Fields |",
        "|---|---|---|---|---|---|---|",
    ])
    for r in records:
        miss = ", ".join(r["missing_fields"]) if r["missing_fields"] else "NONE"
        md.append(
            f"| `{r['split']}` | `{r['file']}` | {r['language']} | {'YES' if r['phase1_rule_matched'] else 'NO (Dropped)'} | `{r['phase2_predicted']}` ({r['phase2_confidence']*100:.0f}%) | {r['extracted_community'] or 'MISSING'} | {miss} |"
        )

    md.extend([
        "",
        "## 3. Identified Confusion & Failure Cases",
    ])
    if confusion_cases:
        for cc in confusion_cases:
            md.append(f"- **`{cc['file']}`**: {cc['reason']}")
    else:
        md.append("- Zero confusion cases recorded across inspected samples.")

    (reports_dir / "Sahil_Proforma_O_Analysis_Report.md").write_text("\n".join(md), encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_proforma_o_analysis()
    print(f"Sahil Proforma-O Analysis: Phase I={res['phase1_correct']}/{res['total_samples']}, Phase II={res['phase2_correct']}/{res['total_samples']}")
