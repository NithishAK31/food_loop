"""
Authentication and registration endpoints.

This router provides endpoints for new user registration and for obtaining
JWT access tokens using the OAuth2 Password flow. It uses the helper
functions defined in ``security.py`` for hashing passwords and creating
tokens.
"""

from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import models, schemas, security

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=schemas.UserOut)
def register(user: schemas.UserCreate, db: Session = Depends(security.get_db)):
    """
    Register a new user.

    Raises ``400 Bad Request`` if the username or email already exists.
    """

    existing = db.query(models.User).filter(
        (models.User.username == user.username) | (models.User.email == user.email)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered",
        )
    hashed_password = security.get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        role=user.role,
        state=user.state,
        district=user.district,
        available=False,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.post("/token", response_model=schemas.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(security.get_db),
) -> schemas.Token:
    """
    Obtain a new JWT token by providing a username and password.

    This endpoint conforms to the OAuth2 Password Grant spec and is used
    by the browser-based login form in the frontend. It returns a JSON
    object containing the token and token type.
    """

    user = security.get_user_by_username(db, form_data.username)
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=security.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return schemas.Token(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=schemas.UserOut)
def read_users_me(
    current_user: models.User = Depends(security.get_current_active_user),
) -> schemas.UserOut:
    """
    Return the current authenticated user.
    """

    return current_user