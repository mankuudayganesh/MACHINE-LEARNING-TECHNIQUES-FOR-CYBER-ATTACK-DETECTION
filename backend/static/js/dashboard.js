/* ============================================
   CyberShield AI - Dashboard JavaScript
   ============================================ */

let selectedFile = null;
let analysisResults = null;
let _allPredPage = 1;
let _allPredPageSize = 100;
let _allPredFilterType = 'all';
let _allPredQuery = '';

// ---------- Sidebar Toggle ----------
function initSidebar() {
    const toggleBtn = document.querySelector('.sidebar-toggle');
    const sidebar = document.querySelector('.sidebar');
    const backdrop = document.querySelector('.sidebar-backdrop');
    
    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', () => {
            sidebar.classList.toggle('show');
            if (backdrop) backdrop.classList.toggle('show');
        });
        
        if (backdrop) {
            backdrop.addEventListener('click', () => {
                sidebar.classList.remove('show');
                backdrop.classList.remove('show');
            });
        }
    }
}

// ---------- File Upload ----------
function initFileUpload() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const browseBtn = document.getElementById('browseBtn');
    const selectedFileEl = document.getElementById('selectedFile');
    
    if (!dropZone || !fileInput) return;
    
    // Click to browse
    if (browseBtn) {
        browseBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            fileInput.click();
        });
    }
    
    dropZone.addEventListener('click', (e) => {
        if (e.target === dropZone || e.target.closest('.drop-zone')) {
            if (!e.target.classList.contains('browse-btn')) {
                fileInput.click();
            }
        }
    });
    
    // Drag and drop
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });
    
    dropZone.addEventListener('dragleave', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
    });
    
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });
    
    // File input change
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });
}

function handleFileSelect(file) {
    selectedFile = file;
    displaySelectedFile(file);
}

function displaySelectedFile(file) {
    const selectedFileEl = document.getElementById('selectedFile');
    const dropZone = document.getElementById('dropZone');
    
    if (selectedFileEl) {
        selectedFileEl.innerHTML = `
            <div class="selected-file">
                <div class="file-info">
                    <i class="bi bi-file-earmark-text"></i>
                    <div>
                        <div class="file-name">${file.name}</div>
                        <div class="file-size">${formatFileSize(file.size)}</div>
                    </div>
                </div>
                <button class="remove-file" onclick="removeSelectedFile()">
                    <i class="bi bi-x-lg"></i>
                </button>
            </div>
        `;
        selectedFileEl.style.display = 'block';
    }
    
    // Show analyze button
    const analyzeBtn = document.getElementById('analyzeBtn');
    if (analyzeBtn) {
        analyzeBtn.disabled = false;
    }
}

function removeSelectedFile() {
    selectedFile = null;
    const selectedFileEl = document.getElementById('selectedFile');
    const fileInput = document.getElementById('fileInput');
    const analyzeBtn = document.getElementById('analyzeBtn');
    
    if (selectedFileEl) {
        selectedFileEl.innerHTML = '';
        selectedFileEl.style.display = 'none';
    }
    
    if (fileInput) {
        fileInput.value = '';
    }
    
    if (analyzeBtn) {
        analyzeBtn.disabled = true;
    }
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// ---------- Analyze File ----------
async function analyzeFile() {
    if (!selectedFile) {
        showToast('Please select a file first', 'warning');
        return;
    }
    
    showLoading();
    
    try {
        const formData = new FormData();
        formData.append('file', selectedFile);
        
        const response = await apiRequest('/predictions/analyze/', {
            method: 'POST',
            body: formData
        });
        
        if (!response) {
            hideLoading();
            return;
        }
        
        if (response.ok) {
            const data = await response.json();
            analysisResults = data;
            displayResults(data);
            showToast('Analysis completed successfully!', 'success');
            
            // Refresh stats and history
            if (typeof loadDashboardStats === 'function') {
                loadDashboardStats();
            }
            if (typeof loadPredictionHistory === 'function') {
                loadPredictionHistory();
            }
        } else {
            const error = await response.json();
            showToast(error.detail || 'Analysis failed', 'error');
        }
    } catch (error) {
        console.error('Analysis error:', error);
        showToast('Analysis failed. Please try again.', 'error');
    } finally {
        hideLoading();
    }
}

// ---------- Display Results ----------
function displayResults(data) {
    const resultsContainer = document.getElementById('resultsContainer');
    if (!resultsContainer) return;
    // Ensure container gets proper styling
    resultsContainer.classList.add('results-container');
    resultsContainer.classList.add('mb-4');
    
    // API returns total_records and attack_count, not total_samples and attacks_detected
    const totalSamples = data.total_records || data.total_samples || 0;
    const attackCount = data.attack_count || data.attacks_detected || 0;
    const normalCount = data.normal_count || 0;
    const attackRate = totalSamples > 0 ? ((attackCount / totalSamples) * 100).toFixed(1) : 0;
    
    resultsContainer.innerHTML = `
        <div class="results-header">
            <h5><i class="bi bi-clipboard-check"></i> Analysis Results</h5>
            <div>
                <button class="btn btn-sm btn-outline-light me-2" onclick="exportResults('csv')">
                    <i class="bi bi-download me-1"></i> Export CSV
                </button>
                <button class="btn btn-sm btn-outline-light" onclick="exportResults('json')">
                    <i class="bi bi-file-code me-1"></i> Export JSON
                </button>
            </div>
        </div>
        <div class="results-summary">
            <div class="summary-item">
                <div class="summary-value">${totalSamples.toLocaleString()}</div>
                <div class="summary-label">Total Samples</div>
            </div>
            <div class="summary-item">
                <div class="summary-value text-danger">${attackCount.toLocaleString()}</div>
                <div class="summary-label">Attacks Detected</div>
            </div>
            <div class="summary-item">
                <div class="summary-value text-success">${normalCount.toLocaleString()}</div>
                <div class="summary-label">Normal Traffic</div>
            </div>
            <div class="summary-item">
                <div class="summary-value ${attackRate > 50 ? 'text-danger' : 'text-warning'}">${attackRate}%</div>
                <div class="summary-label">Attack Rate</div>
            </div>
        </div>
        <div class="results-table-container">
            <h6 class="mb-3">Uploaded File - Predictions (First 100)</h6>
            <div class="table-responsive">
                <table class="table table-dark table-striped table-hover align-middle">
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Prediction</th>
                            <th>Label</th>
                            <th>Confidence</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${generateResultsTableRows(data.predictions || [], data.labels || [], data.confidence || [])}
                    </tbody>
                </table>
            </div>
        </div>
    `;
    
    resultsContainer.style.display = 'block';
    resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function generateResultsTableRows(predictions, labels = [], confidence = []) {
    const displayPredictions = predictions.slice(0, 100);
    return displayPredictions.map((pred, index) => {
        const labelPred = String(pred ?? '').toLowerCase();
        
        // Map prediction to badge color
        const getBadgeColor = (p) => {
            p = String(p).toLowerCase().trim();
            if (p === 'normal') return 'bg-success';
            if (p.includes('dos')) return 'bg-danger';
            if (p.includes('exploit')) return 'bg-danger';
            if (p.includes('generic')) return 'bg-warning';
            if (p.includes('reconnaissance')) return 'bg-info';
            if (p.includes('fuzz')) return 'bg-danger';
            if (p.includes('shellcode')) return 'bg-danger';
            if (p.includes('backdoor')) return 'bg-danger';
            if (p.includes('worm')) return 'bg-danger';
            if (p.includes('analysis')) return 'bg-warning';
            return 'bg-secondary';
        };
        
        const badgeColor = getBadgeColor(labelPred);
        const gt = labels[index] !== undefined ? labels[index] : '-';
        const conf = confidence[index] !== undefined ? Number(confidence[index]).toFixed(4) : '-';
        
        return `
            <tr>
                <td>${index + 1}</td>
                <td class="fw-semibold">${labelPred}</td>
                <td>${gt}</td>
                <td>${conf}</td>
                <td>
                    <span class="badge ${badgeColor} text-uppercase">
                        ${labelPred === 'normal' ? 'Normal' : 'Attack'}
                    </span>
                </td>
            </tr>
        `;
    }).join('');
}

function showAllPredictions() {
    if (!analysisResults) {
        showToast('No results to display', 'warning');
        return;
    }
    _allPredPage = 1; // reset to first page
    _allPredRender();
    const modal = new bootstrap.Modal(document.getElementById('allPredictionsModal'));
    modal.show();
}

function _allPredRender() {
    const preds = analysisResults?.predictions || [];
    const labels = analysisResults?.labels || [];
    const conf = analysisResults?.confidence || [];
    const body = document.getElementById('allPredictionsBody');
    const pageInfo = document.getElementById('allPredPageInfo');
    const prevBtn = document.getElementById('allPredPrev');
    const nextBtn = document.getElementById('allPredNext');
    if (!body || !pageInfo) return;

    // Build filtered index list based on filter type and query
    const q = (_allPredQuery || '').toString().trim().toLowerCase();
    const indices = [];
    
    const getBadgeColor = (p) => {
        p = String(p).toLowerCase().trim();
        if (p === 'normal') return 'bg-success';
        if (p.includes('dos')) return 'bg-danger';
        if (p.includes('exploit')) return 'bg-danger';
        if (p.includes('generic')) return 'bg-warning';
        if (p.includes('reconnaissance')) return 'bg-info';
        return 'bg-secondary';
    };
    
    for (let i = 0; i < preds.length; i++) {
        const predRaw = preds[i];
        const predLabel = String(predRaw ?? '').toLowerCase();
        const predIsAttack = predLabel !== 'normal';
        const gt = (labels[i] !== undefined && labels[i] !== null) ? String(labels[i]).toLowerCase() : null;
        const gtNorm = gt === null ? null : (gt.includes('attack') ? 'attack' : (gt.includes('normal') ? 'normal' : gt));
        const mismatch = gtNorm ? ((predIsAttack ? 'attack' : 'normal') !== gtNorm) : false;

        // Filter type
        if (_allPredFilterType === 'attacks' && predLabel === 'normal') continue;
        if (_allPredFilterType === 'normal' && predLabel !== 'normal') continue;
        if (_allPredFilterType === 'mismatch' && !mismatch) continue;

        // Query matches index (1-based), prediction, label, or status word
        if (q) {
            const idxStr = String(i + 1);
            const statusWord = predIsAttack ? 'attack' : 'normal';
            const confStr = (conf[i] !== undefined && conf[i] !== null) ? String(Number(conf[i]).toFixed(4)) : '';
            const hay = `${idxStr} ${predLabel} ${gtNorm ?? ''} ${statusWord} ${confStr}`.toLowerCase();
            if (!hay.includes(q)) continue;
        }
        indices.push(i);
    }

    const total = indices.length;
    const totalPages = Math.max(1, Math.ceil(total / _allPredPageSize));
    _allPredPage = Math.min(Math.max(1, _allPredPage), totalPages);
    const start = (_allPredPage - 1) * _allPredPageSize;
    const end = Math.min(start + _allPredPageSize, total);

    body.innerHTML = indices.slice(start, end).map((realIdx, rel) => {
        const predRaw = preds[realIdx];
        const labelPred = String(predRaw ?? '').toLowerCase();
        const isAttack = labelPred !== 'normal';
        const badgeColor = getBadgeColor(labelPred);
        const gtShow = labels[realIdx] !== undefined ? labels[realIdx] : '-';
        const c = conf[realIdx] !== undefined ? Number(conf[realIdx]).toFixed(4) : '-';
        return `
            <tr>
                <td>${realIdx + 1}</td>
                <td class="fw-semibold">${labelPred}</td>
                <td>${gtShow}</td>
                <td>${c}</td>
                <td>
                    <span class="badge ${badgeColor} text-uppercase">
                        ${isAttack ? 'Attack' : 'Normal'}
                    </span>
                </td>
            </tr>
        `;
    }).join('');

    pageInfo.textContent = `Page ${_allPredPage}/${totalPages} — ${total} row(s)`;
    if (prevBtn) prevBtn.disabled = _allPredPage <= 1;
    if (nextBtn) nextBtn.disabled = _allPredPage >= totalPages;
}

function allPredPrevPage() {
    _allPredPage -= 1;
    _allPredRender();
}

function allPredNextPage() {
    _allPredPage += 1;
    _allPredRender();
}

function allPredChangePageSize(val) {
    const size = parseInt(val, 10);
    if (!Number.isNaN(size) && size > 0) {
        _allPredPageSize = size;
        _allPredPage = 1;
        _allPredRender();
    }
}

function allPredSetFilter(type) {
    _allPredFilterType = String(type || 'all');
    _allPredPage = 1;
    _allPredRender();
}

function allPredSetQuery(val) {
    _allPredQuery = (val || '').toString();
    _allPredPage = 1;
    _allPredRender();
}

// ---------- Export Results ----------
function exportResults(format) {
    if (!analysisResults) {
        showToast('No results to export', 'warning');
        return;
    }
    
    if (format === 'json') {
        // Use correct field names from API response
        const total_records = analysisResults.total_records || analysisResults.total_samples || 0;
        const attack_count = analysisResults.attack_count || analysisResults.attacks_detected || 0;
        const normal_count = analysisResults.normal_count || 0;
        const predictions = analysisResults.predictions || [];
        const labels = analysisResults.labels || [];
        const confidence = analysisResults.confidence || [];
        const payload = { total_records, attack_count, normal_count, predictions, labels, confidence };
        const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
        downloadBlob(blob, 'analysis_results.json');
    } else if (format === 'csv') {
        const preds = analysisResults.predictions || [];
        const labels = analysisResults.labels || [];
        const conf = analysisResults.confidence || [];
        let csv = 'Index,Prediction,Label,Confidence,Status\n';
        preds.forEach((pred, index) => {
            const p = String(pred ?? '').toLowerCase();
            const isAttack = p !== 'normal';
            const gt = labels[index] !== undefined ? labels[index] : '';
            const c = conf[index] !== undefined ? Number(conf[index]).toFixed(4) : '';
            csv += `${index + 1},${isAttack ? 'attack' : 'normal'},${gt},${c},${isAttack ? 'Attack' : 'Normal'}\n`;
        });
        const blob = new Blob([csv], { type: 'text/csv' });
        downloadBlob(blob, 'analysis_results.csv');
    }
    
    showToast(`Results exported as ${format.toUpperCase()}`, 'success');
}

function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// ---------- Dashboard Stats ----------
async function loadDashboardStats() {
    const statsContainer = document.getElementById('dashboardStats');
    if (!statsContainer) return;
    
    try {
        const response = await apiRequest('/predictions/stats/');
        if (!response || !response.ok) return;
        
        const data = await response.json();
        
        // Update stat cards
        const totalAnalysesEl = document.getElementById('statTotalAnalyses');
        const attacksEl = document.getElementById('statAttacks');
        const normalEl = document.getElementById('statNormal');
        const accuracyEl = document.getElementById('statAccuracy');
        
        if (totalAnalysesEl) totalAnalysesEl.textContent = (data.total_analyses || 0).toLocaleString();
        if (attacksEl) attacksEl.textContent = (data.total_attacks || 0).toLocaleString();
        if (normalEl) normalEl.textContent = (data.total_normal || 0).toLocaleString();
        if (accuracyEl) {
            const total = (data.total_attacks || 0) + (data.total_normal || 0);
            const rate = total > 0 ? ((data.total_attacks / total) * 100).toFixed(1) : 0;
            accuracyEl.textContent = rate + '%';
        }
    } catch (error) {
        console.error('Failed to load stats:', error);
    }
}

// ---------- Prediction History ----------
async function loadPredictionHistory(limit = 5) {
    const historyTable = document.getElementById('historyTableBody');
    if (!historyTable) return;
    
    try {
        const response = await apiRequest(`/predictions/history/?limit=${limit}`);
        if (!response || !response.ok) return;
        
        const data = await response.json();
        
        if (data.length === 0) {
            historyTable.innerHTML = `
                <tr>
                    <td colspan="5" class="text-center py-4">
                        <div class="empty-state">
                            <i class="bi bi-inbox"></i>
                            <p class="mb-0 text-muted">No analysis history yet</p>
                        </div>
                    </td>
                </tr>
            `;
            return;
        }
        
        historyTable.innerHTML = data.map(item => `
            <tr>
                <td>${item.filename}</td>
                <td>${formatDate(item.created_at)}</td>
                <td>${(item.total_samples || 0).toLocaleString()}</td>
                <td>
                    <span class="badge bg-danger">${item.attacks_detected || 0}</span>
                    <span class="badge bg-success ms-1">${item.normal_count || 0}</span>
                </td>
                <td>
                    <button class="btn-icon" onclick="viewPrediction(${item.id})" title="View Details">
                        <i class="bi bi-eye"></i>
                    </button>
                    <button class="btn-icon btn-danger ms-1" onclick="deletePrediction(${item.id})" title="Delete">
                        <i class="bi bi-trash"></i>
                    </button>
                </td>
            </tr>
        `).join('');
    } catch (error) {
        console.error('Failed to load history:', error);
    }
}

async function loadFullHistory() {
    const historyTable = document.getElementById('fullHistoryTableBody');
    if (!historyTable) return;
    
    try {
        showLoading();
        const response = await apiRequest('/predictions/history/');
        hideLoading();
        
        if (!response || !response.ok) return;
        
        const data = await response.json();
        
        if (data.length === 0) {
            historyTable.innerHTML = `
                <tr>
                    <td colspan="6" class="text-center py-5">
                        <div class="empty-state">
                            <i class="bi bi-inbox"></i>
                            <h4>No Analysis History</h4>
                            <p>Upload your first file to start analyzing network traffic</p>
                            <a href="/analyze/" class="btn btn-gradient mt-3">
                                <i class="bi bi-upload me-2"></i> Upload File
                            </a>
                        </div>
                    </td>
                </tr>
            `;
            return;
        }
        
        historyTable.innerHTML = data.map((item, index) => {
            const attackRate = item.total_samples > 0 
                ? ((item.attacks_detected / item.total_samples) * 100).toFixed(1) 
                : 0;
            return `
                <tr>
                    <td>${index + 1}</td>
                    <td>
                        <div class="d-flex align-items-center gap-2">
                            <i class="bi bi-file-earmark-text text-primary"></i>
                            ${item.filename}
                        </div>
                    </td>
                    <td>${formatDate(item.created_at)}</td>
                    <td>${(item.total_samples || 0).toLocaleString()}</td>
                    <td>
                        <span class="badge bg-danger me-1">${(item.attacks_detected || 0).toLocaleString()} attacks</span>
                        <span class="badge bg-success">${(item.normal_count || 0).toLocaleString()} normal</span>
                        <div class="small text-muted mt-1">${attackRate}% attack rate</div>
                    </td>
                    <td>
                        <button class="btn-icon" onclick="viewPrediction(${item.id})" title="View Details">
                            <i class="bi bi-eye"></i>
                        </button>
                        <button class="btn-icon btn-danger ms-1" onclick="deletePrediction(${item.id})" title="Delete">
                            <i class="bi bi-trash"></i>
                        </button>
                    </td>
                </tr>
            `;
        }).join('');
    } catch (error) {
        hideLoading();
        console.error('Failed to load history:', error);
        showToast('Failed to load history', 'error');
    }
}

// ---------- View Prediction ----------
async function viewPrediction(id) {
    try {
        showLoading();
        const response = await apiRequest(`/predictions/${id}/`);
        hideLoading();
        
        if (!response || !response.ok) {
            showToast('Failed to load prediction details', 'error');
            return;
        }
        
        const data = await response.json();
        
        // Show in modal
        const modal = new bootstrap.Modal(document.getElementById('predictionModal'));
        
        const modalBody = document.getElementById('predictionModalBody');
        const modalTitle = document.getElementById('predictionModalTitle');
        
        if (modalTitle) {
            modalTitle.textContent = data.filename;
        }
        
        if (modalBody) {
            const predictions = data.results || [];
            const attackRate = data.total_samples > 0 
                ? ((data.attacks_detected / data.total_samples) * 100).toFixed(1) 
                : 0;
            
            modalBody.innerHTML = `
                <div class="results-summary mb-4">
                    <div class="summary-item">
                        <div class="summary-value">${(data.total_samples || 0).toLocaleString()}</div>
                        <div class="summary-label">Total Samples</div>
                    </div>
                    <div class="summary-item">
                        <div class="summary-value text-danger">${(data.attacks_detected || 0).toLocaleString()}</div>
                        <div class="summary-label">Attacks</div>
                    </div>
                    <div class="summary-item">
                        <div class="summary-value text-success">${(data.normal_count || 0).toLocaleString()}</div>
                        <div class="summary-label">Normal</div>
                    </div>
                    <div class="summary-item">
                        <div class="summary-value ${attackRate > 50 ? 'text-danger' : 'text-warning'}">${attackRate}%</div>
                        <div class="summary-label">Attack Rate</div>
                    </div>
                </div>
                <h6>Sample Predictions (First 50)</h6>
                <div class="table-responsive" style="max-height: 300px; overflow-y: auto;">
                    <table class="table table-sm">
                        <thead>
                            <tr>
                                <th>#</th>
                                <th>Prediction</th>
                                <th>Type</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${predictions.slice(0, 50).map((pred, i) => {
                                const isAttack = pred.toLowerCase() !== 'normal';
                                return `
                                    <tr>
                                        <td>${i + 1}</td>
                                        <td>${pred}</td>
                                        <td><span class="badge ${isAttack ? 'bg-danger' : 'bg-success'}">${isAttack ? 'Attack' : 'Normal'}</span></td>
                                    </tr>
                                `;
                            }).join('')}
                        </tbody>
                    </table>
                </div>
            `;
        }
        
        modal.show();
    } catch (error) {
        hideLoading();
        console.error('Failed to view prediction:', error);
        showToast('Failed to load prediction details', 'error');
    }
}

// ---------- Delete Prediction ----------
async function deletePrediction(id) {
    if (!confirm('Are you sure you want to delete this analysis?')) {
        return;
    }
    
    try {
        const response = await apiRequest(`/predictions/${id}/`, {
            method: 'DELETE'
        });
        
        if (response && (response.ok || response.status === 204)) {
            showToast('Analysis deleted successfully', 'success');
            
            // Refresh data
            if (typeof loadDashboardStats === 'function') {
                loadDashboardStats();
            }
            if (typeof loadPredictionHistory === 'function') {
                loadPredictionHistory();
            }
            if (typeof loadFullHistory === 'function') {
                loadFullHistory();
            }
        } else {
            showToast('Failed to delete analysis', 'error');
        }
    } catch (error) {
        console.error('Delete error:', error);
        showToast('Failed to delete analysis', 'error');
    }
}

// ---------- Settings Functions ----------
async function loadProfile() {
    try {
        const response = await apiRequest('/users/me/');
        if (!response || !response.ok) return;
        
        const user = await response.json();
        setUser(user);
        
        // Update form fields
        const usernameInput = document.getElementById('username');
        const emailInput = document.getElementById('email');
        const fullNameInput = document.getElementById('fullName');
        
        if (usernameInput) usernameInput.value = user.username || '';
        if (emailInput) emailInput.value = user.email || '';
        if (fullNameInput) fullNameInput.value = user.full_name || '';
        
        // Update account info
        const joinDateEl = document.getElementById('joinDate');
        const lastLoginEl = document.getElementById('lastLogin');
        
        if (joinDateEl && user.date_joined) {
            joinDateEl.textContent = formatDate(user.date_joined);
        }
        if (lastLoginEl && user.last_login) {
            lastLoginEl.textContent = formatDate(user.last_login);
        }
        
        updateUserUI();
    } catch (error) {
        console.error('Failed to load profile:', error);
    }
}

async function updateProfile(formData) {
    try {
        const response = await apiRequest('/users/me/', {
            method: 'PATCH',
            body: formData
        });
        
        if (response && response.ok) {
            const user = await response.json();
            setUser(user);
            updateUserUI();
            showToast('Profile updated successfully!', 'success');
            return true;
        } else {
            const error = await response.json();
            showToast(error.detail || 'Failed to update profile', 'error');
            return false;
        }
    } catch (error) {
        console.error('Update profile error:', error);
        showToast('Failed to update profile', 'error');
        return false;
    }
}

async function changePassword(currentPassword, newPassword) {
    try {
        const response = await apiRequest('/users/me/change-password/', {
            method: 'POST',
            body: { current_password: currentPassword, new_password: newPassword }
        });
        
        if (response && response.ok) {
            showToast('Password changed successfully!', 'success');
            return true;
        } else {
            const error = await response.json();
            let errorMsg = 'Failed to change password';
            if (error.current_password) errorMsg = error.current_password[0];
            else if (error.new_password) errorMsg = error.new_password[0];
            else if (error.detail) errorMsg = error.detail;
            showToast(errorMsg, 'error');
            return false;
        }
    } catch (error) {
        console.error('Change password error:', error);
        showToast('Failed to change password', 'error');
        return false;
    }
}

async function deleteAccount() {
    if (!confirm('Are you sure you want to delete your account? This action cannot be undone.')) {
        return;
    }
    
    try {
        const response = await apiRequest('/users/me/', {
            method: 'DELETE'
        });
        
        if (response && (response.ok || response.status === 204)) {
            showToast('Account deleted successfully', 'success');
            setTimeout(() => {
                clearTokens();
                window.location.href = '/';
            }, 1500);
        } else {
            showToast('Failed to delete account', 'error');
        }
    } catch (error) {
        console.error('Delete account error:', error);
        showToast('Failed to delete account', 'error');
    }
}

// ---------- Initialize Dashboard ----------
document.addEventListener('DOMContentLoaded', () => {
    // Check auth for protected pages
    const protectedPages = ['/dashboard/', '/analyze/', '/history/', '/settings/'];
    const currentPath = window.location.pathname;
    
    if (protectedPages.some(page => currentPath.startsWith(page))) {
        if (!requireAuth()) return;
    }
    
    // Init sidebar
    initSidebar();
    
    // Init file upload
    initFileUpload();
    
    // Load dashboard data
    if (currentPath.includes('/dashboard')) {
        loadDashboardStats();
        loadPredictionHistory();
    }
    
    // Load full history
    if (currentPath.includes('/history')) {
        loadFullHistory();
    }
    
    // Load settings
    if (currentPath.includes('/settings')) {
        loadProfile();
    }
});
