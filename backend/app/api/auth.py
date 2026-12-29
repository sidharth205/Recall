import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.core.dependencies import Db
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_token,
    new_refresh_token,
    passwords,
)
from app.db.models import RefreshToken, User
from app.schemas import Credentials, RefreshRequest, Tokens

router = APIRouter(prefix="/auth", tags=["auth"])


def issue_tokens(db: Db, user_id: uuid.UUID) -> Tokens:
    refresh = new_refresh_token()
    db.add(
        RefreshToken(
            user_id=user_id,
            token_hash=hash_token(refresh),
            expires_at=datetime.now(UTC) + timedelta(days=get_settings().refresh_token_days),
        )
    )
    db.commit()
    return Tokens(access_token=create_access_token(user_id), refresh_token=refresh)


def revoke(db: Db, token: str) -> uuid.UUID | None:
    """Revoke a live token in one statement, so it cannot be used twice."""
    now = datetime.now(UTC)
    return db.scalar(
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == hash_token(token),
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        .values(revoked_at=now)
        .returning(RefreshToken.user_id)
    )


@router.post("/register", status_code=201)
def register(body: Credentials, db: Db) -> Tokens:
    user = User(email=body.email.lower(), password_hash=passwords.hash(body.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        raise HTTPException(409, "email already registered") from exc
    return issue_tokens(db, user.id)


@router.post("/login")
def login(body: Credentials, db: Db) -> Tokens:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    valid = passwords.verify(body.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not valid:
        raise HTTPException(401, "wrong email or password")
    return issue_tokens(db, user.id)


@router.post("/refresh")
def refresh(body: RefreshRequest, db: Db) -> Tokens:
    user_id = revoke(db, body.refresh_token)
    if user_id is None:
        raise HTTPException(401, "invalid refresh token")
    return issue_tokens(db, user_id)


@router.post("/logout", status_code=204)
def logout(body: RefreshRequest, db: Db) -> None:
    revoke(db, body.refresh_token)
    db.commit()
