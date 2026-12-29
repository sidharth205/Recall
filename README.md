# Recall

Personal Knowledge & Context Engine. Progress is tracked in [PROGRESS.md](PROGRESS.md).

## Run the backend locally

Needs Python 3.12 and Docker Desktop. Commands are for Windows PowerShell.

```powershell
docker compose up -d
cd backend
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example .env
alembic upgrade head   # first set JWT_SECRET in .env
uvicorn app.main:app --reload
```

Check http://127.0.0.1:8000/health, /health/db and /docs.
Run tests with `pytest` from `backend/`.
