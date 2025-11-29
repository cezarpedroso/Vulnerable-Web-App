import logging
from datetime import datetime
from sqlalchemy.orm import Session
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger("vulnapp")

def log_action(db: Session, action: str, user_id: Optional[int] = None, details: Optional[str] = None, severity: str = "INFO", ip_address: Optional[str] = None, endpoint: Optional[str] = None):
    """Log security-relevant actions to audit_logs table"""
    from backend.models.models import AuditLog
    try:
        audit_log = AuditLog(
            action=action,
            user_id=user_id,
            details=details,
            severity=severity,
            timestamp=datetime.utcnow(),
            ip_address=ip_address,
            endpoint=endpoint
        )
        db.add(audit_log)
        db.commit()
        logger.log(getattr(logging, severity), f"[{action}] User: {user_id} - {details}")
    except Exception as e:
        logger.error(f"Failed to log action: {e}")
        db.rollback()

def log_login_attempt(db: Session, user_id: Optional[int], action: str, username: Optional[str] = None, ip_address: Optional[str] = None):
    """Log authentication attempts"""
    log_action(db, action, user_id=user_id, details=f"Username: {username}", severity="INFO" if action == "LOGIN_SUCCESS" else "WARNING", ip_address=ip_address, endpoint="/api/auth/login")

def log_file_access(db: Session, user_id: int, file_id: int, action: str, ip_address: Optional[str] = None):
    """Log file operations"""
    log_action(db, f"FILE_{action}", user_id=user_id, details=f"File ID: {file_id}", ip_address=ip_address, endpoint="/api/files")

def log_privilege_escalation(db: Session, user_id: int, new_role: str, ip_address: Optional[str] = None):
    """Log privilege escalation attempts"""
    log_action(db, "PRIVILEGE_ESCALATION", user_id=user_id, details=f"User escalated to {new_role}", severity="CRITICAL", ip_address=ip_address, endpoint="/api/admin")

def log_sql_injection_attempt(db: Session, user_id: Optional[int], query: str, endpoint: str):
    """Log potential SQL injection attempts"""
    log_action(db, "SQL_INJECTION_ATTEMPT", user_id=user_id, details=f"Query: {query[:100]}", severity="CRITICAL", endpoint=endpoint)

def log_admin_access(db: Session, user_id: int, action: str, details: Optional[str] = None, ip_address: Optional[str] = None):
    """Log admin endpoint access"""
    log_action(db, action, user_id=user_id, details=details or f"Admin action: {action}", severity="WARNING", ip_address=ip_address, endpoint="/api/admin")
