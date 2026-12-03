# Auth System: React + FastAPI

Register, log in and manage a profile. Same features and same three databases as the PHP version:

| Data | Store |
|---|---|
| username, email, bcrypt password hash | **MySQL** (SQLAlchemy ORM, parameterised queries) |
| name, age, dob, contact, bio, interests | **MongoDB** (`profiles` collection) |
| login sessions (7-day sliding TTL) and login rate limit | **Redis** |

## What changed from the PHP version

| PHP version | This version |
|---|---|
| HTML pages + jQuery AJAX | **React 18** (Vite, React Router, axios) |
| `php/register.php`, `login.php`, `profile.php`, `config.php` | **FastAPI** routers, schemas, dependencies |
| `$_POST` + manual checks | **Pydantic** validation (limits in one file) |
| PDO prepared statements | **SQLAlchemy** (also parameterised, no string-built SQL) |
| `password_hash` | `bcrypt` library (same algorithm) |
| `X-Auth-Token` header | Standard `Authorization: Bearer <token>` |
| `profile.php` POST to save | `PUT /api/profile` (REST style) |
| Save and logout were mixed in one file | `POST /api/auth/logout` is its own endpoint |
| No test suite | 33 automated backend tests |

## Folder structure

```
authapp/
├── docker-compose.yml          MySQL + MongoDB + Redis for local development
├── .gitignore
├── README.md                   this guide
│
├── backend/                    FastAPI (Python)
│   ├── requirements.txt        packages to run
│   ├── requirements-dev.txt    + packages for tests
│   ├── .env.example            settings template (copy to .env)
│   ├── Dockerfile              for deployment (Render, Railway ...)
│   ├── schema.sql              OPTIONAL manual table creation
│   ├── app/
│   │   ├── main.py             creates the app: CORS, size limit, error format, /api/health
│   │   ├── config.py           reads .env (database addresses, CORS origins)
│   │   ├── limits.py           ALL limits in one place
│   │   ├── database.py         MySQL connection + session per request
│   │   ├── models.py           `users` table definition
│   │   ├── schemas.py          request/response shapes + validation rules
│   │   ├── security.py         bcrypt hashing, random tokens
│   │   ├── redis_client.py     sessions and failed-login counter
│   │   ├── mongo_client.py     profiles collection + unique index
│   │   ├── deps.py             "who is calling?" (reads and checks the token)
│   │   └── routers/
│   │       ├── auth.py         register, login, logout
│   │       └── profile.py      read and save profile
│   └── tests/
│       ├── conftest.py         fake MySQL/Redis/MongoDB for tests (no Docker needed)
│       └── test_api.py         33 tests
│
└── frontend/                   React (Vite)
    ├── package.json
    ├── vite.config.js          dev server + proxy of /api to FastAPI
    ├── index.html
    ├── .env.example            VITE_API_URL for production builds
    └── src/
        ├── main.jsx            starts React, loads Bootstrap + styles
        ├── App.jsx             routes: / /login /register /profile
        ├── styles.css          your custom styles (same as before)
        ├── limits.js           mirror of the backend limits (instant feedback)
        ├── api/client.js       axios: adds the token, handles 401, error messages
        ├── context/AuthContext.jsx   login/logout state + localStorage
        ├── components/
        │   ├── Alert.jsx
        │   └── ProtectedRoute.jsx    route guards (replaces the JS redirects)
        └── pages/
            ├── Home.jsx
            ├── Register.jsx
            ├── Login.jsx
            └── Profile.jsx           profile form + logout
```

## Limits

All values are defined once in `backend/app/limits.py` (and mirrored in `frontend/src/limits.js`).

| Limit | Value |
|---|---|
| Username | 3 to 30 characters, letters, numbers, underscore only (case-insensitive, must be unique) |
| Email | valid format, up to 190 characters, stored lowercase, must be unique |
| Password | 8 to 72 characters (bcrypt reads only the first 72 bytes) |
| Name | up to 80 characters |
| Age | 1 to 120 (empty allowed) |
| Date of birth | valid date `YYYY-MM-DD` (empty allowed) |
| Contact | digits, `+ - ( )` and spaces, 7 to 20 characters (empty allowed) |
| Bio | up to 500 characters |
| Interests | up to 15 items, each up to 30 characters, duplicates and blanks removed |
| **Session life** | **7 days, renewed on every request (sliding)**, then login is required again |
| **Login rate limit** | **10 failed attempts per 15 minutes** per IP + username/email, then HTTP 429 |
| **Request size** | **64 KB** maximum body, bigger requests get HTTP 413 |
| Session token | 64 random hex characters (256 bits) |

## API

Interactive documentation is generated automatically at **http://127.0.0.1:8000/docs**.

| Method | URL | Needs login | What it does | Success |
|---|---|---|---|---|
| POST | `/api/auth/register` | no | Create account and empty profile | 201 |
| POST | `/api/auth/login` | no | Check credentials, return token | 200 |
| POST | `/api/auth/logout` | yes | Delete the session in Redis | 200 |
| GET | `/api/profile` | yes | Read account details + profile | 200 |
| PUT | `/api/profile` | yes | Save the profile (whole profile is sent) | 200 |
| GET | `/api/health` | no | Shows if MySQL, Redis and MongoDB are reachable | 200 |

Errors always look like `{"message": "..."}`. Codes used: 401 not logged in or wrong credentials, 409 duplicate, 413 body too large, 422 validation failed, 429 too many login attempts, 500 server error.

## Run on Windows (PowerShell)

### What to install once
- **Python 3.11 or newer** (python.org, tick "Add python.exe to PATH")
- **Node.js 18 or newer** (LTS from nodejs.org)
- **Docker Desktop** (for the three databases)

### Step 1: Start the databases
```powershell
cd authapp
docker compose up -d
docker compose ps
```
Wait until `mysql` shows `healthy` (the first start takes up to a minute). The databases use ports **3308, 27018, 6380** so they do not clash with containers from your old project. (Old containers can stay running.)

### Step 2: Start the backend (terminal 1)
```powershell
cd authapp\backend
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```
If PowerShell refuses to activate the venv, run this once in the same window, then activate again:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```
Check it works: open **http://127.0.0.1:8000/api/health**. You should see `{"mysql":"ok","redis":"ok","mongodb":"ok"}`. The table `users` is created automatically.

### Step 3: Start the frontend (terminal 2)
```powershell
cd authapp\frontend
npm install
npm run dev
```
Open **http://localhost:5173**.

### Step 4: Try it
1. Create an account, then log in with the **username** and again with the **email**.
2. Fill in and save the profile, refresh the page, and the data stays.
3. Click Logout. Opening `/profile` again sends you to login.

### Run the automated tests
They use fake in-memory databases, so Docker is not needed:
```powershell
cd authapp\backend
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

## Deploy (free tier)

**Backend** (Render, Docker):
1. New Web Service, pick the repo, **Root Directory** `backend`, runtime **Docker**.
2. Environment variables:
   ```
   DATABASE_URL = mysql+pymysql://USER:PASSWORD@HOST:4000/authdb?charset=utf8mb4&ssl_ca=/etc/ssl/certs/ca-certificates.crt
   MONGO_URI    = mongodb+srv://USER:PASSWORD@cluster0.xxxxx.mongodb.net/
   MONGO_DB     = authdb
   REDIS_URL    = rediss://default:PASSWORD@HOST:6379
   CORS_ORIGINS = https://YOUR-FRONTEND-ADDRESS
   ```
   (`rediss://` with two s means TLS, needed for Upstash. The `authdb` database must exist in TiDB first: `CREATE DATABASE authdb;`.)
3. Check `https://YOUR-API/api/health`.

**Frontend** (Render Static Site, Vercel or Netlify):
- Root directory `frontend`, build command `npm run build`, publish directory `dist`.
- Environment variable `VITE_API_URL=https://YOUR-API` (set it before building).
- Add a rewrite rule `/*` to `/index.html`, so refreshing `/profile` works.

## Troubleshooting

| Problem | Fix |
|---|---|
| `/api/health` shows `error: OperationalError` for mysql | Docker not ready yet, or wrong `DATABASE_URL`. Run `docker compose ps` and wait for `healthy`. |
| `Unknown database 'authdb'` | The database does not exist. Locally Docker creates it. In the cloud run `CREATE DATABASE authdb;`. |
| mongodb `ServerSelectionTimeoutError` | Wrong `MONGO_URI`, or Atlas Network Access does not allow your IP. |
| redis `ConnectionError` | Wrong `REDIS_URL`, or you used `redis://` instead of `rediss://` for a TLS provider. |
| Port already in use | Change the left number in `docker-compose.yml` and the matching value in `.env`. |
| Browser shows "Cannot reach the server" | The backend is not running on port 8000. |
| CORS error in production | `CORS_ORIGINS` must contain the exact frontend address (no trailing slash). |
| Login always says "Invalid credentials." | Wrong password, or 10 failed attempts were made: wait 15 minutes. |
| Changed `.env` but nothing changed | Restart `uvicorn`. |

## What has and has not been tested

Tested:
- 33 automated API tests (registration, duplicates, validation limits, login by username or email in any letter case, rate limit, session expiry and renewal, logout, per-user data access, profile limits, body size limit, MongoDB failure rollback) using SQLite, a fake Redis and an in-memory MongoDB.
- A real-browser run (Playwright) of the full flow through the React app: register, duplicate error, wrong password, username login, profile save and refresh, server limit message, logout, old token rejected, route guard, expired-session auto logout. That run used a **real Redis server** with the real React and FastAPI code.
- `npm run build` succeeds.

Not tested here: a live **MySQL**, **MongoDB**, **TiDB**, **Atlas** or **Upstash** server, and Docker Compose itself (the sandbox has none of them). The SQLAlchemy and pymongo code paths are standard, and `/api/health` will tell you at once if one of your connections is wrong.
#   a u t h a p p  
 