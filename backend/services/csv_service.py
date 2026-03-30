import os
import tempfile
import pandas as pd
import logging
from fastapi import UploadFile, HTTPException
from services.session_manager import get_session, UPLOAD_DIR

logger = logging.getLogger(__name__)

MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB


def sanitize_table_name(filename: str) -> str:
    """Convert filename to valid SQL table name."""
    name = os.path.splitext(filename)[0]           # remove .csv
    name = name.lower().replace(" ", "_").replace("-", "_")
    name = "".join(c for c in name if c.isalnum() or c == "_")
    if name[0].isdigit():
        name = "t_" + name
    return name


async def ingest_csv(session_id: str, file: UploadFile) -> dict:
    logger.info(f"Starting CSV ingestion for session {session_id}, file: {file.filename}")

    if not file.filename.lower().endswith(".csv"):
        logger.warning(f"Rejected non-CSV file: {file.filename}")
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    session = get_session(session_id)
    conn = session["conn"]

    # Save file temporarily
    table_name = sanitize_table_name(file.filename)
    file_path = os.path.join(UPLOAD_DIR, f"{session_id}_{table_name}.csv")

    contents = await file.read()
    if len(contents) > MAX_UPLOAD_SIZE:
        logger.warning(f"Rejected oversized file: {file.filename} ({len(contents)} bytes)")
        raise HTTPException(status_code=413, detail="CSV file is too large. Maximum size is 10 MB.")

    with open(file_path, "wb") as f:
        f.write(contents)

    logger.debug(f"File saved temporarily: {file_path}")

    # Validate CSV is readable
    try:
        df = pd.read_csv(file_path)
        logger.info(f"CSV validation successful: {len(df)} rows, {len(df.columns)} columns")
    except Exception as e:
        os.remove(file_path)
        logger.error(f"CSV validation failed: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid CSV: {str(e)}")

    if df.empty:
        os.remove(file_path)
        logger.warning("Empty CSV file rejected")
        raise HTTPException(status_code=400, detail="CSV file is empty.")

    # Drop existing table if re-uploading same name
    conn.execute(f"DROP TABLE IF EXISTS {table_name}")
    logger.debug(f"Dropped existing table: {table_name}")

    # Load into DuckDB
    conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM read_csv_auto('{file_path}')")
    logger.info(f"Table created in DuckDB: {table_name}")

    # Store schema
    columns = list(df.columns)
    dtypes = {col: str(dtype) for col, dtype in df.dtypes.items()}
    session["tables"][table_name] = columns
    logger.info(f"Stored table schema: {table_name} -> {columns}")

    # Clean up temp file
    os.remove(file_path)
    logger.debug(f"Temporary file cleaned up: {file_path}")

    result = {
        "table_name": table_name,
        "rows": len(df),
        "columns": columns,
        "dtypes": dtypes,
        "preview": df.head(3).to_dict(orient="records")
    }

    logger.info(f"CSV ingestion completed: {table_name} ({len(df)} rows)")
    return result


def get_schema_context(session_id: str) -> str:
    """Build schema string to inject into GPT prompt."""
    session = get_session(session_id)
    tables = session["tables"]

    logger.debug(f"Session tables for {session_id}: {tables}")

    if not tables:
        logger.warning(f"No tables found for session {session_id}")
        raise HTTPException(status_code=400, detail="Please upload a CSV file first before querying your data.")

    schema_lines = []
    schema_lines.append("Available tables and columns:")
    for table, cols in tables.items():
        col_str = ", ".join(cols)
        schema_lines.append(f"Table: {table}")
        schema_lines.append(f"Columns: {col_str}")
        schema_lines.append("")

    schema = "\n".join(schema_lines)
    logger.debug(f"Schema context built for session {session_id}: {list(tables.keys())}")
    logger.debug(f"Full schema context: {schema}")
    return schema