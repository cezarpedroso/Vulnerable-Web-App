from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from backend.database.config import get_db
from backend.models.models import File as FileModel
from backend.utils.logging import log_sql_injection_attempt

router = APIRouter()

@router.get("/")
async def search_files(
    query: str = Query(...),
    user_id: Optional[int] = Query(None),
    limit: int = Query(100),
    db: Session = Depends(get_db)
):
    """Search files - SQL INJECTION vulnerability"""
    
    sql = f"SELECT id, filename, description, owner_id FROM files WHERE (filename LIKE '%{query}%' OR description LIKE '%{query}%') AND is_deleted = false"
    
    if user_id:
        sql += f" AND owner_id = {user_id}"
    
    sql += f" LIMIT {limit}"
    
    if "'" in query or "--" in query or ";" in query or "union" in query.lower():
        log_sql_injection_attempt(db, None, query, "SEARCH_ENDPOINT")
    
    raw_connection = db.connection().connection
    cursor = raw_connection.cursor()
    
    try:
        cursor.execute(sql)
        rows = cursor.fetchall()
    except Exception as e:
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
            "owner_id": row[3]
        })
    
    return {"results": files, "count": len(files)}

