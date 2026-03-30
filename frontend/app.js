// Configuration
const API_BASE_URL = 'http://localhost:8000/api';
let currentSessionId = null;
let currentChart = null;

// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const csvInput = document.getElementById('csvInput');
const uploadStatus = document.getElementById('uploadStatus');
const uploadInfo = document.getElementById('uploadInfo');
const queryInput = document.getElementById('queryInput');
const submitQueryBtn = document.getElementById('submitQueryBtn');
const queryStatus = document.getElementById('queryStatus');
const chatMessages = document.getElementById('chatMessages');

// Event Listeners
uploadArea.addEventListener('click', () => csvInput.click());
uploadArea.addEventListener('dragover', handleDragOver);
uploadArea.addEventListener('drop', handleDrop);
csvInput.addEventListener('change', handleFileSelect);
submitQueryBtn.addEventListener('click', submitQuery);
queryInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && e.ctrlKey) {
        submitQuery();
    }
});

// Session Management (silent, automatic)
async function createSession() {
    try {
        const response = await fetch(`${API_BASE_URL}/session`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        currentSessionId = data.session_id;
        console.log('✅ Session created:', currentSessionId);
    } catch (error) {
        console.error('❌ Error initializing session:', error.message);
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
        uploadInfo.style.display = 'none';
        return;
    }

    if (!file.name.toLowerCase().endsWith('.csv')) {
        uploadStatus.textContent = '❌ Only CSV files are supported.';
        uploadStatus.className = 'upload-status error';
        return;
    }

    if (file.size > 10 * 1024 * 1024) {
        uploadStatus.textContent = '❌ File is too large. Maximum size is 10 MB.';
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

        if (!response.ok) {
            const error = await response.json();
            const msg = Array.isArray(error.detail)
                ? error.detail.map(e => e.msg).join(', ')
                : error.detail || `Upload failed`;
            throw new Error(msg);
        }
        
        const data = await response.json();
        uploadStatus.textContent = `✅ File uploaded successfully`;
        uploadStatus.className = 'upload-status success';
        
        // Show upload info
        uploadInfo.innerHTML = `
            <div class="upload-info-card">
                <strong>${data.table_name}</strong><br>
                📊 ${data.rows} rows | 📁 ${data.columns.length} columns
            </div>
        `;
        uploadInfo.style.display = 'block';
        
        // Update session info display (show active table count)
        updateSessionInfo(data.table_name);
        
        // Clear file input
        csvInput.value = '';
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

    try {
        // Remove welcome message on first query
        const welcome = chatMessages.querySelector('.chat-welcome');
        if (welcome) welcome.remove();

        // Add user message to chat
        addChatMessage(question, 'user');

        // Clear input
        queryInput.value = '';
        queryInput.focus();

        submitQueryBtn.disabled = true;
        queryStatus.textContent = '⏳ Analyzing...';
        queryStatus.className = 'query-status loading';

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
            const msg = Array.isArray(error.detail)
                ? error.detail.map(e => e.msg).join(', ')
                : error.detail || `HTTP ${response.status}`;
            throw new Error(msg);
        }

        const result = await response.json();
        displayResults(result);
        queryStatus.textContent = '';
        queryStatus.className = 'query-status';
    } catch (error) {
        // Show error as a bot reply in the chat instead of a red status bar
        addChatMessage(
            `<div class="message-content"><div class="bot-insight">⚠️ ${escapeHtml(error.message)}</div></div>`,
            'bot'
        );
        queryStatus.textContent = '';
        queryStatus.className = 'query-status';
    } finally {
        submitQueryBtn.disabled = false;
    }
}

// Chat Functions
function addChatMessage(content, type) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `chat-message chat-${type}`;
    
    if (type === 'user') {
        messageDiv.innerHTML = `<div class="message-content">${escapeHtml(content)}</div>`;
    } else {
        messageDiv.innerHTML = content; // Bot messages are HTML
    }
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight; // Auto-scroll to bottom
}

// Display Results
function displayResults(result) {
    const chartId = 'chart-' + Date.now();
    let botMessage = '<div class="message-content">';

    // Insight (primary response)
    if (result.insight) {
        botMessage += `<div class="bot-insight">💡 ${escapeHtml(result.insight)}</div>`;
    }

    // Chart - if applicable
    if (result.chart_hint && result.rows.length > 0) {
        botMessage += `<div class="bot-chart">
            <canvas id="${chartId}" class="chat-chart"></canvas>
        </div>`;
    }

    // Results Table (compact)
    if (result.rows && result.rows.length > 0) {
        botMessage += `<div class="bot-table">
            <div class="table-header">📋 ${result.row_count} rows found</div>
            <div class="table-wrapper">
                <table>
                    <thead><tr>`;
        
        result.columns.forEach(col => {
            botMessage += `<th>${escapeHtml(col)}</th>`;
        });
        botMessage += '</tr></thead><tbody>';

        result.rows.slice(0, 10).forEach((row, idx) => {
            botMessage += '<tr class="' + (idx % 2 === 0 ? 'even' : 'odd') + '">';

            if (Array.isArray(row)) {
                row.forEach(cell => {
                    botMessage += `<td>${escapeHtml(String(cell ?? ''))}</td>`;
                });
            } else {
                result.columns.forEach(col => {
                    const value = row[col];
                    botMessage += `<td>${escapeHtml(String(value ?? ''))}</td>`;
                });
            }

            botMessage += '</tr>';
        });
        botMessage += '</tbody></table>';
        botMessage += '</div>';

        if (result.rows.length > 10) {
            botMessage += `<div class="table-footer">Showing 10 of ${result.row_count} results</div>`;
        }
        botMessage += '</div>';
    }

    botMessage += '</div>';
    addChatMessage(botMessage, 'bot');

    // Render chart if applicable — use the unique chartId for this message
    if (result.chart_hint && result.rows.length > 0) {
        setTimeout(() => renderChart(result, chartId), 100);
    }
}

function renderChart(result, chartId) {
    const chartCanvas = document.getElementById(chartId);
    if (!chartCanvas || !result.chart_data) return;

    const ctx = chartCanvas.getContext('2d');

    try {
        // Each chart is independent — no global destroy needed
        new Chart(ctx, result.chart_data);
    } catch (error) {
        console.error('Chart rendering failed:', error);
    }
}


function updateSessionInfo(tableName) {
    console.log('📋 Table loaded into session:', tableName);
}

function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return String(text).replace(/[&<>"']/g, m => map[m]);
}

// Initialize
async function init() {
    uploadInfo.style.display = 'none';
    console.log('✅ Frontend initialized. Backend API: ' + API_BASE_URL);
    // Session created automatically when chat starts
    await createSession();
}

init();
