import duckdb
import os
import uuid
import logging
from typing import Dict

logger = logging.getLogger(__name__)

# In-memory store: session_id -> { conn, tables: {name: [cols]} }
_sessions: Dict[str, dict] = {}

UPLOAD_DIR = "/tmp/csv_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def create_session() -> str:
    session_id = str(uuid.uuid4())
    _sessions[session_id] = {
        "conn": duckdb.connect(),  # in-memory DuckDB per session
        "tables": {}               # table_name -> [col1, col2, ...]
    }
    logger.info(f"Session created: {session_id}")
    return session_id


def get_session(session_id: str) -> dict:
    if session_id not in _sessions:
        logger.warning(f"Session not found: {session_id}")
        raise KeyError(f"Session '{session_id}' not found. Please create a session first.")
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