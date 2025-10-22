from sqlalchemy import Column, Integer, String, DateTime, Enum, LargeBinary, Text
from sqlalchemy.sql import func
import enum

# Import the Base class from our database setup
from .database import Base

# Define the Enum for job status directly in Python, matching the SQL ENUM
class JobStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    analysis_complete = "analysis_complete"
    enhancement_running = "enhancement_running"
    validation_running = "validation_running"
    completed = "completed"
    failed = "failed"

class AnalysisJob(Base):
    """
    SQLAlchemy ORM model representing the 'analysis_jobs' table.
    """
    __tablename__ = "analysis_jobs"

    id = Column(Integer, primary_key=True, index=True) # Auto-incrementing primary key
    job_uid = Column(String(36), unique=True, nullable=False, index=True) # UUID for external reference
    
    # Use the Python Enum, SQLAlchemy handles the mapping to the SQL ENUM type
    status = Column(Enum(JobStatus), nullable=False, default=JobStatus.pending, index=True)
    
    repo_url = Column(String(2048), nullable=False)
    
    # Use LargeBinary to store the encrypted token bytes
    encrypted_github_token = Column(LargeBinary, nullable=True) # Allow null if token not needed or provided later
    
    analysis_report_url = Column(String(2048), nullable=True) # URL in MinIO/S3
    error_message = Column(Text, nullable=True) # Store error details

    # Automatically set creation timestamp using database function
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Automatically set update timestamp using database function/trigger
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<AnalysisJob(id={self.id}, job_uid='{self.job_uid}', status='{self.status}')>"
