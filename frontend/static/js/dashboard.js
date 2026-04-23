/*
 * Dashboard script for FoodLoop.  This module handles role-specific
 * functionality for donors, NGOs and volunteers.  It imports helper
 * functions to populate location filters and uses a shared apiFetch
 * wrapper that automatically injects the JWT token.  The base URL is
 * computed from window.location.origin so the frontend works in any
 * environment.
 */

import { populateStateSelect, populateDistrictSelect } from './states.js';

// Determine base URL (e.g. http://localhost:8000)
const dashboardBaseURL = window.location.origin;

// Utility: fetch with Authorization header and baseURL prefix
async function apiFetch(path, options = {}) {
    const token = localStorage.getItem('token');
    if (!token) {
        window.location.href = 'login.html';
        return;
    }
    options.headers = options.headers || {};
    options.headers['Authorization'] = `Bearer ${token}`;
    if (options.body && !(options.body instanceof FormData)) {
        options.headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(options.body);
    }
    const res = await fetch(`${dashboardBaseURL}${path.startsWith('/') ? '' : '/'}${path}`, options);
    if (res.status === 401) {
        // token invalid or expired
        localStorage.removeItem('token');
        window.location.href = 'login.html';
        return Promise.reject('Unauthorised');
    }
    const data = await res.json();
    if (!res.ok) {
        throw new Error(data.detail || 'API error');
    }
    return data;
}

// On page load, get current user and dispatch to role-specific UI
window.addEventListener('DOMContentLoaded', async () => {
    try {
        const user = await apiFetch('/auth/me');
        document.getElementById('userInfo').innerText = `Logged in as ${user.username} (${user.role})`;
        document.getElementById('logoutLink').addEventListener('click', () => {
            localStorage.removeItem('token');
            window.location.href = 'login.html';
        });
        if (user.role === 'donor') {
            document.getElementById('donorSection').style.display = 'block';
            initDonor();
        } else if (user.role === 'ngo') {
            document.getElementById('ngoSection').style.display = 'block';
            initNGO();
        } else if (user.role === 'volunteer') {
            document.getElementById('volunteerSection').style.display = 'block';
            initVolunteer();
        }
    } catch (err) {
        console.error(err);
    }
});

// Donor functionality
function initDonor() {
    loadDonorFoods();
    loadDonorRequests();
    const createForm = document.getElementById('createFoodForm');
    createForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const description = document.getElementById('description').value;
        const quantity = document.getElementById('quantity').value;
        const expiry_date = document.getElementById('expiry_date').value;
        try {
            await apiFetch('/donor/foods', {
                method: 'POST',
                body: { description, quantity, expiry_date },
            });
            createForm.reset();
            loadDonorFoods();
        } catch (err) {
            alert(err);
        }
    });
}

async function loadDonorFoods() {
    const list = document.getElementById('donorFoodsList');
    list.innerHTML = 'Loading...';
    try {
        const foods = await apiFetch('/donor/foods');
        list.innerHTML = '';
        foods.forEach(food => {
            const li = document.createElement("li");
            li.innerHTML = `${food.description} (Qty: ${food.quantity}) - Expires: ${food.expiry_date} - Available: ${food.available} `;
            // Toggle button
            const toggleBtn = document.createElement("button");
            toggleBtn.className = "btn btn-toggle";
            toggleBtn.textContent = "Toggle";
            toggleBtn.addEventListener('click', async () => {
                try {
                    await apiFetch(`/donor/foods/${food.id}/toggle`, { method: 'POST' });
                    loadDonorFoods();
                } catch (err) {
                    alert(err);
                }
            });
            li.appendChild(toggleBtn);
            // Delete button
            const delBtn = document.createElement("button");
            delBtn.className = "btn btn-reject";
            delBtn.textContent = "Delete";
            delBtn.addEventListener('click', async () => {
                if (confirm('Delete this food item?')) {
                    try {
                        await apiFetch(`/donor/foods/${food.id}`, { method: 'DELETE' });
                        loadDonorFoods();
                    } catch (err) {
                        alert(err);
                    }
                }
            });
            li.appendChild(delBtn);
            list.appendChild(li);
        });
    } catch (err) {
        list.innerText = "Failed to load foods: " + err;
    }
}

async function loadDonorRequests() {
    const list = document.getElementById("donorRequestsList");
    list.innerHTML = "Loading...";
    try {
        const requests = await apiFetch('/donor/requests');
        list.innerHTML = "";
        requests.forEach(req => {
            const li = document.createElement("li");
            li.innerHTML = `Request #${req.id} for food ${req.food_id} from NGO ${req.ngo_id} - Status: ${req.status}`;
            if (req.status === "requested") {
                const acceptBtn = document.createElement("button");
                acceptBtn.className = "btn btn-accept";
                acceptBtn.textContent = "Accept";
                acceptBtn.addEventListener('click', async () => {
                    try {
                        await apiFetch(`/donor/requests/${req.id}/accept`, { method: 'POST' });
                        loadDonorRequests();
                        loadDonorFoods();
                    } catch (err) {
                        alert(err);
                    }
                });
                li.appendChild(acceptBtn);
                const rejectBtn = document.createElement("button");
                rejectBtn.className = "btn btn-reject";
                rejectBtn.textContent = "Reject";
                rejectBtn.addEventListener('click', async () => {
                    try {
                        await apiFetch(`/donor/requests/${req.id}/reject`, { method: 'POST' });
                        loadDonorRequests();
                    } catch (err) {
                        alert(err);
                    }
                });
                li.appendChild(rejectBtn);
            }
            if (req.status === "accepted") {
                const handoverBtn = document.createElement("button");
                handoverBtn.className = "btn btn-accept";
                handoverBtn.textContent = "Hand Over";
                handoverBtn.addEventListener('click', async () => {
                    try {
                        await apiFetch(`/donor/requests/${req.id}/handover`, { method: 'POST' });
                        loadDonorRequests();
                    } catch (err) {
                        alert(err);
                    }
                });
                li.appendChild(handoverBtn);
            }
            list.appendChild(li);
        });
    } catch (err) {
        list.innerText = "Failed to load requests: " + err;
    }
}

// NGO functionality
function initNGO() {
    // Populate state and district selects for searching
    populateStateSelect('stateSearch', 'All states');
    const stateSearch = document.getElementById('stateSearch');
    stateSearch.addEventListener('change', (e) => {
        populateDistrictSelect('districtSearch', e.target.value, 'All districts');
    });
    const searchForm = document.getElementById('searchFoodForm');
    searchForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const state = document.getElementById('stateSearch').value;
        const district = document.getElementById('districtSearch').value;
        loadAvailableFoods(state, district);
    });
    // initial load without filters
    loadAvailableFoods();
    loadNGORequests();
}

async function loadAvailableFoods(state = "", district = "") {
    const list = document.getElementById("availableFoodsList");
    list.innerHTML = "Loading...";
    let query = "";
    if (state) query += `state=${encodeURIComponent(state)}`;
    if (district) {
        query += (query ? "&" : "") + `district=${encodeURIComponent(district)}`;
    }
    try {
        const foods = await apiFetch(`/ngo/foods${query ? '?' + query : ''}`);
        list.innerHTML = "";
        foods.forEach(food => {
            const li = document.createElement("li");
            li.innerHTML = `${food.description} (Qty: ${food.quantity}) - ${food.state}/${food.district} - Expires: ${food.expiry_date}`;
            const requestBtn = document.createElement("button");
            requestBtn.className = "btn btn-accept";
            requestBtn.textContent = "Request";
            requestBtn.addEventListener('click', async () => {
                try {
                    await apiFetch('/ngo/requests', { method: 'POST', body: { food_id: food.id } });
                    alert('Requested food successfully');
                    loadNGORequests();
                } catch (err) {
                    alert(err);
                }
            });
            li.appendChild(requestBtn);
            list.appendChild(li);
        });
    } catch (err) {
        list.innerText = "Failed to load available foods: " + err;
    }
}

async function loadNGORequests() {
    const list = document.getElementById("ngoRequestsList");
    list.innerHTML = "Loading...";
    try {
        const requests = await apiFetch('/ngo/requests');
        list.innerHTML = "";
        requests.forEach(req => {
            const li = document.createElement("li");
            li.innerHTML = `Request #${req.id} for food ${req.food_id} - Status: ${req.status}`;
            // If accepted, allow assignment
            if (req.status === "accepted") {
                const assignBtn = document.createElement("button");
                assignBtn.className = "btn btn-toggle";
                assignBtn.textContent = "Assign Volunteer";
                assignBtn.addEventListener("click", () => {
                    showVolunteerAssignmentForm(req);
                });
                li.appendChild(assignBtn);
            }
            list.appendChild(li);
        });
    } catch (err) {
        list.innerText = "Failed to load your requests: " + err;
    }
}

async function showVolunteerAssignmentForm(req) {
    const container = document.getElementById("assignVolunteerSection");
    // Clear and create assignment form
    container.innerHTML = `<h4>Assign Volunteer for Request #${req.id}</h4><p>Loading volunteers...</p>`;
    try {
        // Fetch all available volunteers (simplified; ideally filter by location)
        const volunteers = await fetchVolunteers();
        if (volunteers.length === 0) {
            container.innerHTML = `<h4>Assign Volunteer for Request #${req.id}</h4><p>No volunteers available</p>`;
            return;
        }
        // Build select dropdown
        let html = `<label for="volunteerSelect">Select Volunteer:</label><select id="volunteerSelect">`;
        volunteers.forEach(vol => {
            html += `<option value="${vol.id}">${vol.username} (${vol.state}/${vol.district})</option>`;
        });
        html += `</select><button id="assignBtn">Assign</button>`;
        container.innerHTML = `<h4>Assign Volunteer for Request #${req.id}</h4>` + html;
        document.getElementById("assignBtn").addEventListener("click", async () => {
            const volunteerId = document.getElementById("volunteerSelect").value;
            try {
                await apiFetch(`/ngo/requests/${req.id}/assign`, {
                    method: 'POST',
                    body: { request_id: req.id, volunteer_id: parseInt(volunteerId) },
                });
                alert("Volunteer assigned");
                container.innerHTML = "";
                loadNGORequests();
            } catch (err) {
                alert(err);
            }
        });
    } catch (err) {
        container.innerHTML = `<h4>Assign Volunteer for Request #${req.id}</h4><p>Error loading volunteers: ${err}</p>`;
    }
}

// For simplicity, the assignment UI will be minimal. We'll fetch volunteers based on filters.
async function fetchVolunteers(state, district) {
    let query = "";
    if (state) query += `state=${encodeURIComponent(state)}`;
    if (district) query += (query ? "&" : "") + `district=${encodeURIComponent(district)}`;
    return apiFetch(`/ngo/volunteers${query ? '?' + query : ''}`);
}

// Volunteer functionality
function initVolunteer() {
    const toggleBtn = document.getElementById('toggleAvailabilityBtn');
    toggleBtn.addEventListener('click', async () => {
        try {
            const res = await apiFetch('/volunteer/toggle', { method: 'POST' });
            document.getElementById('volunteerAvailability').innerText = `Available: ${res.available}`;
        } catch (err) {
            alert(err);
        }
    });
    loadVolunteerAvailability();
    loadVolunteerAssignments();
}

async function loadVolunteerAvailability() {
    try {
        const user = await apiFetch('/auth/me');
        if (user.role === 'volunteer') {
            document.getElementById('volunteerAvailability').innerText = `Available: ${user.available}`;
        }
    } catch {
        // ignore
    }
}

async function loadVolunteerAssignments() {
    const list = document.getElementById('assignmentsList');
    list.innerHTML = 'Loading...';
    try {
        const assignments = await apiFetch('/volunteer/assignments');
        list.innerHTML = '';
        assignments.forEach(assign => {
            const li = document.createElement("li");
            li.innerHTML = `Assignment #${assign.id} - Request ${assign.request_id} - Status: ${assign.status}`;
            if (assign.status === 'assigned') {
                const collectBtn = document.createElement('button');
                collectBtn.className = 'btn btn-accept';
                collectBtn.textContent = 'Collected';
                collectBtn.addEventListener('click', async () => {
                    try {
                        await apiFetch(`/volunteer/assignments/${assign.id}/collect`, { method: 'POST' });
                        loadVolunteerAssignments();
                    } catch (err) {
                        alert(err);
                    }
                });
                li.appendChild(collectBtn);
            } else if (assign.status === 'collected') {
                const deliverBtn = document.createElement('button');
                deliverBtn.className = 'btn btn-accept';
                deliverBtn.textContent = 'Delivered';
                deliverBtn.addEventListener('click', async () => {
                    try {
                        await apiFetch(`/volunteer/assignments/${assign.id}/deliver`, { method: 'POST' });
                        loadVolunteerAssignments();
                    } catch (err) {
                        alert(err);
                    }
                });
                li.appendChild(deliverBtn);
            }
            list.appendChild(li);
        });
    } catch (err) {
        list.innerText = "Failed to load assignments: " + err;
    }
}