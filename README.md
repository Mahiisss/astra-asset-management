# Astra: Military Asset Management

![Selenium E2E Tests](https://github.com/Mahiisss/astra-asset-management/actions/workflows/e2e.yml/badge.svg)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-Express-339933?logo=nodedotjs&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-better--sqlite3-003B57?logo=sqlite&logoColor=white)
![Selenium](https://img.shields.io/badge/Tests-Selenium%20%2B%20pytest-43B02A?logo=selenium&logoColor=white)

A full-stack app for tracking military assets (vehicles, weapons, ammunition and equipment) across bases. It handles purchases, transfers, assignments and expenditures, keeps stock counts correct, and gives each role access to only what it should see.

**Live demo:** [astra-asset-management.vercel.app](https://astra-asset-management.vercel.app). Log in with one of the [demo accounts](#demo-accounts). The backend runs on Render's free tier, so it sleeps when idle and the first login can take up to a minute. Its database is also reset on every restart, so anything you add won't be there next time.

## Contents

- [Features](#features)
- [Roles](#roles)
- [Security](#security)
- [Architecture](#architecture)
- [Running locally](#running-locally)
- [Demo accounts](#demo-accounts)
- [API](#api)
- [Tests](#tests)
- [Limitations](#limitations)
- [Project structure](#project-structure)

## Features

**Dashboard**
- Totals for vehicles, weapons, ammunition and equipment
- A "Stock by Base" chart showing how each asset type is split across bases
- Low-stock flags below 20 units, 5,000 rounds or 50 kg
- Inventory table with search, a type filter and (for admins) a base filter
- Recent purchases and transfers

**Workflows**

| Workflow | What it does | Effect on stock |
|----------|--------------|-----------------|
| Purchases | Record new stock for a base | Adds stock (creates the asset if it's new) |
| Transfers | Move assets from one base to another | Removes from the source base and adds to the destination |
| Assignments | Give assets to personnel, and mark them returned | Removes stock, adds it back on return |
| Expenditures | Record assets used in training or operations, or lost | Removes stock |

Transfers, assignments and expenditures check available stock first, so a base can't move or use more than it has. Each workflow runs in a single database transaction, so the stock check and the update succeed or fail together.

Purchases, transfers, assignments and expenditures are never edited or deleted, and each one records who made it and when. A mistake is corrected with a new entry. The one exception is returning an assignment: that marks the existing assignment as returned and doesn't record who returned it.

**Net movement:** click an asset on the dashboard to see how its current stock was reached:

```
Net balance = Purchased + Transferred in − Transferred out − Assigned − Expended
```

**Other**
- An Activity Log page with every purchase, transfer, assignment and expenditure in one timeline, filterable by type
- Date-range filters and CSV export on every records page
- Bases are picked from a dropdown, so a typo can't create a new base
- Success and error messages after every action
- Works on phones: the sidebar turns into a scrollable top menu

## Roles

Commanders and officers belong to one base. The backend enforces these rules; the UI hiding a button isn't relied on.

| Action | Admin | Base Commander | Logistics Officer |
|--------|:-----:|:--------------:|:-----------------:|
| View dashboard and records | All bases | Own base | Own base |
| Filter by base | Yes | No | No |
| Record purchases | Any base | Own base | No |
| Transfer assets | Any base | From own base | No |
| Assign and return assets | Any base | Own base | No |
| Record expenditures | Any base | Own base | Own base |
| View activity log | All bases | Own base | Own base |

Logging in returns a JWT that lasts 8 hours and carries the user's role and base. Three Express middlewares check every request:

- `authenticate` checks the token
- `authorize(...roles)` checks the role is allowed to do this
- `baseFilter` limits queries to the user's base (admins see everything)

## Security

| Risk | How it's handled |
|------|------------------|
| Password guessing | Failed logins are rate-limited per IP: 10 per 15 minutes by default. Successful logins don't count. |
| Finding valid emails | A wrong email and a wrong password get the same message and take about the same time. |
| Stored passwords | Hashed with bcrypt and never returned by the API. |
| Forged tokens | Tokens are signed with `JWT_SECRET`. In production the server won't start without it. |
| Bad input | Every write endpoint checks its fields: quantities must be whole numbers above 0, bases, asset types and units must be known values, and text has length limits. |
| Touching another base's stock | Commanders and officers can only change stock at their own base, checked on the server. |
| HTTP-level attacks | Security headers via helmet, a 10 KB request size limit, and a 400 (no stack trace) for malformed JSON. |
| Calls from other websites | When `CORS_ORIGIN` is set, only those sites can call the API. When it's not set (local development), any site can. |

## Architecture

```mermaid
flowchart LR
    A[React app<br/>React Router + Axios] -- "REST + JWT" --> B[Express API]
    B --> C{Middleware<br/>authenticate · authorize · baseFilter}
    C --> D[Routes<br/>assets · purchases · transfers<br/>assignments · expenditures]
    D --> E[(SQLite<br/>better-sqlite3)]
```

| Layer | Technology |
|-------|-----------|
| Frontend | React 19, React Router 7, Axios |
| Backend | Node.js, Express 5 |
| Database | SQLite via better-sqlite3 (WAL mode, transactions) |
| Auth | JWT, bcryptjs |
| Security | helmet, express-rate-limit, request validation |
| Tests | Selenium WebDriver, pytest, GitHub Actions |
| Hosting | Vercel (frontend), Render (backend) |

Tables: `users`, `assets`, `purchases`, `transfers`, `assignments`, `expenditures`.

## Running locally

You need Node.js 20 or newer. Python 3.10+ is only needed for the tests.

```bash
git clone https://github.com/Mahiisss/astra-asset-management.git
cd astra-asset-management
```

**Backend**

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

Without `JWT_SECRET`, the server uses a development-only secret. With `NODE_ENV=production`, it refuses to start without one.

```bash
npm run dev
```

The API runs at `http://localhost:5000`. On startup it adds the demo users, and adds sample assets if there are none.

**Frontend**

```bash
cd frontend
npm install
npm start
```

The app opens at `http://localhost:3000` and calls `http://localhost:5000/api`. To use a different backend, set `REACT_APP_API_URL`.

## Demo accounts

| Role | Email | Password | Base |
|------|-------|----------|------|
| Admin | `admin@mil.gov` | `admin123` | All bases |
| Base Commander | `commander@mil.gov` | `commander123` | Alpha Base |
| Logistics Officer | `officer@mil.gov` | `officer123` | Bravo Base |

## API

Every route except login and health needs `Authorization: Bearer <token>`.

| Method | Endpoint | Who can use it |
|--------|----------|----------------|
| `POST` | `/api/auth/login` | Anyone (rate-limited) |
| `GET` | `/api/auth/me` | Logged-in users |
| `GET` | `/api/health` | Anyone |
| `GET` | `/api/assets` | All roles (filtered by base) |
| `GET` | `/api/assets/summary` | All roles (dashboard numbers) |
| `POST` | `/api/assets` | Admin, Commander |
| `GET` / `POST` | `/api/purchases` | View: all roles · Create: Admin, Commander |
| `GET` / `POST` | `/api/transfers` | View: all roles · Create: Admin, Commander |
| `GET` / `POST` | `/api/assignments` | View: all roles · Create: Admin, Commander |
| `PATCH` | `/api/assignments/:id/return` | Admin, Commander |
| `GET` / `POST` | `/api/expenditures` | All roles (own base) |
| `GET` | `/api/activity` | All roles (filtered by base) |
| `GET` | `/api/bases` | All roles (the list for the dropdowns) |

List endpoints accept `?from=YYYY-MM-DD&to=YYYY-MM-DD`. `/api/activity` also takes `?type=purchase|transfer|assignment|expenditure`.

## Tests

100 tests, written with Selenium WebDriver and pytest using the Page Object Model: 57 browser tests and 43 API and security tests. GitHub Actions builds the app and runs them in headless Chrome on every push. The tests start their own backend with a separate database, so real data is never touched.

| Area | What is tested |
|------|----------------|
| Login | Each role logs in, wrong password, empty fields, logout, every page locked without login, a forged admin token is refused |
| Roles | Which "create" buttons each role sees, each user sees only their base, the base field is locked for commanders, officers can't return assignments |
| Workflows | Purchases, transfers, assignments, returns and expenditures change stock correctly. Too little stock, same-base transfers and bad quantities are refused |
| Dashboard | Totals and chart match the inventory table, search and type filters, low-stock flags, net movement |
| Other features | Activity log (all four types, type filter, base visibility), date filters, CSV export content, success messages, phone layout, Enter to log in |
| API security | No token or a fake token, role and base rules enforced by the backend (not just hidden in the UI), input validation, login rate limiting, login timing, security headers |

```bash
cd backend && npm install
cd ../frontend && npm install && npm run build
cd ../e2e
pip install -r requirements.txt
pytest -v
```

Set `HEADED=1` to watch the browser. Screenshots of failed tests are saved in `e2e/screenshots/`.

Bugs the tests found (all fixed):

- Logistics officers could record expenditures from another base's stock, and commanders could assign or return another base's stock. The API had no base check.
- The API accepted negative quantities, so a negative purchase reduced stock and a negative transfer moved stock the wrong way.
- `GET /api/auth/me` always returned 401 because of an undefined variable.
- A temporary `/api/seed` route was public and needed no login.
- Without `JWT_SECRET`, login worked but every later request failed, because tokens were signed and checked with different secrets.
- A wrong email was rejected in about 1 ms but a wrong password in about 70 ms, so response time showed which emails exist. Login now checks the password against a dummy hash when the email isn't found.

## Limitations

- The role and base are stored inside the token. If an admin changed a user's role, the old token would keep working with the old role until it expires (up to 8 hours).
- The live demo's database is reset whenever the free Render server restarts.
- Returning an assignment doesn't record who returned it or when.

## Project structure

```
astra-asset-management/
├── backend/
│   ├── db/              # SQLite connection, schema and seed data
│   ├── middleware/      # authenticate, authorize, baseFilter, request validation
│   ├── routes/          # auth, assets, purchases, transfers, assignments, expenditures, activity, bases
│   ├── config.js        # secrets and settings in one place
│   └── index.js         # Express app, security headers, error handling
├── frontend/src/
│   ├── api/             # Axios instance (adds the JWT, handles 401)
│   ├── context/         # login state, role checks, toast messages
│   ├── components/      # layout, sidebar, table filters, CSV export
│   ├── utils/           # date formatting, low-stock rules, CSV builder
│   └── pages/           # Login, Dashboard, Purchases, Transfers, Assignments, Expenditures, Activity Log
├── e2e/                 # Selenium + pytest tests
│   ├── pages/           # Page Object Model classes
│   ├── conftest.py      # starts the app with a test database
│   └── test_*.py
└── .github/workflows/   # runs the tests on every push
```

## Author

Mahi Soni · [GitHub](https://github.com/Mahiisss) · [LinkedIn](https://linkedin.com/in/mahisoni45)
