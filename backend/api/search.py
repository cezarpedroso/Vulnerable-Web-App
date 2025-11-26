from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.database.config import get_db

router = APIRouter()

@router.get("/")
async def search_files(query: str, db: Session = Depends(get_db)):
    sql = f"SELECT id, filename, description, owner_id FROM files WHERE filename LIKE '%{query}%' OR description LIKE '%{query}%'"
    
    raw_connection = db.connection().connection
    cursor = raw_connection.cursor()
    
    try:
        cursor.execute(sql)
        rows = cursor.fetchall()
    except Exception as e:
        raw_connection.rollback()
        db.rollback()
        raise e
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
    
    return files
