# KRUSHI MITRA Backend

## Local setup
1. Install Python 3.11 or newer.
2. Create a virtual environment: `python -m venv .venv`
3. Activate it (Windows PowerShell): `.venv\Scripts\Activate.ps1`
4. Install packages: `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and add your Gemini API key.
6. Run: `uvicorn main:app --reload --port 8000`
7. Open `http://127.0.0.1:8000/docs`.

## Render deployment
Deploy this `backend` directory as the service root. Build command: `pip install -r requirements.txt`. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`. Add `GEMINI_API_KEY`, `GEMINI_MODEL`, `CORS_ORIGINS` and `DATA_DIR=/var/data` environment variables. Attach a persistent disk mounted at `/var/data`; otherwise SQLite data may be lost on redeploy/restart.

The current application stores one shared demonstration farmer profile (id=1). It is suitable for a classroom/demo deployment, not a public multi-user service. Add authentication and per-user database records before opening it to multiple unrelated farmers.
