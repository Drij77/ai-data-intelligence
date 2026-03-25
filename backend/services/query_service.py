import re
import logging
from fastapi import HTTPException
from services.session_manager import get_session

logger = logging.getLogger(__name__)


# Whitelist safe SQL operations only
BLOCKED_KEYWORDS = ["DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "CREATE", "TRUNCATE", "EXEC"]


def is_safe_sql(sql: str) -> bool:
    upper = sql.upper()
    for keyword in BLOCKED_KEYWORDS:
        # Match as whole word to avoid false positives
        if re.search(rf"\b{keyword}\b", upper):
            return False
    return True


def execute_query(session_id: str, sql: str) -> dict:
    logger.info(f"Executing query for session {session_id}: {sql[:100]}...")

    session = get_session(session_id)
    conn = session["conn"]

    # Safety check
    if not is_safe_sql(sql):
        logger.warning(f"Unsafe SQL blocked for session {session_id}: {sql}")
        raise HTTPException(
            status_code=400,
            detail="Query contains disallowed operations. Only SELECT queries are permitted."
        )

    try:
        df = conn.execute(sql).fetchdf()
        logger.info(f"Query executed successfully: {len(df)} rows returned")
    except Exception as e:
        error_msg = str(e).lower()
        logger.error(f"Query execution failed: {error_msg}")

        # Provide user-friendly error messages for common issues
        if "no such column" in error_msg or "column" in error_msg and "not found" in error_msg:
            raise HTTPException(
                status_code=400,
                detail="The query references a column that doesn't exist in your data. Please check your question and try again."
            )
        elif "no such table" in error_msg or "table" in error_msg and "not found" in error_msg:
            raise HTTPException(
                status_code=400,
                detail="The query references a table that doesn't exist. Please upload your data first."
            )
        elif "syntax error" in error_msg:
            raise HTTPException(
                status_code=400,
                detail="There was a syntax error in the generated query. Please try rephrasing your question."
            )
        elif "division by zero" in error_msg:
            raise HTTPException(
                status_code=400,
                detail="The query resulted in a division by zero error. Please check your calculations."
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Query execution failed: {str(e)}. Please try rephrasing your question."
            )

    if df.empty:
        logger.info("Query returned no results")
        return {
            "columns": [],
            "rows": [],
            "row_count": 0,
            "chart_hint": None
        }

    columns = list(df.columns)
    rows = df.head(100).to_dict(orient="records")  # cap at 100 rows for response size

    # Suggest chart type based on result shape
    chart_hint = suggest_chart(df)

    logger.debug(f"Query result: {len(columns)} columns, {len(rows)} rows, chart_hint: {chart_hint}")
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(df),
        "chart_hint": chart_hint
    }


def suggest_chart(df) -> str | None:
    """Heuristic to suggest chart type to the frontend."""
    cols = list(df.columns)
    numeric_cols = df.select_dtypes(include="number").columns.tolist()

    if len(df) == 1 and len(numeric_cols) >= 1:
        return "stat"           # single KPI card

    if len(cols) == 2 and len(numeric_cols) == 1:
        if len(df) <= 10:
            return "bar"        # category vs value → bar chart
        return "line"           # many rows → line chart

    if len(numeric_cols) >= 2:
        return "scatter"        # multi numeric → scatter

    if len(cols) == 2 and len(df) <= 8:
        return "pie"            # small category breakdown → pie

    return "table"              # fallback