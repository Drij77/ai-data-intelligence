// Configuration
const API_BASE_URL = 'http://localhost:8000/api';
let currentSessionId = null;

// DOM Elements
const createSessionBtn = document.getElementById('createSessionBtn');
const deleteSessionBtn = document.getElementById('deleteSessionBtn');
const sessionStatus = document.getElementById('sessionStatus');
const uploadArea = document.getElementById('uploadArea');
const csvInput = document.getElementById('csvInput');
const uploadStatus = document.getElementById('uploadStatus');
const queryInput = document.getElementById('queryInput');
const submitQueryBtn = document.getElementById('submitQueryBtn');
const queryStatus = document.getElementById('queryStatus');
const resultsContainer = document.getElementById('resultsContainer');

// Event Listeners
createSessionBtn.addEventListener('click', createSession);
deleteSessionBtn.addEventListener('click', deleteSession);
uploadArea.addEventListener('click', () => csvInput.click());
uploadArea.addEventListener('dragover', handleDragOver);
uploadArea.addEventListener('drop', handleDrop);
csvInput.addEventListener('change', handleFileSelect);
submitQueryBtn.addEventListener('click', submitQuery);

// Session Management
async function createSession() {
    try {
        createSessionBtn.disabled = true;
        sessionStatus.textContent = '⏳ Creating session...';
        
        const response = await fetch(`${API_BASE_URL}/session`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        currentSessionId = data.session_id;
        
        sessionStatus.innerHTML = `✅ Session created: <strong>${currentSessionId}</strong>`;
        deleteSessionBtn.disabled = false;
        uploadArea.style.pointerEvents = 'auto';
        queryInput.disabled = false;
    } catch (error) {
        sessionStatus.textContent = `❌ Error: ${error.message}`;
    } finally {
        createSessionBtn.disabled = false;
    }
}

async function deleteSession() {
    if (!currentSessionId) {
        sessionStatus.textContent = '❌ No active session.';
        return;
    }

    try {
        deleteSessionBtn.disabled = true;
        sessionStatus.textContent = '⏳ Deleting session...';
        
        const response = await fetch(`${API_BASE_URL}/session`, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json',
                'X-Session-ID': currentSessionId
            }
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        currentSessionId = null;
        sessionStatus.textContent = '✅ Session deleted.';
        deleteSessionBtn.disabled = true;
        uploadArea.style.pointerEvents = 'none';
        queryInput.disabled = true;
        resultsContainer.innerHTML = '<p class="empty-state">Results will appear here...</p>';
    } catch (error) {
        sessionStatus.textContent = `❌ Error: ${error.message}`;
    } finally {
        deleteSessionBtn.disabled = false;
    }
}

// File Upload
function handleDragOver(e) {
    e.preventDefault();
    uploadArea.style.borderColor = '#764ba2';
    uploadArea.style.background = '#f0f2ff';
}

function handleDrop(e) {
    e.preventDefault();
    uploadArea.style.borderColor = '#667eea';
    uploadArea.style.background = '#f8f9ff';
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        csvInput.files = files;
        handleFileSelect();
    }
}

async function handleFileSelect() {
    const file = csvInput.files[0];
    
    if (!file) {
        uploadStatus.textContent = '';
        return;
    }

    if (!currentSessionId) {
        uploadStatus.textContent = '❌ Please create a session first.';
        uploadStatus.className = 'upload-status error';
        return;
    }

    if (!file.name.endsWith('.csv')) {
        uploadStatus.textContent = '❌ Only CSV files are supported.';
        uploadStatus.className = 'upload-status error';
        return;
    }

    try {
        uploadStatus.textContent = '⏳ Uploading...';
        uploadStatus.className = 'upload-status loading';
        
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            headers: { 'X-Session-ID': currentSessionId },
            body: formData
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        uploadStatus.textContent = `✅ File uploaded: ${data.table_name}`;
        uploadStatus.className = 'upload-status success';
    } catch (error) {
        uploadStatus.textContent = `❌ Upload failed: ${error.message}`;
        uploadStatus.className = 'upload-status error';
    }
}

// Query
async function submitQuery() {
    const question = queryInput.value.trim();

    if (!question) {
        queryStatus.textContent = '⚠️ Please enter a question.';
        queryStatus.className = 'query-status';
        return;
    }

    if (!currentSessionId) {
        queryStatus.textContent = '❌ Please create a session first.';
        queryStatus.className = 'query-status error';
        return;
    }

    try {
        submitQueryBtn.disabled = true;
        queryStatus.textContent = '⏳ Analyzing...';
        queryStatus.className = 'query-status loading';
        resultsContainer.innerHTML = '<p class="empty-state">Processing your question...</p>';

        const response = await fetch(`${API_BASE_URL}/query/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-Session-ID': currentSessionId
            },
            body: JSON.stringify({ question })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || `HTTP ${response.status}`);
        }

        const result = await response.json();
        displayResults(result);
        queryStatus.textContent = '✅ Query completed successfully.';
        queryStatus.className = 'query-status success';
    } catch (error) {
        queryStatus.textContent = `❌ Query failed: ${error.message}`;
        queryStatus.className = 'query-status error';
        resultsContainer.innerHTML = '<p class="empty-state">Results will appear here...</p>';
    } finally {
        submitQueryBtn.disabled = false;
    }
}

// Display Results
function displayResults(result) {
    let html = '<div class="result-item">';

    // Question
    html += `<h3>Question</h3>`;
    html += `<p>${escapeHtml(result.question)}</p>`;

    // Insight
    if (result.insight) {
        html += `<div class="result-insight">💡 <strong>Insight:</strong> ${escapeHtml(result.insight)}</div>`;
    }

    // SQL Query
    html += `<h3 style="margin-top: 15px;">SQL Generated</h3>`;
    html += `<div class="result-sql">${escapeHtml(result.sql)}</div>`;

    // Results Table
    if (result.rows && result.rows.length > 0) {
        html += `<h3 style="margin-top: 15px;">Results</h3>`;
        html += '<div class="result-table">';
        html += '<table>';
        
        // Headers
        html += '<thead><tr>';
        result.columns.forEach(col => {
            html += `<th>${escapeHtml(col)}</th>`;
        });
        html += '</tr></thead>';

        // Rows
        html += '<tbody>';
        result.rows.slice(0, 50).forEach(row => {
            html += '<tr>';

            if (Array.isArray(row)) {
                row.forEach(cell => {
                    html += `<td>${escapeHtml(String(cell ?? ''))}</td>`;
                });
            } else {
                result.columns.forEach(col => {
                    const value = row[col];
                    html += `<td>${escapeHtml(String(value ?? ''))}</td>`;
                });
            }

            html += '</tr>';
        });
        html += '</tbody>';
        html += '</table>';
        html += '</div>';

        if (result.rows.length > 50) {
            html += `<p style="margin-top: 10px; color: #999; font-size: 0.9em;">Showing 50 of ${result.rows.length} results</p>`;
        }
    } else {
        html += '<p style="color: #999; margin-top: 10px;">No results returned.</p>';
    }

    html += '</div>';
    resultsContainer.innerHTML = html;
}

function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// Initialize
function init() {
    queryInput.disabled = true;
    deleteSessionBtn.disabled = true;
    uploadArea.style.pointerEvents = 'none';
    console.log('✅ Frontend initialized. Backend API: ' + API_BASE_URL);
}

init();
