import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Header
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.database.config import get_db
from backend.models.models import File as FileModel, User
from backend.api.auth import verify_token

router = APIRouter()

UPLOAD_DIR = "uploads"

class FileUpdate(BaseModel):
    description: str = None
    is_public: bool = None

def get_current_user(authorization: str = Header(None), db: Session = Depends(get_db)):
    if not authorization:
        return None
    
    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)
    
    if not payload:
        return None
    
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    return user

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    is_public: bool = True,
    description: str = None,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    current_user = get_current_user(authorization, db)
    
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    new_file = FileModel(
        filename=file.filename,
        filepath=file_path,
        is_public=is_public,
        owner_id=current_user.id,
        description=description
    )
    
    db.add(new_file)
    db.commit()
    db.refresh(new_file)
    
    return {
        "message": "File uploaded successfully",
        "file": {
            "id": new_file.id,
            "filename": new_file.filename,
            "is_public": new_file.is_public
        }
    }

@router.get("/{file_id}")
async def get_file(file_id: int, db: Session = Depends(get_db)):
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(file.filepath, filename=file.filename)

@router.get("/{file_id}/info")
async def get_file_info(file_id: int, db: Session = Depends(get_db)):
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    return {
        "id": file.id,
        "filename": file.filename,
        "is_public": file.is_public,
        "owner_id": file.owner_id,
        "description": file.description,
        "uploaded_at": file.uploaded_at
    }

@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    if os.path.exists(file.filepath):
        os.remove(file.filepath)
    
    db.delete(file)
    db.commit()
    
    return {"message": "File deleted successfully"}

@router.get("/download/path")
async def download_by_path(path: str):
    if os.path.exists(path):
        return FileResponse(path)
    else:
        raise HTTPException(status_code=404, detail="File not found")
