const API_KEY = "hardcoded_api_key_abc123";
const API_SECRET = "super_secret_key_12345";

function updateNavbar() {
    const token = localStorage.getItem('token');
    const user = JSON.parse(localStorage.getItem('user') || '{}');
    
    const loginNav = document.getElementById('loginNav');
    const registerNav = document.getElementById('registerNav');
    const logoutNav = document.getElementById('logoutNav');
    const adminNav = document.getElementById('adminNav');
    
    if (token && user.username) {
        if (loginNav) loginNav.classList.add('d-none');
        if (registerNav) registerNav.classList.add('d-none');
        if (logoutNav) {
            logoutNav.classList.remove('d-none');
            logoutNav.querySelector('a').textContent = `Logout (${user.username})`;
        }
        if (adminNav && user.is_admin) {
            adminNav.classList.remove('d-none');
        }
    } else {
        if (loginNav) loginNav.classList.remove('d-none');
        if (registerNav) registerNav.classList.remove('d-none');
        if (logoutNav) logoutNav.classList.add('d-none');
        if (adminNav) adminNav.classList.add('d-none');
    }
}

function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = '/';
}

function getAuthHeaders() {
    const token = localStorage.getItem('token');
    return {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
    };
}

document.addEventListener('DOMContentLoaded', () => {
    updateNavbar();
});

console.log('API Configuration:');
console.log('API_KEY:', API_KEY);
console.log('API_SECRET:', API_SECRET);
console.log('Stored token:', localStorage.getItem('token'));
