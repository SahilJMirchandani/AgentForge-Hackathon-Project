"""
ARA Project Phase II — Master Stage 1 & Stage 2 Suite Runner
Executes:
  1. prepare_phase2_samples.py (Demo + Separate Held-Out Eval Dataset)
  2. validate_dataset.py       (Nitin - Stage 1)
  3. analyze_classifier.py     (Vedant - Stage 1)
  4. proforma_o_analysis.py    (Sahil - Stage 1)
  5. leaving_cert_analysis.py  (Vijay - Stage 1)
  6. evaluate_phase2.py        (Nitin & Vedant - Stage 2)
  7. Generates consolidated reports/Phase_II_Final_Demonstration_Report.md
"""

import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))
sys.path.insert(0, str(BASE_DIR / "backend"))

from prepare_phase2_samples import build_demo_dataset, build_eval_test_set  # noqa: E402
from validate_dataset import run_validation  # noqa: E402
from analyze_classifier import run_analysis  # noqa: E402
from proforma_o_analysis import run_proforma_o_analysis  # noqa: E402
from leaving_cert_analysis import run_lc_analysis  # noqa: E402
from evaluate_phase2 import run_evaluation  # noqa: E402


def main() -> None:
    print("=" * 70)
    print("ARA PROJECT PHASE II — FULL STAGE 1 + STAGE 2 SUITE")
    print("=" * 70)

    demo_n = build_demo_dataset()
    eval_n = build_eval_test_set()
    print(f"[1/6] Samples ready: demo={demo_n}, held_out_eval={eval_n}")

    val_res = run_validation()
    print("[2/6] Nitin Dataset Validation complete -> reports/Nitin_Dataset_Validation_Report.md")

    ved_res = run_analysis()
    print("[3/6] Vedant Classifier Analysis complete -> reports/Vedant_Classifier_Analysis_Report.md")

    sah_res = run_proforma_o_analysis()
    print("[4/6] Sahil Proforma-O Analysis complete -> reports/Sahil_Proforma_O_Analysis_Report.md")

    vij_res = run_lc_analysis()
    print("[5/6] Vijay LC & OCR Analysis complete -> reports/Vijay_LC_OCR_Analysis_Report.md")

    ev_res = run_evaluation()
    print("[6/6] Stage 2 Comparative Evaluation complete -> reports/Nitin_Phase2_Evaluation_Report.md")

    p1 = ev_res["phase1_metrics"]
    p2 = ev_res["phase2_metrics"]

    demo_md = [
        "# ARA Project — Phase II Final Demonstration & Integration Summary",
        "**Team**: Vedant • Sahil • Vijay • Nitin",
        f"**Generated**: {datetime.now().isoformat()}",
        "",
        "## 1. Stage 1 Individual Deliverables Completed",
        f"- **Vedant (Classifier Analysis)**: [`Vedant_Classifier_Analysis_Report.md`](./Vedant_Classifier_Analysis_Report.md) + `vedant_baseline_predictions.json` ({ved_res['eval_predictions_summary']['correct']}/{ved_res['eval_predictions_summary']['total']} evaluated).",
        f"- **Sahil (Proforma-O Analysis)**: [`Sahil_Proforma_O_Analysis_Report.md`](./Sahil_Proforma_O_Analysis_Report.md) + `sahil_proforma_o_results.json` (Phase I: {sah_res['phase1_correct']}/{sah_res['total_samples']} → Phase II: {sah_res['phase2_correct']}/{sah_res['total_samples']}).",
        f"- **Vijay (Leaving Certificate & OCR Analysis)**: [`Vijay_LC_OCR_Analysis_Report.md`](./Vijay_LC_OCR_Analysis_Report.md) + `vijay_lc_ocr_results.json` (Phase I: {vij_res['phase1_correct']}/{vij_res['total_samples']} → Phase II: {vij_res['phase2_correct']}/{vij_res['total_samples']}).",
        f"- **Nitin (Dataset Validation & Evaluation)**: [`Nitin_Dataset_Validation_Report.md`](./Nitin_Dataset_Validation_Report.md) + [`Nitin_Phase2_Evaluation_Report.md`](./Nitin_Phase2_Evaluation_Report.md).",
        "",
        "## 2. Stage 2 Comparative Evaluation (Held-Out `data/eval_test_set/`)",
        f"- **Phase I Rules Baseline**: **{p1['accuracy']}%** accuracy ({p1['correct']}/{p1['total']}), Macro F1 **{p1['macro_f1']}%**",
        f"- **Phase II Integrated**: **{p2['accuracy']}%** accuracy ({p2['correct']}/{p2['total']}), Macro F1 **{p2['macro_f1']}%**",
        "",
        "## 3. Verified CSV Output Columns (`reports/sample_exports/`)",
        "- `ARA_CVC_Sample.csv`: VC No, Decision No, Issue Date, Validity Decision, Caste, Category, District, Missing Fields.",
        "- `ARA_LC_Sample.csv`: 23 school register columns including Serial No, GR No, UDISE, Student Name, DOB, Religion, Caste, Conduct.",
        "- `ARA_ProformaO_Sample.csv`: Minority Classification, Community/Mother Tongue, Declaration Date, Domicile Status.",
        "- `ARA_Master_Dossier_Sample.csv`: Consolidated candidate dossier + Name/Caste/Statutory cross-document audit flags.",
        "",
        "## 4. Honest Limitations & Deferred Scope (Per Plan)",
        "- Evaluation metrics above are measured on synthetic English/Marathi/Bilingual PDF test sets (`data/eval_test_set/`) because ARA's ~15,000 real confidential scans and Phase I `.safetensors` weights are not yet present in the repository.",
        "- Neural LayoutLMv3 fine-tuning (`scripts/train_classifier.py`) and GPU PaddleOCR scanning on image-only scans will run once ARA provides the 15,000 document dataset on a CUDA workstation.",
    ]
    out_path = BASE_DIR / "reports" / "Phase_II_Final_Demonstration_Report.md"
    out_path.write_text("\n".join(demo_md), encoding="utf-8")
    print(f"\nDONE! Consolidated Demo Report: {out_path}")


if __name__ == "__main__":
    main()
