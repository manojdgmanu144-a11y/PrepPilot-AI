# PrepPilot AI

**Agentic RAG-Based Intelligent Interview Trainer**  
IBM SkillsBuild AICTE Internship 2026 — Problem Statement #22

---

## Overview

PrepPilot AI is a full-stack AI-powered interview preparation platform that:

- **Analyses your resume** and extracts skills, projects and experience using PyMuPDF
- **Generates personalised interview questions** using IBM Granite (`ibm/granite-4-h-small`) via watsonx.ai, grounded by a 116-chunk RAG knowledge base
- **Conducts a mock interview** with one question at a time, AI-powered answer evaluation and constructive feedback
- **Scores answers** on a five-dimension rubric: technical correctness, relevance, conceptual understanding, completeness, communication clarity
- **Shows full results** including per-question breakdowns, strengths, weaknesses and improved sample answers
- **Skill gap analysis** — identifies weak topics and missing concepts from interview history
- **Personalised learning roadmap** — IBM Granite generates targeted learning items from your skill gaps
- **Analytics dashboard** — session history, score trends, category breakdowns, performance charts

> **Live IBM Granite status:** `AI_MOCK_MODE=false`, `watsonx_configured=true`, `model=ibm/granite-4-h-small`  
> All AI responses in production are real IBM Granite generations — never unlabelled mock output.

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Vite 5, Tailwind CSS 3, React Router 6, Recharts, Zustand |
| Backend | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2 (async) |
| AI | IBM Granite (`ibm/granite-4-h-small`) via `ibm-watsonx-ai` SDK |
| RAG | ChromaDB 0.5, `sentence-transformers/all-MiniLM-L6-v2` (local offline) |
| Database | SQLite (application data) + ChromaDB (vector store) |
| PDF | PyMuPDF (fitz) |

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- An IBM Cloud account with watsonx.ai access (or use `AI_MOCK_MODE=true` for dev mode)

### 1. Clone & navigate

```powershell
git clone https://github.com/your-username/preppilot-ai.git
cd preppilot-ai
```

### 2. Backend setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env — add your IBM credentials or set AI_MOCK_MODE=true for dev mode

# Start the backend
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

### 4. Open the application

- **Frontend:** http://localhost:5173
- **API docs (Swagger):** http://localhost:8000/docs
- **Health check:** http://localhost:8000/api/v1/health
- **Config check:** http://localhost:8000/api/v1/health/config

---

## IBM watsonx.ai Setup

1. Create a free IBM Cloud account at https://cloud.ibm.com
2. Create a watsonx.ai project at https://www.ibm.com/watsonx
3. Generate an API key in IBM Cloud IAM
4. Copy your Project ID from the watsonx.ai project settings
5. Add to `backend/.env`:

```env
WATSONX_API_KEY=your_api_key
WATSONX_PROJECT_ID=your_project_id
WATSONX_URL=https://us-south.ml.cloud.ibm.com
AI_MOCK_MODE=false
```

**Important:** Use `https://us-south.ml.cloud.ibm.com` (not `https://us-south.ml.ibm.com`). The region must match your project region.

---

## Development Mock Mode

Set `AI_MOCK_MODE=true` in `backend/.env` to run all AI features with static mock responses.  
This allows full UI development and testing without IBM credentials.  
Mock mode is logged at startup and shown as an amber "Mock Mode" badge in the UI header — it cannot be used accidentally in production without being clearly visible.  
Every mock response includes `mock_mode: true` — real and mock responses are never mixed silently.

---

## Running Tests

```powershell
cd backend
.\venv\Scripts\Activate.ps1
pytest -v
```

**Current test results: 131 / 131 passing** (Python 3.11.9, pytest 8.2.2)

| Test file | Tests | Coverage |
|-----------|-------|----------|
| `test_health.py` | 3 | Health endpoints, root |
| `test_profiles.py` | 8 | Profile CRUD, validation, duplicate guard |
| `test_resume.py` | 8 | PDF upload, extraction, apply, delete |
| `test_ai.py` | 24 | Question generation, evaluation, JSON repair, role slug, params |
| `test_rag.py` | 17 | Chunker, vector store, ingestion, RAG generate |
| `test_interview.py` | 13 | Session lifecycle, evaluation persistence, guards |
| `test_analytics.py` | 14 | Dashboard stats, performance data, skill gaps, history |
| `test_roadmap.py` | 11 | Roadmap generation, item fields, progress updates |
| `test_granite_client.py` | 33 | Client init, error classification, retries, model checks |

Frontend production build:

```powershell
cd frontend
npm run build
```

✅ Builds clean — 2217 modules transformed, 803 kB bundle.

---

## End-to-End QA

A full journey QA script is provided at `backend/qa_full_journey.py`. It calls every real API endpoint from health check through roadmap generation using live IBM Granite.

```powershell
# Backend must be running first
cd backend
.\venv\Scripts\Activate.ps1
python qa_full_journey.py
```

**Latest result: 61 / 61 PASS** (all with `AI_MOCK_MODE=false`, live IBM Granite)

---

## Project Structure

```
preppilot-ai/
├── backend/
│   ├── app/
│   │   ├── api/v1/                 # REST route handlers
│   │   │   ├── health.py           # GET /health, GET /health/config
│   │   │   ├── profiles.py         # POST/GET/PATCH /profiles
│   │   │   ├── resume.py           # POST /resume/upload, /resume/apply, DELETE /resume
│   │   │   ├── ai.py               # GET /ai/status, POST /ai/generate-questions, /ai/evaluate-answer
│   │   │   ├── knowledge.py        # POST /knowledge/ingest, /knowledge/search, GET /knowledge/stats
│   │   │   ├── rag.py              # POST /rag/generate
│   │   │   ├── interviews.py       # POST /interviews/start, /answer, /complete, GET /interviews/{id}
│   │   │   ├── analytics.py        # GET /analytics/dashboard, /performance, /skill-gaps, /history
│   │   │   └── roadmap.py          # GET /roadmap, POST /roadmap/generate, PATCH /roadmap/{id}/progress
│   │   ├── services/               # Business logic
│   │   │   ├── question_service.py # Granite question gen + RAG, JSON normalization
│   │   │   ├── evaluation_service.py # 5-dimension rubric evaluation
│   │   │   ├── interview_service.py  # Session orchestration
│   │   │   ├── rag_service.py      # 2-stage RAG retrieval, role filtering
│   │   │   ├── roadmap_service.py  # Granite roadmap gen, skill gap analysis
│   │   │   └── analytics_service.py
│   │   ├── crud/                   # Database read/write operations
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   ├── schemas/                # Pydantic request/response schemas
│   │   ├── ai/                     # Embeddings, vector store, mock AI, prompts
│   │   ├── ingestion/              # RAG chunker, ingest pipeline, 11 KB docs
│   │   ├── core/
│   │   │   └── granite_client.py   # IBM watsonx.ai SDK wrapper, retry, async
│   │   └── utils/
│   │       ├── json_repair.py      # Granite JSON recovery (fences, primed arrays, wrapper keys)
│   │       └── pdf_validator.py    # PDF upload validation
│   ├── tests/                      # pytest test suite — 131 tests
│   ├── qa_full_journey.py          # End-to-end API journey test (61 steps)
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    └── src/
        ├── pages/
        │   ├── LandingPage.jsx
        │   ├── auth/ProfileSetupPage.jsx
        │   ├── dashboard/DashboardPage.jsx      # Analytics, session history, roadmap link
        │   ├── resume/ResumeUploadPage.jsx
        │   ├── preparation/InterviewPrepPage.jsx # RAG toggle, source citations
        │   ├── analysis/KnowledgeBasePage.jsx
        │   ├── interview/MockInterviewPage.jsx   # Live interview, Granite timing hints
        │   ├── interview/ResultsPage.jsx         # Per-question accordion, scores
        │   ├── analysis/SkillGapPage.jsx
        │   ├── roadmap/RoadmapPage.jsx
        │   └── NotFoundPage.jsx
        ├── services/               # Axios API clients (api.js with 120 s AI timeout)
        ├── store/                  # Zustand global state
        └── components/             # Layout (mobile hamburger), shared UI
```

---

## API Endpoints

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/health` | Basic health check |
| GET | `/api/v1/health/config` | watsonx config, mock mode, model ID |

### Profiles

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/profiles` | Create candidate profile |
| GET | `/api/v1/profiles/{id}` | Get profile (includes `has_resume` flag) |
| PATCH | `/api/v1/profiles/{id}` | Partial update profile |

### Resume

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/resume/upload/{profile_id}` | Upload PDF, extract fields (returns extracted data, does **not** save to profile) |
| POST | `/api/v1/resume/apply` | Apply (possibly user-edited) extracted data to profile; sets `has_resume=true` |
| DELETE | `/api/v1/resume/{profile_id}` | Remove resume data, clears `has_resume` |

### AI & RAG

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/ai/status` | AI configuration status |
| POST | `/api/v1/ai/generate-questions` | Generate interview questions (direct, no RAG) |
| POST | `/api/v1/ai/evaluate-answer` | Evaluate a candidate answer (5-dimension rubric) |
| POST | `/api/v1/knowledge/ingest` | Ingest knowledge base documents into ChromaDB |
| GET | `/api/v1/knowledge/stats` | Vector store statistics (total chunks, sources) |
| POST | `/api/v1/knowledge/search` | Semantic search across knowledge base |
| POST | `/api/v1/rag/generate` | RAG-grounded question generation with source citations |

### Interviews

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/interviews/start` | Start mock interview session |
| GET | `/api/v1/interviews/{session_id}` | Get session state + questions |
| POST | `/api/v1/interviews/{session_id}/answer` | Submit answer body `{"answer": "..."}`, receive evaluation |
| POST | `/api/v1/interviews/{session_id}/next` | Advance to next question |
| POST | `/api/v1/interviews/{session_id}/complete` | Mark session complete |

### Analytics

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/analytics/dashboard?user_id={id}` | Dashboard summary stats |
| GET | `/api/v1/analytics/performance?user_id={id}` | Score trends and category charts |
| GET | `/api/v1/analytics/skill-gaps?user_id={id}` | Skill gap analysis |
| GET | `/api/v1/analytics/history?user_id={id}` | Interview history list |

### Roadmap

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/roadmap?user_id={id}` | Get saved roadmap items |
| POST | `/api/v1/roadmap/generate?user_id={id}` | Generate personalised roadmap via IBM Granite |
| PATCH | `/api/v1/roadmap/{item_id}/progress` | Update roadmap item status |

---

## Implementation Status

| Phase | Description | Status | Tests |
|-------|-------------|--------|-------|
| 1 | Project scaffold, FastAPI foundation, landing page, health endpoints | ✅ Complete | 3 |
| 2 | Candidate profile CRUD, PDF resume upload, PyMuPDF extraction, extraction review | ✅ Complete | 16 |
| 3 | IBM Granite client, question generation service, 5-dimension answer evaluation | ✅ Complete | 24 |
| 4 | RAG knowledge base (11 docs, 116 chunks), ChromaDB, semantic retrieval, RAG-grounded generation | ✅ Complete | 17 |
| 5 | Mock interview session, one-question-at-a-time flow, evaluation display, results page | ✅ Complete | 13 |
| 6 | Analytics dashboard (Recharts), skill gap analysis, personalised learning roadmap, progress tracking | ✅ Complete | 25 |
| 7 | QA hardening, expanded tests (131 total), README, end-to-end QA script (61/61), deployment docs | ✅ Complete | 33 |

---

## Knowledge Base

The RAG knowledge base lives in `backend/app/ingestion/knowledge_base/` and contains 11 Markdown documents:

| Document | Role tag |
|----------|----------|
| `python_developer.md` | `python_developer` |
| `java_developer.md` | `java_developer` |
| `data_analyst.md` | `data_analyst` |
| `ai_ml_engineer.md` | `ai_ml_engineer` |
| `software_developer.md` | `software_developer` |
| `system_design.md` | `software_developer` |
| `behavioral_hr.md` | (all roles) |
| `agile_devops.md` | `software_developer` |
| `databases.md` | `data_analyst` |
| `cloud_platforms.md` | `ai_ml_engineer` |
| `frontend_web.md` | `software_developer` |

**Total:** 116 chunks in ChromaDB collection `preppilot_knowledge_minilm`  
**Embeddings:** `sentence-transformers/all-MiniLM-L6-v2` (fully local/offline, no API calls)  
**Retrieval strategy:** 2-stage — role-specific first, then general semantic fallback; minimum relevance threshold 0.20

---

## JSON Repair & Granite Resilience

The [`backend/app/utils/json_repair.py`](backend/app/utils/json_repair.py) module handles all known Granite response quirks:

- Plain JSON arrays: `[{"question": "..."}]`
- Markdown code fences: ` ```json ... ``` `
- Prompt-primed arrays: Granite continuing from `[` → `{"question": ...}]`
- Wrapper keys: `{"questions": [...]}`, `{"interview_questions": [...]}`, `{"items": [...]}`, etc.
- Single question dicts: `{"question": "...", "category": "..."}`
- Prose prefix before JSON
- Plain string items in arrays (treated as topic/question text)

---

## Score Disclaimer

All scores produced by PrepPilot AI measure the quality of written answers against the rubric criteria.  
They do not predict hiring outcomes, interview success or employment suitability.  
Use them as a learning tool only.

---

## License

MIT — see [LICENSE](LICENSE) for details.
