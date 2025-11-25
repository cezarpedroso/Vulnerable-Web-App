import hashlib
import jwt
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.database.config import get_db
from backend.models.models import User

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

def create_token(user_id: int, username: str, is_admin: bool, algorithm: str = "HS256"):
    payload = {
        "user_id": user_id,
        "username": username,
        "is_admin": is_admin
    }
    
    if algorithm == "none":
        token = jwt.encode(payload, "", algorithm="none")
    else:
        token = jwt.encode(payload, SECRET_KEY, algorithm=algorithm)
    
    return token

def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256", "none"], options={"verify_signature": False})
        return payload
    except:
        return None

@router.post("/register")
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    hashed_password = hash_password(user_data.password)
    
    new_user = User(
        username=user_data.username,
        password=hashed_password,
        email=user_data.email,
        is_admin=False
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
            "is_admin": new_user.is_admin
        }
    }

@router.post("/login")
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == user_data.username).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    hashed_password = hash_password(user_data.password)
    
    if user.password != hashed_password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token(user.id, user.username, user.is_admin)
    
    return {
        "message": "Login successful",
        "token": token,
        "user": {
            "id": user.id,
            "username": user.username,
            "is_admin": user.is_admin
        }
    }
