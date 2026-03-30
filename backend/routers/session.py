import logging
from fastapi import APIRouter, Header
from models import SessionCreateResponse, SessionInfoResponse, SessionDeleteResponse
from services.session_manager import create_session, delete_session, get_session

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=SessionCreateResponse)
def new_session():
    """Create a new session. Returns session_id to use in subsequent requests."""
    session_id = create_session()
    logger.info(f"New session created via API: {session_id}")
    return {"session_id": session_id}


@router.delete("/", response_model=SessionDeleteResponse)
def end_session(x_session_id: str = Header(...)):
    """Destroy session and free DuckDB memory."""
    logger.info(f"Session deletion requested: {x_session_id}")
    delete_session(x_session_id)
    return {"message": "Session deleted."}


@router.get("/", response_model=SessionInfoResponse)
def session_info(x_session_id: str = Header(...)):
    """Get current session info."""
    session = get_session(x_session_id)
    table_count = len(session["tables"])
    logger.debug(f"Session info requested for {x_session_id}: {table_count} tables")
    return {
        "session_id": x_session_id,
        "tables_loaded": list(session["tables"].keys())
    }