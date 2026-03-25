# AI Data Intelligence - Frontend

A modern, user-friendly interface for querying CSV data using natural language powered by GPT-4o-mini.

## Features

✨ **Session Management** - Create and manage isolated analysis sessions
📁 **CSV Upload** - Drag-and-drop or click to upload CSV files
🤖 **Natural Language Queries** - Ask questions about your data in plain English
📊 **Instant Results** - View query results with generated SQL and insights
💡 **AI Insights** - Automated plain-English summaries of results

## Getting Started

### Prerequisites

- Python 3.8+
- Backend API running on `http://localhost:8000`

### Installation

No installation needed! It's just static HTML/CSS/JavaScript.

### Running the Frontend

**Option 1: Using Python (Built-in)**
```bash
cd frontend
python -m http.server 3000
```

**Option 2: Using Python 3**
```bash
python3 -m http.server 3000
```

**Option 3: Using Node.js (if installed)**
```bash
npx http-server -p 3000
```

**Option 4: Using VSCode Live Server Extension**
- Install "Live Server" extension in VS Code
- Right-click `index.html` and select "Open with Live Server"

### Access the Application

Open your browser and navigate to:
```
http://localhost:3000
```

## Usage

1. **Create a Session**
   - Click "Create Session" to start a new analysis session
   - Note the session ID displayed

2. **Upload Data**
   - Click the upload area or drag & drop a CSV file
   - Supported format: `.csv`
   - The data will be loaded into DuckDB

3. **Ask Questions**
   - Type your question in the query box
   - Examples:
     - "Show me the sales by region"
     - "What are the top 5 products by revenue?"
     - "How many customers are in each state?"
   - Click "Ask Question" or press Enter

4. **View Results**
   - See the generated SQL query
   - Read the AI-generated insight
   - Browse the results table
   - Up to 50 rows displayed (view all in database)

5. **Clean Up**
   - Click "Delete Session" to end the analysis session

## API Integration

The frontend communicates with the backend via these endpoints:

### Sessions
- `POST /api/session` - Create a new session
- `DELETE /api/session` - Delete a session

### Upload
- `POST /api/upload` - Upload a CSV file

### Query
- `POST /api/query/` - Execute a natural language query

**Headers required:**
- `X-Session-ID`: Your session ID (for upload and query endpoints)
- `Content-Type`: application/json (for query endpoint)

## Project Structure

```
frontend/
├── index.html        # Main HTML file
├── style.css         # Styling and responsive design
├── app.js            # JavaScript API logic
├── package.json      # Project metadata
└── README.md         # This file
```

## Troubleshooting

### "Please create a session first"
- Click the "Create Session" button before uploading or querying

### CORS Errors
- Ensure the backend is running and has CORS enabled
- Check that `API_BASE_URL` in `app.js` matches your backend URL

### "File upload failed"
- Verify the file is a valid CSV format
- Check that your session is still active
- Ensure the backend is running

### Query returns "UNSUPPORTED"
- The question might not be answerable with your data
- Try rephrasing your question
- Verify your CSV file was uploaded successfully

## Configuration

To change the backend API URL, edit `app.js`:

```javascript
const API_BASE_URL = 'http://localhost:8000/api';
```

## Browser Support

- Chrome/Chromium (recommended)
- Firefox
- Safari
- Edge

## License

MIT License - Feel free to use and modify!

## Notes

- Sessions are stored in-memory on the backend (local development only)
- For production, implement persistent session storage
- CSV files are converted to DuckDB tables per session
- Results are limited to 50 rows in the UI but all data is available in the database
