import logging
from fastapi import APIRouter, UploadFile, File, Header, HTTPException
from models import UploadResponse, SchemaResponse
from services.csv_service import ingest_csv, get_schema_context
from services.session_manager import get_session

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=UploadResponse)
async def upload_csv(
    file: UploadFile = File(...),
    x_session_id: str = Header(...)
):
    """Upload a CSV file and load it into the session's DuckDB."""
    logger.info(f"CSV upload requested for session {x_session_id}: {file.filename}")
    result = await ingest_csv(x_session_id, file)
    logger.info(f"CSV upload completed: {result['table_name']} ({result['rows']} rows)")
    return {
        "message": f"'{file.filename}' uploaded successfully.",
        **result
    }


@router.get("/schema", response_model=SchemaResponse)
def get_schema(x_session_id: str = Header(...)):
    """Return all table schemas for the current session."""
    session = get_session(x_session_id)
    table_count = len(session["tables"])
    logger.debug(f"Schema requested for session {x_session_id}: {table_count} tables")
    return {"tables": session["tables"]}