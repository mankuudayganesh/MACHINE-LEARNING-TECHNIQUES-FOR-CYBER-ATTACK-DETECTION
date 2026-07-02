/* ============================================
   CyberShield AI - Main JavaScript
   ============================================ */

const API_BASE = '/api';

// ---------- Token Management ----------
function getAccessToken() {
    return localStorage.getItem('accessToken');
}

function getRefreshToken() {
    return localStorage.getItem('refreshToken');
}

function setTokens(access, refresh) {
    localStorage.setItem('accessToken', access);
    if (refresh) {
        localStorage.setItem('refreshToken', refresh);
    }
}

function clearTokens() {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('refreshToken');
    localStorage.removeItem('user');
}

function getUser() {
    const user = localStorage.getItem('user');
    return user ? JSON.parse(user) : null;
}

function setUser(user) {
    localStorage.setItem('user', JSON.stringify(user));
}

function isAuthenticated() {
    return !!getAccessToken();
}

// ---------- API Request Helper ----------
async function apiRequest(endpoint, options = {}) {
    const url = endpoint.startsWith('http') ? endpoint : `${API_BASE}${endpoint}`;
    
    const headers = {
        ...options.headers
    };
    
    // Add auth header if we have a token
    const token = getAccessToken();
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }
    
    // Add content type for JSON
    if (options.body && !(options.body instanceof FormData)) {
        headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(options.body);
    }
    
    try {
        let response = await fetch(url, { ...options, headers });
        
        // Handle 401 - try to refresh token
        if (response.status === 401 && getRefreshToken()) {
            const refreshed = await refreshAccessToken();
            if (refreshed) {
                // Retry the original request
                headers['Authorization'] = `Bearer ${getAccessToken()}`;
                response = await fetch(url, { ...options, headers });
            } else {
                // Refresh failed, logout
                logout();
                return null;
            }
        }
        
        return response;
    } catch (error) {
        console.error('API request error:', error);
        throw error;
    }
}

// ---------- Token Refresh ----------
async function refreshAccessToken() {
    const refreshToken = getRefreshToken();
    if (!refreshToken) return false;
    
    try {
        const response = await fetch(`${API_BASE}/auth/refresh/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh: refreshToken })
        });
        
        if (response.ok) {
            const data = await response.json();
            setTokens(data.access, data.refresh);
            return true;
        }
        return false;
    } catch (error) {
        console.error('Token refresh failed:', error);
        return false;
    }
}

// ---------- Authentication ----------
async function login(email, password) {
    const response = await fetch(`${API_BASE}/auth/login/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
    });
    
    const data = await response.json();
    
    if (response.ok) {
        setTokens(data.access, data.refresh);
        setUser(data.user);
        return { success: true, user: data.user };
    }
    
    return { success: false, error: data.detail || 'Login failed' };
}

async function register(userData) {
    const response = await fetch(`${API_BASE}/auth/register/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(userData)
    });
    
    const data = await response.json();
    
    if (response.ok) {
        return { success: true, data };
    }
    
    // Format error messages
    let errorMsg = 'Registration failed';
    if (data.email) errorMsg = data.email[0];
    else if (data.username) errorMsg = data.username[0];
    else if (data.password) errorMsg = data.password[0];
    else if (data.detail) errorMsg = data.detail;
    
    return { success: false, error: errorMsg };
}

function logout() {
    clearTokens();
    window.location.href = '/';
}

// ---------- User Info ----------
async function fetchCurrentUser() {
    const response = await apiRequest('/users/me/');
    if (response && response.ok) {
        const user = await response.json();
        setUser(user);
        return user;
    }
    return null;
}

// ---------- Toast Notifications ----------
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer') || createToastContainer();
    
    const toastId = 'toast-' + Date.now();
    const bgClass = {
        'success': 'bg-success',
        'error': 'bg-danger',
        'warning': 'bg-warning',
        'info': 'bg-primary'
    }[type] || 'bg-primary';
    
    const iconClass = {
        'success': 'bi-check-circle-fill',
        'error': 'bi-x-circle-fill',
        'warning': 'bi-exclamation-triangle-fill',
        'info': 'bi-info-circle-fill'
    }[type] || 'bi-info-circle-fill';
    
    const toastHTML = `
        <div id="${toastId}" class="toast align-items-center text-white ${bgClass} border-0" role="alert">
            <div class="d-flex">
                <div class="toast-body">
                    <i class="bi ${iconClass} me-2"></i>
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', toastHTML);
    const toastEl = document.getElementById(toastId);
    const toast = new bootstrap.Toast(toastEl, { delay: 4000 });
    toast.show();
    
    toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    container.style.zIndex = '9999';
    document.body.appendChild(container);
    return container;
}

// ---------- Navbar Scroll Effect ----------
function initNavbarScroll() {
    const navbar = document.querySelector('.navbar');
    if (!navbar) return;
    
    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    });
}

// ---------- Loading Overlay ----------
function showLoading() {
    let overlay = document.getElementById('loadingOverlay');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.id = 'loadingOverlay';
        overlay.className = 'loading-overlay';
        overlay.innerHTML = '<div class="loading-spinner"></div>';
        document.body.appendChild(overlay);
    }
    overlay.style.display = 'flex';
}

function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.style.display = 'none';
    }
}

// ---------- Format Date ----------
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// ---------- Auth Guards ----------
function requireAuth() {
    if (!isAuthenticated()) {
        window.location.href = '/login/';
        return false;
    }
    return true;
}

function requireGuest() {
    if (isAuthenticated()) {
        window.location.href = '/dashboard/';
        return false;
    }
    return true;
}

// ---------- Update UI with User Info ----------
function updateUserUI() {
    const user = getUser();
    if (!user) return;
    
    // Update user avatar
    const avatarEl = document.getElementById('userAvatar');
    if (avatarEl && user.full_name) {
        avatarEl.textContent = user.full_name.charAt(0).toUpperCase();
    } else if (avatarEl && user.username) {
        avatarEl.textContent = user.username.charAt(0).toUpperCase();
    }
    
    // Update user name
    const nameEl = document.getElementById('userName');
    if (nameEl) {
        nameEl.textContent = user.full_name || user.username;
    }
}

// ---------- Initialize ----------
document.addEventListener('DOMContentLoaded', () => {
    // Init AOS
    if (typeof AOS !== 'undefined') {
        AOS.init({
            duration: 800,
            once: true,
            offset: 100
        });
    }
    
    // Init navbar scroll
    initNavbarScroll();
    
    // Update user UI
    if (isAuthenticated()) {
        updateUserUI();
    }
});
