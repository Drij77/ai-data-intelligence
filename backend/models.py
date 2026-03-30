"""
Pydantic models for request/response validation and API documentation.
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, validator


# ========================
# Session Models
# ========================
class SessionCreateResponse(BaseModel):
    """Response when creating a new session."""
    session_id: str = Field(..., description="Unique session identifier (UUID)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }


class SessionInfoResponse(BaseModel):
    """Response containing session information."""
    session_id: str = Field(..., description="Unique session identifier")
    tables_loaded: List[str] = Field(default_factory=list, description="List of table names currently loaded")
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "tables_loaded": ["users", "sales", "products"]
            }
        }


class SessionDeleteResponse(BaseModel):
    """Response when deleting a session."""
    message: str = Field(..., description="Confirmation message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Session deleted."
            }
        }


# ========================
# Upload Models
# ========================
class UploadResponse(BaseModel):
    """Response when uploading a CSV file."""
    message: str = Field(..., description="Upload status message")
    table_name: str = Field(..., description="Generated table name from filename")
    rows: int = Field(..., ge=0, description="Number of rows in the CSV")
    columns: List[str] = Field(..., description="Column names from the CSV")
    dtypes: Dict[str, str] = Field(..., description="Data type mapping for each column")
    preview: List[Dict[str, Any]] = Field(default_factory=list, description="Preview of first 3 rows")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "'sales.csv' uploaded successfully.",
                "table_name": "sales",
                "rows": 150,
                "columns": ["date", "region", "amount"],
                "dtypes": {"date": "object", "region": "object", "amount": "int64"},
                "preview": [
                    {"date": "2026-01-01", "region": "North", "amount": 5000},
                    {"date": "2026-01-02", "region": "South", "amount": 3200}
                ]
            }
        }


class SchemaResponse(BaseModel):
    """Response containing table schemas for the session."""
    tables: Dict[str, List[str]] = Field(..., description="Mapping of table names to column lists")
    
    class Config:
        json_schema_extra = {
            "example": {
                "tables": {
                    "sales": ["date", "region", "amount"],
                    "users": ["user_id", "name", "email"]
                }
            }
        }


# ========================
# Query Models
# ========================
class QueryRequest(BaseModel):
    """Request model for natural language queries."""
    question: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Natural language question about the data"
    )
    
    @validator('question')
    def question_not_empty(cls, v):
        """Ensure question is not just whitespace."""
        if not v.strip():
            raise ValueError('Question cannot be empty or whitespace only')
        return v.strip()
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What are the total sales by region for the last quarter?"
            }
        }


class QueryResponse(BaseModel):
    """Response from executing a natural language query."""
    question: str = Field(..., description="Original user question")
    sql: str = Field(..., description="Generated SQL query")
    insight: str = Field(..., description="AI-generated plain-English insight")
    chart_hint: Optional[str] = Field(
        default=None,
        description="Suggested chart type: bar, line, pie, scatter, stat, or table"
    )
    chart_data: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Pre-formatted Chart.js configuration object (null if chart not applicable)"
    )
    columns: List[str] = Field(..., description="Column names from query results")
    rows: List[Dict[str, Any]] = Field(..., description="Query result rows (limited to 100)")
    row_count: int = Field(..., ge=0, description="Total number of rows returned by query")
    elapsed_seconds: float = Field(..., ge=0, description="Query execution time in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What are the top 3 regions by sales?",
                "sql": "SELECT region, SUM(amount) as total FROM sales GROUP BY region ORDER BY total DESC LIMIT 3",
                "insight": "The North region leads with $45,000 in total sales, followed by West and South.",
                "chart_hint": "bar",
                "chart_data": {
                    "type": "bar",
                    "data": {
                        "labels": ["North", "West", "South"],
                        "datasets": [{
                            "label": "total",
                            "data": [45000, 32000, 28000],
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
                },
                "columns": ["region", "total"],
                "rows": [
                    {"region": "North", "total": 45000},
                    {"region": "West", "total": 32000},
                    {"region": "South", "total": 28000}
                ],
                "row_count": 3,
                "elapsed_seconds": 0.85
            }
        }


# ========================
# Error Models
# ========================
class ErrorResponse(BaseModel):
    """Standard error response."""
    detail: str = Field(..., description="Error message describing what went wrong")
    
    class Config:
        json_schema_extra = {
            "example": {
                "detail": "Session not found. Please create a session first."
            }
        }


class ValidationErrorDetail(BaseModel):
    """Detailed validation error."""
    loc: List[str] = Field(..., description="Location of the error in the request")
    msg: str = Field(..., description="Error message")
    type: str = Field(..., description="Error type")


class ValidationErrorResponse(BaseModel):
    """Response for Pydantic validation errors."""
    detail: List[ValidationErrorDetail] = Field(..., description="List of validation errors")
    
    class Config:
        json_schema_extra = {
            "example": {
                "detail": [
                    {
                        "loc": ["body", "question"],
                        "msg": "ensure this value has at least 3 characters",
                        "type": "value_error.any_str.min_length"
                    }
                ]
            }
        }


# ========================
# Health Check Models
# ========================
class HealthResponse(BaseModel):
    """Response from health check endpoint."""
    status: str = Field(..., description="Health status")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "ok"
            }
        }
