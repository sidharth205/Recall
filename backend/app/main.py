import threading
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api import auth, documents, workspaces
from app.db.postgres import get_db
from app.workers.ingestion import run_forever


@asynccontextmanager
async def lifespan(_: FastAPI):
    stop = threading.Event()
    thread = threading.Thread(target=run_forever, args=(stop,), daemon=True)
    thread.start()
    yield
    stop.set()
    thread.join(timeout=10)


app = FastAPI(title="Recall API", version="0.1.0", lifespan=lifespan)
app.include_router(documents.router)
app.include_router(auth.router)
app.include_router(workspaces.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def health_db(db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "database unavailable") from exc
    return {"status": "ok"}
