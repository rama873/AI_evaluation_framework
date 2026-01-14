# Model Framework Evaluation - Project Guide

## Project Overview

**AI Evaluation Console (AEC)** - A full-stack application for evaluating RAG (Retrieval-Augmented Generation) pipelines. Users can upload golden datasets, run LLM-as-Judge evaluations against model outputs, and generate synthetic test data.

## Tech Stack

### Backend
| Layer | Technology |
|-------|------------|
| Framework | FastAPI 0.109.0 |
| ORM | SQLAlchemy 2.0.25 (async) |
| Database | PostgreSQL via asyncpg |
| Validation | Pydantic 2.5.3 |
| LLM Eval | DeepEval + LangChain |
| LLM Provider | Groq API |
| Storage | Supabase Storage |

### Frontend
| Layer | Technology |
|-------|------------|
| Framework | React 19.2.0 |
| Build Tool | Vite 7.2.4 |
| Routing | react-router-dom 7.11.0 |
| Charts | Recharts 3.6.0 |

## Project Structure

```
model_framework_evaluation/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI entry point
│   │   ├── api/v1/                # API routes
│   │   │   ├── __init__.py        # Router aggregation
│   │   │   └── endpoints/
│   │   │       ├── datasets.py    # Dataset CRUD
│   │   │       ├── rag_evaluation.py
│   │   │       └── synthetic.py
│   │   ├── core/
│   │   │   ├── config.py          # Settings (pydantic-settings)
│   │   │   ├── database.py        # SQLAlchemy async setup
│   │   │   └── supabase_storage.py
│   │   ├── models/                # SQLAlchemy ORM models
│   │   ├── schemas/               # Pydantic request/response
│   │   └── services/              # Business logic
│   │       ├── evaluation_service.py
│   │       ├── synthetic_service.py
│   │       └── dataset_validator.py
│   ├── requirements.txt
│   └── .env                       # Environment config
├── aec-ui/
│   ├── src/
│   │   ├── components/            # Feature components
│   │   └── pages/                 # Route pages
│   └── package.json
└── .claude/docs/                  # Pattern documentation
```

## Database Models

| Table | Purpose |
|-------|---------|
| `rag_datasets` | Dataset metadata (name, version, status) |
| `rag_dataset_rows` | Individual Q/A pairs |
| `rag_dataset_versions` | Version history |
| `rag_evaluation_runs` | Evaluation results |

## Essential Commands

### Backend
```bash
cd backend

# Setup
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Linux/Mac
pip install -r requirements.txt

# Run
uvicorn app.main:app --reload --port 8000

# API Docs: http://localhost:8000/docs
```

### Frontend
```bash
cd aec-ui
npm install
npm run dev                    # http://localhost:5173
npm run build                  # Production build
npm run lint                   # ESLint
```

## API Endpoints

### Datasets `/api/v1/datasets/`
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/upload` | Upload CSV/Excel dataset |
| GET | `/` | List datasets (paginated) |
| GET | `/{id}` | Get dataset with rows |
| GET | `/{id}/preview` | Preview rows |
| DELETE | `/{id}` | Delete dataset |

### Evaluation `/api/v1/rag/evaluation/`
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/upload` | Upload model output file |
| POST | `/start` | Start evaluation run |
| GET | `/{run_id}/results` | Get evaluation results |

### Synthetic `/api/v1/rag/synthetic/`
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/config` | Get generation config |
| POST | `/preview` | Preview synthetic rows |
| POST | `/generate` | Generate synthetic dataset |

## Environment Variables

Required in `backend/.env`:
```
DATABASE_URL=postgresql+asyncpg://user:pass@host:port/db
GROQ_API_KEY=your_groq_api_key
```

Optional:
```
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_SERVICE_KEY=xxx
CORS_ORIGINS=http://localhost:5173
DEBUG=true
```

## Additional Documentation

| Topic | File |
|-------|------|
| Backend patterns (DI, schemas, services, async) | `.claude/docs/backend_patterns.md` |
| Frontend patterns (state, API, components) | `.claude/docs/architectural_patterns.md` |
| Evaluation implementation details | `backend/EVALUATION_IMPLEMENTATION.md` |

## Quick Reference

**Adding a new backend endpoint:**
1. Create endpoint in `backend/app/api/v1/endpoints/`
2. Create schema in `backend/app/schemas/`
3. Add router to `backend/app/api/v1/__init__.py`
4. Follow patterns in `datasets.py`

**Adding a new frontend feature:**
1. Create component in `aec-ui/src/components/`
2. Add route in `RAGPage.jsx`
3. Add sidebar link in `Sidebar.jsx`

**Running both services:**
```bash
# Terminal 1: Backend
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend
cd aec-ui && npm run dev
```
