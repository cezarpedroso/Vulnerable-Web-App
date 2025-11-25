import os
import hashlib
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.models.models import User, File, Comment, Base

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/vulnapp")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def hash_password(password: str) -> str:
    return hashlib.md5(password.encode()).hexdigest()

def seed_database():
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        existing_admin = db.query(User).filter(User.username == "admin").first()
        if existing_admin:
            print("Admin user already exists")
            return
        
        admin_user = User(
            username="admin",
            password=hash_password("admin123"),
            email="admin@vulnapp.com",
            is_admin=True
        )
        
        regular_user = User(
            username="testuser",
            password=hash_password("password"),
            email="test@vulnapp.com",
            is_admin=False
        )
        
        db.add(admin_user)
        db.add(regular_user)
        db.commit()
        
        print("✓ Database seeded successfully!")
        print("Admin credentials: admin / admin123")
        print("Test user credentials: testuser / password")
        
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
