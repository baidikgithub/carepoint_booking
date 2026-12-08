from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..auth import CurrentUser, DbSession, authenticate, create_access_token, hash_password
from ..models import Role, User
from ..schemas import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _token_response(user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(user), user=UserOut.model_validate(user))


def _invalid_credentials() -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def register(data: RegisterIn, db: DbSession):
    email = data.email.lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = User(name=data.name, email=email, password_hash=hash_password(data.password), role=Role.CUSTOMER)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered") from None
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: DbSession):
    user = authenticate(db, data.email, data.password)
    if user is None:
        raise _invalid_credentials()
    return _token_response(user)


@router.post("/token", response_model=TokenOut, summary="Login (OAuth2 form, used by the /docs Authorize button)")
def token(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    user = authenticate(db, form.username, form.password)
    if user is None:
        raise _invalid_credentials()
    return _token_response(user)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
