/*
 * Registration script for FoodLoop.  This module imports state/district data
 * and dynamically populates the select fields.  It also computes the base
 * URL from the current page so that the frontend works when served from
 * different hosts or ports.  The form submission sends a JSON body to
 * the backend /auth/register endpoint and displays a message on success or
 * failure.
 */

import { populateStateSelect, populateDistrictSelect } from './states.js';

// Determine the base URL dynamically (e.g. http://localhost:8000)
const baseURL = window.location.origin;

// Populate state and district selects on page load
window.addEventListener('DOMContentLoaded', () => {
    populateStateSelect('stateSelect', 'Select state');
    // When state changes, update districts
    const stateSelect = document.getElementById('stateSelect');
    stateSelect.addEventListener('change', (e) => {
        populateDistrictSelect('districtSelect', e.target.value, 'Select district');
    });
});

// Handle registration form submission
document.getElementById('registerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('username').value;
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    const role = document.getElementById('role').value;
    const state = document.getElementById('stateSelect').value;
    const district = document.getElementById('districtSelect').value;
    const body = { username, email, password, role, state, district };
    const messageEl = document.getElementById('registerMessage');
    messageEl.innerText = 'Processing...';
    try {
        const res = await fetch(`${baseURL}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        const data = await res.json();
        if (res.ok) {
            messageEl.style.color = 'green';
            messageEl.innerText = 'Registration successful! You can now log in.';
            // Optionally redirect to login page
        } else {
            messageEl.style.color = 'red';
            messageEl.innerText = data.detail || 'Registration failed';
        }
    } catch (err) {
        messageEl.style.color = 'red';
        messageEl.innerText = 'Network error: ' + err;
    }
});