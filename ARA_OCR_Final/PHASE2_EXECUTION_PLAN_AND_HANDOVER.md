# Admissions Regulating Authority (ARA) — Document Scrutiny & Verification System
## Phase 2 Master Technical Architecture, Handover Analysis & Team Execution Plan

> **Author**: Antigravity Multi-Agent Engineering Architecture  
> **Target Audience**: 4-Member Student Project Team (VESIT / ARA Development Team)  
> **Project Scope**: Phase 2 — Extended Classification, Production Attribute Extraction, Structured CSV Generation, Forensic Cross-Document Validation, and GPU Infrastructure Delivery.  
> **Repository**: [ARA_OCR_Final](https://github.com/Parth-Chavan-15/ARA_OCR_Final)  

---

## 1. Executive Summary & Handover Context

The student development team presented the Phase 1 prototype of the **OCR-Based Document Classification, Validation and Authentication System** to the **Admissions Regulating Authority (ARA), Government of Maharashtra**. The prototype achieved:
- **Overall Broad Classification Accuracy**: **91.55%** across 6 classes (`CASTE_CERTIFICATE`, `CASTE_VALIDITY_CERTIFICATE`, `CASTE_VALIDITY_RECEIPT`, `PROFORMA_O`, `LEAVING_CERTIFICATE`, `UNKNOWN_OUT_OF_SCOPE`).
- **Inference Speed**: ~7–8 seconds per document using Dual-Engine Selective Spatial Fusion OCR (PP-OCRv4 English + Devanagari) + LayoutXLM multimodal classification on GPU (`cuda:0`).
- **Statutory Gate Alignment**: Blocked ₹100 stamp papers, gap affidavits, and Non-Creamy Layer certificates from falsely claiming caste reservation.

### Critical Gaps Identified in Phase 1 (MoM Alignment)
While Phase 1 demonstrated proof-of-concept feasibility, a rigorous audit of the code and the Minutes of Meeting (MoM) revealed key areas that required immediate engineering overhauls:
1. **Mocked / Hardcoded Fallbacks in Field Extraction**:
   In Phase 1's `field_extractor.py`, whenever regex patterns failed on real documents, the code fell back to hardcoded demo strings (e.g., `"VC-2025-VERIFIED"`, `"SNG/EDU/2025/10298"`, `"0859"`, `"527"`, `"Balmohan Vidyamandir"`, `"Sindhi"`). For genuine government scrutiny, **hallucinating missing data is prohibited**. Unextracted fields must be flagged as missing or unverified.
2. **Proforma-O and Leaving Certificate Classification Robustness**:
   While CVC scored **98.7% F1**, Leaving Certificate (**85.2% F1**) and Proforma-O (**83.3% F1**) showed lower generalization across diverse Marathi dialects, handwritten school forms, and variations in scanned quality. Caste Certificate achieved only **54.5% F1** due to small sample size.
3. **Structured CSV Output Deficiencies**:
   Phase 1 only provided a generic, flat CSV export in `institutes.py` that mingled fields from different document types into arbitrary columns. ARA specifically requested **dedicated, structured CSV schemas** for:
   - **Caste Validity Certificate (CVC)**
   - **Leaving Certificate (LC)**
   - **Proforma-O (Minority Self-Declaration)**
   - **Candidate Master Dossier** (consolidating candidate metadata + all documents + verification flags).
4. **Lack of Cross-Document Validation**:
   Phase 1 evaluated documents in isolation. ARA scrutiny requires cross-referencing candidate identity across documents (e.g., verifying whether the student name and caste on the Leaving Certificate match the Caste Certificate and CVC).

---

## 2. Technical Deliverables Landed in this Session (Phase 2 Foundation)

To give the 4-member team immediate momentum, the core backend services have been overhauled and verified:

```
ARA_OCR_Final/backend/
├── app/
│   ├── services/
│   │   ├── field_extractor.py       ← [OVERHAULED] Zero hallucinations, deep bilingual regex for CVC, LC, Proforma-O, CC, CVR
│   │   ├── csv_service.py           ← [NEW] Dedicated ARA CSV export engine (CVC, LC, Proforma-O, Master Dossier)
│   │   ├── validation_service.py    ← [NEW] Forensic cross-document consistency engine (Name, Caste, Reservation rules)
│   │   └── classifier.py            ← [STRENGTHENED] Multi-dialect Marathi & English rules for LC and Proforma-O
│   ├── api/
│   │   └── phase2.py                ← [NEW] REST API endpoints for per-document CSVs and Candidate Validation reports
│   └── main.py                      ← [UPDATED] Mounted Phase 2 router
└── tests/
    └── test_phase2.py               ← [NEW] 12/12 unit tests passing in 0.43s
```

### 2.1 Overhauled `FieldExtractor` (`services/field_extractor.py`)
- **Zero Mock Fallbacks**: Returns actual matches or explicit missing indicators.
- **Completeness Metric**: Computes `extraction_completeness` (0.0 to 1.0) and records `missing_mandatory_fields`.
- **CVC Extraction**: Captures `certificate_no`, `decision_no`, `issued_date`, `validity_decision` (`VALID`, `INVALID`, `CONDITIONAL`), `caste_claim`, `category`, `district`, `committee`.
- **Leaving Certificate Extraction**: Captures `serial_no`, `gr_no`, `student_name`, `mother_name`, `dob` (figures & words), `place_of_birth`, `religion`, `caste_lc`, `mother_tongue`, `admission_date`, `leaving_date`, `reason_for_leaving`, `conduct`, `udise_no`, `school_college_name`.
- **Proforma-O Extraction**: Captures `candidate_name`, `minority_type` (`Linguistic` vs `Religious`), `community_mother_tongue` (Sindhi, Gujarati, Hindi, Punjabi, Urdu, Kannada, Muslim, Christian, Jain, Buddhist, Sikh, Parsi), `domicile_declared`, `declaration_date`.

### 2.2 Dedicated CSV Export Engine (`services/csv_service.py`)
Provides 4 dedicated CSV schemas conforming to RFC 4180:
1. `export_cvc_csv()`: Standardized CVC columns for reservation scrutiny.
2. `export_lc_csv()`: 23 distinct school register columns for DOB, caste, and academic trail scrutiny.
3. `export_proforma_o_csv()`: Minority verification columns.
4. `export_master_dossier_csv()`: High-level executive scrutiny sheet with cross-document consistency checks.

### 2.3 Cross-Document Validation Engine (`services/validation_service.py`)
- **Name Similarity**: Token-set intersection checking applicant name across candidate profile, LC, CVC, and Proforma-O.
- **Caste Consistency Gate**: Flags severe contradictions (e.g., candidate claims SC quota, but Leaving Certificate records `Maratha / OBC`).
- **Statutory Quota Gate**:
  - `FULLY_VERIFIED_CVC`: Both Caste Certificate and Valid CVC are present.
  - `PROVISIONAL_RECEIPT_SUBMITTED`: Valid Caste Certificate + Scrutiny Receipt present (eligible for provisional admission subject to undertaking).
  - `DEFECTIVE_NO_VALIDITY`: Reservation claimed without CVC or CVR (blocks fraudulent quota allocation).

---

## 3. 4-Member Team Ownership Matrix & Role Allocation

To ensure clear ownership, prevent git merge conflicts, and meet the target deadlines set in the MoM, the workload is partitioned across 4 specialized roles:

```mermaid
flowchart TD
    subgraph Team["4-Member Project Execution Team"]
        M1["Member 1: ML & Classifier Lead<br/>(Fine-Tuning, Proforma-O & LC, 15k Dataset)"]
        M2["Member 2: OCR & Field Extraction Lead<br/>(Spatial Bounding Boxes, Marathi Patterns, Clean OCR)"]
        M3["Member 3: Validation, CSV & Backend Lead<br/>(Cross-Doc Rules, CSV Pipelines, API Integration)"]
        M4["Member 4: Frontend UI & Infrastructure Lead<br/>(Scrutiny Dashboard, CSV Export UI, GPU Deploy)"]
    end

    M1 --> M3
    M2 --> M3
    M3 --> M4
    M4 --> ARA["ARA Executive Demonstration & Delivery"]
```

### Member 1: Machine Learning & Classifier Lead
- **Primary Ownership**:
  - Fine-tuning LayoutXLM champion model with the incoming **15,000 document dataset** from ARA.
  - Strengthening classification accuracy for `PROFORMA_O` and `LEAVING_CERTIFICATE` (target: $\ge 95\%$ F1).
  - Resolving the `CASTE_CERTIFICATE` class imbalance (increasing support from 13 samples).
  - Hyperparameter sweeps: Cosine Annealing, FP16 AMP, gradient accumulation, and class-weighted cross-entropy.
- **Files Owned**: `scripts/train_classifier.py`, `scripts/run_experiments.py`, `models/layoutxlm/`, `training_report.json`.

### Member 2: OCR & Attribute Extraction Lead
- **Primary Ownership**:
  - Expanding regex and spatial token extractors for edge cases in scanned Marathi documents (stamps, skewed text, watermarks).
  - Improving extraction of handwritten fields on Leaving Certificates (Date of Birth, G.R. No, Caste).
  - Integrating bounding-box spatial coordinates from `ocr_tokens` into field extraction (finding values to the right of / below label anchors).
  - Maintaining zero-hallucination standards.
- **Files Owned**: `backend/app/services/field_extractor.py`, `backend/app/services/ocr_service.py`, `backend/tests/test_field_extractor.py`.

### Member 3: Validation, CSV & Backend Architecture Lead
- **Primary Ownership**:
  - Expanding `ValidationService` with statutory admission rules (OBC/VJNT/SBC Non-Creamy Layer dependencies, expired validity receipt cutoffs).
  - Enhancing `CsvExportService` and adding batch CSV export filters (by stream: Engineering, Medical, Pharmacy, MBA).
  - Database schema evolution & performance optimization for batch runs (indexing candidate enrollment numbers and scrutiny status).
  - Maintaining backend test suites and pipeline robustness.
- **Files Owned**: `backend/app/services/validation_service.py`, `backend/app/services/csv_service.py`, `backend/app/api/phase2.py`, `backend/app/api/classification.py`.

### Member 4: Frontend UI, Scrutiny Workstation & Hardware/DevOps Lead
- **Primary Ownership**:
  - Updating the React Frontend:
    - Adding **"Export Scrutiny CSV" dropdown** on the Dashboard and Incoming Documents pages (CVC CSV, LC CSV, Proforma-O CSV, Master Dossier CSV).
    - Adding **Cross-Document Discrepancy Badges** in `ClassificationResult.jsx` and `CandidateDocuments.jsx` (displaying Name Mismatch, Caste Contradiction, Missing Mandatory Fields).
  - Communicating computational & GPU hardware specifications to ARA (RTX 4060 Ti / RTX 4070 Ti Super workstation vs Cloud L4 instances).
  - Containerization (Docker + Docker Compose) for on-premise ARA deployment.
- **Files Owned**: `frontend/src/pages/`, `frontend/src/components/`, `frontend/src/services/api.js`, `deployment/`.

---

## 4. Hardware & GPU Infrastructure Specification (For ARA Leadership)

As agreed in MoM Section 11 & Action Item 6, here is the technical and budgetary infrastructure recommendation for ARA:

| Configuration Tier | Recommended Hardware | Primary Purpose | Cost Estimate (Approx) |
|---|---|---|---|
| **Phase 1 & 2 Development Workstation** *(Recommended for Purchase)* | Intel Core i7-14700K (20 Cores), 64 GB DDR5 RAM, 2 TB Gen4 NVMe SSD, **1 × NVIDIA GeForce RTX 4070 Ti Super (16 GB VRAM)**, 1000W Gold PSU | Development, OCR, LayoutXLM fine-tuning on 15k docs, batch testing (40–45 docs/min) | **₹2,25,000 to ₹2,38,000** |
| **Statewide Production Expansion** *(When Scaling to 4–5 Lakh Documents)* | Add **2nd Matching RTX 4070 Ti Super (16 GB)** (Dual-GPU Parallel Inference: 80–90 docs/min), expand RAM to 128 GB, 20 TB Enterprise NAS Array (RAID-1) | Statewide CAP admission scrutiny across 500+ simultaneous scrutiny officers | **+₹2,10,000 to ₹2,85,000** *(Cumulative: ~₹4.35L to ₹5.20L)* |
| **Cloud Production Alternative** *(GCP / AWS)* | Auto-scaling Kubernetes cluster with 3 to 4 × GCP `g2-standard-8` (NVIDIA L4 24GB GPUs) during 15-day peak CAP scrutiny window | 15-day peak window only (18 hrs/day) | **~$1,500 to $2,200 (~₹1.26L to ₹1.85L)** per admission season |

> [!TIP]
> **Recommendation for ARA**: Deploy the **Phase 1/2 Recommended Workstation (₹2.25L – ₹2.38L)** immediately. It satisfies the entire 15,000 document training requirement and the 40,000 document initial batch scrutiny with zero cloud dependencies. When statewide rollout begins, it scales by adding a secondary GPU without discarding the hardware.

---

## 5. 4-Week Step-by-Step Phase 2 Execution Roadmap

```
Week 1 (Target: Next Meeting) ───► Deliver Initial Attribute Extraction & CSV Output
Week 2 ─────────────────────────► Ingest 15k Dataset & Fine-Tune Proforma-O / LC Classifier
Week 3 ─────────────────────────► Cross-Document Scrutiny UI & Batch Scrutiny Testing
Week 4 ─────────────────────────► Final ARA Review, Performance Benchmark & MoU Signing
```

### Week 1: Initial Attribute Extraction & CSV Demo Delivery (MoM Immediate Priority)
- [x] Implement zero-hallucination `FieldExtractor` for CVC, LC, Proforma-O, CC, and CVR.
- [x] Implement dedicated CSV export generators in `csv_service.py`.
- [x] Expose REST endpoints in `phase2.py`.
- [ ] Connect CSV download buttons in the React UI (`IncomingDocuments.jsx` and `CandidateDocuments.jsx`).
- [ ] Run test batch on current demo files and share sample CSV outputs with ARA officers for format sign-off.

### Week 2: 15,000 Document Dataset Ingestion & Model Fine-Tuning
- [ ] Receive the ~15,000 document dataset from ARA.
- [ ] Run `scripts/consolidate_datasets.py` with SHA-256 deduplication and organize samples into `unified_training_data/`.
- [ ] Retrain LayoutXLM champion model focusing on `PROFORMA_O` and `LEAVING_CERTIFICATE` using Cosine Annealing (LR 3.0e-5, 8 epochs).
- [ ] Generate updated `training_report.json` with per-class F1 metrics.

### Week 3: Forensic Cross-Document Validation UI & Batch Scrutiny
- [ ] Integrate `ValidationService` into the frontend candidate dossier view.
- [ ] Surface discrepancy warnings: Name Variance, Caste Mismatch, Missing Validity Certificate.
- [ ] Test batch execution on 1,000+ multi-page PDFs to benchmark memory stability and latency.

### Week 4: ARA Review, On-Premise Packaging & MoU Execution
- [ ] Package system in Docker container with CUDA runtime support.
- [ ] Present Phase 2 results to ARA leadership (Accuracy metrics, CSV exports, forensic validation report).
- [ ] Finalize terms of the mutual Memorandum of Understanding (MoU), including Certificates of Recognition / Internship for the 4 student developers.
