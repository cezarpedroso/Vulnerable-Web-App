import os
import shutil
import hashlib
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Header, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.database.config import get_db
from backend.models.models import File as FileModel, User, FileShare, FileVersion
from backend.utils.auth_utils import get_current_user
from backend.utils.logging import log_file_access

router = APIRouter()

UPLOAD_DIR = "uploads"

class FileUpdate(BaseModel):
    description: str = None
    is_public: bool = None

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
    
    # Weak file path handling - potential path traversal
    filename = file.filename
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    # No file type validation
    file_content = await file.read()
    file_size = len(file_content)
    
    with open(file_path, "wb") as buffer:
        buffer.write(file_content)
    
    # Weak hash generation for content
    content_hash = hashlib.md5(file_content).hexdigest()
    
    new_file = FileModel(
        filename=filename,
        filepath=file_path,
        is_public=is_public,
        owner_id=current_user.id,
        description=description,
        file_size=file_size,
        file_type=filename.split('.')[-1] if '.' in filename else 'unknown',
        content_hash=content_hash
    )
    
    db.add(new_file)
    db.commit()
    db.refresh(new_file)
    
    log_file_access(db, current_user.id, new_file.id, "UPLOAD")
    
    return {
        "message": "File uploaded successfully",
        "file": {
            "id": new_file.id,
            "filename": new_file.filename,
            "is_public": new_file.is_public,
            "size": file_size,
            "hash": content_hash  # Exposed weak hash
        }
    }

@router.get("/{file_id}")
async def get_file(
    file_id: int,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Download file - weak authorization (IDOR vulnerability)"""
    file = db.query(FileModel).filter(FileModel.id == file_id, FileModel.is_deleted == False).first()
    
    if not file:
        raise HTTPException(status_code=404, detail=f"File {file_id} not found")
    
    # Weak access control - only checks if file is public
    if not file.is_public:
        current_user = get_current_user(authorization, db)
        if not current_user or (current_user.id != file.owner_id and current_user.role != "admin"):
            raise HTTPException(status_code=403, detail="Access denied to file")
    
    # Update download count
    file.download_count += 1
    db.commit()
    
    log_file_access(db, file.owner_id if not current_user else current_user.id, file.id, "DOWNLOAD")
    
    return FileResponse(file.filepath, filename=file.filename)

@router.get("/{file_id}/info")
async def get_file_info(file_id: int, db: Session = Depends(get_db)):
    """Get file info - information disclosure"""
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    return {
        "id": file.id,
        "filename": file.filename,
        "is_public": file.is_public,
        "owner_id": file.owner_id,  # Exposed
        "description": file.description,
        "uploaded_at": file.uploaded_at.isoformat(),
        "file_size": file.file_size,
        "download_count": file.download_count,
        "content_hash": file.content_hash,  # Weak hash exposed
        "version": file.version
    }

@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Delete file - weak authorization"""
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    current_user = get_current_user(authorization, db)
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Weak authorization - IDOR
    if current_user.id != file.owner_id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Soft delete
    file.is_deleted = True
    db.commit()
    
    return {"message": "File deleted successfully"}

@router.put("/{file_id}/update")
async def update_file(
    file_id: int,
    update_data: FileUpdate,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Update file metadata - weak authorization"""
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    current_user = get_current_user(authorization, db)
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # IDOR: check only user_id
    if current_user.id != file.owner_id:
        raise HTTPException(status_code=403, detail="Cannot modify this file")
    
    if update_data.description is not None:
        file.description = update_data.description
    if update_data.is_public is not None:
        file.is_public = update_data.is_public
    
    db.commit()
    return {"message": "File updated", "file": {"id": file.id, "is_public": file.is_public}}

@router.post("/{file_id}/share")
async def share_file(
    file_id: int,
    share_with_user_id: int,
    permission: str = "read",
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Share file with another user - weak access control"""
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    current_user = get_current_user(authorization, db)
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # IDOR: anyone can share any file
    if current_user.id != file.owner_id:
        raise HTTPException(status_code=403, detail="Only owner can share")
    
    # Check if user exists
    share_user = db.query(User).filter(User.id == share_with_user_id).first()
    if not share_user:
        raise HTTPException(status_code=404, detail=f"User {share_with_user_id} not found")
    
    # Weak share tokens
    import secrets
    share_token = secrets.token_hex(8)
    
    share = FileShare(
        file_id=file_id,
        shared_with_user_id=share_with_user_id,
        permission=permission,
        share_token=share_token
    )
    
    db.add(share)
    db.commit()
    
    return {
        "message": "File shared",
        "share_token": share_token,
        "permission": permission
    }

@router.get("/{file_id}/history")
async def get_file_history(
    file_id: int,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Get file version history - weak authorization"""
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    # No authorization check - information disclosure
    versions = db.query(FileVersion).filter(FileVersion.file_id == file_id).all()
    
    return {
        "file_id": file_id,
        "versions": [
            {
                "version": v.version_number,
                "created_at": v.created_at.isoformat(),
                "created_by": v.created_by
            }
            for v in versions
        ]
    }

@router.get("/download/path")
async def download_by_path(path: str):
    """Direct path-based download - PATH TRAVERSAL vulnerability"""
    # No validation on path parameter
    if os.path.exists(path):
        return FileResponse(path)
    else:
        raise HTTPException(status_code=404, detail="File not found")
