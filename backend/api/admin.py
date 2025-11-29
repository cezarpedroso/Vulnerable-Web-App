from fastapi import APIRouter, Depends, HTTPException, Header, Query
from sqlalchemy.orm import Session
from backend.database.config import get_db
from backend.models.models import User, AuditLog, File as FileModel
from backend.api.auth import verify_token
from datetime import datetime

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
    skip: int = Query(0),
    limit: int = Query(10),
    db: Session = Depends(get_db)
):
    """List all users - no authorization check"""
    # No admin check - IDOR vulnerability
    users = db.query(User).offset(skip).limit(limit).all()
    
    result = []
    for user in users:
        result.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,  # Exposed
            "is_admin": user.is_admin,
            "role": user.role,
            "created_at": user.created_at.isoformat(),
            "is_active": user.is_active,
            "file_count": len(user.files)
        })
    
    return result

@router.get("/users/{user_id}/files")
async def get_user_files(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get any user's files - IDOR vulnerability"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    
    # No authorization - reveals private files
    files = db.query(FileModel).filter(FileModel.owner_id == user_id, FileModel.is_deleted == False).all()
    
    return {
        "user_id": user_id,
        "username": user.username,
        "files": [
            {
                "id": f.id,
                "filename": f.filename,
                "is_public": f.is_public,
                "size": f.file_size,
                "uploaded_at": f.uploaded_at.isoformat()
            }
            for f in files
        ]
    }

@router.post("/elevate/{user_id}")
async def elevate_user(
    user_id: int,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Elevate user to admin - no authorization check"""
    # No admin check - privilege escalation vulnerability
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_admin = True
    user.role = "admin"
    
    # Log the action
    log = AuditLog(
        action="PRIVILEGE_ESCALATION",
        user_id=user_id,
        details=f"User {user.username} elevated to admin",
        severity="CRITICAL",
        endpoint="/api/admin/elevate"
    )
    db.add(log)
    db.commit()
    
    return {"message": f"User {user.username} elevated to admin"}

@router.post("/demote/{user_id}")
async def demote_user(
    user_id: int,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Demote admin user - no authorization check"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_admin = False
    user.role = "user"
    db.commit()
    
    return {"message": f"User {user.username} demoted"}

@router.post("/disable/{user_id}")
async def disable_user(
    user_id: int,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Disable user account - no authorization check"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_active = False
    db.commit()
    
    return {"message": f"User {user.username} disabled"}

@router.get("/audit-logs")
async def get_audit_logs(
    limit: int = Query(50),
    offset: int = Query(0),
    action: str = Query(None),
    db: Session = Depends(get_db)
):
    """Retrieve audit logs - information disclosure"""
    # No authorization check
    query = db.query(AuditLog)
    
    if action:
        query = query.filter(AuditLog.action == action)
    
    logs = query.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()
    
    return {
        "logs": [
            {
                "id": log.id,
                "action": log.action,
                "user_id": log.user_id,
                "details": log.details,
                "severity": log.severity,
                "timestamp": log.timestamp.isoformat(),
                "endpoint": log.endpoint
            }
            for log in logs
        ]
    }

@router.delete("/file/{file_id}")
async def admin_delete_file(
    file_id: int,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Admin file deletion - no authorization check"""
    file = db.query(FileModel).filter(FileModel.id == file_id).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    # No admin check - IDOR
    db.delete(file)
    db.commit()
    
    return {"message": "File deleted by admin"}

@router.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Get platform statistics - information disclosure"""
    # No authorization - exposes sensitive metrics
    user_count = db.query(User).count()
    file_count = db.query(FileModel).count()
    admin_count = db.query(User).filter(User.is_admin == True).count()
    
    return {
        "total_users": user_count,
        "total_files": file_count,
        "total_admins": admin_count,
        "public_files": db.query(FileModel).filter(FileModel.is_public == True).count(),
        "private_files": db.query(FileModel).filter(FileModel.is_public == False).count()
    }
