import re
import time
import logging
from fastapi import APIRouter, Header
from models import QueryRequest, QueryResponse
from services.csv_service import get_schema_context
from services.llm_service import natural_language_to_sql, generate_insight, UnsupportedQueryError
from services.query_service import execute_query
from services.session_manager import get_session

logger = logging.getLogger(__name__)

router = APIRouter()

GREETING_PATTERNS = re.compile(
    r"^(hi+|hello+|hey+|howdy|greetings|sup|what'?s up|good\s*(morning|afternoon|evening)|namaste|hola)[\s!?.]*$",
    re.IGNORECASE
)

GREETING_REPLY = (
    "Hello! I'm your AI data assistant. Upload a CSV file and ask me anything about your data — "
    "like 'Show total sales by region' or 'What are the top 5 products?'"
)


def _chat_only_response(question: str, insight: str) -> dict:
    """Return a lightweight response with just a text reply and no data."""
    return {
        "question": question,
        "sql": "",
        "insight": insight,
        "chart_hint": None,
        "chart_data": None,
        "columns": [],
        "rows": [],
        "row_count": 0,
        "elapsed_seconds": 0.0,
    }


@router.post("/", response_model=QueryResponse)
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

    question = body.question.strip()

    # Intercept greetings — reply friendly without hitting the data pipeline
    if GREETING_PATTERNS.match(question):
        logger.info(f"Greeting detected for session {x_session_id}, returning friendly reply")
        return _chat_only_response(question, GREETING_REPLY)

    # Step 1: Build schema context
    logger.debug(f"Building schema context for session {x_session_id}")
    schema_context = get_schema_context(x_session_id)
    session = get_session(x_session_id)
    available_tables = session["tables"]

    # Step 2: NL → SQL
    logger.debug("Converting natural language to SQL")
    try:
        sql = natural_language_to_sql(question, schema_context, available_tables)
    except UnsupportedQueryError:
        table_list = ", ".join(f"'{t}'" for t in available_tables.keys())
        reply = (
            f"I couldn't find relevant data to answer that question. "
            f"Your uploaded data contains the following table(s): {table_list}. "
            f"Try asking something like 'Show me all rows from {next(iter(available_tables), 'your table')}' "
            f"or 'What are the column totals?'"
        )
        logger.info(f"Unsupported query for session {x_session_id}: returning natural language reply")
        return _chat_only_response(question, reply)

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
        "chart_data": result["chart_data"],
        "columns": result["columns"],
        "rows": result["rows"],
        "row_count": result["row_count"],
        "elapsed_seconds": elapsed
    }