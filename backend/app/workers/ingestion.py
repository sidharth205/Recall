import logging
import threading

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentChunk, IngestionJob
from app.db.postgres import get_engine
from app.ingestion.chunking import chunk
from app.ingestion.extractors.text import ExtractionError, extract
from app.services import storage

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 3


def run_one(db: Session) -> bool:
    job = db.scalar(
        select(IngestionJob)
        .where(IngestionJob.status == "QUEUED")
        .order_by(IngestionJob.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if job is None:
        return False
    job_id, doc = job.id, db.get(Document, job.document_id)
    if job.attempts >= MAX_ATTEMPTS:
        job.status = doc.status = "FAILED"
        db.commit()
        return True
    job.attempts += 1
    job.status, doc.status = "RUNNING", "PROCESSING"
    db.commit()
    try:
        pieces = chunk(extract(storage.read(doc.storage_key), doc.file_type))
        db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == doc.id))
        db.add_all(
            DocumentChunk(
                document_id=doc.id,
                chunk_index=i,
                page_number=p.page,
                section=p.section,
                text=p.text,
            )
            for i, p in enumerate(pieces)
        )
        job.status, job.error_message = "DONE", None
        doc.status = "PARTIALLY_INDEXED"  # INDEXED comes after Phase 3
        db.commit()
    except Exception as exc:
        db.rollback()
        log.exception("ingestion job %s failed", job_id)
        job = db.get(IngestionJob, job_id)
        if job is None:  # document was deleted meanwhile
            return True
        permanent = isinstance(exc, ExtractionError)
        retry = not permanent and job.attempts < MAX_ATTEMPTS
        job.status = "QUEUED" if retry else "FAILED"
        job.error_message = str(exc) if permanent else "processing error"
        db.get(Document, job.document_id).status = job.status
        db.commit()
    return True


def run_forever(stop: threading.Event) -> None:
    recovered = False
    while not stop.is_set():
        busy = False
        try:
            with Session(get_engine()) as db:
                if not recovered:  # assumes a single server instance
                    db.execute(
                        update(IngestionJob)
                        .where(IngestionJob.status == "RUNNING")
                        .values(status="QUEUED")
                    )
                    db.commit()
                    recovered = True
                busy = run_one(db)
        except Exception:
            log.exception("worker loop error")
        if not busy:
            stop.wait(2)