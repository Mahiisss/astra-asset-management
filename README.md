# 🎯 Astra — Military Asset Management System

![Selenium E2E Tests](https://github.com/Mahiisss/astra-asset-management/actions/workflows/e2e.yml/badge.svg)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-Express-339933?logo=nodedotjs&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-better--sqlite3-003B57?logo=sqlite&logoColor=white)
![JWT](https://img.shields.io/badge/Auth-JWT-000000?logo=jsonwebtokens&logoColor=white)
![Selenium](https://img.shields.io/badge/Tests-Selenium%20%2B%20pytest-43B02A?logo=selenium&logoColor=white)

A full-stack web application to track military assets (vehicles, weapons, ammunition and equipment) across multiple bases.
It covers the real logistics workflow — **purchases, transfers, assignments and expenditures** — with accurate stock tracking and **role-based access control**.

🔗 **Live demo:** [military-asset-management-gzzq.vercel.app](https://military-asset-management-gzzq.vercel.app) · log in with the [demo credentials](#-demo-credentials) (the free backend sleeps when idle, so the first login can take up to a minute)

---

## 📑 Contents

- [Features](#-features)
- [Role-Based Access Control](#-role-based-access-control)
- [Security](#%EF%B8%8F-security)
- [Architecture](#-architecture)
- [Getting Started](#%EF%B8%8F-getting-started)
- [Demo Credentials](#-demo-credentials)
- [API Reference](#-api-reference)
- [Automated Testing](#-automated-testing)
- [Project Structure](#-project-structure)

---

## ✨ Features

### 📊 Dashboard
- Stat cards for total **vehicles, weapons, ammunition and equipment**
- **Stock by Base** chart showing how each asset type is split across bases
- **Low-stock alerts**, plus a status badge on every asset (below 20 units, 5,000 rounds or 50 kg)
- Asset inventory table with **search**, **type filter** and (for admins) **base filter**
- Recent purchases and transfers at a glance

### 📦 Asset Workflows

| Workflow | What it does | Effect on stock |
|----------|--------------|-----------------|
| **Purchases** | Record new acquisitions for a base | Adds stock (creates the asset if it's new) |
| **Transfers** | Move assets from one base to another | Removes from source, adds to destination — in one database transaction |
| **Assignments** | Assign assets to personnel, and mark them returned | Removes stock, adds it back on return |
| **Expenditures** | Log assets used in training, operations or lost | Removes stock |

Every workflow checks available stock first, so a base can never transfer, assign or use more than it has.
Each one runs in a **database transaction**: the stock check and the update succeed or fail together.

Records are **append-only**, like a real audit trail: a mistake is corrected with a new entry, never by editing or deleting history.

### 🧾 Activity Log, Filters and Export
- **Activity Log** page: one timeline of every purchase, transfer, assignment and expenditure, filterable by type
- **Date range filters** on every records page
- **Export to CSV** for every table (opens in Excel or Google Sheets)

### 💡 Usability
- Bases are picked from a **dropdown**, so a typo can't create a new base by accident
- Success messages after every action, and clear error messages from the server
- Works on **phones**: the sidebar becomes a scrollable top menu
- Press **Enter** to log in

### 📈 Net Movement Tracking
Click any asset on the dashboard to see exactly how its current stock was reached:

```
Net Balance = Purchased + Transferred In − Transferred Out − Assigned − Expended
```

---

## 🔐 Role-Based Access Control

Each user has a role, and commanders and officers are tied to one base. Rules are enforced in the **backend middleware**, not just hidden in the UI.

| Action | Admin | Base Commander | Logistics Officer |
|--------|:-----:|:--------------:|:-----------------:|
| View dashboard and records | All bases | Own base only | Own base only |
| Filter by base | ✅ | — | — |
| Record purchases | ✅ Any base | ✅ Own base | ❌ |
| Transfer assets | ✅ Any base | ✅ From own base | ❌ |
| Assign and return assets | ✅ Any base | ✅ Own base | ❌ |
| Log expenditures | ✅ Any base | ✅ Own base | ✅ Own base |
| View activity log | All bases | Own base | Own base |

**How it works:** login returns a **JWT** (signed, 8-hour expiry) containing the user's role and base. Three Express middlewares guard every route:
- `authenticate` — verifies the token
- `authorize(...roles)` — checks the role is allowed for that action
- `baseFilter` — limits queries to the user's own base (admins see everything)

Passwords are hashed with **bcrypt** and never returned by the API.

---

## 🛡️ Security

| Protection | How |
|------------|-----|
| Password guessing | Failed logins are **rate-limited** per IP (10 per 15 minutes by default); successful logins don't count |
| Token forgery | One shared `JWT_SECRET` for signing and checking tokens; in production the server **refuses to start** without it |
| Bad input | Every write endpoint **validates** its fields: quantities must be whole numbers above 0, bases, asset types and units must be known values, text has length limits |
| Cross-base access | Commanders and officers can only change stock at **their own base**, checked on the server |
| HTTP hardening | Security headers via **helmet**, 10 KB request size limit, malformed JSON answered with 400 (no stack traces) |
| Cross-origin calls | `CORS_ORIGIN` limits which websites may call the API |

---

## 🏗 Architecture

```mermaid
flowchart LR
    A[React app<br/>React Router + Axios] -- "REST + JWT" --> B[Express API]
    B --> C{Middleware<br/>authenticate · authorize · baseFilter}
    C --> D[Routes<br/>assets · purchases · transfers<br/>assignments · expenditures]
    D --> E[(SQLite<br/>better-sqlite3)]
```

| Layer | Technology |
|-------|-----------|
| Frontend | React 19 (hooks, Context API), React Router 7, Axios |
| Backend | Node.js, Express 5 |
| Database | SQLite via better-sqlite3 (WAL mode, transactions) |
| Auth | JWT, bcryptjs |
| Security | helmet, express-rate-limit, request validation |
| Testing | Selenium WebDriver, pytest, GitHub Actions |
| Deployment | Vercel (frontend), Render (backend) |

**Database tables:** `users`, `assets`, `purchases`, `transfers`, `assignments`, `expenditures`. Every purchase, transfer, assignment and expenditure records who made it and when, giving a full audit trail.

---

## ⚙️ Getting Started

**Prerequisites:** Node.js 20 or newer. (Python 3.10+ is only needed to run the tests.)

### 1. Clone

```bash
git clone https://github.com/Mahiisss/astra-asset-management.git
cd astra-asset-management
```

### 2. Backend

```bash
cd backend
npm install
```

Create `backend/.env`:

```
JWT_SECRET=choose-a-long-random-secret
PORT=5000
# Optional:
# CORS_ORIGIN=http://localhost:3000     (comma-separated list of allowed frontends)
# LOGIN_RATE_LIMIT=10                   (failed logins allowed per IP per 15 minutes)
# BASES=Alpha Base,Bravo Base           (the bases shown in the dropdowns)
```

In development the server falls back to a built-in secret if `JWT_SECRET` is missing; with `NODE_ENV=production` it refuses to start without one.

Then start the server:

```bash
npm run dev
```

On startup the server adds the demo users and sample assets if the database is empty.

The API runs at `http://localhost:5000`.

### 3. Frontend

```bash
cd frontend
npm install
npm start
```

The app opens at `http://localhost:3000` and talks to `http://localhost:5000/api` by default.
To use a different backend, set `REACT_APP_API_URL`.

---

## 🔑 Demo Credentials

| Role | Email | Password | Base |
|------|-------|----------|------|
| Admin | `admin@mil.gov` | `admin123` | All bases |
| Base Commander | `commander@mil.gov` | `commander123` | Alpha Base |
| Logistics Officer | `officer@mil.gov` | `officer123` | Bravo Base |

---

## 🌐 API Reference

All routes except login and health need an `Authorization: Bearer <token>` header.

| Method | Endpoint | Who can use it |
|--------|----------|----------------|
| `POST` | `/api/auth/login` | Public (rate-limited) |
| `GET` | `/api/auth/me` | Logged-in user |
| `GET` | `/api/health` | Public |
| `GET` | `/api/assets` | All roles (filtered by base) |
| `GET` | `/api/assets/summary` | All roles (dashboard stats) |
| `POST` | `/api/assets` | Admin, Commander |
| `GET` / `POST` | `/api/purchases` | View: all · Create: Admin, Commander |
| `GET` / `POST` | `/api/transfers` | View: all · Create: Admin, Commander |
| `GET` / `POST` | `/api/assignments` | View: all · Create: Admin, Commander |
| `PATCH` | `/api/assignments/:id/return` | Admin, Commander |
| `GET` / `POST` | `/api/expenditures` | All roles (own base) |
| `GET` | `/api/activity` | All roles (filtered by base) |
| `GET` | `/api/bases` | All roles (list of bases for the dropdowns) |

The list endpoints accept `?from=YYYY-MM-DD&to=YYYY-MM-DD`, and `/api/activity` also takes `?type=purchase|transfer|assignment|expenditure`.

---

## 🧪 Automated Testing

End-to-end tests written with **Selenium WebDriver + pytest**, using the **Page Object Model**.
GitHub Actions builds the app and runs them in headless Chrome on every push.

**99 tests:** 57 browser (UI) tests and 42 API and security tests.

| Area | What the tests check |
|------|----------------------|
| Login | Each role logs in, wrong password and empty fields, logout, every page locked without login, forged admin token rejected |
| Role-based access | Which "create" buttons each role sees, each user only sees their own base, base field locked for commanders, officers can't return assignments |
| Workflows | Purchases, transfers, assignments (and returns) and expenditures update stock correctly; insufficient stock, same-base transfers and invalid quantities are refused |
| Dashboard | Stat cards and chart match the inventory table, search and type filters, low-stock flags, net movement breakdown |
| Features | Activity log (all four action types, type filter, base visibility), date filters, CSV export content, success messages, phone layout, Enter-to-login |
| API security | No token or fake token, role and base rules enforced by the backend (not just hidden in the UI), input validation, login rate limiting, security headers |

The tests start their own backend with a **separate test database**, so they never touch real data.

```bash
cd backend && npm install
cd ../frontend && npm install && npm run build
cd ../e2e
pip install -r requirements.txt
pytest -v
```

Set `HEADED=1` to watch the browser while the tests run. Screenshots of failed tests are saved in `e2e/screenshots/`.

### 🐞 Bugs Found by the Tests (all fixed)

- Logistics officers could log expenditures for another base's stock, and commanders could assign or return another base's stock: the API had no base check
- The API accepted negative quantities, so a negative purchase reduced stock and a negative transfer moved stock the wrong way
- `GET /api/auth/me` always returned 401 because of an undefined variable
- A temporary `/api/seed` route was public and needed no login
- Without `JWT_SECRET`, login worked but every later request failed, because tokens were signed and checked with different secrets

---

## 📂 Project Structure

```
astra-asset-management/
├── backend/
│   ├── db/              # SQLite connection, schema and seed data
│   ├── middleware/      # authenticate, authorize, baseFilter, request validation
│   ├── routes/          # auth, assets, purchases, transfers, assignments, expenditures, activity
│   ├── config.js        # secrets and settings in one place
│   └── index.js         # Express app, security headers, error handling
│
├── frontend/
│   └── src/
│       ├── api/         # Axios instance (adds the JWT, handles 401)
│       ├── context/     # AuthContext (login state, role checks), toast messages
│       ├── components/  # Layout with sidebar, table filters and CSV export
│       ├── utils/       # date formatting, low-stock rules, CSV builder
│       └── pages/       # Login, Dashboard, Purchases, Transfers, Assignments, Expenditures, Activity Log
│
├── e2e/                 # Selenium + pytest test suite
│   ├── pages/           # Page Object Model classes
│   ├── conftest.py      # starts the app with a test database
│   └── test_*.py
│
└── .github/workflows/   # runs the tests on every push
```

---

## 📘 What I Learned

- Building a complete full-stack app, from database schema to deployed UI
- Securing an API with JWT authentication, role-based authorization and per-base data filtering
- Keeping inventory consistent with validation and database transactions
- Hardening an API: rate limiting, security headers, input validation and safe error handling
- Writing Selenium end-to-end tests with the Page Object Model, plus API security tests, running in CI

---

## 👩‍💻 Author

**Mahi Soni**
[GitHub](https://github.com/Mahiisss) · [LinkedIn](https://linkedin.com/in/mahisoni45)
