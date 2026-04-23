// Handle login form submission
/*
 * Login script for FoodLoop.  Uses FormData to send the username and
 * password to the backend and stores the returned JWT token in
 * localStorage.  The base URL is derived from the current origin to
 * support running the frontend and backend on different ports or hosts.
 */

// Compute base URL from current location
const loginBaseURL = window.location.origin;

document.getElementById('loginForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);
    const messageEl = document.getElementById('loginMessage');
    messageEl.innerText = 'Logging in...';
    try {
        const res = await fetch(`${loginBaseURL}/auth/token`, {
            method: 'POST',
            body: formData,
        });
        const data = await res.json();
        if (res.ok) {
            localStorage.setItem('token', data.access_token);
            window.location.href = 'dashboard.html';
        } else {
            messageEl.style.color = 'red';
            messageEl.innerText = data.detail || 'Login failed';
        }
    } catch (err) {
        messageEl.style.color = 'red';
        messageEl.innerText = 'Network error: ' + err;
    }
});