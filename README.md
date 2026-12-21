


# TokOps Expense Tracker

A lightweight Flask-based expense tracking service with a simple vanilla
JavaScript frontend. The API exposes CRUD operations for expenses plus
summary endpoints (totals, per-category, per-person) backed by SQLite.

## Project Structure

```
app/
  main.py                     Flask application factory (create_app)
  database/connection.py      SQLite connection + schema initialization
  models/expense.py           Expense dataclass/model and mock reference data
  routes/expense_routes.py    Flask Blueprint exposing the /expenses API
  services/expense_service.py Business logic: CRUD + summaries + seeding
  utils/validators.py         Request payload validation helpers
frontend/
  index.html                 Single-page UI
  app.js                      Frontend logic (fetch, render, theming)
requirements.txt              Python dependencies
```

## Requirements

- Python 3.10+
- pip

## Setup

```bash
git clone https://github.com/datsy-ajay/TokOps_folder.git
cd TokOps_folder

python -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

## Running the Service

```bash
python -m flask --app app.main run --debug
```

The app also exposes a module-level `app` object (`app/main.py:app = create_app()`),
so it can be run directly with any WSGI server, e.g.:

```bash
flask --app app.main:app run
```

Once running, the frontend is served at:

```
http://127.0.0.1:5000/
```

Health check endpoint:

```
GET /health
```

## API Overview

Base path: `/expenses`

| Method | Path                         | Description                              |
|--------|------------------------------|-------------------------------------------|
| POST   | `/expenses`                  | Create a new expense                      |
| GET    | `/expenses`                  | List expenses (filters: title, category, person, start_date, end_date) |
| GET    | `/expenses/<id>`             | Get a single expense                      |
| PUT/PATCH | `/expenses/<id>`          | Update an expense (partial update allowed)|
| DELETE | `/expenses/<id>`             | Delete an expense                         |
| GET    | `/expenses/summary/total`    | Total amount across all expenses          |
| GET    | `/expenses/summary/persons`  | Totals grouped by person                  |
| GET    | `/expenses/summary/categories` | Totals grouped by category              |

All list/summary endpoints accept optional `start_date` / `end_date` query
parameters (`YYYY-MM-DD`) for date-range filtering.

## Database

SQLite database file path defaults to `app/expenses.db` and is created
automatically on startup via `initialize_database` in
`app/database/connection.py`. It is excluded from version control via
`.gitignore` since it is runtime/local data.

To seed sample data, call `expense_service.seed_mock_expenses()` (e.g. from a
Flask shell or a small bootstrap script) — it inserts a fixed set of sample
expenses without duplicating rows on repeated runs.

## Pushing / Syncing with GitHub

This repository is intended to be hosted at:

```
https://github.com/datsy-ajay/TokOps_folder.git
```

To publish local changes:

```bash
git add .
git commit -m "Describe your change"
git push origin main
```

If the remote isn't configured yet in your local clone:

```bash
git remote add origin https://github.com/datsy-ajay/TokOps_folder.git
git push -u origin main
```
