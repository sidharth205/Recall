import hashlib
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.workspaces import owned
from app.config import get_settings
from app.core.dependencies import CurrentUser, Db
from app.db.models import Document, IngestionJob, User, Workspace
from app.schemas import DocumentOut, DocumentStatus
from app.services import storage

router = APIRouter(prefix="/documents", tags=["documents"])
MAGIC = {"pdf": b"%PDF-", "docx": b"PK", "txt": b"", "md": b"", "csv": b""}


def owned_document(db: Db, user: User, document_id: uuid.UUID) -> Document:
    doc = db.scalar(
        select(Document)
        .join(Workspace, Workspace.id == Document.workspace_id)
        .where(Document.id == document_id, Workspace.owner_id == user.id)
    )
    if doc is None:
        raise HTTPException(404, "document not found")
    return doc


@router.post("/upload", status_code=202, response_model=DocumentOut)
def upload(
    workspace_id: Annotated[uuid.UUID, Form()],
    file: Annotated[UploadFile, File()],
    db: Db,
    user: CurrentUser,
):
    owned(db, user, workspace_id)
    name = Path(file.filename or "").name[-255:]
    kind = Path(name).suffix.lower().lstrip(".")
    if kind not in MAGIC:
        raise HTTPException(415, "use PDF, DOCX, TXT, MD or CSV")
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "file too large")
    if not data or not data.startswith(MAGIC[kind]):
        raise HTTPException(400, "file is empty or doesn't match its type")

    doc_id = uuid.uuid4()
    doc = Document(
        id=doc_id,
        workspace_id=workspace_id,
        filename=name,
        file_type=kind,
        storage_key=f"{workspace_id}/{doc_id}.{kind}",
        file_size=len(data),
        checksum=hashlib.sha256(data).hexdigest(),
    )
    db.add(doc)
    try:
        db.flush()
    except IntegrityError as exc:
        raise HTTPException(409, "this file is already in the workspace") from exc
    storage.save(doc.storage_key, data)
    db.add(IngestionJob(document_id=doc.id))
    db.commit()
    return doc


@router.get("", response_model=list[DocumentOut])
def list_all(workspace_id: uuid.UUID, db: Db, user: CurrentUser):
    owned(db, user, workspace_id)
    query = select(Document).where(Document.workspace_id == workspace_id)
    return db.scalars(query.order_by(Document.created_at)).all()


@router.get("/{document_id}", response_model=DocumentOut)
def get_one(document_id: uuid.UUID, db: Db, user: CurrentUser):
    return owned_document(db, user, document_id)


@router.get("/{document_id}/status")
def status(document_id: uuid.UUID, db: Db, user: CurrentUser) -> DocumentStatus:
    doc = owned_document(db, user, document_id)
    job = db.scalar(
        select(IngestionJob)
        .where(IngestionJob.document_id == doc.id)
        .order_by(IngestionJob.created_at.desc())
        .limit(1)
    )
    return DocumentStatus(status=doc.status, error=job.error_message if job else None)


@router.post("/{document_id}/reindex", status_code=202)
def reindex(document_id: uuid.UUID, db: Db, user: CurrentUser) -> DocumentStatus:
    doc = owned_document(db, user, document_id)
    if doc.status in ("QUEUED", "PROCESSING"):
        raise HTTPException(409, "already being processed")
    doc.status = "QUEUED"
    db.add(IngestionJob(document_id=doc.id))
    db.commit()
    return DocumentStatus(status=doc.status, error=None)


@router.delete("/{document_id}", status_code=204)
def remove(document_id: uuid.UUID, db: Db, user: CurrentUser) -> None:
    doc = owned_document(db, user, document_id)
    key = doc.storage_key
    db.delete(doc)
    db.commit()
    storage.delete(key)