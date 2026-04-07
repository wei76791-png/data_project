import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

# Load .env from project root (one level up from backend/)
_env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(_env_path)

DB_HOST     = os.getenv("DB_HOST", "localhost")
DB_PORT     = os.getenv("DB_PORT", "3306")
DB_NAME     = os.getenv("DB_NAME", "vocabulary_db")
DB_USER     = os.getenv("DB_USER", "vocab_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "VocabPass2026!")

# pymysql driver; charset=utf8mb4 for Chinese/Arabic/Japanese
DATABASE_URL = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,   # detects stale connections automatically
    pool_recycle=3600,    # recycle connections after 1 hour
    echo=False,           # set True to log SQL queries
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency - yields a DB session, ensures it is closed after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
