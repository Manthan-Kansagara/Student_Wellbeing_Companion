# Student Wellbeing Companion

A student wellbeing companion with a React frontend, FastAPI backend, CrewAI response flow using Groq, and MongoDB persistence. The assistant focuses on wellbeing conversations, responds briefly to everyday greetings, and redirects unrelated requests.

This project is for educational and supportive use. It is not a medical service, does not diagnose conditions, and does not replace care from a qualified professional.

## Features

- Account registration, login, and server-side sessions.
- Password recovery using expiring, single-use reset links sent over SMTP.
- Wellbeing-focused chat backed by CrewAI and Groq.
- Per-user chat history, including an option to delete chat history.
- Optional audio transcription through Gemini.

## Technology

- Frontend: React, Vite, React Router
- Backend: Python 3.11, FastAPI, CrewAI
- Database: MongoDB
- AI services: Groq for chat; Google AI Studio Gemini API for optional audio transcription

## Requirements

- Python 3.11 recommended (the backend supports Python 3.10–3.12).
- [uv](https://docs.astral.sh/uv/) for Python environment and dependencies.
- Node.js 20 or newer and npm.
- MongoDB locally for development, or a hosted MongoDB connection string.
- A Groq API key. A Google AI Studio API key is only needed for audio transcription.

## Run locally on Windows

Run commands from the repository root unless the step changes directories.

1. Create the Python environment and install the locked backend dependencies:

   ```powershell
   uv venv --python 3.11 Backend/.venv
   uv sync --project Backend --frozen
   ```

2. Create and edit the backend environment file:

   ```powershell
   Copy-Item Backend/.env.example Backend/.env
   notepad Backend/.env
   ```

   Set `GROQ_API_KEY` and `MONGO_URI`. Set `GOOGLE_API_KEY` if using audio transcription. New accounts need a recovery email. To send password reset emails, configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, and `SMTP_FROM_EMAIL`. If SMTP is not configured in development, the reset URL is printed in the backend terminal. Keep `Backend/.env` private. `COOKIE_SECURE=false` is for local HTTP development only.

3. Install frontend dependencies:

   ```powershell
   Set-Location frontend
   npm ci
   ```

4. Start MongoDB, then start the API from the repository root in one terminal:

   ```powershell
   uv run --project Backend uvicorn assignment.main:app --reload --app-dir Backend/src
   ```

5. In another terminal, start the frontend:

   ```powershell
   Set-Location .\frontend
   npm run dev
   ```

   Open <http://localhost:5173>.

## API routes

| Route | Method | Purpose |
| --- | --- | --- |
| `/health/` | GET | Check that the API process is responding |
| `/register/` | POST | Create an account |
| `/login/` | POST | Start a session |
| `/forgot-password/` | POST | Request a password reset email |
| `/reset-password/` | POST | Set a new password using a reset token |
| `/logout/` | POST | Revoke the current session |
| `/user/` | GET | Return the signed-in user |
| `/user/recovery-email/` | PUT | Set a recovery email for the signed-in user |
| `/chat/` | GET, POST, DELETE | Read, send, or delete the signed-in user's chat history |
| `/transcribe-audio/` | POST | Transcribe a short audio recording |

## Render deployment guide (planned)

Deployment is a future step; this section records the intended setup and the work to complete before the first production deploy. Render supports static sites for frontend assets and web services for server-side apps such as FastAPI. See Render's [Static Sites](https://render.com/docs/static-sites) and [FastAPI deployment](https://render.com/docs/deploy-fastapi) guides.

The intended setup is two Render services connected to this repository:

### Frontend: Static Site

- Root directory: `frontend`
- Build command: `npm ci && npm run build`
- Publish directory: `dist`

### Backend: Web Service

- Root directory: `Backend`
- Runtime: Python
- Build command: `uv sync --frozen --no-dev`
- Start command: `uv run uvicorn assignment.main:app --host 0.0.0.0 --port $PORT --app-dir src`
- Set `PYTHON_VERSION` to a supported version, preferably Python 3.11.

### Before deploying

The current frontend calls `http://localhost:8000` directly in several components. That works only for local development. Before deployment, move the API origin into a Vite environment variable (for example, `VITE_API_BASE_URL`) and use it consistently across the frontend. Set that variable to the deployed API URL in the Render Static Site environment.

Then configure the backend for the deployed origins and hosted services:

- Set `MONGO_URI` to a hosted MongoDB connection string; a local `localhost` database is not reachable by Render.
- Set `DB_NAME`, `GROQ_API_KEY`, `MODEL`, and `SECRET_KEY` as backend environment variables. Never commit real credentials.
- Set `FRONTEND_URL` to the deployed frontend URL and update FastAPI CORS to allow that origin with credentials.
- Set `COOKIE_SECURE=true` for HTTPS, and review cookie `SameSite` behavior because the frontend and API will use different Render hostnames. Validate session login across these origins before launch.
- Configure SMTP environment variables to enable password reset email delivery. Add `GOOGLE_API_KEY` only if the deployed app uses audio transcription.
- Configure the backend health check path as `/health/` in Render.

After these changes, verify registration, login/logout, cross-origin session cookies, chat persistence, delete-history, password reset emails, and optional transcription against the deployed services. Do not put private keys in `VITE_*` variables: Vite embeds frontend variables into publicly served assets.

## Maintenance

- Update this README when setup commands, environment variables, API routes, or deployment settings change.
- Keep `Backend/uv.lock` and `frontend/package-lock.json` in sync with dependency changes.
- Review authentication, cookie, CORS, and secret-handling changes before deploying.