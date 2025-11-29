# Vulnerable File Sharing Platform

## Overview

This is an **intentionally vulnerable** web application designed for penetration testing practice and cybersecurity education. The platform implements a file sharing system with user authentication, file uploads/downloads, comments, and admin functionality. **This application contains deliberate OWASP Top 10 vulnerabilities and should NEVER be deployed in production.**

The application serves as a hands-on learning environment for web application security testing, allowing students to identify and exploit common vulnerabilities, then practice secure coding by fixing them.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Framework
- **Technology**: Python with FastAPI
- **Rationale**: FastAPI provides a modern, fast web framework with automatic API documentation and type checking
- **Structure**: Modular API design with separate routers for authentication, files, comments, admin, and search functionality

### Database Layer
- **Technology**: PostgreSQL with SQLAlchemy ORM (SQLite fallback for development)
- **Rationale**: PostgreSQL provides robust relational database capabilities; SQLAlchemy offers ORM abstraction for database operations
- **Models**: Eight core entities - Users, Sessions, APITokens, Files, FileVersions, FileShares, Comments, and AuditLogs
- **Connection**: Direct raw SQL execution capability is exposed in search functionality (intentionally vulnerable)
- **Audit Trail**: AuditLog table tracks all security-relevant actions with IP address and endpoint tracking

### Authentication System
- **Mechanism**: JWT (JSON Web Tokens) with MD5 password hashing + Session tokens
- **Design Decisions**: 
  - Hardcoded secret keys for JWT signing (`super_secret_key_12345`)
  - Weak MD5 hashing algorithm for passwords (intentionally insecure)
  - Token verification disabled (`verify_signature=False`)
  - Support for "none" algorithm (critical vulnerability)
  - Weak session token generation
  - API token system with predictable tokens
  - No token expiration implemented
- **Cons**: Entirely insecure by design for educational demonstration

### Frontend Architecture
- **Technology**: Server-side rendered HTML with Jinja2 templates + Bootstrap 5
- **JavaScript**: Vanilla JavaScript for API interactions
- **Client-side Storage**: LocalStorage for JWT tokens and user data
- **Design Pattern**: Traditional MVC with templates rendered by FastAPI
- **Rationale**: Simple architecture that exposes common web vulnerabilities (XSS, CSRF, etc.)

### File Upload System
- **Storage**: Local filesystem in `uploads/` directory
- **Security**: No file type validation, no size limits, no sanitization (intentionally vulnerable)
- **Access Control**: Public/private flag on files, but enforcement is weak
- **Features**: File versioning, sharing, and download tracking
- **Rationale**: Demonstrates unrestricted file upload vulnerabilities

### API Design
- **Pattern**: RESTful endpoints organized by feature domain
- **Endpoints**:
  - `/api/auth/*` - Registration, login, API tokens, user info
  - `/api/files/*` - Upload, download, delete, share, version history
  - `/api/comments/*` - CRUD operations for file comments
  - `/api/admin/*` - User management, privilege escalation, audit logs
  - `/api/search/*` - File search with SQL injection vulnerability
- **Authorization**: Header-based Bearer token (weakly implemented)

### Security Vulnerabilities (Intentional)

**Authentication & Authorization**:
- Broken JWT implementation (accepts "none" algorithm)
- Hardcoded secrets exposed in client-side code
- MD5 password hashing (cryptographically broken)
- No authorization checks on admin endpoints
- Insecure direct object references (IDOR)
- Weak session token generation
- API token enumeration
- User information disclosure

**Server-Side Vulnerabilities**:
- CORS misconfiguration (allows all origins with credentials)
- SSRF via fetch-from-url endpoint (no URL validation)
- Rate limiting bypass on forgot-password endpoint

**Injection Flaws**:
- SQL injection in search endpoint (raw string concatenation)
- ORDER BY injection in advanced search
- XSS vulnerabilities in comment rendering
- Path traversal in file download endpoint

**Data Exposure**:
- Sensitive credentials in client-side JavaScript
- User enumeration via error messages (reveals username existence)
- Audit logs accessible without authentication
- File metadata exposure (owner_id, content hash)
- No HTTPS enforcement
- Database credentials in environment variables

**Business Logic Flaws**:
- Privilege escalation without authorization
- File sharing without proper validation
- Weak file permissions system
- Soft-delete bypass opportunities

## Code Organization

### Backend Structure
- **`backend/api/`** - API routers (auth, files, comments, admin, search)
- **`backend/utils/auth_utils.py`** - Centralized authentication helper (get_current_user)
- **`backend/utils/logging.py`** - Security event logging functions and audit trail
- **`backend/models/models.py`** - SQLAlchemy ORM models (User, Session, APIToken, File, FileVersion, FileShare, Comment, AuditLog)
- **`backend/database/config.py`** - Database connection and configuration with SQLite fallback

### Key Features
1. **Data Models**:
   - User roles system (user, moderator, admin)
   - Session management with tokens
   - API token generation for per-application access
   - File versioning and sharing capabilities
   - Comprehensive audit logging with IP and endpoint tracking

2. **Realistic Vulnerabilities**:
   - Session token management (weak generation)
   - API token enumeration and exposure
   - User enumeration via registration/login endpoints
   - Information disclosure in error messages
   - ORDER BY injection in advanced search
   - Hash-based file enumeration
   - Hidden admin panel (requires discovery)

3. **IDOR Vulnerabilities**:
   - User file listing endpoint
   - Admin file deletion without proper checks
   - File sharing without validation
   - File version history without authorization

4. **Business Logic Weaknesses**:
   - Privilege escalation endpoints (no authorization)
   - File download tracking/analytics
   - Admin user enumeration endpoints
   - Weak file permissions system
   - Client-side authorization bypass

## External Dependencies

### Python Packages
- **FastAPI**: Web framework for building APIs
- **SQLAlchemy**: ORM for database operations
- **PyJWT**: JWT token encoding/decoding
- **python-multipart**: File upload handling
- **psycopg2**: PostgreSQL database adapter
- **Jinja2**: Template engine for HTML rendering

### Frontend Libraries
- **Bootstrap 5**: CSS framework (CDN)
- **Bootstrap JavaScript Bundle**: UI components (CDN)

### Database
- **Primary**: PostgreSQL (Neon-backed on Replit)
- **Fallback**: SQLite for local development
- **Connection**: Via SQLAlchemy engine using `DATABASE_URL` environment variable

### File System
- **Upload Directory**: `uploads/` - Local filesystem storage for uploaded files
- **Static Assets**: `static/` - CSS and JavaScript files
- **Templates**: `templates/` - Jinja2 HTML templates

### Environment Variables
- `DATABASE_URL`: PostgreSQL connection string (falls back to SQLite if not set)

### Hardcoded Secrets (Intentional Vulnerabilities)
- JWT Secret Key: `super_secret_key_12345`
- API Key: `hardcoded_api_key_abc123`
- Default Admin: `admin` / `admin123`
- Default Test User: `testuser` / `password`
