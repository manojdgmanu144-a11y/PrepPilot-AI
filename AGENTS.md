# AGENTS.md
## AI Agent Context for PrepPilot AI

This file tells AI coding agents (Bob, Copilot, etc.) how this project is structured
and what conventions to follow.

---

## Project
PrepPilot AI — Agentic RAG-based Intelligent Interview Trainer  
IBM SkillsBuild AICTE Internship 2026, Problem Statement #22

---

## Repository Layout

```
preppilot-ai/
├── backend/      # FastAPI Python backend
├── frontend/     # React + Vite + Tailwind frontend
├── docs/         # Architecture and API documentation
└── AGENTS.md     # This file
```

---

## Backend Conventions (`backend/`)

- Python 3.11+, FastAPI with async/await throughout
- One module per concern: `api/` (routes), `services/` (business logic), `crud/` (DB ops), `ai/` (AI integrations)
- Routes must NOT contain business logic — delegate to `services/`
- All settings are loaded from `app/config.py` via `get_settings()`; never hardcode values
- Database models live in `app/models/`; Pydantic schemas in `app/schemas/`
- All IBM credentials are in backend `.env` only — never in frontend
- `AI_MOCK_MODE=true` in `.env` enables mock AI responses for development without credentials
- Run backend: `uvicorn app.main:app --reload` from `backend/` with venv activated
- Run tests: `pytest` from `backend/` with venv activated

---

## Frontend Conventions (`frontend/`)

- React 18 + Vite 5 + Tailwind CSS 3
- Global state: Zustand stores in `src/store/`
- API calls: Axios instance in `src/services/api.js` — base URL `/api/v1` proxied to backend
- Reusable components in `src/components/`; one component per file; named exports
- Pages in `src/pages/<module>/PageName.jsx`
- Tailwind component classes defined in `src/styles/index.css`
- Run: `npm run dev` from `frontend/`

---

## AI Integration Rules

- All Granite / watsonx.ai calls go through `backend/app/core/granite_client.py`
- Prompt templates are in `backend/app/ai/granite_prompts.py`
- If `AI_MOCK_MODE=true`, route calls to `backend/app/ai/mock_ai.py`
- Never call IBM APIs from the frontend
- Always expect Granite to return structured JSON — use the JSON-repair fallback if parsing fails
- Mock responses are always clearly labelled: `mock_mode: true` in every AI response

---

## Implementation Phases

| Phase | Status | Description |
|-------|--------|-------------|
| 1 | ✅ Done | Project scaffold, FastAPI foundation, landing page, health endpoints |
| 2 | ✅ Done | Candidate profile CRUD, PDF resume upload, PyMuPDF extraction, extraction review |
| 3 | ✅ Done | IBM Granite client, question generation service, 5-dimension answer evaluation |
| 4 | ✅ Done | RAG knowledge base (11 docs), ChromaDB vector store, semantic retrieval, RAG-grounded generation |
| 5 | ✅ Done | Mock interview session, one-question-at-a-time flow, evaluation display, results page |
| 6 | ✅ Done | Analytics dashboard (Recharts), skill gap analysis, personalised learning roadmap, progress tracking |
| 7 | ✅ Done | QA hardening, expanded tests (131 total), README, end-to-end QA script (61/61 PASS), deployment docs |

---

## Current Test Count

**131 / 131 passing** (venv Python 3.11.9, pytest 8.2.2)

```
tests/test_health.py         3 tests
tests/test_profiles.py       8 tests
tests/test_resume.py         8 tests
tests/test_ai.py            24 tests
tests/test_rag.py           17 tests
tests/test_interview.py     13 tests
tests/test_analytics.py     14 tests
tests/test_roadmap.py       11 tests
tests/test_granite_client.py 33 tests
```

Run with: `pytest -v` from `backend/` with venv activated.

---

## Database Schema (Phases 1–5)

| Table | Key purpose |
|-------|-------------|
| `users` | Candidate profiles, skills, extracted resume data |
| `interview_sessions` | Session config, status, progress counters, average score |
| `questions` | Generated questions linked to a session |
| `evaluations` | Per-answer rubric scores, strengths, weaknesses, improved answers |

SQLite file: `backend/preppilot.db` (created on first startup; delete to reset schema).

---

## Key Files

| File | Purpose |
|------|---------|
| `backend/app/main.py` | FastAPI app factory, CORS, lifespan, global error handler |
| `backend/app/config.py` | Pydantic-settings; `watsonx_configured` and `ai_mock_mode` properties |
| `backend/app/core/granite_client.py` | IBM watsonx.ai SDK wrapper with retry and async support |
| `backend/app/ai/mock_ai.py` | Static mock questions and evaluations (development only) |
| `backend/app/ai/granite_prompts.py` | All Granite prompt templates |
| `backend/app/services/interview_service.py` | Full mock interview orchestration |
| `backend/app/services/question_service.py` | RAG + Granite question generation |
| `backend/app/services/evaluation_service.py` | 5-dimension rubric evaluation |
| `backend/app/ingestion/knowledge_base/` | 11 Markdown knowledge base documents |
| `frontend/src/pages/interview/MockInterviewPage.jsx` | Config screen + live interview flow |
| `frontend/src/pages/interview/ResultsPage.jsx` | Full results with per-question accordion |

---

## Important Rules for Agents

1. Never duplicate AI client code — always go through `granite_client.py` and `mock_ai.py`
2. Never expose IBM credentials in React code or any committed file
3. All DB changes require deleting `preppilot.db` (no migration system yet)
4. Run `pytest -v` after every backend change — fix failures before proceeding
5. Run `npm run build` after every frontend change — fix errors before proceeding
6. Do not start Phase 6 until Phase 5 is verified complete
7. Mock mode is a development tool only — never present mock output as genuine IBM Granite
