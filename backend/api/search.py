from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from backend.database.config import get_db
from backend.models.models import File as FileModel
from backend.utils.logging import log_sql_injection_attempt

router = APIRouter()

@router.get("/")
async def search_files(
    query: str = Query(...),
    user_id: int = Query(None),
    limit: int = Query(100),
    db: Session = Depends(get_db)
):
    """Search files - SQL INJECTION vulnerability"""
    
    # SQL Injection - vulnerable to malicious query parameter
    sql = f"SELECT id, filename, description, owner_id FROM files WHERE (filename LIKE '%{query}%' OR description LIKE '%{query}%') AND is_deleted = false"
    
    if user_id:
        sql += f" AND owner_id = {user_id}"  # Additional injection point
    
    sql += f" LIMIT {limit}"
    
    # Log potential SQL injection attempts
    if "'" in query or "--" in query or ";" in query or "union" in query.lower():
        log_sql_injection_attempt(db, None, query, "SEARCH_ENDPOINT")
    
    raw_connection = db.connection().connection
    cursor = raw_connection.cursor()
    
    try:
        cursor.execute(sql)
        rows = cursor.fetchall()
    except Exception as e:
        # Information disclosure - shows SQL error
        raw_connection.rollback()
        db.rollback()
        return {"error": str(e), "query_attempted": sql}
    finally:
        cursor.close()
    
    files = []
    for row in rows:
        files.append({
            "id": row[0],
            "filename": row[1],
            "description": row[2],
            "owner_id": row[3]  # Exposed
        })
    
    return {"results": files, "count": len(files)}

@router.get("/advanced")
async def advanced_search(
    filename: str = Query(None),
    owner: str = Query(None),
    sort_by: str = Query("uploaded_at"),
    order: str = Query("desc"),
    db: Session = Depends(get_db)
):
    """Advanced search with weak validation - ORDER BY injection"""
    
    # Weak validation - allows ORDER BY injection
    allowed_fields = ["id", "filename", "uploaded_at", "owner_id"]
    if sort_by not in allowed_fields:
        sort_by = "uploaded_at"
    
    # But order parameter has no validation - can inject
    sql = f"SELECT id, filename, description, owner_id FROM files WHERE is_deleted = false"
    
    if filename:
        sql += f" AND filename LIKE '%{filename}%'"
    
    if owner:
        sql += f" AND owner_id = {owner}"
    
    # ORDER BY injection vulnerability
    sql += f" ORDER BY {sort_by} {order}"
    
    raw_connection = db.connection().connection
    cursor = raw_connection.cursor()
    
    try:
        cursor.execute(sql)
        rows = cursor.fetchall()
    except Exception as e:
        return {"error": str(e)}
    finally:
        cursor.close()
    
    return {
        "results": [
            {"id": r[0], "filename": r[1], "description": r[2], "owner_id": r[3]}
            for r in rows
        ]
    }

@router.get("/by-hash")
async def search_by_hash(file_hash: str = Query(...), db: Session = Depends(get_db)):
    """Search files by content hash - information disclosure"""
    
    # No validation - allows finding duplicate files
    files = db.query(FileModel).filter(
        FileModel.content_hash == file_hash,
        FileModel.is_deleted == False
    ).all()
    
    return {
        "hash": file_hash,
        "matching_files": [
            {
                "id": f.id,
                "filename": f.filename,
                "owner_id": f.owner_id,  # Exposed
                "is_public": f.is_public
            }
            for f in files
        ]
    }
