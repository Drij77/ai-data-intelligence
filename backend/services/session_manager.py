import duckdb
import os
import tempfile
import time
import uuid
import logging
from typing import Dict
from fastapi import HTTPException

logger = logging.getLogger(__name__)

# In-memory store: session_id -> { conn, tables: {name: [cols]}, created_at }
_sessions: Dict[str, dict] = {}

UPLOAD_DIR = os.path.join(tempfile.gettempdir(), "csv_uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

SESSION_TTL_SECONDS = 2 * 60 * 60  # 2 hours


def _evict_expired_sessions():
    """Remove sessions older than SESSION_TTL_SECONDS."""
    now = time.time()
    expired = [sid for sid, s in _sessions.items() if now - s["created_at"] > SESSION_TTL_SECONDS]
    for sid in expired:
        try:
            _sessions[sid]["conn"].close()
        except Exception:
            pass
        del _sessions[sid]
        logger.info(f"Session evicted (TTL expired): {sid}")


def create_session() -> str:
    _evict_expired_sessions()
    session_id = str(uuid.uuid4())
    _sessions[session_id] = {
        "conn": duckdb.connect(),  # in-memory DuckDB per session
        "tables": {},              # table_name -> [col1, col2, ...]
        "created_at": time.time()
    }
    logger.info(f"Session created: {session_id}")
    return session_id


def get_session(session_id: str) -> dict:
    if session_id not in _sessions:
        logger.warning(f"Session not found: {session_id}")
        raise HTTPException(status_code=404, detail="Session not found. Please create a session first.")
    logger.debug(f"Session retrieved: {session_id}")
    return _sessions[session_id]


def delete_session(session_id: str):
    if session_id in _sessions:
        _sessions[session_id]["conn"].close()
        del _sessions[session_id]
        logger.info(f"Session deleted: {session_id}")
    else:
        logger.warning(f"Attempted to delete non-existent session: {session_id}")


def list_sessions():
    session_count = len(_sessions)
    logger.debug(f"Listed {session_count} active sessions")
    return list(_sessions.keys())