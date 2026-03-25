import time
import logging
from fastapi import APIRouter, Header
from pydantic import BaseModel
from services.csv_service import get_schema_context
from services.llm_service import natural_language_to_sql, generate_insight
from services.query_service import execute_query
from services.session_manager import get_session

logger = logging.getLogger(__name__)

router = APIRouter()


class QueryRequest(BaseModel):
    question: str


@router.post("/")
def run_query(
    body: QueryRequest,
    x_session_id: str = Header(...)
):
    """
    Full pipeline:
    1. Get schema for session
    2. NL → SQL via GPT
    3. Execute SQL on DuckDB
    4. Generate plain-English insight
    5. Return results + chart hint + insight
    """
    start = time.time()
    logger.info(f"Query request for session {x_session_id}: '{body.question[:100].encode('ascii', 'replace').decode('ascii')}'")

    # Validate input
    if not body.question or not body.question.strip():
        logger.warning(f"Empty question received for session {x_session_id}")
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="Please provide a valid question."
        )

    question = body.question.strip()
    if len(question) < 3:
        logger.warning(f"Question too short for session {x_session_id}: '{question}'")
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="Question is too short. Please provide a more detailed question."
        )

    # Step 1: Build schema context
    logger.debug(f"Building schema context for session {x_session_id}")
    schema_context = get_schema_context(x_session_id)
    session = get_session(x_session_id)
    available_tables = session["tables"]

    # Step 2: NL → SQL
    logger.debug("Converting natural language to SQL")
    sql = natural_language_to_sql(question, schema_context, available_tables)

    # Step 3: Execute
    logger.debug("Executing SQL query")
    result = execute_query(x_session_id, sql)

    # Step 4: Generate insight (non-blocking, best-effort)
    logger.debug("Generating insight")
    insight = generate_insight(question, sql, result["rows"])

    elapsed = round(time.time() - start, 2)
    logger.info(f"Query completed for session {x_session_id} in {elapsed}s: {result['row_count']} rows returned")

    return {
        "question": question,
        "sql": sql,
        "insight": insight,
        "chart_hint": result["chart_hint"],
        "columns": result["columns"],
        "rows": result["rows"],
        "row_count": result["row_count"],
        "elapsed_seconds": elapsed
    }