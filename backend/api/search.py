from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.database.config import get_db

router = APIRouter()

@router.get("/")
async def search_files(query: str, db: Session = Depends(get_db)):
    sql = f"SELECT id, filename, description, owner_id FROM files WHERE filename LIKE '%{query}%' OR description LIKE '%{query}%'"
    
    result = db.execute(sql)
    rows = result.fetchall()
    
    files = []
    for row in rows:
        files.append({
            "id": row[0],
            "filename": row[1],
            "description": row[2],
            "owner_id": row[3]
        })
    
    return files
