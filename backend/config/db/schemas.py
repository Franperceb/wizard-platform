from pydantic import BaseModel, Field, HttpUrl
from typing import Optional
import datetime
import uuid

# Import the JobStatus enum from our models to reuse it
from .models import JobStatus

# --- Base Model for common fields ---
class AnalysisJobBase(BaseModel):
    repo_url: HttpUrl # Pydantic automatically validates this is a valid URL

# --- Schema for creating a new job (API Input) ---
class AnalysisJobCreate(AnalysisJobBase):
    # The GitHub token is optional when creating the job
    github_token: Optional[str] = Field(None, description="User's GitHub token (will be encrypted)")

# --- Schema for representing a job in API responses (API Output) ---
class AnalysisJob(AnalysisJobBase):
    id: int                     # Database primary key
    job_uid: uuid.UUID          # Unique identifier for external use
    status: JobStatus           # Current status from the enum
    analysis_report_url: Optional[HttpUrl] = None # URL to the report in MinIO/S3
    error_message: Optional[str] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    # Pydantic configuration to allow creating this model from an ORM object
    model_config = {
        "from_attributes": True # Formerly orm_mode = True
    }

# --- Schema for the status polling endpoint response ---
class JobStatusResponse(BaseModel):
    job_uid: uuid.UUID
    status: JobStatus
    # Only include the report URL if the job is completed successfully
    analysis_report_url: Optional[HttpUrl] = Field(None, description="URL to the report (available when status is 'completed')")
    error_message: Optional[str] = Field(None, description="Error details (available when status is 'failed')")
    updated_at: datetime.datetime
