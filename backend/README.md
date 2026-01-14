# AEC Backend

FastAPI backend for the AI Evaluation Console (AEC).

## Setup

### 1. Create Virtual Environment

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note:** The evaluation service uses DeepEval and LangChain. If you encounter import errors, ensure all dependencies are installed:
```bash
pip install -U deepeval langchain langchain-groq langchain-openai
```

### 3. Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your Supabase credentials
```

**Required environment variables:**
```
DATABASE_URL=postgresql+asyncpg://postgres.[project-ref]:[password]@aws-0-[region].pooler.supabase.com:6543/postgres
GROQ_API_KEY=your_groq_api_key_here  # Get from https://console.groq.com/
GROQ_MODEL=openai/gpt-oss-120b  # Default model for LLM-as-Judge evaluation
```

### 4. Run Development Server

```bash
uvicorn app.main:app --reload --port 8000
```

## API Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   └── datasets.py    # RAG datasets endpoints
│   │       └── __init__.py        # API router
│   ├── core/
│   │   ├── config.py              # Settings management
│   │   └── database.py            # SQLAlchemy setup
│   ├── models/
│   │   └── rag_datasets.py        # SQLAlchemy models
│   ├── schemas/
│   │   └── rag_datasets.py        # Pydantic schemas
│   └── main.py                    # FastAPI app
├── .env.example                   # Environment template
├── requirements.txt               # Dependencies
└── README.md
```

## Database Tables

### rag_datasets
Main dataset metadata table.

### rag_dataset_rows  
Individual Q/A pairs within datasets.

### rag_dataset_versions
Version history for datasets.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/datasets/` | List all datasets |
| GET | `/api/v1/datasets/summary` | Get validation summary |
| GET | `/api/v1/datasets/{id}` | Get dataset details |
| GET | `/api/v1/datasets/{id}/preview` | Preview dataset rows |
| POST | `/api/v1/datasets/` | Create new dataset |
| PUT | `/api/v1/datasets/{id}` | Update dataset |
| DELETE | `/api/v1/datasets/{id}` | Delete dataset |
| POST | `/api/v1/datasets/{id}/upload` | Upload dataset file |
| POST | `/api/v1/datasets/{id}/validate` | Re-validate dataset |
