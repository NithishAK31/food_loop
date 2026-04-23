# FoodLoop – Surplus Food Redistribution Platform

FoodLoop is a web application designed to connect **donors** (restaurants and event organisers) with **NGOs** and **volunteers** to redistribute surplus food.  The platform addresses the UN Sustainable Development Goals on **Zero Hunger (SDG 2)** and **Responsible Consumption & Production (SDG 12)** by reducing food waste and supporting those in need.  This repository provides a complete implementation using a **FastAPI** backend, **MySQL** database and a simple **HTML/JavaScript/CSS** front‑end.  The code is organised so that new features can be added incrementally over multiple sprints.

> **Why FastAPI?**  FastAPI is database‑agnostic and works well with SQLAlchemy or other ORMs【536863920809465†L32-L40】.  By modularising routers and models, the codebase remains maintainable and easily testable【536863920809465†L126-L145】.  FastAPI also generates interactive documentation automatically at `/docs`【592632732596274†L143-L164】.

## Project Structure

```
foodloop/
├── backend/
│   └── app/
│       ├── main.py         # FastAPI application and router inclusion
│       ├── database.py     # SQLAlchemy engine, session and Base
│       ├── models.py       # ORM models (User, Food, Request, Assignment)
│       ├── schemas.py      # Pydantic schemas for validation and serialization
│       ├── security.py     # Password hashing, JWT utilities and dependencies
│       └── routers/        # Modular API endpoints
│           ├── __init__.py
│           ├── auth.py     # Register, login and current user endpoints
│           ├── donors.py   # Donor CRUD and request management
│           ├── ngos.py     # NGO search, request and assignment endpoints
│           └── volunteers.py # Volunteer availability and assignment actions
├── frontend/
│   ├── index.html          # Landing page
│   ├── register.html       # Registration form
│   ├── login.html          # Login form
│   ├── dashboard.html      # Role‑based dashboard
│   └── static/
│       ├── css/
│       │   └── styles.css   # Basic styling
│       └── js/
│           ├── register.js  # Handle registration requests
│           ├── login.js     # Handle login and token storage
│           └── dashboard.js # Role‑specific UI and API interactions
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## Running the Backend

1. **Install Python dependencies.**  Create a virtual environment and install packages:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure the database.**  The application expects a MySQL database.  Set the `DATABASE_URL` environment variable to something like:

   ```bash
   export DATABASE_URL="mysql+pymysql://<user>:<password>@localhost:3306/foodloop"
   ```

   FastAPI is database‑agnostic, so you can swap MySQL for another engine by adjusting this URL【536863920809465†L32-L40】.  The `database.py` module uses SQLAlchemy’s `create_engine()` and `sessionmaker()` to connect【536863920809465†L42-L70】.

   **Initial schema:**  If you are creating the database from scratch (e.g. via MySQL
   Workbench), you can execute the SQL script located at
   `sql/schema.sql` to create the required tables.  The script defines the
   `users`, `foods`, `requests` and `assignments` tables with appropriate
   foreign keys and constraints.  For example, the `role` column uses
   an `ENUM` type to restrict values to `donor`, `ngo` or `volunteer`, and
   the `requests` table enforces a unique constraint on `(food_id, ngo_id)` so
   an NGO can only request each food once.

3. **Run the server.**  Use Uvicorn to start the FastAPI application with automatic reload:

   ```bash
   uvicorn backend.app.main:app --reload
   ```

5. **Set a secret key.**  The application uses a `SECRET_KEY` for signing JWT tokens.  In production this should be a long, random string stored securely (e.g. in an environment variable or secret manager).  Set it before starting the server:

```bash
export SECRET_KEY="change-me-to-a-secure-random-value"
```

Without a secret key, the application defaults to a placeholder value.  Always
override it in real deployments to prevent token forgery.

4. **Explore the API docs.**  Navigate to <http://localhost:8000/docs> for the auto‑generated interactive API.  You can test endpoints and see request/response models right in the browser【592632732596274†L143-L164】.

## Running the Front‑End

The front‑end consists of static HTML, CSS and JavaScript files.  You can open them directly in a browser or serve them with a simple web server.  During local development, the JavaScript files expect the backend to run on `http://localhost:8000` and store the JWT token in `localStorage`.

To serve the front‑end from Python, mount the `frontend` directory as static files in FastAPI:

```python
from fastapi.staticfiles import StaticFiles
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
```

Alternatively, you can open `frontend/index.html` directly in your browser and it will communicate with the backend.

### Location drop‑downs

The registration form uses a drop‑down menu for selecting the **state** and **district**.  The list of states and districts is defined in `frontend/static/js/states.js`.  To update or extend this list (for example, when new districts are created), edit the `statesAndDistricts` array in that file.  The JavaScript automatically populates the drop‑downs and disables the district selector until a state is chosen.

## Sprint Roadmap

This codebase is designed to evolve through ten sprints.  The first sprint covers project setup, user registration and login.  Later sprints add donor food posting, NGO search and requests, volunteer availability, assignments, tracking and reporting.  All business logic is expressed as FastAPI routes and easily testable functions.  See the project plan for sprint‑by‑sprint goals.

## Authentication & Security

Passwords are hashed using **bcrypt** via Passlib.  JWT tokens are generated with **python‑jose** and include expiration claims.  The `security.py` module provides reusable dependencies for obtaining the current user and verifying credentials.

## Extending the Project

The current implementation demonstrates the core workflow of FoodLoop.  You can extend it by:

* Adding pagination and search improvements (e.g. fuzzy search on food descriptions).
* Implementing a message queue or email notifications when a request is accepted or assigned.
* Integrating a map API to display the routes for volunteers.
* Adding user profile pages and more granular permissions.

We hope this serves as a solid foundation for building a real‑world food redistribution platform.