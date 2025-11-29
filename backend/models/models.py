from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.database.config import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password = Column(String)
    email = Column(String, index=True)
    is_admin = Column(Boolean, default=False)
    role = Column(String, default="user")  # user, moderator, admin
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    bio = Column(Text, nullable=True)  # Weak user info exposure
    
    files = relationship("File", back_populates="owner")
    comments = relationship("Comment", back_populates="author")
    sessions = relationship("Session", back_populates="user")
    api_tokens = relationship("APIToken", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")

class Session(Base):
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    session_token = Column(String, unique=True, index=True)  # Weak session tokens
    ip_address = Column(String)
    user_agent = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)  # Sessions can expire
    is_active = Column(Boolean, default=True)
    
    user = relationship("User", back_populates="sessions")

class APIToken(Base):
    __tablename__ = "api_tokens"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    token = Column(String, unique=True, index=True)  # Weak token generation
    name = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    permissions = Column(Text, default="read,write")  # Weak permission model
    
    user = relationship("User", back_populates="api_tokens")

class File(Base):
    __tablename__ = "files"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True)
    filepath = Column(String)
    is_public = Column(Boolean, default=True)
    owner_id = Column(Integer, ForeignKey("users.id"), index=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow, index=True)
    description = Column(Text, nullable=True)
    file_size = Column(Integer, default=0)
    file_type = Column(String, nullable=True)
    version = Column(Integer, default=1)
    content_hash = Column(String, nullable=True)  # Weak hash (MD5)
    download_count = Column(Integer, default=0)
    is_deleted = Column(Boolean, default=False)  # Soft delete
    
    owner = relationship("User", back_populates="files")
    comments = relationship("Comment", back_populates="file")
    shares = relationship("FileShare", back_populates="file")
    versions = relationship("FileVersion", back_populates="file")

class FileVersion(Base):
    __tablename__ = "file_versions"
    
    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("files.id"), index=True)
    version_number = Column(Integer)
    filepath = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(Integer, ForeignKey("users.id"))
    
    file = relationship("File", back_populates="versions")

class FileShare(Base):
    __tablename__ = "file_shares"
    
    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("files.id"), index=True)
    shared_with_user_id = Column(Integer, ForeignKey("users.id"))
    permission = Column(String, default="read")  # read, write, admin
    share_token = Column(String, unique=True, index=True)  # Weak share tokens
    shared_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    
    file = relationship("File", back_populates="shares")

class Comment(Base):
    __tablename__ = "comments"
    
    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text)
    file_id = Column(Integer, ForeignKey("files.id"), index=True)
    author_id = Column(Integer, ForeignKey("users.id"), index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    edited_at = Column(DateTime, nullable=True)
    is_deleted = Column(Boolean, default=False)
    reply_to = Column(Integer, ForeignKey("comments.id"), nullable=True)  # Nested comments
    
    file = relationship("File", back_populates="comments")
    author = relationship("User", back_populates="comments")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    action = Column(String, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    details = Column(Text, nullable=True)
    severity = Column(String, default="INFO", index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    ip_address = Column(String, nullable=True)
    endpoint = Column(String, nullable=True)
    
    user = relationship("User", back_populates="audit_logs")
