import os
import re
import logging
from openai import OpenAI
from fastapi import HTTPException

logger = logging.getLogger(__name__)


class UnsupportedQueryError(Exception):
    """Raised when the LLM determines the question cannot be answered from the available data."""
    pass


# Module-level client — reused across calls
_openai_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _openai_client


SYSTEM_PROMPT_TEMPLATE = """You are a SQL expert. The user has uploaded CSV data into DuckDB with the following tables:

{schema}

CRITICAL RULES:
- Use ONLY the exact table names shown above (case-sensitive)
- Use ONLY the exact column names shown above (case-sensitive)
- Do NOT assume or create table/column names not listed
- If the question cannot be answered with the available data, respond with: UNSUPPORTED
- Always use lowercase column names in your SQL
- For date filtering, use CAST or strptime if needed
- If the query involves aggregation, use appropriate GROUP BY clauses
- For text searches, use ILIKE for case-insensitive matching
- Validate that all referenced columns exist in the schema above
"""


def extract_sql(raw: str) -> str:
    """Strip markdown fences and trailing semicolons that GPT sometimes adds."""
    raw = raw.strip()
    # Remove ```sql ... ``` or ``` ... ```
    raw = re.sub(r"```(?:sql)?", "", raw, flags=re.IGNORECASE).replace("```", "")
    # Strip trailing semicolons — DuckDB execute() doesn't need them and the validator rejects them
    raw = raw.strip().rstrip(";").strip()
    return raw


BLOCKED_KEYWORDS = [
    r'\bDROP\b', r'\bDELETE\b', r'\bINSERT\b', r'\bUPDATE\b',
    r'\bALTER\b', r'\bCREATE\b', r'\bTRUNCATE\b', r'\bEXEC\b',
    r'\bATTACH\b', r'\bDETACH\b', r'\bPRAGMA\b', r'\bEXECUTE\b',
    r'\bCALL\b', r'\bMERGE\b', r'\bUPSERT\b', r'\bVACUUM\b', r'\bCOPY\b'
]

SQL_RESERVED_KEYWORDS = {
    'SELECT', 'FROM', 'WHERE', 'GROUP', 'BY', 'HAVING', 'ORDER', 'LIMIT',
    'ASC', 'DESC', 'AS', 'AND', 'OR', 'NOT', 'IN', 'ON', 'JOIN', 'INNER',
    'LEFT', 'RIGHT', 'FULL', 'OUTER', 'UNION', 'ALL', 'DISTINCT', 'CASE',
    'WHEN', 'THEN', 'ELSE', 'END', 'IS', 'NULL', 'LIKE', 'ILIKE', 'BETWEEN',
    'EXISTS', 'CAST', 'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'ROUND', 'DATE',
    'STRFTIME', 'TRUE', 'FALSE', 'OFFSET', 'WITH'
}


def validate_sql_query(sql: str, schema_context: str, available_tables: dict = None) -> tuple[bool, str]:
    """
    Basic validation of generated SQL query.
    Returns (is_valid, error_message)
    """
    sql_upper = sql.upper().strip()

    # Check for basic SQL structure
    if not sql_upper.startswith("SELECT"):
        return False, "Query must be a SELECT statement."

    # Check for dangerous operations (additional safety)
    for pattern in BLOCKED_KEYWORDS:
        if re.search(pattern, sql_upper):
            return False, "Query contains disallowed operations."

    # Disallow semicolons entirely to prevent statement chaining
    if ";" in sql:
        return False, "Semicolons are not allowed in generated queries."

    # Use provided available_tables if given, otherwise parse from schema_context
    if available_tables is not None:
        table_names = set(available_tables.keys())
    else:
        # Fallback: Extract table names from schema context
        table_pattern = r'Table: (\w+)'
        table_names = set(re.findall(table_pattern, schema_context))

    logger.debug(f"Available tables for validation: {table_names}")

    # Extract table references from SQL
    from_pattern = r'\bFROM\s+(\w+)'
    join_pattern = r'\bJOIN\s+(\w+)'
    sql_tables = set(re.findall(from_pattern, sql, re.IGNORECASE))
    sql_tables.update(re.findall(join_pattern, sql, re.IGNORECASE))

    # Check if all referenced tables exist (case-insensitive comparison)
    missing_tables = []
    for sql_table in sql_tables:
        if not any(sql_table.lower() == avail_table.lower() for avail_table in table_names):
            missing_tables.append(sql_table)

    if missing_tables:
        logger.warning(f"Missing tables in SQL: {missing_tables}, available: {table_names}")
        return False, f"Referenced table(s) not found: {', '.join(missing_tables)}. Available tables: {', '.join(table_names)}"

    return True, ""


def natural_language_to_sql(user_query: str, schema_context: str, available_tables: dict = None) -> str:
    logger.info(f"Converting NL to SQL: '{user_query[:100].encode('ascii', 'replace').decode('ascii')}'")
    logger.debug(f"Schema context: {schema_context[:500]}...")
    client = _get_client()
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(schema=schema_context)

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_query}
            ],
            temperature=0,        # deterministic SQL
            max_tokens=500
        )
    except Exception as e:
        logger.error(f"LLM API error: {str(e)}")
        raise HTTPException(status_code=502, detail=f"LLM error: {str(e)}")

    raw_sql = response.choices[0].message.content.strip()
    logger.debug(f"Raw LLM response: {raw_sql}")

    if "UNSUPPORTED" in raw_sql.upper():
        logger.warning(f"Query marked as unsupported: {user_query}")
        raise UnsupportedQueryError(user_query)

    sql = extract_sql(raw_sql)

    # Validate the generated SQL
    logger.debug(f"Validating SQL: {sql}")
    logger.debug(f"Available tables: {list(available_tables.keys()) if available_tables else 'None'}")
    is_valid, error_msg = validate_sql_query(sql, schema_context, available_tables)
    if not is_valid:
        logger.error(f"SQL validation failed: {error_msg} - Generated SQL: {sql}")
        raise HTTPException(
            status_code=422,
            detail=f"Generated query validation failed: {error_msg}"
        )

    logger.info(f"SQL generation successful: {sql[:100]}...")
    return sql


def generate_insight(user_query: str, sql: str, results: list) -> str:
    """Ask GPT to summarize the query results in plain English."""
    if not results:
        logger.debug("No results to generate insight for")
        return "No data was found for this query."

    logger.debug(f"Generating insight for query: {user_query[:50]}...")
    client = _get_client()
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "You are a data analyst. Summarize the query result in 1-2 sentences in plain English. Be concise and specific. If the results show a single metric, phrase it naturally like 'Your total sales is $X'."
                },
                {
                    "role": "user",
                    "content": f"Question: {user_query}\nSQL: {sql}\nResults (first 5 rows): {results[:5]}"
                }
            ],
            temperature=0.3,
            max_tokens=150
        )
        insight = response.choices[0].message.content.strip()
        logger.debug(f"Insight generated: {insight[:100]}...")
        return insight if insight else "Query executed successfully."
    except Exception:
        logger.warning("Insight generation failed, using fallback")
        return "Query executed successfully."  # insight is optional, don't fail the whole request