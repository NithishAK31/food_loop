"""
Security utilities and dependencies.

This module handles password hashing with Passlib and JWT creation and
verification via python-jose. It also defines reusable dependencies for
getting the current user and enforcing authentication in routes.
"""

import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from . import models
from .database import SessionLocal

# Secret key for JWT signing. In production this should be a strong
# random value stored securely (e.g. environment variable or secret
# manager). Never hardcode secrets in source code.
SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def get_db():
    """
    FastAPI dependency that yields a database session. This ensures that
    sessions are properly closed after each request.
    """

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_password_hash(password: str) -> str:
    """Hash a plaintext password using bcrypt."""

    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its hashed version."""

    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.

    The ``data`` dict should contain the user identifier (e.g. username) under
    the ``sub`` key. Additional claims can be provided. The token will
    automatically include an expiration claim based on ``expires_delta`` or
    ``ACCESS_TOKEN_EXPIRE_MINUTES``.
    """

    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    """Retrieve a user by username, or return None if not found."""

    return db.query(models.User).filter(models.User.username == username).first()


async def get_current_user(
    db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)
) -> models.User:
    """
    FastAPI dependency that returns the currently authenticated user.

    It decodes the JWT token, extracts the username from the ``sub`` claim
    and loads the user from the database. Raises ``HTTPException`` if the
    token is invalid or the user does not exist.
    """

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user_by_username(db, username)
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: models.User = Depends(get_current_user),
) -> models.User:
    """
    Additional dependency that can perform further checks on the current user.
    Currently it simply returns the authenticated user but can be extended
    (e.g. to check if the user is deactivated).
    """

    return current_user