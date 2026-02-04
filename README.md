# Roommate Expenses — Shared Bills & Subscription Manager (FastAPI + SQLite)

A lightweight web app to manage shared household expenses and recurring monthly bills (subscriptions).  
Built to replace Tricount-style manual tracking with an opinionated flow: subscriptions create monthly obligations, payments create expenses, balances and settlements update automatically.

## Demo (Local)
- API Docs: `http://127.0.0.1:8000/docs`
- Dashboard: `http://127.0.0.1:8000/dashboard`

## Key Features
- **Dynamic roommates**: add/remove users anytime.
- **Expenses CRUD**: add/edit/delete expenses.
- **Permanent subscriptions**: rent, internet, electricity, etc.
- **Monthly obligations**: subscriptions generate a monthly unpaid/paid state.
- **Accurate balances**: includes unpaid monthly obligations (people owe their share even before payment).
- **One-click actions (dashboard)**:
  - Generate current month’s obligations
  - Pay a subscription (creates expense + marks obligation paid)
  - Add expense quickly
  - View recent expenses and delete mistakes
- **Reminders**: due-soon unpaid bills (logic endpoint).
- **Monthly summaries**: view month-only results.
- **Settlement suggestions**: minimal-transfer “who pays whom” output.

## Tech Stack
- **Backend:** FastAPI (Python)
- **Database:** SQLite
- **Frontend:** Minimal HTML/CSS/JS served by FastAPI (mobile-friendly layout)
- **Dev Server:** Uvicorn

## API Endpoints (high level)
- Users: `GET/POST/DELETE /users`
- Expenses: `GET/POST/PUT/DELETE /expenses`
- Subscriptions: `GET/POST/DELETE /subscriptions`
- Monthly generation: `POST /subscriptions/generate-month`
- Pay subscription: `POST /subscriptions/{id}/apply?paid_by=<user_id>`
- Balances: `GET /balances`
- Settlements: `GET /settlements`
- Reminders: `GET /reminders`
- Monthly summary: `GET /monthly-summary/{YYYY-MM}`
- Dashboard: `GET /dashboard`

## Running Locally (Windows)
```bat
cd roommate-expenses
venv\Scripts\activate
uvicorn app.main:app --reload
