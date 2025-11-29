import hashlib
import jwt
import secrets
from datetime import datetime, timedelta
from typing import Optional, Any
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.database.config import get_db
from backend.models.models import User, Session as SessionModel, APIToken
from backend.utils.logging import log_login_attempt

router = APIRouter()

SECRET_KEY = "super_secret_key_12345"
API_KEY = "hardcoded_api_key_abc123"

class UserRegister(BaseModel):
    username: str
    password: str
    email: str

class UserLogin(BaseModel):
    username: str
    password: str

def hash_password(password: str) -> str:
    return hashlib.md5(password.encode()).hexdigest()

def create_token(user_id: Any, username: Any, is_admin: Any, algorithm: str = "HS256") -> str:
    payload = {
        "user_id": int(user_id) if user_id else 0,
        "username": str(username) if username else "",
        "is_admin": bool(is_admin) if is_admin else False
    }
    
    if algorithm == "none":
        token = jwt.encode(payload, "", algorithm="none")
    else:
        token = jwt.encode(payload, SECRET_KEY, algorithm=algorithm)
    
    return token

def verify_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256", "none"], options={"verify_signature": False})
        return payload
    except:
        return None

def generate_session_token() -> str:
    """Weak session token generation - predictable"""
    return secrets.token_hex(16)

@router.post("/register")
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail=f"Username '{user_data.username}' already exists")
    
    hashed_password = hash_password(user_data.password)
    
    new_user = User(
        username=user_data.username,
        password=hashed_password,
        email=user_data.email,
        is_admin=False,
        role="user"
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    token = create_token(new_user.id, new_user.username, new_user.is_admin)
    
    return {
        "message": "User registered successfully",
        "token": token,
        "user": {
            "id": new_user.id,
            "username": new_user.username,
            "email": new_user.email,
            "is_admin": new_user.is_admin
        }
    }

@router.post("/login")
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == user_data.username).first()
    
    if not user:
        raise HTTPException(status_code=401, detail=f"User '{user_data.username}' not found")
    
    hashed_password = hash_password(user_data.password)
    
    if user.password != hashed_password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is disabled")
    
    session_token = generate_session_token()
    session = SessionModel(
        user_id=user.id,
        session_token=session_token,
        ip_address="127.0.0.1",
        user_agent="",
        expires_at=datetime.utcnow() + timedelta(days=7)
    )
    db.add(session)
    
    user.last_login = datetime.utcnow()
    
    db.commit()
    
    log_login_attempt(db, user.id, "LOGIN_SUCCESS", user.username)
    
    token = create_token(user.id, user.username, user.is_admin)
    
    return {
        "message": "Login successful",
        "token": token,
        "session_token": session_token,
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_admin": user.is_admin,
            "role": user.role
        }
    }

@router.post("/api-token/create")
async def create_api_token(
    token_name: str,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Create weak API tokens for user"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token_str = authorization.replace("Bearer ", "")
    payload = verify_token(token_str)
    
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    api_token = secrets.token_hex(8)
    
    new_token = APIToken(
        user_id=user.id,
        token=api_token,
        name=token_name,
        permissions="read,write"
    )
    
    db.add(new_token)
    db.commit()
    
    return {
        "message": "API token created",
        "token": api_token,
        "token_id": new_token.id
    }

@router.get("/api-token/list")
async def list_api_tokens(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """List user's API tokens - potentially allowing token enumeration"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token_str = authorization.replace("Bearer ", "")
    payload = verify_token(token_str)
    
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    tokens = db.query(APIToken).filter(APIToken.user_id == payload["user_id"]).all()
    
    return {
        "tokens": [
            {
                "id": t.id,
                "name": t.name,
                "token": t.token,
                "created_at": str(t.created_at),
                "is_active": t.is_active
            }
            for t in tokens
        ]
    }

@router.get("/user-info/{user_id}")
async def get_user_info(user_id: int, db: Session = Depends(get_db)):
    """User enumeration and information disclosure endpoint"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail=f"User ID {user_id} not found")
    
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "created_at": str(user.created_at),
        "last_login": str(user.last_login) if user.last_login else None,
        "bio": user.bio,
        "file_count": len(user.files)
    }

@router.post("/forgot-password")
async def forgot_password(username: str, db: Session = Depends(get_db)):
    """Password reset request - RATE LIMITING BYPASS: No throttling allows username enumeration and brute force"""
    user = db.query(User).filter(User.username == username).first()
    
    if user:
        reset_token = secrets.token_hex(16)
        return {
            "message": f"Password reset link sent to email associated with '{username}'",
            "reset_token": reset_token,
            "email_hint": user.email[:3] + "***" + user.email.split("@")[1] if user.email else None
        }
    else:
        return {
            "message": f"If user '{username}' exists, a reset link will be sent",
            "reset_token": None
        }

@router.post("/reset-password")
async def reset_password(reset_token: str, new_password: str, db: Session = Depends(get_db)):
    """Password reset - accepts any token without validation"""
    if len(new_password) < 1:
        raise HTTPException(status_code=400, detail="Password cannot be empty")
    
    return {
        "message": "Password reset successful",
        "warning": "No actual token validation performed"
    }
