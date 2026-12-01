# 🎯 KristalBall — Military Asset Management System

![Selenium E2E Tests](https://github.com/Mahiisss/military-asset-management/actions/workflows/e2e.yml/badge.svg)

A full-stack web application built to manage and track military assets such as vehicles, weapons, and ammunition across multiple bases.
The system supports real-world logistics workflows including purchases, transfers, assignments, and expenditures with accurate inventory tracking and role-based access control.

---

## 🚀 Overview

KristalBall enables military administrators, base commanders, and logistics officers to efficiently manage assets across locations.

### Key Capabilities:

* Centralized asset tracking
* Real-time inventory updates
* Complete movement history (purchase → transfer → usage)
* Secure role-based access

---

## 🛠 Tech Stack

### Frontend

* React (Functional Components + Hooks)
* React Router DOM
* Axios

### Backend

* Node.js
* Express.js

### Database

* SQLite (better-sqlite3)

### Authentication

* JWT (JSON Web Tokens)
* bcryptjs

---

## 🧠 Core Features

### 📊 Dashboard

* Displays asset statistics (vehicles, weapons, ammunition, equipment)
* Filter by base, type, and search
* Real-time updates

---

### 📦 Asset Management

#### ➤ Purchases

* Record new asset acquisitions
* Automatically updates inventory

#### ➤ Transfers

* Move assets between bases
* Updates stock at both source and destination

#### ➤ Assignments

* Assign assets to personnel
* Deducts from available stock

#### ➤ Expenditures

* Log asset usage or loss
* Maintains accurate inventory balance

---

### 📈 Net Movement Tracking

Click any asset to view detailed breakdown:

* Purchased quantity
* Transferred In / Out
* Assigned quantity
* Expended quantity
* Final Net Balance

Ensures full transparency and traceability of all asset movements.

---

## 🔐 Role-Based Access Control (RBAC)

| Role                  | Access                             |
| --------------------- | ---------------------------------- |
| **Admin**             | Full system access                 |
| **Base Commander**    | Manage assets within assigned base |
| **Logistics Officer** | View data + log expenditures       |

Implemented using JWT authentication and middleware authorization.

---

## 🏗 System Architecture

```
React Frontend → Axios API Calls → Express Backend → SQLite Database
```

---

## 📂 Project Structure

```
military-asset-management/
├── backend/
│   ├── db/
│   ├── routes/
│   ├── middleware/
│   ├── index.js
│   └── package.json
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── e2e/                  # Selenium + pytest test suite
│   ├── pages/            # Page Object Model classes
│   ├── conftest.py       # starts the app with a test database
│   └── test_*.py
│
├── .github/workflows/    # runs the tests on every push
├── .gitignore
└── README.md
```

---

## ⚙️ Setup Instructions

### 1. Clone Repository

```
git clone https://github.com/Mahiisss/military-asset-management.git
cd military-asset-management
```

---

### 2. Backend Setup

```
cd backend
npm install
node db/seed.js   # run once
npm run dev
```

Backend runs at:
http://localhost:5000

---

### 3. Frontend Setup

```
cd frontend
npm install
npm start
```

Frontend runs at:
http://localhost:3000

---

## 🧪 Automated Testing (Selenium)

End-to-end tests written with **Selenium WebDriver + pytest**, using the **Page Object Model**.
GitHub Actions builds the app and runs them in headless Chrome on every push.

**63 tests:** 46 browser (UI) tests and 17 API security tests.

| Area | What the tests check |
|------|----------------------|
| Login | Each role logs in, wrong password and empty fields, logout, every page locked without login, forged admin token rejected |
| Role-based access | Which "create" buttons each role sees, each user only sees their own base, base field locked for commanders, officers can't return assignments |
| Workflows | Purchases, transfers, assignments (and returns) and expenditures update stock correctly; insufficient stock, same-base transfers and invalid quantities are refused |
| Dashboard | Stat cards match the inventory table, search and type filters, net movement breakdown |
| API security | Calls without a token or with a fake token, and role/base rules enforced by the backend (not just hidden in the UI) |

The tests start their own backend with a **separate test database**, so they never touch real data.

```
cd backend && npm install
cd ../frontend && npm install && npm run build
cd ../e2e
pip install -r requirements.txt
pytest -v
```

Set `HEADED=1` to watch the browser while the tests run. Screenshots of failed tests are saved in `e2e/screenshots/`.

### Bugs found by the tests

These are marked as expected failures (`xfail`) until they are fixed:

- Logistics officers can log expenditures for **another base's** stock (no base check on the API)
- Commanders can assign out **another base's** stock (no base check on the API)
- The API accepts **negative quantities**: a negative purchase reduces stock and a negative transfer moves stock the wrong way (only the browser form blocks them)
- `GET /api/auth/me` always returns 401 because of an undefined variable
- The temporary `GET /api/seed` route is public and needs no login
- If `JWT_SECRET` is not set, login works but every request after it fails (tokens are signed with a fallback secret but verified without it)

---

## 🔑 Demo Credentials

| Role      | Email                                         | Password     |
| --------- | --------------------------------------------- | ------------ |
| Admin     | [admin@mil.gov](mailto:admin@mil.gov)         | admin123     |
| Commander | [commander@mil.gov](mailto:commander@mil.gov) | commander123 |
| Officer   | [officer@mil.gov](mailto:officer@mil.gov)     | officer123   |

---

## 🌐 API Endpoints

* POST `/api/auth/login`
* GET `/api/assets`
* POST `/api/purchases`
* POST `/api/transfers`
* POST `/api/assignments`
* POST `/api/expenditures`

---

## 📊 Key Functional Logic

```
Stock = Purchased 
      + Transferred In 
      - Transferred Out 
      - Assigned 
      - Expended
```

Ensures accurate real-time inventory tracking.

---

## 🚀 Deployment

* Backend: Render
* Frontend: Vercel

(Add your live links here after deployment)

---

## 🎥 Demo Video

(Add your screen recording link here)

---

## 📘 Learning Outcomes

* Built complete full-stack application
* Implemented secure authentication (JWT)
* Designed real-world inventory logic
* Integrated frontend with REST APIs
* Applied role-based authorization
* Managed structured data using SQLite
* Wrote Selenium end-to-end and API security tests with CI

---

## 👨‍💻 Author

Mahi
