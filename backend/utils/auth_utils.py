from fastapi import Header, Depends
from sqlalchemy.orm import Session
from backend.database.config import get_db
from backend.models.models import User
from backend.api.auth import verify_token

def get_current_user(authorization: str = Header(None), db: Session = Depends(get_db)):
    """Extract and verify current user from authorization header"""
    if not authorization:
        return None
    
    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)
    
    if not payload:
        return None
    
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    return user
