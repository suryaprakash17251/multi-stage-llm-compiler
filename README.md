# 🤖 App Compiler

A production-grade, multi-stage compilation pipeline that translates open-ended natural language prompts into complete, strictly validated, and syntactically verified full-stack web applications (FastAPI backend + SQL Migrations + React pages).

> **Note on Security & Costs:** This repository does **not** expose private API keys. It is designed to work out-of-the-box with standard environment variables, and the Live Demo UI includes a **"Bring-Your-Own-Key" (🔑)** option so evaluators can run prompts using their own Groq or OpenAI keys for unlimited testing at $0 cost to the creator.

---

## 🏛️ System Architecture

Rather than relying on a fragile single-prompt generation, this system acts like a **structured compiler**. It breaks down the generation, structures intermediate formats, cross-references layers for consistency, and validates the output syntax using a deterministic local Python AST checking and auto-repair engine.

```mermaid
graph TD
    NL[Natural Language Prompt] -->|Stage 1| Intent[Intent Schema]
    Intent -->|Stage 2| Design[System Design Schema]
    
    subgraph Stage 3: Parallel Generation
        Design --> UI_Gen[UI Schema]
        Design --> API_Gen[API Schema]
        Design --> DB_Gen[DB Schema]
        Design --> Auth_Gen[Auth Schema]
    end
    
    UI_Gen & API_Gen & DB_Gen & Auth_Gen -->|Stage 4| Refine[Cross-Layer Refinement]
    
    subgraph Stage 5: Core Repair Loop
        Refine --> Validate{Local AST Validator}
        Validate -->|Errors Found| PythonRepair[Deterministic Python Repair]
        PythonRepair -->|Incomplete?| LLMRepair[Precision LLM Repair]
        LLMRepair --> Validate
        Validate -->|All Checks Passed| ExecReady[Consistent Verified Schemas]
    end
    
    ExecReady -->|Stage 6| Runtime[Runtime Executor]
    Runtime -->|Verify Compilation| Final[Working Application Code]
```

---

## 📂 Project Directory Structure

```text
app-compiler/
│
├── requirements.txt         # Core dependencies (FastAPI, Streamlit, Pydantic, etc.)
├── .env.example             # Safe environment variable configuration template
├── .env                     # Your local secrets (Not committed to Git)
├── render.yaml              # Cloud deployment manifest
├── README.md                # System documentation
│
├── backend/
│   ├── __init__.py
│   ├── main.py              # FastAPI server → /generate, /health, /docs
│   ├── schemas.py           # Strict Pydantic contracts for every compilation layer
│   │
│   ├── pipeline/
│   │   ├── __init__.py
│   │   ├── llm.py           # Robust LLM connector (5-attempt backoff + random jitter)
│   │   ├── stage1_intent.py # Parses NL → structured Pydantic intent
│   │   ├── stage2_design.py # Designs layouts, data flows, and role access permissions
│   │   ├── stage3_schema.py # Generates independent parallel schemas (UI, API, DB, Auth)
│   │   ├── stage4_refine.py # Performs cross-layer alignment & consistency checks
│   │   ├── stage5_validate.py # Static validator (UI-API mapping, field/role declarations)
│   │   ├── repair.py        # CORE: Automated Python + targeted LLM repair engine
│   │   └── runner.py        # Pipeline orchestrator, metrics aggregator & timer
│   │
│   ├── runtime/
│   │   └── executor.py      # Translates schemas to FastAPI code, runs local Python compile() checks
│   │
│   └── eval/
│       ├── run_eval.py      # Automated benchmark runner (20-prompt dataset)
│       └── cost_analysis.py # Cost vs. Quality matrix & tradeoff report generator
│
└── frontend/
    ├── app.py               # Streamlit Developer Dashboard (Live workspace)
    └── .streamlit/
        ├── config.toml      # Headless Streamlit parameters
        └── secrets.toml     # Backend URL configurations
```

---

## 🛠️ The Core Verification & Auto-Repair Loop

### 1. Multi-Stage Pipeline (Single Prompt = Rejection)
1. **Intent Extraction:** Converts ambiguous user prompts into clean arrays of entities, features, roles, and business rules.
2. **System Design:** Architects pages, maps data flows, sets up integrations, and structures role permissions.
3. **Parallel Generation:** Threads generate UI layout (pages & components), REST API endpoints, SQL relations/tables, and JWT auth rules simultaneously.
4. **Refinement:** A single LLM pass aligns components with API paths and SQL columns.
5. **Validation:** Checks five core areas: component-to-endpoint mapping, endpoint-to-table field type safety, role safety, JWT rule coverage, and database primary/foreign keys.

### 2. Validation & Repair Engine (Core Strength)
When inconsistencies or errors are detected, the compiler doesn't throw a blind retry. It attempts to repair them in **two consecutive tiers**:
* **Tier 1: Deterministic Python Repairs:** Simple missing primary keys, undeclared auth roles, or missing endpoint rules are fixed immediately in native Python code. This operates at **$0 cost** and **<1ms latency**.
* **Tier 2: Targeted LLM Repair:** For complex inconsistencies (e.g. nested validation failures), the system takes the validation logs and current schemas and prompts the LLM to patch *only* the erroneous section, preserving the remaining valid code.

### 3. Execution Awareness
The pipeline does not assume the output is functional. Stage 6 (`backend/runtime/executor.py`) compiles the generated FastAPI python code using the Python parser (`compile(code, mode="exec")`). If there are syntax issues, undefined classes, or missing dependencies, the compiler catches the error and marks the schema as non-executable.

---

## 🚀 Setup & Execution Guide

### 📋 Prerequisites
* Python `3.9+` (tested on `3.11`)
* Groq or OpenAI API Key (configured as `OPENAI_API_KEY`)

### 1. Clone & Environment Setup
Navigate to the root directory and copy the environment variables:
```bash
cp .env.example .env
```
Open `.env` and fill in your keys:
```env
OPENAI_API_KEY=gsk_your_groq_key_or_sk_your_openai_key
MODEL=llama-3.1-8b-instant
BACKEND_URL=http://localhost:8000
```

### 2. Launch the Application

#### A. Start the FastAPI Backend
```bash
venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
* Backend live at `http://127.0.0.1:8000`
* Swagger docs available at `http://127.0.0.1:8000/docs`

#### B. Start the Streamlit Developer Dashboard (New Terminal Window)
```bash
venv\Scripts\streamlit run frontend/app.py
```
* Dashboard live at `http://localhost:8501`

---

## 📊 Benchmarking & Performance Reports

We have preconfigured a dataset of **10 real product prompts** and **10 edge cases** (vague, conflicting, incomplete requirements) to measure compiler resilience.

### 1. Run the Evaluation Benchmarks
```bash
venv\Scripts\python backend/eval/run_eval.py
```
This runs the full suite and outputs results to `eval_results.json`.

### 2. Generate the Cost vs Quality Analysis Report
```bash
venv\Scripts\python backend/eval/cost_analysis.py
```
This parses the benchmark output and writes a beautiful markdown report directly to `COST_QUALITY_REPORT.md` analyzing token overhead, latency, and success rates under different model routing strategies (Premium vs. Light vs. Hybrid).

### 3. Run Unit Tests
```bash
venv\Scripts\python -m pytest
```

---

## 🧠 Advanced Engineering & LLM Control
* **Staggered Backoff + Jitter:** Groq rate limits are strictly enforced. To prevent parallel Stage 3 threads from triggering concurrent `429` locks, calls use a jittered exponential backoff that naturally staggers parallel network requests.
* **Truncated JSON Recovery:** If the LLM output is truncated due to context limit cutoffs, a custom bracket stack analyzer (`_fix_truncated_json`) reconstructs the trailing JSON structure dynamically, maintaining syntax safety without failing.
