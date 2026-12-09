# Student Wellbeing Companion

A student wellbeing companion with a React frontend, FastAPI backend, CrewAI response flow using Groq, and MongoDB persistence. The assistant focuses on wellbeing conversations, responds briefly to everyday greetings, and redirects unrelated requests.

This project is for educational and supportive use. It is not a medical service, does not diagnose conditions, and does not replace care from a qualified professional.

## Features

- Account registration, login, and server-side sessions.
- Password recovery using expiring, single-use reset links sent through Brevo's HTTPS API.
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

   Set `GROQ_API_KEY` and `MONGO_URI`. Set `GOOGLE_API_KEY` if using audio transcription. To send password reset emails, set `BREVO_API_KEY` and `BREVO_SENDER_EMAIL` to a verified sender in Brevo. Keep `Backend/.env` private. `COOKIE_SECURE=false` and `COOKIE_SAMESITE=lax` are for local HTTP development only.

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

## Render deployment

The root [`render.yaml`](render.yaml) defines a free Render web service for the FastAPI backend and a free static site for the Vite frontend. Render's [Blueprints](https://render.com/docs/blueprint-spec), [Python version settings](https://render.com/docs/python-version), and [FastAPI deployment guide](https://render.com/docs/deploy-fastapi) describe the underlying configuration.

1. Create a MongoDB Atlas `M0` free cluster and a database user with `readWrite` access to `virtual_psychiatrist`. Copy the connection string for Render. After the backend service exists, add the backend's outbound IP ranges from Render's **Connect → Outbound** panel to Atlas **Network Access**. Avoid `0.0.0.0/0` when you can restrict access to the Render ranges.
2. In Render, create a Blueprint from this GitHub repository and deploy the services defined in `render.yaml`.
3. When prompted, enter `MONGO_URI`, `GROQ_API_KEY`, `BREVO_API_KEY`, and `BREVO_SENDER_EMAIL` as backend values. `GOOGLE_API_KEY` is optional and only needed for audio transcription. Keep all secrets in Render's environment settings, never in Git or `VITE_*` variables.
4. The Blueprint pre-fills the frontend and backend origins using the service names above. After Render creates the services, confirm their assigned `onrender.com` URLs match those values. If a URL differs, update `FRONTEND_URL` and `CORS_ORIGINS` on the backend and `VITE_API_BASE_URL` on the frontend, then redeploy.
5. Confirm the backend responds at `/health/`, then verify registration, login/logout, chat persistence, deletion, password reset email, and audio transcription if `GOOGLE_API_KEY` is configured.

Production cookies use `Secure` and `SameSite=None` so browser sessions can be sent to the API from the hosted frontend. The frontend API origin is public configuration; API keys belong only on the backend. Free web services can sleep when idle, so the first request after inactivity may be delayed.

## Maintenance

- Update this README when setup commands, environment variables, API routes, or deployment settings change.
- Keep `Backend/uv.lock` and `frontend/package-lock.json` in sync with dependency changes.
- Review authentication, cookie, CORS, and secret-handling changes before deploying.
