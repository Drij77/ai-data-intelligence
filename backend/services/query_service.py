import re
import logging
from fastapi import HTTPException
from services.session_manager import get_session

logger = logging.getLogger(__name__)


# Whitelist safe SQL operations only — keep in sync with llm_service.py blocklist
BLOCKED_KEYWORDS = [
    "DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "CREATE", "TRUNCATE", "EXEC",
    "ATTACH", "DETACH", "PRAGMA", "EXECUTE", "CALL", "MERGE", "UPSERT", "VACUUM", "COPY"
]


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
            "chart_hint": None,
            "chart_data": None
        }

    columns = list(df.columns)
    rows = df.head(100).to_dict(orient="records")  # cap at 100 rows for response size

    # Suggest chart type and build chart data
    chart_hint = suggest_chart(df)
    chart_data = build_chart_data(df, chart_hint, columns) if chart_hint and chart_hint != "table" else None

    logger.debug(f"Query result: {len(columns)} columns, {len(rows)} rows, chart_hint: {chart_hint}")
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(df),
        "chart_hint": chart_hint,
        "chart_data": chart_data
    }


def suggest_chart(df) -> str | None:
    """Heuristic to suggest chart type to the frontend."""
    cols = list(df.columns)
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    non_numeric_cols = [c for c in cols if c not in numeric_cols]

    if len(df) == 1 and len(numeric_cols) >= 1:
        return "stat"           # single KPI card

    if len(numeric_cols) >= 2:
        return "scatter"        # multi numeric → scatter

    if len(cols) == 2 and len(numeric_cols) == 1:
        if len(df) <= 8:
            return "pie"        # small category + value → pie
        if len(df) <= 20:
            return "bar"        # medium category vs value → bar
        return "line"           # many rows → line chart

    if len(non_numeric_cols) >= 1 and len(numeric_cols) >= 1:
        return "bar"            # mixed → bar

    return "table"              # fallback


def build_chart_data(df, chart_hint: str, columns: list) -> dict | None:
    """Build Chart.js configuration object from query results."""
    try:
        if chart_hint == "stat":
            return build_stat_chart(df, columns)
        elif chart_hint == "pie":
            return build_pie_chart(df, columns)
        elif chart_hint == "bar":
            return build_bar_chart(df, columns)
        elif chart_hint == "line":
            return build_line_chart(df, columns)
        elif chart_hint == "scatter":
            return build_scatter_chart(df, columns)
        else:
            return None
    except Exception as e:
        logger.warning(f"Failed to build chart data: {str(e)}")
        return None


def build_stat_chart(df, columns: list) -> dict:
    """Build doughnut chart for single KPI."""
    # Pick the first numeric column for value display
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    target_col = numeric_cols[0] if numeric_cols else columns[0] if columns else None
    if target_col is None:
        return None
    value = df.iloc[0][target_col]
    col_name = target_col
    
    return {
        "type": "doughnut",
        "data": {
            "labels": [col_name],
            "datasets": [{
                "data": [float(value) if isinstance(value, (int, float)) else 0],
                "backgroundColor": ["#667eea"]
            }]
        },
        "options": {
            "responsive": True,
            "maintainAspectRatio": True,
            "plugins": {
                "legend": {"display": False}
            }
        }
    }


def build_pie_chart(df, columns: list) -> dict:
    """Build pie chart for category breakdown."""
    col1 = columns[0] if columns else None
    col2 = columns[1] if len(columns) > 1 else columns[0]
    
    if not col1:
        return None
    
    labels = [str(val) for val in df[col1].head(10)]
    data = [float(val) if isinstance(val, (int, float)) else 0 for val in df[col2].head(10)]
    
    colors = [
        "#667eea", "#764ba2", "#f093fb", "#4facfe", "#00f2fe",
        "#43e97b", "#fa709a", "#fee140", "#30cfd0", "#330867"
    ]
    
    return {
        "type": "pie",
        "data": {
            "labels": labels,
            "datasets": [{
                "data": data,
                "backgroundColor": colors[:len(labels)]
            }]
        },
        "options": {
            "responsive": True,
            "maintainAspectRatio": True,
            "plugins": {"legend": {"position": "bottom"}}
        }
    }


def build_bar_chart(df, columns: list) -> dict:
    """Build bar chart for category vs numeric."""
    col1 = columns[0] if columns else None
    col2 = columns[1] if len(columns) > 1 else columns[0]
    
    if not col1:
        return None
    
    labels = [str(val) for val in df[col1]]
    data = [float(val) if isinstance(val, (int, float)) else 0 for val in df[col2]]
    
    return {
        "type": "bar",
        "data": {
            "labels": labels,
            "datasets": [{
                "label": col2,
                "data": data,
                "backgroundColor": "#667eea",
                "borderColor": "#5568d3",
                "borderWidth": 1
            }]
        },
        "options": {
            "responsive": True,
            "maintainAspectRatio": True,
            "scales": {"y": {"beginAtZero": True}},
            "plugins": {"legend": {"display": True}}
        }
    }


def build_line_chart(df, columns: list) -> dict:
    """Build line chart for trends."""
    col1 = columns[0] if columns else None
    col2 = columns[1] if len(columns) > 1 else columns[0]
    
    if not col1:
        return None
    
    labels = [str(val) for val in df[col1]]
    data = [float(val) if isinstance(val, (int, float)) else 0 for val in df[col2]]
    
    return {
        "type": "line",
        "data": {
            "labels": labels,
            "datasets": [{
                "label": col2,
                "data": data,
                "borderColor": "#667eea",
                "backgroundColor": "rgba(102, 126, 234, 0.1)",
                "tension": 0.4,
                "fill": True,
                "pointBackgroundColor": "#667eea"
            }]
        },
        "options": {
            "responsive": True,
            "maintainAspectRatio": True,
            "scales": {"y": {"beginAtZero": True}},
            "plugins": {"legend": {"display": True}}
        }
    }


def build_scatter_chart(df, columns: list) -> dict:
    """Build scatter chart for multi-column numeric data."""
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    
    if len(numeric_cols) < 2:
        return None
    
    col1 = numeric_cols[0]
    col2 = numeric_cols[1]
    
    data_points = [
        {
            "x": float(row[col1]) if isinstance(row[col1], (int, float)) else 0,
            "y": float(row[col2]) if isinstance(row[col2], (int, float)) else 0
        }
        for _, row in df.iterrows()
    ]
    
    return {
        "type": "scatter",
        "data": {
            "datasets": [{
                "label": f"{col1} vs {col2}",
                "data": data_points,
                "backgroundColor": "rgba(102, 126, 234, 0.6)",
                "borderColor": "#667eea"
            }]
        },
        "options": {
            "responsive": True,
            "maintainAspectRatio": True,
            "scales": {
                "x": {"type": "linear", "position": "bottom", "title": {"display": True, "text": str(col1)}},
                "y": {"title": {"display": True, "text": str(col2)}}
            },
            "plugins": {"legend": {"display": True}}
        }
    }
