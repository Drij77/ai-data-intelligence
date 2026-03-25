# AI Data Intelligence System Documentation

## 4.3 System Documentation

### Design Decisions

#### 1. Session-Based Architecture
**Decision**: Implemented per-session in-memory DuckDB databases instead of a shared persistent database.

**Rationale**:
- Data isolation between users/sessions prevents data leakage
- Simplified resource management - sessions can be easily created/destroyed
- No complex multi-tenancy requirements
- Faster query performance for small datasets (DuckDB in-memory)

**Implementation**:
- Each session gets a unique UUID
- DuckDB connection stored in memory with table schemas
- Session cleanup removes database and temporary files

#### 2. Natural Language to SQL Pipeline
**Decision**: Used OpenAI GPT models for NL-to-SQL conversion with schema-aware prompting.

**Rationale**:
- Eliminates need for custom NLP models and training data
- Handles complex queries that rule-based systems struggle with
- Provides flexibility for various data schemas
- Reduces development time and maintenance overhead

**Implementation**:
- System prompt includes exact table/column names from schema
- Validation ensures only SELECT queries are executed
- Fallback error handling for unsupported queries

#### 3. FastAPI Backend with CORS
**Decision**: Chose FastAPI for the REST API with permissive CORS settings.

**Rationale**:
- FastAPI provides automatic OpenAPI documentation
- Async support for file uploads and API calls
- Type validation with Pydantic models
- High performance for I/O bound operations

**Implementation**:
- Request/response logging middleware
- Session ID passed via headers
- Error handling with appropriate HTTP status codes

#### 4. Frontend-Backend Separation
**Decision**: Simple HTML/JS frontend communicating with REST API.

**Rationale**:
- No complex build process or framework dependencies
- Easy deployment and maintenance
- Direct API calls without additional abstraction layers
- Suitable for internal tools and prototypes

**Implementation**:
- Vanilla JavaScript with fetch API
- Drag-and-drop file upload
- Real-time status updates

### Trade-offs

#### 1. In-Memory vs Persistent Storage
**Trade-off**: In-memory DuckDB vs persistent database storage.

**Pros of In-Memory**:
- Faster queries for small datasets
- No disk I/O overhead
- Automatic cleanup on session end
- Simpler deployment (no database setup)

**Cons of In-Memory**:
- Data loss on server restart
- Memory limits for large datasets
- No data persistence between sessions
- Resource usage scales with concurrent users

**Mitigation**: Temporary file storage for uploaded CSVs with cleanup on session deletion.

#### 2. External LLM Dependency
**Trade-off**: OpenAI API integration vs self-hosted models.

**Pros of OpenAI**:
- High-quality NL-to-SQL conversion
- No model training/maintenance overhead
- Access to latest GPT capabilities
- Cost-effective for variable usage

**Cons of OpenAI**:
- External API dependency and potential outages
- API costs scale with usage
- Data sent to external service (privacy concerns)
- Rate limiting and quota management


### Scalability Considerations

#### 1. Horizontal Scaling
**Current Limitation**: Single server instance with in-memory sessions.

**Scaling Strategy**:
- Stateless API design allows load balancer distribution
- Session affinity required for in-memory databases
- Consider Redis for session storage in distributed setup
- Database sharding if moving to persistent storage

#### 2. Database Performance
**Current State**: DuckDB in-memory per session.

**Scalability Factors**:
- Memory usage scales with dataset size and concurrent sessions
- Query performance degrades with large datasets (>100MB)
- No connection pooling or optimization

**Improvements**:
- Implement dataset size limits
- Add query result caching
- Consider persistent DuckDB files for larger datasets
- Database connection pooling for shared storage

#### 3. LLM API Limits
**Current Constraints**: OpenAI API rate limits and costs.

**Scalability Solutions**:
- Implement request queuing and rate limiting
- Cache frequent query patterns
- Consider model fine-tuning for domain-specific queries
- Fallback to rule-based SQL generation for simple queries

#### 4. Concurrent Users
**Current Capacity**: Limited by server memory and API quotas.

**Scaling Approaches**:
- Session cleanup policies (timeout inactive sessions)
- Memory monitoring and alerts
- Horizontal pod scaling in containerized environments
- CDN for static frontend assets