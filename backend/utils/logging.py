import logging
from datetime import datetime
from sqlalchemy.orm import Session
from backend.models.models import AuditLog

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger("vulnapp")

def log_action(db: Session, action: str, user_id: int = None, details: str = None, severity: str = "INFO"):
    """Log security-relevant actions to audit_logs table"""
    try:
        audit_log = AuditLog(
            action=action,
            user_id=user_id,
            details=details,
            severity=severity,
            timestamp=datetime.utcnow()
        )
        db.add(audit_log)
        db.commit()
        logger.log(getattr(logging, severity), f"[{action}] User: {user_id} - {details}")
    except Exception as e:
        logger.error(f"Failed to log action: {e}")
        db.rollback()

def log_login_attempt(db: Session, username: str, success: bool, details: str = ""):
    """Log authentication attempts"""
    severity = "INFO" if success else "WARNING"
    action = "LOGIN_SUCCESS" if success else "LOGIN_FAILED"
    log_action(db, action, details=f"Username: {username} {details}", severity=severity)

def log_file_access(db: Session, user_id: int, file_id: int, action: str):
    """Log file operations"""
    log_action(db, f"FILE_{action}", user_id=user_id, details=f"File ID: {file_id}")

def log_privilege_escalation(db: Session, admin_id: int, target_user_id: int):
    """Log privilege escalation attempts"""
    log_action(db, "PRIVILEGE_ESCALATION", user_id=admin_id, 
              details=f"Elevated user ID: {target_user_id}", severity="WARNING")

def log_sql_injection_attempt(db: Session, query: str, details: str = ""):
    """Log potential SQL injection attempts"""
    log_action(db, "SQL_INJECTION_ATTEMPT", 
              details=f"Query: {query[:100]}... {details}", severity="CRITICAL")

def log_admin_access(db: Session, user_id: int, endpoint: str):
    """Log admin endpoint access"""
    log_action(db, "ADMIN_ACCESS", user_id=user_id, 
              details=f"Endpoint: {endpoint}", severity="WARNING")
