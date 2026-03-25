# AI Data Intelligence - Backend

Backend service for the AI Data Intelligence project.

## Overview

- Framework: FastAPI
- In-memory DB: DuckDB (per-session)
- LLM: OpenAI (GPT)
- API root: `http://localhost:8000/api`

## Prerequisites

- Python 3.8+
- `pip` available
- (Optional) `uvicorn` installed via `pip install uvicorn`
- OpenAI API Key in env: `OPENAI_API_KEY`

## Environment Setup

If your project includes a `.env.example` file, create `.env` from it:

```bash
cd backend
cp .env.example .env
```

Edit `.env` and set:

```bash
OPENAI_API_KEY=your_api_key_here
```

## Installation

```bash
cd backend
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run backend

### For development (automatic reload)

```bash
cd backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### For production (no reload)

```bash
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

## Endpoints

API prefix: `/api`

### Sessions
- `POST /api/session` - Create new session.
- `DELETE /api/session` - Delete session (header `x-session-id`).
- `GET /api/session` - Get session info (header `x-session-id`).

### Upload
- `POST /api/upload` - Upload CSV file (form file plus header `x-session-id`).
- `GET /api/upload/schema` - Get loaded schema (header `x-session-id`).

### Query
- `POST /api/query` - Ask natural language question (body `{ "question": "..." }`, header `x-session-id`).

## Session storage

- Session data is in-memory: `_sessions` dictionary in `services/session_manager.py`.
- Each session contains:
  - `conn`: DuckDB connection
  - `tables`: loaded table schema map
- Uploaded CSVs are temporarily saved in `UPLOAD_DIR` (`/tmp/csv_uploads`) and sanitized.

## Notes

- This setup is for local development and demo only.
- In production, lock CORS, add auth, use persistent DB/session store, and secure OpenAI usage.
