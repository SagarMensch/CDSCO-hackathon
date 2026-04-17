# Product Requirements Document (PRD)
## CDSCO RegIntel — AI-Driven Regulatory Workflow Automation & Data Anonymisation
### Version 1.0 | Classification: Internal — Confidential | April 2026

---

## Table of Contents

1. Executive Summary
2. Problem Statement & Scope
3. Solution Architecture Overview
4. Technical Stack (100% On-Premise, Nvidia L4 24GB)
5. AI/ML Architecture (Hybrid RAG, HNSW)
6. Module-Level Specifications
7. Database Schema & Design
8. API Contract
9. Security Architecture
10. Performance Optimization
11. System Flow Diagrams
12. Deployment Architecture
13. Non-Functional Requirements (NFRs)
14. Risk Register
15. Appendix

---

## 1. Executive Summary

**Product Name:** CDSCO RegIntel
**Mission:** Reduce CDSCO regulatory review time from weeks to hours by deploying a fully air-gapped, GPU-accelerated AI platform that automates document ingestion, PII/PHI anonymisation, SAE classification, completeness checks, and semantic search — all without a single external API call.

**Key Constraints:**
- Hardware: Single Nvidia L4 GPU (24 GB VRAM)
- Network: Zero egress; fully on-premise
- Compliance: DPDP Act 2023, ICMR, NDHM, CDSCO Schedule Y
- Users: CDSCO officers, Pharma Sponsors, Clinical Investigators
- Languages: English, Hindi (document corpus)

**Projected Impact:**

| Metric | Before | After |
|---|---|---|
| NDA Review Time | 14–21 days | 2–4 hours |
| SAE Triage Time | 4–6 hours | < 8 minutes |
| Duplicate SAE Detection | Manual (missed ~30%) | 98.5% precision |
| PII Leak Risk | High | Near-zero (automated) |
| Officer Throughput | 3–4 cases/day | 20–25 cases/day |

---

## 2. Problem Statement & Scope

### 2.1 Current Pain Points

**Volume Problem:** CDSCO receives thousands of NDA submissions, Clinical Trial Applications (CTAs), and SAE reports annually. Each NDA is 200–800 pages; each SAE narrative is 3–12 pages of unstructured text. Officers manually read, classify, and cross-check everything.

**Data Quality Problem:** SAE reports have inconsistent formatting. Fields are blank, narratives contradict structured data, and the same adverse event is sometimes filed multiple times by different investigators — causing duplicate counting that distorts safety signals.

**Privacy Problem:** Documents contain raw patient names, Aadhaar numbers, hospital record IDs, and physician contact details. There is no automated mechanism to strip this before archival, creating significant DPDP Act 2023 exposure.

**Decision Latency Problem:** A CDSCO officer reviewing a 500-page NDA cannot simultaneously cross-reference 3,000 historical SAE records, existing drug profiles, and Schedule Y checklists. Critical safety patterns are missed.

### 2.2 In-Scope

- SUGAM portal document ingestion (NDA, CTA, periodic safety reports)
- SAE portal narrative ingestion and structured field parsing
- Automated PII/PHI detection and irreversible anonymisation
- Hybrid RAG-based semantic Q&A over regulatory documents
- Document completeness assessment against CDSCO checklists
- SAE severity classification and duplicate detection
- Version diffing between document revisions
- Officer review dashboard with explainable AI outputs
- Audit trail and tamper-evident logging

### 2.3 Out-of-Scope (v1.0)

- Automated approval/rejection decision (human in the loop mandatory)
- Integration with international pharmacovigilance databases (EMA, FDA FAERS)
- Mobile application
- Real-time collaboration features

---

## 3. Solution Architecture Overview

### 3.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        CDSCO RegIntel Platform                          │
│                    (Air-Gapped, On-Premise Deployment)                  │
├─────────────────┬──────────────────┬──────────────────┬─────────────────┤
│   INGESTION     │  AI/ML ENGINE    │  STORAGE LAYER   │  PRESENTATION   │
│   LAYER         │  (L4 GPU)        │                  │  LAYER          │
│                 │                  │                  │                 │
│ ┌─────────────┐ │ ┌──────────────┐ │ ┌──────────────┐ │ ┌─────────────┐ │
│ │ SUGAM File  │ │ │  LLM Engine  │ │ │  PostgreSQL  │ │ │  React/TS   │ │
│ │ Adapter     │ │ │  (LLaMA 3.1  │ │ │  (Primary)   │ │ │  Dashboard  │ │
│ │             │ │ │   8B 4-bit)  │ │ │              │ │ │             │ │
│ └──────┬──────┘ │ └──────┬───────┘ │ └──────────────┘ │ └─────────────┘ │
│        │        │        │         │ ┌──────────────┐ │                 │
│ ┌─────────────┐ │ ┌──────────────┐ │ │  Qdrant      │ │ ┌─────────────┐ │
│ │ SAE Portal  │ │ │  Embedding   │ │ │  (Vector DB  │ │ │  FastAPI    │ │
│ │ Adapter     │ │ │  Engine      │ │ │   + HNSW)    │ │ │  Backend    │ │
│ │             │ │ │  (BGE-M3)    │ │ │              │ │ │             │ │
│ └──────┬──────┘ │ └──────┬───────┘ │ └──────────────┘ │ └─────────────┘ │
│        │        │        │         │ ┌──────────────┐ │                 │
│ ┌─────────────┐ │ ┌──────────────┐ │ │  MinIO       │ │ ┌─────────────┐ │
│ │ Document    │ │ │  PII/PHI NER │ │ │  (Object     │ │ │  Celery +   │ │
│ │ Processor   │ │ │  (spaCy +    │ │ │   Storage)   │ │ │  Redis      │ │
│ │ (OCR+Parse) │ │ │   Custom)    │ │ │              │ │ │  (Task Q)   │ │
│ └──────┬──────┘ │ └──────┬───────┘ │ └──────────────┘ │ └─────────────┘ │
│        │        │        │         │ ┌──────────────┐ │                 │
│ ┌─────────────┐ │ ┌──────────────┐ │ │  Redis       │ │                 │
│ │ Chunker &   │ │ │  BM25 Sparse │ │ │  (Cache +    │ │                 │
│ │ Normaliser  │ │ │  Retriever   │ │ │   Sessions)  │ │                 │
│ └──────┬──────┘ │ └──────┬───────┘ │ └──────────────┘ │                 │
│        │        │        │         │ ┌──────────────┐ │                 │
│        │        │ ┌──────────────┐ │ │  SQLite      │ │                 │
│        │        │ │  Cross-Enc.  │ │ │  (Audit Log  │ │                 │
│        │        │ │  Re-ranker   │ │ │   Append-    │ │                 │
│        │        │ │  (BGE-Rerank)│ │ │   Only)      │ │                 │
│        │        │ └──────────────┘ │ └──────────────┘ │                 │
└────────┴────────┴──────────────────┴──────────────────┴─────────────────┘
```

### 3.2 GPU Memory Allocation Strategy (L4 24 GB VRAM)

```
Nvidia L4 24 GB VRAM Budget
═══════════════════════════════════════════════════════════
│ LLaMA 3.1 8B (Q4_K_M quantization via llama.cpp)       │  ~5.5 GB │
│ BGE-M3 Embedding Model (fp16)                           │  ~2.2 GB │
│ BGE-Reranker-v2-M3 Cross-Encoder (fp16)                 │  ~1.1 GB │
│ spaCy + Custom Medical NER (en_core_web_trf)            │  ~0.8 GB │
│ CUDA runtime + PyTorch overhead                         │  ~1.5 GB │
│ KV Cache for LLaMA (4096 ctx, 8 concurrent requests)   │  ~6.0 GB │
│ Embedding batch processing buffer                       │  ~2.0 GB │
│ Safety reserve                                          │  ~4.9 GB │
═══════════════════════════════════════════════════════════
                                            TOTAL:  24.0 GB ✓
```

**Model Multiplexing Strategy:** The platform uses a time-sliced GPU scheduler. LLM inference and embedding generation are never concurrent; the embedding model is unloaded from VRAM during long-form generation and reloaded from RAM (PCIe transfer ~2s), making throughput predictable.

---

## 4. Technical Stack

### 4.1 Hardware Requirements (Minimum)

| Component | Specification |
|---|---|
| GPU | Nvidia L4 (24 GB GDDR6, 300W TDP) |
| CPU | Intel Xeon Gold 6338 or AMD EPYC 7543 (32+ cores) |
| RAM | 256 GB DDR5 ECC |
| Storage | 4× 3.84 TB NVMe SSD (RAID 10) + 40 TB NAS (archival) |
| Network | 25 GbE (internal only; no internet) |
| OS | Ubuntu Server 22.04 LTS (FIPS 140-2 mode) |

### 4.2 Software Stack

**AI/ML Runtime:**

| Component | Technology | Version | Purpose |
|---|---|---|---|
| LLM Inference | llama.cpp + Python bindings | b3852+ | Run LLaMA 3.1 8B Q4_K_M |
| Embedding Model | sentence-transformers + FAISS | 3.x | BGE-M3 dense embeddings |
| Sparse Retrieval | BM25s (pure Python) | 0.2.x | Keyword-based retrieval |
| Cross-Encoder | sentence-transformers | 3.x | BGE-Reranker-v2-M3 |
| NER/NLP | spaCy + transformers | 3.7.x | PII/PHI detection + medical NER |
| Vector DB | Qdrant | 1.9.x | HNSW vector indexing |
| OCR | Tesseract 5 + PaddleOCR | 5.x / 2.7 | Scanned document processing |
| PDF Parsing | PyMuPDF (fitz) + pdfplumber | 1.24.x | Structured extraction |

**Backend:**

| Component | Technology | Version |
|---|---|---|
| API Framework | FastAPI | 0.111.x |
| Task Queue | Celery + Redis | 5.4.x |
| ORM | SQLAlchemy 2.0 | 2.0.x |
| Auth | python-jose (JWT) + Argon2 | latest |
| Rate Limiting | slowapi | latest |
| Validation | Pydantic v2 | 2.7.x |

**Frontend:**

| Component | Technology |
|---|---|
| Framework | React 18 + TypeScript 5 |
| State Management | Zustand + TanStack Query |
| UI Components | Shadcn/UI + Radix |
| Charts | Recharts + D3.js |
| PDF Viewer | React-PDF |
| Build | Vite 5 |

**Databases:**

| Database | Purpose | Justification |
|---|---|---|
| PostgreSQL 16 | Primary relational store | ACID, JSONB, row-level security |
| Qdrant | Vector store + HNSW index | Filterable, on-disk persistence |
| Redis 7 | Cache + session + Celery broker | Sub-millisecond reads |
| MinIO | Object storage for raw docs | S3-compatible, on-prem |
| SQLite (append-only) | Immutable audit log | Tamper-evidence via hash chain |

**Infrastructure:**

| Component | Technology |
|---|---|
| Container Runtime | Docker 26 + Docker Compose |
| Reverse Proxy | Nginx (TLS 1.3 termination) |
| Monitoring | Prometheus + Grafana |
| Log Aggregation | Loki + Promtail |
| Secret Management | HashiCorp Vault (on-prem) |

---

## 5. AI/ML Architecture

### 5.1 Hybrid RAG Pipeline

The core intelligence of RegIntel is a **Hybrid Retrieval-Augmented Generation** pipeline that combines three complementary retrieval strategies:

```
Query Input
     │
     ▼
┌────────────────────────────────────────────────────────────┐
│                    QUERY PROCESSING                        │
│                                                            │
│   Raw Query ──► HyDE Generator ──► Hypothetical Document  │
│       │         (LLaMA 3.1 8B)          │                  │
│       │                                 │                  │
│       └─────────────────┬───────────────┘                  │
│                         ▼                                  │
│               Query Expansion (n=3 variants)               │
│               via LLM paraphrase prompting                 │
└─────────────────────────┬──────────────────────────────────┘
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
  ┌──────────────┐ ┌─────────────┐ ┌──────────────┐
  │ DENSE        │ │ SPARSE      │ │ STRUCTURED   │
  │ RETRIEVAL    │ │ RETRIEVAL   │ │ RETRIEVAL    │
  │              │ │             │ │              │
  │ BGE-M3 embed │ │ BM25s       │ │ PostgreSQL   │
  │ → Qdrant     │ │ over full   │ │ full-text    │
  │   HNSW ANN   │ │ corpus      │ │ + metadata   │
  │   ef=200     │ │             │ │ filters      │
  │ Top-K: 20    │ │ Top-K: 20   │ │ Top-K: 10   │
  └──────┬───────┘ └──────┬──────┘ └──────┬───────┘
         │                │               │
         └────────────────┴───────────────┘
                          │
                          ▼
              ┌───────────────────────┐
              │  RECIPROCAL RANK      │
              │  FUSION (RRF)         │
              │  k=60, merge top-50   │
              └───────────┬───────────┘
                          │
                          ▼
              ┌───────────────────────┐
              │  CROSS-ENCODER        │
              │  RE-RANKING           │
              │  BGE-Reranker-v2-M3   │
              │  Final Top-8 chunks   │
              └───────────┬───────────┘
                          │
                          ▼
              ┌───────────────────────┐
              │  CONTEXTUAL           │
              │  COMPRESSION          │
              │  (LLM-based context   │
              │   window pruning)     │
              └───────────┬───────────┘
                          │
                          ▼
              ┌───────────────────────┐
              │  LLaMA 3.1 8B         │
              │  GENERATION           │
              │  with CoT prompting   │
              │  + citation anchors   │
              └───────────────────────┘
```

### 5.2 HNSW Configuration (Qdrant)

```python
# Qdrant collection configuration
collection_config = {
    "vectors": {
        "dense": {
            "size": 1024,          # BGE-M3 output dim
            "distance": "Cosine",
            "hnsw_config": {
                "m": 32,           # Connections per node (higher = better recall, more memory)
                "ef_construct": 200, # Build quality (higher = better index quality)
                "full_scan_threshold": 10_000,  # Use HNSW above this count
                "on_disk": False    # Keep index in RAM for speed
            }
        },
        "sparse": {
            "index": {
                "full_scan_threshold": 5_000
            }
        }
    },
    "optimizers_config": {
        "indexing_threshold": 20_000,  # Flush threshold
        "memmap_threshold": 100_000    # Move to mmap above this
    },
    "quantization_config": {
        "scalar": {
            "type": "int8",            # 4x memory reduction
            "quantile": 0.99,
            "always_ram": True
        }
    },
    "payload_schema": {
        "doc_type": "keyword",
        "drug_name": "keyword",
        "submission_date": "datetime",
        "severity": "keyword",
        "anonymised": "bool"
    }
}
```

**Why M=32 and ef_construct=200?**
- M=32 gives ~98% recall@10 on medical text benchmarks vs M=16's ~94%
- ef_construct=200 amortizes build cost across millions of lookups
- Int8 scalar quantization cuts memory 4x with <1% recall loss on BGE-M3

### 5.3 Chunking Strategy

```
Document Ingestion
        │
        ▼
┌──────────────────────────────────────────────────────┐
│          HIERARCHICAL CHUNKING ENGINE                │
│                                                      │
│  Level 1: Section Detection                          │
│  ─ Uses heading patterns + TOC extraction            │
│  ─ Creates section-level "parent" nodes              │
│                                                      │
│  Level 2: Semantic Chunking                          │
│  ─ Splits at natural paragraph boundaries            │
│  ─ Target: 512 tokens ± 50 (overlap: 64 tokens)     │
│  ─ Never splits mid-sentence or mid-table            │
│                                                      │
│  Level 3: Sentence-level index                       │
│  ─ For high-precision citation retrieval             │
│  ─ Linked to parent chunk via foreign key            │
│                                                      │
│  Metadata Attached Per Chunk:                        │
│  { doc_id, page_no, section, chunk_idx,              │
│    token_count, has_table, has_figure,               │
│    pii_cleared: bool, anonymised_version: uuid }     │
└──────────────────────────────────────────────────────┘
```

**Parent-Child Retrieval:** When a child chunk is retrieved, the full parent section is passed to the LLM — giving narrow search precision with broad generation context.

### 5.4 PII/PHI Detection & Anonymisation Pipeline

```
Raw Document Text
        │
        ▼
┌────────────────────────────────────────────────────┐
│            PII/PHI DETECTION LAYER                 │
│                                                    │
│  Stage 1: Rule-Based Detection (Regex + Patterns)  │
│  ────────────────────────────────────────────────  │
│  • Aadhaar numbers: \d{4}\s\d{4}\s\d{4}           │
│  • PAN numbers: [A-Z]{5}[0-9]{4}[A-Z]             │
│  • Phone numbers: [+91|0]\d{10}                   │
│  • IP addresses, Email, Dates-of-birth             │
│  • Hospital MRN patterns                          │
│                                                    │
│  Stage 2: NER-Based Detection (spaCy + Custom)     │
│  ────────────────────────────────────────────────  │
│  • PERSON entity → patient/physician names         │
│  • ORG → hospital names (context-dependent)        │
│  • GPE → city/address when co-referenced           │
│  • Custom entity: PATIENT_ID, INVESTIGATOR_ID      │
│                                                    │
│  Stage 3: LLM-Based Contextual Detection           │
│  ────────────────────────────────────────────────  │
│  • Prompts LLaMA: "Identify any remaining PII/PHI  │
│    in the following text..."                       │
│  • Catches indirect identifiers (e.g., "the only   │
│    female patient in Jaipur trial")                │
│  • Confidence-scored; human review if conf < 0.7  │
│                                                    │
│  Stage 4: k-Anonymity Verification                 │
│  ────────────────────────────────────────────────  │
│  • Checks quasi-identifiers: age+gender+condition  │
│  • Enforces k≥5 (5 patients must share same        │
│    demographic combination before storage)         │
└─────────────────────┬──────────────────────────────┘
                      │
                      ▼
┌────────────────────────────────────────────────────┐
│            ANONYMISATION ENGINE                    │
│                                                    │
│  Strategy per PII Type:                           │
│  • Names → consistent pseudonym (AES-256 keyed    │
│    hash → name lookup table; same person = same   │
│    pseudonym across all documents for linkage)    │
│  • Dates → shifted ±14–30 days (uniform random,  │
│    reproducible per patient key)                   │
│  • Aadhaar/PAN → format-preserving encryption     │
│  • Addresses → generalised to district level      │
│  • Free-text narratives → redaction with [ANON-X] │
│    placeholder tokens                             │
│                                                    │
│  Irreversibility: Anonymised docs stored separately│
│  Raw docs stored in encrypted cold store;          │
│  key managed by HashiCorp Vault                    │
└────────────────────────────────────────────────────┘
```


### 5.6 SAE Duplicate Detection

```
Incoming SAE Report
        │
        ▼
┌───────────────────────────────────────────────┐
│  FEATURE EXTRACTION                           │
│  • Drug name (normalised via WHODD dictionary)│
│  • ATC code (WHO Anatomical Therapeutic Chem.)│
│  • MedDRA preferred term (LLM extracted)      │
│  • Reporter type (investigator/sponsor/patient)│
│  • Age band, sex, indication                  │
│  • Onset date (±7-day tolerance window)       │
└─────────────────────┬─────────────────────────┘
                      │
          ┌───────────┴───────────┐
          ▼                       ▼
┌──────────────────┐   ┌──────────────────────────┐
│ EXACT MATCH      │   │ FUZZY SEMANTIC MATCH      │
│ (Blocking stage) │   │ (Candidate stage)         │
│                  │   │                           │
│ Hash(drug +      │   │ Embed SAE narrative →      │
│ MedDRA term +    │   │ ANN search in Qdrant       │
│ onset_week +     │   │ ef=50, top-20 candidates   │
│ reporter_id)     │   │                           │
│                  │   │ BM25 sparse search over    │
│ → Instant exact  │   │ key clinical terms         │
│   duplicate flag │   │                           │
└─────────┬────────┘   └──────────┬───────────────┘
          │                        │
          └──────────┬─────────────┘
                     ▼
         ┌───────────────────────┐
         │  CROSS-ENCODER        │
         │  SIMILARITY SCORE     │
         │  (0.0 – 1.0)          │
         │                       │
         │  ≥ 0.92 → Duplicate   │
         │  0.75–0.91 → Review   │
         │  < 0.75 → Unique      │
         └───────────────────────┘
```

---

## 6. Module-Level Specifications

### 6.1 Module 1 — Document Ingestion & Preprocessing

**Input Formats Supported:** PDF, DOCX, XLSX, XML (eCTD format), HTML, TIFF (scanned)

**Processing Pipeline:**
```
Raw File (MinIO)
      │
      ▼
File Type Router
      │
   ┌──┴──┐
PDF │   DOCX│ XLSX│  XML│
      │
      ▼
PyMuPDF extraction (text + layout)
      │
      ├──► Text quality score < 0.6 → PaddleOCR fallback
      │
      ▼
Table detection (pdfplumber tabular extraction)
      │
      ▼
Figure detection → caption extraction
      │
      ▼
Normalise encoding (UTF-8, handle Devanagari)
      │
      ▼
Language detection (langdetect) → route Hindi sections
      │
      ▼
Hierarchical chunker → metadata tagging
      │
      ▼
PII/PHI pipeline → anonymised version
      │
      ├──► Store anonymised chunks → Qdrant + PostgreSQL
      └──► Store raw encrypted → MinIO cold tier
```

**Performance Target:** 500-page PDF processed in < 4 minutes end-to-end.

### 6.2 Module 2 — Completeness Assessment Engine

**Mechanism:** The engine maintains a structured checklist registry in PostgreSQL. Each application type (NDA, CTA, BA/BE study, etc.) has an associated checklist derived from Schedule Y, CDSCO guidance documents, and DTD schema.

```python
# Checklist enforcement logic (simplified)
class CompletenessChecker:
    def check(self, doc_id: str, app_type: ApplicationType) -> CheckReport:
        checklist = self.registry.get_checklist(app_type)
        extracted_fields = self.extractor.extract(doc_id)  # LLM + regex hybrid
        
        missing = []
        flagged = []
        
        for item in checklist.required_fields:
            value = extracted_fields.get(item.field_name)
            if value is None:
                missing.append(MissingField(field=item, severity="CRITICAL"))
            elif not item.validator(value):
                flagged.append(FlaggedField(field=item, value=value, 
                                            reason=item.validation_message))
        
        # LLM cross-check for semantic completeness
        narrative_check = self.llm.check_consistency(
            extracted_fields, checklist.semantic_rules
        )
        
        return CheckReport(
            missing_count=len(missing),
            flagged_count=len(flagged),
            completeness_score=self.score(missing, flagged, checklist),
            details=missing + flagged,
            narrative_observations=narrative_check,
            officer_recommendation=self.recommend(missing, flagged)
        )
```

**Checklist Coverage:**
The system utilizes **Dynamic Rule Templates** to ensure alignment with CDSCO guidelines, which are "dynamic in nature and may be amended from time to time." Rather than relying on a fixed number of fields, the PostgreSQL registry stores these checklists as modular templates. This allows the engine to dynamically pull relevant modules based on the submission type — for example, pulling a specific module for Class C Medical Devices and a different module for Vaccines — ensuring the system remains adaptable to regulatory changes.

### 6.3 Module 3 — SAE Classification Engine

**Severity Classification (WHO-UMC causality + CTCAE grading):**

```
Input: SAE Narrative + Structured Fields
            │
            ▼
  ┌─────────────────────────────────────────┐
  │  Multi-label Classification             │
  │  (LLaMA 3.1 8B)             │
  │                                         │
  │  Output Labels:                         │
  │  • Outcome: Death / Disability /        │
  │    Hospitalisation / Life-threatening / │
  │    Congenital anomaly / Other serious   │
  │                                         │
  │  • Causality: Certain / Probable /      │
  │    Possible / Unlikely / Unclassifiable │
  │                                         │
  │  • Relatedness: Drug A / Drug B / None  │
  │    (if polypharmacy)                    │
  │                                         │
  │  • MedDRA System Organ Class (SOC)      │
  │  • MedDRA Preferred Term (PT)           │
  │                                         │
  │  Confidence score per label             │
  │  Evidence spans cited from narrative    │
  └─────────────────────────────────────────┘
            │
            ▼
  ┌─────────────────────────────────────────┐
  │  Risk Pattern Detection                 │
  │                                         │
  │  • Disproportionality Analysis (PRR,    │
  │    ROR) against historical SAE database │
  │  • Signal detection: PRR > 2 AND        │
  │    chi-square > 4 → Flag as signal      │
  │  • Clustering: DBSCAN on SAE embeddings │
  │    to find emerging adverse event       │
  │    patterns across trials               │
  └─────────────────────────────────────────┘
```

### 6.4 Module 4 — Document Version Diffing

**Algorithm:** Semantic diff using both structural (Myers diff on extracted text) and semantic (cosine distance on section embeddings) comparison.

```
Version N (old)          Version N+1 (new)
      │                         │
      ▼                         ▼
Section extraction        Section extraction
      │                         │
      ├────────── Align sections (Hungarian algorithm on
      │           section heading similarity) ──────────┤
      │                         │
      ▼                         ▼
  Text diff (difflib)    Semantic diff
  • Line-level changes   • Embed each section
  • Insertions in green  • Cosine distance > 0.15
  • Deletions in red     • = "substantive change"
  • Moves detected       • Flag for officer attention
      │                         │
      └──────────┬──────────────┘
                 ▼
      ┌─────────────────────────┐
      │  LLM Summary of Changes │
      │  "Section 4.2 (Safety)  │
      │   was substantially     │
      │   revised: new contra-  │
      │   indication added for  │
      │   hepatic impairment"   │
      └─────────────────────────┘
```

### 6.5 Module 5 — Officer Dashboard & Q&A

The AI assistant allows officers to ask natural language questions over the document corpus:

**Example Officer Queries:**
- "Show all SAEs where causality is 'probable' or higher for Drug X since January 2024"
- "What is the recommended dose adjustment for renal impairment mentioned in the protocol?"
- "Compare the safety section changes between version 2 and version 4 of the NDA"
- "Are there any missing manufacturing details in the current submission?"

**Response Format:** Structured answer + cited source passages + confidence score + "Requires Human Verification" flag where confidence < 0.75.

---

## 7. Database Schema & Design

### 7.1 PostgreSQL Schema (Primary)

```sql
-- Core document registry
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    submission_id VARCHAR(64) NOT NULL,        -- SUGAM portal ref
    doc_type VARCHAR(32) NOT NULL,             -- NDA / CTA / SAE / PSUR
    drug_name VARCHAR(256),
    sponsor_id UUID REFERENCES sponsors(id),
    version_no INTEGER DEFAULT 1,
    parent_version_id UUID REFERENCES documents(id),
    raw_file_path TEXT,                        -- MinIO path (encrypted)
    anon_file_path TEXT,                       -- MinIO path (anonymised)
    status VARCHAR(32) DEFAULT 'PROCESSING',   -- PROCESSING/READY/FLAGGED/REVIEWED
    completeness_score FLOAT,
    pii_cleared BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    ingested_by UUID REFERENCES users(id),
    CONSTRAINT chk_doc_type CHECK (doc_type IN ('NDA','CTA','SAE','PSUR','BA_BE','AMENDMENT'))
);

-- Document chunks (for RAG)
CREATE TABLE document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    page_no INTEGER,
    section_title VARCHAR(512),
    content TEXT NOT NULL,                     -- Anonymised text
    token_count INTEGER,
    qdrant_point_id UUID,                      -- Link to vector store
    has_table BOOLEAN DEFAULT FALSE,
    has_figure BOOLEAN DEFAULT FALSE,
    UNIQUE(document_id, chunk_index)
);

-- SAE registry
CREATE TABLE serious_adverse_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id),
    drug_name VARCHAR(256) NOT NULL,
    atc_code VARCHAR(10),
    meddra_soc VARCHAR(128),
    meddra_pt VARCHAR(256),
    outcome VARCHAR(64),
    causality VARCHAR(32),
    onset_date DATE,
    report_date DATE,
    reporter_type VARCHAR(32),
    duplicate_of UUID REFERENCES serious_adverse_events(id),
    duplicate_confidence FLOAT,
    severity_label VARCHAR(32),               -- AI classified
    severity_confidence FLOAT,
    prr_score FLOAT,                          -- Proportional Reporting Ratio
    signal_detected BOOLEAN DEFAULT FALSE,
    requires_review BOOLEAN DEFAULT FALSE,
    CONSTRAINT chk_outcome CHECK (outcome IN ('DEATH','DISABILITY','HOSPITALIZATION','LIFE_THREATENING','CONGENITAL','OTHER'))
);

-- Completeness check reports
CREATE TABLE completeness_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id),
    app_type VARCHAR(32),
    completeness_score FLOAT NOT NULL,
    missing_fields JSONB,                     -- [{"field": "...", "severity": "..."}]
    flagged_fields JSONB,
    narrative_observations TEXT,
    officer_recommendation VARCHAR(32),       -- APPROVE / REJECT / QUERY / PAUSE_TRIAL
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    reviewed_by UUID REFERENCES users(id),
    review_decision VARCHAR(32),
    review_notes TEXT,
    reviewed_at TIMESTAMPTZ
);

-- Version diff records
CREATE TABLE document_diffs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    doc_v1_id UUID REFERENCES documents(id),
    doc_v2_id UUID REFERENCES documents(id),
    diff_summary TEXT,
    changed_sections JSONB,                   -- [{section, change_type, significance}]
    semantic_distance FLOAT,
    critical_changes BOOLEAN DEFAULT FALSE,
    generated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Audit log (append-only, hash-chained)
CREATE TABLE audit_events (
    id BIGSERIAL PRIMARY KEY,
    event_type VARCHAR(64) NOT NULL,
    actor_id UUID,
    resource_type VARCHAR(32),
    resource_id UUID,
    action VARCHAR(32),
    metadata JSONB,
    event_time TIMESTAMPTZ DEFAULT NOW(),
    prev_hash VARCHAR(64),                    -- SHA-256 of previous row
    row_hash VARCHAR(64)                      -- SHA-256 of this row
);

-- Row-level security
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
CREATE POLICY sponsor_isolation ON documents
    USING (sponsor_id = current_setting('app.current_sponsor')::uuid
           OR current_setting('app.role') = 'CDSCO_OFFICER');
```

### 7.2 Vector Store Schema (Qdrant)

```yaml
Collection: regulatory_docs
  - Point ID: uuid (matches document_chunks.qdrant_point_id)
  - Dense Vector: 1024-dim float32 (BGE-M3)
  - Sparse Vector: BM25 weights dict
  - Payload:
      doc_id: uuid
      doc_type: string (enum)
      drug_name: string
      submission_date: datetime
      section_title: string
      chunk_index: int
      severity: string | null
      anonymised: bool
      page_no: int
      has_table: bool

Collection: sae_embeddings  
  - Dense Vector: 1024-dim (SAE narrative embedding)
  - Payload: sae_id, drug_name, meddra_pt, onset_week, reporter_type
```

### 7.3 Redis Key Patterns

```
Sessions:       session:{user_id}:{session_uuid}     TTL: 8h
Rate limits:    rl:{user_id}:{endpoint}              TTL: 60s
Doc cache:      doc:summary:{doc_id}                 TTL: 24h
Completeness:   completeness:{doc_id}                TTL: 24h
LLM response:   llm:{query_hash}                     TTL: 6h
Task status:    task:{celery_task_id}                TTL: 48h
```

---

## 8. API Contract

### 8.1 Authentication

All API endpoints require JWT bearer token. Roles:
- `CDSCO_OFFICER` — full read + review decisions
- `SPONSOR` — submit documents, view own submissions
- `INVESTIGATOR` — submit SAE, view own cases
- `ADMIN` — system management only

### 8.2 Core Endpoints

```
POST   /api/v1/documents/ingest
       Body: { file: multipart, doc_type, submission_id, drug_name }
       Returns: { document_id, task_id, status: "QUEUED" }

GET    /api/v1/documents/{doc_id}/status
       Returns: { status, completeness_score, pii_cleared, processing_steps[] }

GET    /api/v1/documents/{doc_id}/summary
       Returns: { summary, key_findings[], missing_fields[], sae_count }

POST   /api/v1/documents/diff
       Body: { doc_v1_id, doc_v2_id }
       Returns: { changed_sections[], critical_changes, summary, diff_html }

POST   /api/v1/sae/submit
       Body: { narrative: text, structured_fields: object }
       Returns: { sae_id, severity_label, duplicate_check }

GET    /api/v1/sae/{sae_id}/classification
       Returns: { outcome, causality, meddra_pt, confidence, evidence_spans[] }

POST   /api/v1/query
       Body: { question: text, doc_ids?: uuid[], filters?: object }
       Returns: { answer, sources[], confidence, requires_review: bool }

POST   /api/v1/completeness/{doc_id}/check
       Returns: { score, missing[], flagged[], recommendation }

GET    /api/v1/dashboard/officer-summary
       Returns: { pending_count, flagged_saes, signal_alerts[], recent_activity[] }

POST   /api/v1/review/{doc_id}/decision
       Body: { decision: APPROVE|REJECT|QUERY|PAUSE_TRIAL, notes }
       Returns: { decision_id, audit_ref }
```

### 8.3 Streaming Endpoints

For long-running LLM generation, responses stream via Server-Sent Events:

```
GET    /api/v1/query/stream?question=...
       Content-Type: text/event-stream
       Events: { type: "token" | "source" | "done" | "error", data: string }
```

---

## 9. Security Architecture

### 9.1 Data Classification

```
┌───────────────────────────────────────────────────────┐
│  CLASSIFICATION TIERS                                 │
│                                                       │
│  TIER 1 — TOP SECRET                                 │
│  Raw documents containing PII/PHI                    │
│  • AES-256-GCM encrypted at rest (Vault-managed key) │
│  • Stored in MinIO cold tier (separate volume)        │
│  • Access: restricted to system process + Admin       │
│  • Retention: 10 years; purge on schedule             │
│                                                       │
│  TIER 2 — CONFIDENTIAL                               │
│  Anonymised documents, AI analysis, reports           │
│  • AES-256 at rest (LUKS volume encryption)          │
│  • TLS 1.3 in transit                                │
│  • Access: role-based (CDSCO officers, sponsors)     │
│                                                       │
│  TIER 3 — INTERNAL                                   │
│  Audit logs, system metrics, model artifacts          │
│  • Encrypted at rest; append-only audit log          │
│  • Access: Admin + monitoring only                    │
└───────────────────────────────────────────────────────┘
```

### 9.2 Authentication & Authorisation

```
User Login
    │
    ▼
LDAP/AD Integration (on-prem)
    │ credential verification
    ▼
Argon2id password hash check (if local fallback)
    │
    ▼
MFA Challenge (TOTP — Google Authenticator compatible)
    │
    ▼
JWT Issue (RS256 signed)
    │  access_token TTL: 15 min
    │  refresh_token TTL: 8 hours
    ▼
API Gateway (Nginx) — rate limiting: 100 req/min/user
    │
    ▼
FastAPI middleware → role extraction → RBAC enforcement
    │
    ▼
PostgreSQL Row-Level Security — final data isolation
```

### 9.3 Model Security

- **Prompt Injection Prevention:** All user inputs sanitised; system prompt sandboxed with `[INST]` delimiters; LLM output parsed against expected schema before serving
- **Model Artifact Integrity:** SHA-256 hash of GGUF model file verified on startup
- **Inference Isolation:** LLM inference runs in a separate process with restricted syscalls (seccomp profile)
- **No Training on User Data:** Fine-tuning occurs only on pre-approved synthetic + consented data; production data never touches training pipeline

### 9.4 Network Security

```
Internet → [BLOCKED — Air-gapped]

Internal Network:
  User Browser → HTTPS (TLS 1.3) → Nginx (port 443)
                                        │
                     ┌─────────────────┤
                     │                 │
              React static         FastAPI (8000)
              (served by Nginx)         │
                                   Internal network:
                                   Postgres :5432 (TLS required)
                                   Qdrant   :6333 (internal only)
                                   Redis    :6379 (AUTH + TLS)
                                   MinIO    :9000 (TLS + IAM)
                                   Vault    :8200 (mTLS)
```

### 9.5 Audit Trail Design (Hash-Chained)

Every database write, model inference, PII detection event, and officer decision is recorded:

```python
def append_audit_event(event: AuditEvent) -> None:
    prev = db.query("SELECT row_hash FROM audit_events ORDER BY id DESC LIMIT 1")
    prev_hash = prev.row_hash if prev else "GENESIS"
    
    row_data = f"{event.event_type}|{event.actor_id}|{event.resource_id}|{event.event_time}"
    row_hash = sha256(f"{prev_hash}:{row_data}".encode()).hexdigest()
    
    db.execute("""
        INSERT INTO audit_events (event_type, actor_id, resource_type, resource_id, 
                                   action, metadata, prev_hash, row_hash)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
    """, event.event_type, event.actor_id, ..., prev_hash, row_hash)
```

Any tampering with past audit events breaks the hash chain and is immediately detectable.

---

## 10. Performance Optimization Techniques

### 10.1 LLM Inference Optimization

| Technique | Implementation | Gain |
|---|---|---|
| Q4_K_M quantization | GGUF format via llama.cpp | 4x memory, <2% quality loss |
| Flash Attention 2 | llama.cpp compiled with CUDA | 2–3x throughput |
| Speculative decoding | Draft model: LLaMA 1B, target: 8B | 2.5x token/s |
| Prefix caching | KV cache for system prompt prefix | -40% TTFT for repeated queries |
| Batched inference | Max batch=8 via continuous batching | ~4x GPU utilisation |
| Response caching | Redis LRU cache on query SHA-256 | 100x for repeated queries |

### 10.2 Retrieval Optimization

| Technique | Detail | Effect |
|---|---|---|
| HNSW ef=200 at build, ef=100 at query | Quality/speed tradeoff | <5ms for top-20 at 1M vectors |
| Int8 scalar quantization in Qdrant | 4x memory savings | Fit 4M vectors in 16 GB RAM |
| Async parallel retrieval | Dense + sparse + structured retrieval concurrent | 3x faster than sequential |
| Query result caching | 6-hour TTL on identical queries | Near-zero latency for popular queries |
| Payload indexing | Indexed: doc_type, drug_name, submission_date | 10–100x filter speed |

### 10.3 Document Processing Optimization

```
Optimization 1: Parallel chunk processing
  - Celery workers process chunks in parallel (8 workers)
  - Each worker handles 64 chunks/batch
  - GPU embedding: BGE-M3 batched at 64 sentences/forward pass

Optimization 2: Progressive processing
  - First pass: structural extraction + completeness (< 30 seconds)
  - Second pass: PII detection (background, 1–2 min)
  - Third pass: full embedding + indexing (background, 2–4 min)
  - Officer sees preliminary results immediately

Optimization 3: Incremental diffing
  - Version diffs cached; only changed sections re-processed

Optimization 4: Warm model loading
  - LLaMA stays loaded in VRAM during working hours
  - Embedding model hot-swapped only when needed (PCIe: 2s swap)
```

### 10.4 Database Optimization

```sql
-- Partial indexes for common officer queries
CREATE INDEX idx_docs_pending ON documents(created_at DESC)
    WHERE status = 'READY' AND completeness_score < 0.85;

CREATE INDEX idx_sae_signals ON serious_adverse_events(drug_name, meddra_pt)
    WHERE signal_detected = TRUE;

CREATE INDEX idx_chunks_doc ON document_chunks(document_id, chunk_index);

-- Materialised view for officer dashboard (refreshed every 5 min)
CREATE MATERIALIZED VIEW officer_dashboard_stats AS
SELECT
    COUNT(*) FILTER (WHERE status = 'READY') AS pending_review,
    COUNT(*) FILTER (WHERE completeness_score < 0.7) AS incomplete_docs,
    COUNT(*) FILTER (WHERE signal_detected) AS sae_signals,
    AVG(completeness_score) AS avg_completeness
FROM documents d
LEFT JOIN serious_adverse_events s ON s.document_id = d.id;
```

---

## 11. System Flow Diagrams

### 11.1 Complete End-to-End Flow

```
╔═══════════════════════════════════════════════════════════════════════════╗
║              CDSCO RegIntel — Complete Processing Flow                   ║
╠═══════════════════════════════════════════════════════════════════════════╣
║                                                                           ║
║  PHARMA SPONSOR / INVESTIGATOR                                           ║
║  ┌──────────────────────────────────────────────────────────────────┐   ║
║  │ 1. Upload NDA (500-page PDF) + SAE Report via web portal         │   ║
║  └───────────────────────────────┬──────────────────────────────────┘   ║
║                                  │ HTTPS POST /api/v1/documents/ingest  ║
║                                  ▼                                       ║
║  INGESTION LAYER                                                         ║
║  ┌──────────────────────────────────────────────────────────────────┐   ║
║  │ 2. File stored in MinIO (raw, encrypted, Tier-1)                 │   ║
║  │ 3. Celery task enqueued → immediate task_id returned to client   │   ║
║  └───────────────────────────────┬──────────────────────────────────┘   ║
║                                  │ Async Celery worker picks up         ║
║                                  ▼                                       ║
║  PROCESSING PIPELINE                                                     ║
║  ┌──────────────────────────────────────────────────────────────────┐   ║
║  │ 4a. PyMuPDF extracts text + tables + figures                     │   ║
║  │ 4b. PaddleOCR for scanned pages (quality score < 0.6)           │   ║
║  │ 4c. Language detection → Hindi sections routed separately        │   ║
║  │ 4d. Hierarchical chunker → 512-token chunks with metadata        │   ║
║  └───────────────────────────────┬──────────────────────────────────┘   ║
║                                  │                                       ║
║                     ┌────────────┴────────────┐                         ║
║                     ▼                          ▼                         ║
║  PII/PHI PIPELINE              COMPLETENESS ENGINE                      ║
║  ┌──────────────────┐          ┌──────────────────────────────┐        ║
║  │ 5a. Regex PII    │          │ 6a. Load Schedule Y checklist │        ║
║  │ 5b. spaCy NER    │          │ 6b. LLM + regex field extract │        ║
║  │ 5c. LLM context  │          │ 6c. k-anonymity check        │        ║
║  │ 5d. k-anon verify│          │ 6d. Generate completeness     │        ║
║  │ 5e. Pseudonymise │          │     report + score            │        ║
║  └────────┬─────────┘          └──────────────┬───────────────┘        ║
║           │                                    │                         ║
║           ▼                                    ▼                         ║
║  ┌──────────────────────────────────────────────────────────────────┐   ║
║  │ 7. BGE-M3 embedding of anonymised chunks (batch=64, GPU)         │   ║
║  │ 8. Upsert to Qdrant HNSW index + BM25 inverted index            │   ║
║  │ 9. Store metadata in PostgreSQL document_chunks table            │   ║
║  └───────────────────────────────┬──────────────────────────────────┘   ║
║                                  │ If doc_type == SAE                   ║
║                                  ▼                                       ║
║  SAE CLASSIFICATION                                                      ║
║  ┌──────────────────────────────────────────────────────────────────┐   ║
║  │ 10a. LLaMA 3.1 8B classifies: outcome, causality, MedDRA        │   ║
║  │ 10b. Duplicate detection: exact hash + HNSW ANN + cross-encoder  │   ║
║  │ 10c. PRR / ROR signal calculation against historical SAE DB      │   ║
║  │ 10d. DBSCAN clustering for emerging pattern detection            │   ║
║  └───────────────────────────────┬──────────────────────────────────┘   ║
║                                  │                                       ║
║                                  ▼                                       ║
║  CDSCO OFFICER DASHBOARD                                                 ║
║  ┌──────────────────────────────────────────────────────────────────┐   ║
║  │ 11. Officer receives notification: case ready for review         │   ║
║  │ 12. Dashboard shows:                                             │   ║
║  │     • 3-paragraph AI summary of NDA                             │   ║
║  │     • Completeness score: 94% (2 missing fields listed)         │   ║
║  │     • SAE count: 1 (Hospitalisation — High Risk — Not duplicate) │   ║
║  │     • Signal alert: PRR=3.2 for cardiac SOC events              │   ║
║  │     • Version diff: 3 substantive changes in safety section     │   ║
║  │ 13. Officer asks follow-up Q: "What was the dose in patient 4?" │   ║
║  │     → Hybrid RAG retrieves answer with page citation            │   ║
║  └───────────────────────────────┬──────────────────────────────────┘   ║
║                                  │ Officer clicks decision button        ║
║                                  ▼                                       ║
║  DECISION & STORAGE                                                      ║
║  ┌──────────────────────────────────────────────────────────────────┐   ║
║  │ 14. Decision recorded: APPROVE / REJECT / QUERY / PAUSE_TRIAL   │   ║
║  │ 15. Audit event written (hash-chained, tamper-evident)           │   ║
║  │ 16. Anonymised structured data → CDSCO drug safety database     │   ║
║  │ 17. Raw PII data → cold tier (encrypted, retention policy set)  │   ║
║  └──────────────────────────────────────────────────────────────────┘   ║
╚═══════════════════════════════════════════════════════════════════════════╝
```

### 11.2 Hybrid RAG Query Flow

```
Officer Query: "Are there any serious cardiac events in NDA-2024-1143?"
                                │
                                ▼
                    ┌───────────────────────┐
                    │ Query Pre-processing  │
                    │ • Entity extraction   │
                    │ • Filter: doc NDA-    │
                    │   2024-1143 + cardiac │
                    │ • Expand: "cardiac"→  │
                    │   ["cardiotoxic",     │
                    │    "myocardial",      │
                    │    "arrhythmia"]      │
                    └──────────┬────────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                 ▼
     Dense (HNSW)        Sparse (BM25)     SQL Metadata
     ef_search=100       top-20 by TF-IDF  WHERE sae.drug
     top-20 by cosine    on expanded query  = 'drug_in_NDA'
     similarity          terms              AND meddra_soc
                                           = 'CARDIAC'
              └────────────────┼────────────────┘
                               ▼
                        RRF Merge (k=60)
                        Deduplicate → 35 candidates
                               │
                               ▼
                    Cross-Encoder Re-rank
                    BGE-Reranker-v2-M3
                    Score all 35 pairs
                    Select top-8 chunks
                               │
                               ▼
                    Contextual Compression
                    "Prune to cardiac-relevant
                     sentences only" via LLM
                               │
                               ▼
                    ┌───────────────────────┐
                    │  LLaMA 3.1 8B         │
                    │  Context: 8 chunks    │
                    │  + system prompt      │
                    │  + CoT instruction    │
                    │                       │
                    │  Output:              │
                    │  "Yes. Section 7.3    │
                    │  (page 214) reports   │
                    │  2 SAEs classified as │
                    │  'cardiac arrhythmia' │
                    │  (MedDRA PT). Causal- │
                    │  ity: possible (1),   │
                    │  unlikely (1). PRR    │
                    │  signal: 2.1 [p.214,  │
                    │  SAE report SAE-0047] │
                    │  Confidence: 0.93"    │
                    └───────────────────────┘
```

---

## 12. Deployment Architecture

### 12.1 Docker Compose Services

```yaml
services:

  nginx:
    image: nginx:1.27-alpine
    ports: ["443:443"]
    volumes: [./nginx.conf, ./ssl/]
    depends_on: [frontend, backend]

  frontend:
    build: ./frontend
    # React build served by Nginx; this is dev only

  backend:
    build: ./backend
    environment:
      - DATABASE_URL=postgresql://...
      - REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
      - VAULT_ADDR=http://vault:8200
      - MINIO_ENDPOINT=minio:9000
      - QDRANT_HOST=qdrant
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              device_ids: ['0']
              capabilities: [gpu]

  llm-worker:
    build: ./llm_worker
    command: python -m llm_server --model /models/llama-3.1-8b-q4.gguf
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              device_ids: ['0']
              capabilities: [gpu]

  celery-worker:
    build: ./backend
    command: celery -A app.tasks worker --concurrency=8 --queues=ingestion,sae,embedding
    depends_on: [redis, postgres, qdrant]

  postgres:
    image: postgres:16-alpine
    volumes: [pgdata:/var/lib/postgresql/data]
    environment:
      POSTGRES_DB: cdsco_regintel
      POSTGRES_PASSWORD: ${PG_PASSWORD}
    command: >
      postgres
        -c ssl=on
        -c ssl_cert_file=/etc/ssl/server.crt
        -c ssl_key_file=/etc/ssl/server.key
        -c log_statement=all
        -c shared_preload_libraries=pg_stat_statements

  qdrant:
    image: qdrant/qdrant:v1.9.0
    volumes: [qdrantdata:/qdrant/storage]
    environment:
      QDRANT__SERVICE__API_KEY: ${QDRANT_API_KEY}

  redis:
    image: redis:7-alpine
    command: redis-server --requirepass ${REDIS_PASSWORD} --appendonly yes

  minio:
    image: minio/minio:latest
    command: server /data --console-address ":9001"
    volumes: [miniodata:/data]
    environment:
      MINIO_ROOT_USER: ${MINIO_ACCESS_KEY}
      MINIO_ROOT_PASSWORD: ${MINIO_SECRET_KEY}

  vault:
    image: hashicorp/vault:1.17
    cap_add: [IPC_LOCK]
    volumes: [vaultdata:/vault/data]

  prometheus:
    image: prom/prometheus:v2.51
    volumes: [./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml]

  grafana:
    image: grafana/grafana:10.4
    volumes: [grafanadata:/var/lib/grafana]
    ports: ["3001:3000"]          # Internal monitoring only
```

### 12.2 Model Files Layout

```
/models/
├── llama-3.1-8b-q4_k_m.gguf          # 5.5 GB — main LLM
├── llama-3.1-8b-regintel-lora.gguf   # LoRA weights (merged)
├── bge-m3/                            # Embedding model
│   ├── config.json
│   ├── pytorch_model.bin
│   └── tokenizer/
├── bge-reranker-v2-m3/                # Cross-encoder
└── spacy/
    ├── en_core_web_trf/               # Base NER
    └── en_medical_ner_custom/         # Custom medical NER
```

### 12.3 Backup Strategy

```
Backup Schedule:
  PostgreSQL:    pg_dump → MinIO cold tier (daily, retain 90 days)
  Qdrant:        Snapshot API → MinIO (daily, retain 30 days)
  MinIO:         MinIO replication → NAS (real-time, versioned)
  Vault:         Vault snapshot → encrypted USB (weekly, offsite)
  Audit SQLite:  rsync → NAS (real-time, append-only, no overwrites)
  Model files:   Hashed + stored on NAS (version-locked)
```

---

## 13. Non-Functional Requirements

| NFR | Target | Measurement |
|---|---|---|
| P50 query response (Q&A) | < 8 seconds | 95th percentile over 30 days |
| P99 query response (Q&A) | < 20 seconds | 95th percentile |
| Document ingestion (500-page PDF) | < 4 minutes | 90th percentile |
| SAE classification latency | < 45 seconds | 90th percentile |
| Duplicate detection accuracy | > 98.5% precision, > 96% recall | Monthly evaluation |
| PII recall | > 99.5% | Weekly red-team audit |
| System availability | 99.5% (< 44h downtime/year) | Uptime monitoring |
| Concurrent users | 50 simultaneous | Load test via Locust |
| GPU utilisation | < 85% sustained | Prometheus metrics |
| Data at rest encryption | AES-256-GCM | FIPS 140-2 compliant |
| Audit log integrity | 100% hash-chain valid | Daily verification job |
| DPDP Act compliance | Zero PII in anonymised store | Automated quarterly scan |

---

## 14. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| LLM hallucination in officer summary | Medium | High | Citation anchors mandatory; confidence < 0.75 triggers human review flag |
| PII leakage through LLM inference | Low | Critical | LLM never sees unanonymised text; PII pipeline runs before LLM |
| GPU VRAM exhaustion causing OOM | Medium | Medium | Memory budget enforced; circuit breaker queues requests > 8 concurrent |
| HNSW index corruption on crash | Low | High | Qdrant WAL + daily snapshots; rebuild from PostgreSQL source of truth |
| Single point of failure (single GPU) | High | High | Offline queue with 4h SLA; critical SAEs bypass LLM via rule-based fallback |
| Prompt injection via malicious document content | Medium | High | Input sanitisation; LLM in sandbox process; output schema validation |

---

## 15. Appendix

### A. Glossary

- **CDSCO:** Central Drugs Standard Control Organisation
- **SUGAM:** CDSCO's e-portal for regulatory submissions
- **NDA:** New Drug Application
- **CTA:** Clinical Trial Application
- **SAE:** Serious Adverse Event
- **PSUR:** Periodic Safety Update Report
- **HNSW:** Hierarchical Navigable Small World (graph-based ANN algorithm)
- **RRF:** Reciprocal Rank Fusion (score fusion for hybrid retrieval)
- **PRR:** Proportional Reporting Ratio (pharmacovigilance disproportionality metric)
- **MedDRA:** Medical Dictionary for Regulatory Activities
- **BGE-M3:** BAAI General Embedding Multi-Lingual Multi-Functionality model
- **DPDP:** Digital Personal Data Protection Act 2023

### B. Open Source Licenses Summary

All components use permissively licensed or Apache 2.0 / MIT software. LLaMA 3.1 is used under Meta's Community License (permits deployment for < 700M MAU). BGE-M3 and BGE-Reranker are MIT licensed.

### C. Future Roadmap (v2.0)

- Multi-GPU scaling (NVLink or PCIe switching for 2× L4)
- Integration with WHO-UMC VigiBase (offline quarterly snapshot sync)
- Automated PSUR generation from SAE time-series
- Digital signature integration for officer decisions (DSC/eSign)
- Federated learning for multi-site SAE pattern learning without data sharing

---

*Document End*
*CDSCO RegIntel PRD v1.0 — Prepared for IndiaAI Hackathon 2026*
*Classification: Internal — Confidential*
