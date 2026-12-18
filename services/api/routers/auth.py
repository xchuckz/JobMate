import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from sqlalchemy.orm import Session
from ..config import settings
from ..database import get_db
from ..models import User, RefreshToken
from ..schemas import (
    UserRegisterRequest,
    UserLoginRequest,
    UserProfileUpdate,
    UserResponse,
    TokenResponse,
)
from ..security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_refresh_token,
    hash_token,
    decode_access_token,
    security_bearer,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Distributed Valkey/Redis rate-limit counter with local in-memory fallback (FR-AUTH-6: 5 attempts/min)
_login_attempts_fallback: dict[str, list[float]] = {}
try:
    import redis as _redis_mod

    _rl_redis = _redis_mod.Redis.from_url(
        settings.redis_url, decode_responses=True, socket_connect_timeout=0.3, socket_timeout=0.5
    )
    _rl_redis.ping()
except Exception:
    _rl_redis = None


def check_login_rate_limit(request: Request):
    client_ip = request.client.host if request.client else "127.0.0.1"
    if _rl_redis is not None:
        try:
            key = f"login_rl:{client_ip}"
            pipe = _rl_redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, 60)
            count, _ = pipe.execute()
            if int(count) > 5:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many login attempts. Please wait 1 minute before trying again.",
                )
            return
        except HTTPException:
            raise
        except Exception:
            pass

    now = datetime.datetime.now().timestamp()
    attempts = [t for t in _login_attempts_fallback.get(client_ip, []) if now - t < 60]
    _login_attempts_fallback[client_ip] = attempts
    if len(attempts) >= 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please wait 1 minute before trying again.",
        )
    _login_attempts_fallback[client_ip].append(now)


def get_current_user(credentials=Depends(security_bearer), db: Session = Depends(get_db)) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(req: UserRegisterRequest, response: Response, db: Session = Depends(get_db)):
    # FR-AUTH-1: Email + password >= 10 chars, argon2id hashing
    existing = db.query(User).filter(User.email == req.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    user = User(
        email=req.email.lower(),
        password_hash=hash_password(req.password),
        profile={
            "target_roles": [],
            "experience_level": "Mid-Level",
            "preferred_technologies": [],
        },
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # FR-AUTH-2: 15-minute access token + 7-day refresh token in httpOnly cookie
    access_token = create_access_token(user.id, user.email, user.is_operator)
    raw_refresh, token_hash, expires_at = generate_refresh_token()

    rt_record = RefreshToken(user_id=user.id, token_hash=token_hash, expires_at=expires_at)
    db.add(rt_record)
    db.commit()

    response.set_cookie(
        key="refresh_token",
        value=raw_refresh,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=7 * 24 * 3600,
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    req: UserLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    check_login_rate_limit(request)

    user = db.query(User).filter(User.email == req.email.lower()).first()
    if not user or not verify_password(user.password_hash, req.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    access_token = create_access_token(user.id, user.email, user.is_operator)
    raw_refresh, token_hash, expires_at = generate_refresh_token()

    rt_record = RefreshToken(user_id=user.id, token_hash=token_hash, expires_at=expires_at)
    db.add(rt_record)
    db.commit()

    response.set_cookie(
        key="refresh_token",
        value=raw_refresh,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=7 * 24 * 3600,
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(request: Request, response: Response, db: Session = Depends(get_db)):
    raw_refresh = request.cookies.get("refresh_token")
    if not raw_refresh:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")

    token_hash = hash_token(raw_refresh)
    rt = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash, RefreshToken.revoked.is_(False)).first()

    if not rt:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    now = datetime.datetime.now(datetime.timezone.utc)
    if rt.expires_at.replace(tzinfo=datetime.timezone.utc) < now:
        rt.revoked = True
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")

    # Rotate refresh token
    rt.revoked = True
    user = rt.user
    new_raw_refresh, new_token_hash, new_expires_at = generate_refresh_token()
    new_rt = RefreshToken(user_id=user.id, token_hash=new_token_hash, expires_at=new_expires_at)
    db.add(new_rt)
    db.commit()

    response.set_cookie(
        key="refresh_token",
        value=new_raw_refresh,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=7 * 24 * 3600,
    )

    access_token = create_access_token(user.id, user.email, user.is_operator)
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    # FR-AUTH-3: Logout invalidates refresh token
    raw_refresh = request.cookies.get("refresh_token")
    if raw_refresh:
        token_hash = hash_token(raw_refresh)
        rt = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
        if rt:
            rt.revoked = True
            db.commit()

    response.delete_cookie("refresh_token")
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)):
    return UserResponse.model_validate(user)


@router.patch("/me", response_model=UserResponse)
def update_profile(
    profile_data: UserProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # FR-AUTH-4: Set target roles, experience level, preferred technologies
    curr_profile = dict(user.profile or {})
    if profile_data.target_roles is not None:
        curr_profile["target_roles"] = profile_data.target_roles
    if profile_data.experience_level is not None:
        curr_profile["experience_level"] = profile_data.experience_level
    if profile_data.preferred_technologies is not None:
        curr_profile["preferred_technologies"] = profile_data.preferred_technologies

    user.profile = curr_profile
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.delete("/me")
def delete_account(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # FR-AUTH-5: Deletes user and all related data in one transaction via ON DELETE CASCADE
    db.delete(user)
    db.commit()
    response.delete_cookie("refresh_token")
    return {"message": "Account and all associated data permanently deleted"}
