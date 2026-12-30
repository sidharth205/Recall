import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.core.dependencies import CurrentUser, Db
from app.db.models import Document, User, Workspace
from app.schemas import WorkspaceCreate, WorkspaceOut, WorkspaceUpdate
from app.services import storage

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def owned(db: Db, user: User, workspace_id: uuid.UUID) -> Workspace:
    workspace = db.scalar(
        select(Workspace).where(Workspace.id == workspace_id, Workspace.owner_id == user.id)
    )
    if workspace is None:  # same answer for "missing" and "not yours"
        raise HTTPException(404, "workspace not found")
    return workspace


@router.post("", status_code=201, response_model=WorkspaceOut)
def create(body: WorkspaceCreate, db: Db, user: CurrentUser):
    workspace = Workspace(owner_id=user.id, **body.model_dump())
    db.add(workspace)
    db.commit()
    return workspace


@router.get("", response_model=list[WorkspaceOut])
def list_all(db: Db, user: CurrentUser):
    query = select(Workspace).where(Workspace.owner_id == user.id)
    return db.scalars(query.order_by(Workspace.created_at)).all()


@router.get("/{workspace_id}", response_model=WorkspaceOut)
def get_one(workspace_id: uuid.UUID, db: Db, user: CurrentUser):
    return owned(db, user, workspace_id)


@router.patch("/{workspace_id}", response_model=WorkspaceOut)
def edit(workspace_id: uuid.UUID, body: WorkspaceUpdate, db: Db, user: CurrentUser):
    workspace = owned(db, user, workspace_id)
    for key, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(workspace, key, value)
    db.commit()
    return workspace


@router.delete("/{workspace_id}", status_code=204)
def remove(workspace_id: uuid.UUID, db: Db, user: CurrentUser) -> None:
    workspace = owned(db, user, workspace_id)
    keys = db.scalars(
        select(Document.storage_key).where(Document.workspace_id == workspace.id)
    ).all()
    db.delete(workspace)
    db.commit()
    for key in keys:
        storage.delete(key)
