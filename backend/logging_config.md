# Logging Configuration for AI Data Intelligence Backend
#
# This file contains logging configuration and usage examples.
# The application uses Python's built-in logging module with structured logging.

# Log Levels:
# - DEBUG: Detailed information for debugging
# - INFO: General information about application operation
# - WARNING: Warning messages for potential issues
# - ERROR: Error messages for failures
# - CRITICAL: Critical errors that may cause application failure

# Current Configuration:
# - Console output: INFO level and above
# - File output: All levels to 'app.log'
# - Format: timestamp - logger_name - level - message

# Log Files:
# - app.log: Main application log file
# - Contains all log levels with timestamps

# Key Logging Points:
# 1. Request/Response logging (main.py middleware)
# 2. Session management (session_manager.py)
# 3. CSV upload processing (csv_service.py)
# 4. LLM interactions (llm_service.py)
# 5. Query execution (query_service.py)
# 6. API endpoint access (routers/)

# Example Log Entries:
#
# INFO - Request: POST /api/query - Client: 127.0.0.1
# INFO - Session created: 123e4567-e89b-12d3-a456-426614174000
# INFO - CSV ingestion completed: sales_data (1000 rows)
# INFO - Converting NL to SQL: 'what is total sales...'
# INFO - Query executed successfully: 1 rows returned
# INFO - Query completed for session 123... in 2.34s: 1 rows returned
# INFO - Response: 200 - 2.34s
#
# ERROR - Query execution failed: no such column
# WARNING - Session not found: invalid-session-id

# To change log levels, modify main.py:
# logging.basicConfig(level=logging.DEBUG)  # For more verbose logging
# logging.basicConfig(level=logging.WARNING)  # For less verbose logging

# To disable file logging, comment out the FileHandler in main.py
# To change log file location, modify the filename in FileHandler

# Monitoring Recommendations:
# - Monitor ERROR/CRITICAL logs for immediate attention
# - Review WARNING logs for potential issues
# - Use INFO logs for general application health
# - DEBUG logs are useful for troubleshooting specific issues

# Log Rotation:
# Consider implementing log rotation for production use:
# from logging.handlers import RotatingFileHandler
# handler = RotatingFileHandler('app.log', maxBytes=10*1024*1024, backupCount=5)