from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.database.config import get_db
from backend.models.models import Comment, File, User
from backend.api.auth import verify_token

router = APIRouter()

class CommentCreate(BaseModel):
    content: str

def get_current_user(authorization: str = Header(None), db: Session = Depends(get_db)):
    if not authorization:
        return None
    
    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)
    
    if not payload:
        return None
    
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    return user

@router.get("/{file_id}")
async def get_comments(file_id: int, db: Session = Depends(get_db)):
    file = db.query(File).filter(File.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    comments = db.query(Comment).filter(Comment.file_id == file_id).all()
    
    result = []
    for comment in comments:
        result.append({
            "id": comment.id,
            "content": comment.content,
            "author": comment.author.username,
            "created_at": comment.created_at.isoformat()
        })
    
    return result

@router.post("/{file_id}")
async def create_comment(
    file_id: int,
    comment_data: CommentCreate,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    current_user = get_current_user(authorization, db)
    
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    file = db.query(File).filter(File.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    new_comment = Comment(
        content=comment_data.content,
        file_id=file_id,
        author_id=current_user.id
    )
    
    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)
    
    return {
        "message": "Comment added successfully",
        "comment": {
            "id": new_comment.id,
            "content": new_comment.content,
            "author": current_user.username
        }
    }
