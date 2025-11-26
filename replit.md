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
- **Technology**: PostgreSQL with SQLAlchemy ORM
- **Rationale**: PostgreSQL provides robust relational database capabilities; SQLAlchemy offers ORM abstraction for database operations
- **Models**: Four core entities - Users, Files, Comments, and AuditLogs with foreign key relationships
- **Connection**: Direct raw SQL execution capability is exposed in search functionality (intentionally vulnerable)
- **Audit Trail**: AuditLog table tracks all security-relevant actions (logins, file access, admin actions, SQL injection attempts)

### Authentication System
- **Mechanism**: JWT (JSON Web Tokens) with MD5 password hashing
- **Design Decisions**: 
  - Hardcoded secret keys for JWT signing (`super_secret_key_12345`)
  - Weak MD5 hashing algorithm for passwords (intentionally insecure)
  - Token verification disabled (`verify_signature=False`)
  - Support for "none" algorithm (critical vulnerability)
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
- **Rationale**: Demonstrates unrestricted file upload vulnerabilities

### API Design
- **Pattern**: RESTful endpoints organized by feature domain
- **Endpoints**:
  - `/api/auth/*` - Registration, login
  - `/api/files/*` - Upload, download, delete
  - `/api/comments/*` - CRUD operations for file comments
  - `/api/admin/*` - User management, privilege escalation
  - `/api/search/*` - File search with SQL injection vulnerability
- **Authorization**: Header-based Bearer token (weakly implemented)

### Security Vulnerabilities (Intentional)

**Authentication & Authorization**:
- Broken JWT implementation (accepts "none" algorithm)
- Hardcoded secrets exposed in client-side code
- MD5 password hashing (cryptographically broken)
- No authorization checks on admin endpoints
- Insecure direct object references (IDOR)

**Injection Flaws**:
- SQL injection in search endpoint (raw string concatenation)
- XSS vulnerabilities in comment rendering
- Path traversal risks in file operations

**Data Exposure**:
- Sensitive credentials in client-side JavaScript
- User enumeration via error messages
- No HTTPS enforcement
- Database credentials in environment variables

## Code Organization

### Backend Structure
- **`backend/api/`** - API routers (auth, files, comments, admin, search)
- **`backend/utils/auth_utils.py`** - Centralized authentication helper (get_current_user)
- **`backend/utils/logging.py`** - Security event logging functions and audit trail
- **`backend/models/`** - SQLAlchemy ORM models (User, File, Comment, AuditLog)
- **`backend/database/`** - Database connection and configuration

### Recent Improvements (v1.1)
1. **Code Cleanup**: Extracted duplicate `get_current_user()` to `backend/utils/auth_utils.py`
2. **Logging System**: Added centralized logging with helper functions:
   - `log_login_attempt()` - Track authentication attempts
   - `log_file_access()` - Monitor file operations
   - `log_privilege_escalation()` - Alert on privilege changes
   - `log_sql_injection_attempt()` - Detect SQL injection attacks
   - `log_admin_access()` - Track admin endpoint usage
3. **Audit Trail**: New `AuditLog` table with action, user_id, details, severity, and timestamp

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
- **PostgreSQL**: Primary data store
- **Connection**: Via SQLAlchemy engine using `DATABASE_URL` environment variable
- **Default**: `postgresql://user:password@localhost/vulnapp`

### File System
- **Upload Directory**: `uploads/` - Local filesystem storage for uploaded files
- **Static Assets**: `static/` - CSS and JavaScript files
- **Templates**: `templates/` - Jinja2 HTML templates

### Environment Variables
- `DATABASE_URL`: PostgreSQL connection string (defaults to local development database)

### Hardcoded Secrets (Intentional Vulnerabilities)
- JWT Secret Key: `super_secret_key_12345`
- API Key: `hardcoded_api_key_abc123`
- Default Admin: `admin` / `admin123`
- Default Test User: `testuser` / `password`