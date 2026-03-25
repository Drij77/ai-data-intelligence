# AI Data Intelligence

A full-stack web application that enables natural language querying of CSV data using AI-powered SQL generation.

## 🚀 Features

- **Natural Language Queries**: Ask questions about your CSV data in plain English
- **AI-Powered SQL Generation**: GPT-4 converts questions to SQL queries
- **Session-Based Analysis**: Isolated data sessions with DuckDB in-memory storage
- **Drag & Drop Upload**: Easy CSV file upload with validation
- **Real-time Results**: Instant query execution and AI-generated insights
- **Modern UI**: Clean, responsive web interface

## 🏗️ Architecture

### Backend (FastAPI)
- **Framework**: FastAPI with async support
- **Database**: DuckDB (in-memory, per-session)
- **AI Integration**: OpenAI GPT-4 for NL-to-SQL conversion
- **Session Management**: UUID-based isolated sessions
- **Security**: SQL injection prevention and input validation

### Frontend (Vanilla JS)
- **UI**: HTML5, CSS3, JavaScript (ES6+)
- **API Communication**: Fetch API with async/await
- **File Handling**: Drag-and-drop CSV upload
- **Responsive Design**: Mobile-friendly interface

## 📋 Prerequisites

- Python 3.8+
- OpenAI API Key
- Modern web browser

## 🛠️ Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/ai-data-intelligence.git
cd ai-data-intelligence
```

### 2. Backend Setup
```bash
cd backend
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Environment Configuration
```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:
```bash
OPENAI_API_KEY=your_openai_api_key_here
```

### 4. Frontend Setup
No installation required! The frontend is static HTML/CSS/JS.

## 🚀 Running the Application

### Option 1: Run Both Services (Recommended)

**Terminal 1 - Backend:**
```bash
cd backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
python -m http.server 3000
```

### Option 2: Run Backend Only
```bash
cd backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
Then open `frontend/index.html` directly in your browser.

### Option 3: Using VS Code Live Server
- Install "Live Server" extension in VS Code
- Right-click `frontend/index.html` → "Open with Live Server"

## 🌐 Access the Application

- **Frontend UI**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs (FastAPI auto-generated)

## 📖 Usage

1. **Create Session**: Click "Create Session" to start a new analysis session
2. **Upload CSV**: Drag & drop or click to upload your CSV file
3. **Ask Questions**: Type natural language questions like:
   - "Show me sales by region"
   - "What are the top 5 products?"
   - "How many customers are from California?"
4. **View Results**: See generated SQL, AI insights, and data table
5. **Clean Up**: Delete session when done

## 🔌 API Endpoints

### Sessions
- `POST /api/session` - Create new session
- `DELETE /api/session` - Delete session (requires `x-session-id` header)
- `GET /api/session` - Get session info (requires `x-session-id` header)

### Upload
- `POST /api/upload` - Upload CSV file (requires `x-session-id` header)
- `GET /api/upload/schema` - Get table schemas (requires `x-session-id` header)

### Query
- `POST /api/query` - Execute natural language query (requires `x-session-id` header)

## 📁 Project Structure

```
ai-data-intelligence/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── requirements.txt        # Python dependencies
│   ├── services/
│   │   ├── csv_service.py      # CSV processing & DuckDB ingestion
│   │   ├── llm_service.py      # OpenAI integration
│   │   ├── query_service.py    # SQL execution
│   │   └── session_manager.py  # Session handling
│   └── routers/
│       ├── upload.py           # Upload endpoints
│       ├── query.py            # Query endpoints
│       └── session.py          # Session endpoints
├── frontend/
│   ├── index.html              # Main UI
│   ├── style.css               # Styling
│   ├── app.js                  # Frontend logic
│   └── package.json            # Metadata
├── architecture_diagram.drawio # System architecture
├── ARCHITECTURE_DOCUMENTATION.md # Technical docs
└── README.md                   # This file
```

## 🔧 Configuration

### Backend
- **API Host/Port**: Configure in uvicorn command
- **Upload Directory**: Set in `services/session_manager.py`
- **OpenAI Model**: Modify in `services/llm_service.py`

### Frontend
- **API Base URL**: Edit `API_BASE_URL` in `frontend/app.js`

## 🐛 Troubleshooting

### Common Issues

**"Please create a session first"**
- Always create a session before uploading or querying

**CORS Errors**
- Ensure backend is running on port 8000
- Check `API_BASE_URL` in frontend matches backend

**"UNSUPPORTED" Query Response**
- Question may not be answerable with available data
- Try rephrasing or check uploaded CSV structure

**File Upload Fails**
- Verify CSV format and file size
- Check session is active
- Ensure backend has write permissions for temp directory

### Development Tips

- Use `--reload` flag for automatic backend restarts
- Check browser console for frontend errors
- View FastAPI docs at `/docs` for API testing
- Monitor backend logs for debugging

## 🚀 Deployment

### Backend (Production)
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### Frontend (Production)
- Serve static files from `frontend/` directory
- Use any web server (nginx, Apache, etc.)
- Or deploy to CDN/static hosting

