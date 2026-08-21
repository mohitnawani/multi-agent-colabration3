from datetime import datetime, timezone

import jwt
import redis
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.config import settings
from app.models.database import get_db
from app.models.orm_models import User
from app.models.schemas import UserLogin, UserOut, UserRegister
from app.services.auth.dependencies import COOKIE_NAME, get_current_user
from app.services.auth.redis_session import blacklist_token
from app.services.auth.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

router = APIRouter()

redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)


def _check_rate_limit(request: Request, max_calls: int = 5, period: int = 60):
    client_ip = request.client.host if request.client else "unknown"
    key = f"rate_limit:auth:{client_ip}"
    try:
        current = redis_client.incr(key)
        if current == 1:
            redis_client.expire(key, period)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Rate limiter unavailable")

    if current > max_calls:
        raise HTTPException(status_code=429, detail="Too many requests")


def _set_auth_cookie(request: Request, response: Response, token: str) -> None:
    secure = settings.cookie_secure
    forwarded = request.headers.get("x-forwarded-proto", "")
    if not secure and (forwarded.lower() == "https" or request.url.scheme == "https"):
        secure = True
    samesite: str = "none" if secure else "lax"
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite=samesite,
        secure=secure,
        max_age=60 * 60 * 24 * 7,
        path="/",
    )


@router.post("/auth/register", status_code=201)
def register(
    payload: UserRegister,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    _check_rate_limit(request, max_calls=5, period=60)
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="email already registered")

    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token, _, _ = create_access_token(user.id)
    _set_auth_cookie(request, response, token)
    return {"message": "registered", "user": UserOut.model_validate(user)}


@router.post("/auth/login")
def login(
    payload: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    _check_rate_limit(request, max_calls=5, period=60)
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="invalid email or password")

    token, _, _ = create_access_token(user.id)
    _set_auth_cookie(request, response, token)
    return {"message": "logged in", "user": UserOut.model_validate(user)}


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(COOKIE_NAME)
    auth_header = request.headers.get("Authorization")
    if not token and auth_header and auth_header.startswith("Bearer "):
        token = auth_header[7:]

    if token:
        try:
            payload = decode_access_token(token)
            jti = payload.get("jti")
            if jti:
                ttl = max(
                    1, int(payload["exp"]) - int(datetime.now(timezone.utc).timestamp())
                )
                try:
                    blacklist_token(jti, ttl)
                except redis.RedisError as exc:
                    raise HTTPException(
                        status_code=503,
                        detail="logout is temporarily unavailable; please retry",
                    ) from exc
        except jwt.PyJWTError:
            pass

    response.delete_cookie(COOKIE_NAME, path="/")
    return {"message": "logged out"}


@router.get("/auth/me")
def me(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)
