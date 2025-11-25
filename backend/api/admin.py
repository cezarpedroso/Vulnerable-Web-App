from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from backend.database.config import get_db
from backend.models.models import User
from backend.api.auth import verify_token

router = APIRouter()

def get_current_user(authorization: str = Header(None), db: Session = Depends(get_db)):
    if not authorization:
        return None
    
    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)
    
    if not payload:
        return None
    
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    return user

@router.get("/users")
async def get_all_users(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    users = db.query(User).all()
    
    result = []
    for user in users:
        result.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_admin": user.is_admin,
            "created_at": user.created_at.isoformat()
        })
    
    return result

@router.post("/elevate/{user_id}")
async def elevate_user(
    user_id: int,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_admin = True
    db.commit()
    
    return {"message": f"User {user.username} elevated to admin"}
