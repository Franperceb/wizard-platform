from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings # Import our settings

# Create the SQLAlchemy engine using the database URL from settings
engine = create_engine(settings.SQLALCHEMY_DATABASE_URL)

# Create a configured "Session" class
# autocommit=False and autoflush=False are standard defaults for web applications
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create a Base class for our ORM models (declarative base)
Base = declarative_base()

# --- Dependency for FastAPI ---
def get_db():
    """
    FastAPI dependency that provides a database session per request.
    Ensures the session is closed after the request is finished.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
