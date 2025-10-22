import uuid
from sqlalchemy.orm import Session
from sqlalchemy import select, update

# Import our database model, status enum, and session getter
from . import models
from .models import JobStatus
from .database import get_db # Although typically used via dependency injection in API

# Import security functions for encryption/decryption
from .security import encrypt_token, decrypt_token

# --- CREATE Operations ---

def create_analysis_job(db: Session, repo_url: str, github_token: str | None = None) -> models.AnalysisJob | None:
    """
    Creates a new analysis job record in the database.
    Encrypts the GitHub token before storing.
    """
    job_uid = str(uuid.uuid4()) # Generate a unique ID for the job
    encrypted_token_bytes = None
    
    if github_token:
        encrypted_token_bytes = encrypt_token(github_token)
        if encrypted_token_bytes is None:
            print(f"❌ Failed to encrypt token for job creation.")
            # Decide on error handling: raise exception or return None? Returning None for now.
            return None 
            
    try:
        db_job = models.AnalysisJob(
            job_uid=job_uid,
            repo_url=repo_url,
            encrypted_github_token=encrypted_token_bytes,
            status=JobStatus.pending # Initial status
        )
        db.add(db_job)
        db.commit()
        db.refresh(db_job) # Refresh to get ID, created_at, etc. from DB
        print(f"✅ Created AnalysisJob with job_uid: {job_uid}")
        return db_job
    except Exception as e:
        print(f"❌ Error creating AnalysisJob in DB: {e}")
        db.rollback() # Rollback transaction on error
        return None

# --- READ Operations ---

def get_analysis_job_by_uid(db: Session, job_uid: str) -> models.AnalysisJob | None:
    """Retrieves an analysis job by its unique job_uid."""
    try:
        stmt = select(models.AnalysisJob).where(models.AnalysisJob.job_uid == job_uid)
        result = db.execute(stmt).scalar_one_or_none()
        return result
    except Exception as e:
        print(f"❌ Error retrieving AnalysisJob {job_uid}: {e}")
        return None

def get_decrypted_token_for_job(db: Session, job_uid: str) -> str | None:
    """Retrieves a job and returns its decrypted GitHub token."""
    db_job = get_analysis_job_by_uid(db, job_uid)
    if db_job and db_job.encrypted_github_token:
        decrypted_token = decrypt_token(db_job.encrypted_github_token)
        if decrypted_token is None:
            print(f"❌ Failed to decrypt token for job {job_uid}")
            return None
        return decrypted_token
    elif db_job:
        print(f"ℹ️ Job {job_uid} exists but has no associated token.")
        return None # Job exists but no token
    else:
        return None # Job not found

# --- UPDATE Operations ---

def update_job_status(db: Session, job_uid: str, status: JobStatus) -> models.AnalysisJob | None:
    """Updates the status of an existing analysis job."""
    try:
        stmt = (
            update(models.AnalysisJob)
            .where(models.AnalysisJob.job_uid == job_uid)
            .values(status=status)
            .returning(models.AnalysisJob) # Return the updated row
        )
        result = db.execute(stmt).scalar_one_or_none()
        if result:
            db.commit()
            print(f"✅ Updated status for job {job_uid} to '{status.value}'")
            return result
        else:
            print(f"⚠️ Job {job_uid} not found for status update.")
            return None
    except Exception as e:
        print(f"❌ Error updating status for job {job_uid}: {e}")
        db.rollback()
        return None

def update_job_report_url(db: Session, job_uid: str, report_url: str) -> models.AnalysisJob | None:
    """Updates the job record with the URL of the generated report."""
    try:
        stmt = (
            update(models.AnalysisJob)
            .where(models.AnalysisJob.job_uid == job_uid)
            .values(analysis_report_url=report_url)
            .returning(models.AnalysisJob)
        )
        result = db.execute(stmt).scalar_one_or_none()
        if result:
            db.commit()
            print(f"✅ Updated report URL for job {job_uid}")
            return result
        else:
            print(f"⚠️ Job {job_uid} not found for report URL update.")
            return None
    except Exception as e:
        print(f"❌ Error updating report URL for job {job_uid}: {e}")
        db.rollback()
        return None
        
def update_job_error(db: Session, job_uid: str, error_message: str) -> models.AnalysisJob | None:
    """Updates the job status to 'failed' and records an error message."""
    try:
        stmt = (
            update(models.AnalysisJob)
            .where(models.AnalysisJob.job_uid == job_uid)
            .values(status=JobStatus.failed, error_message=error_message)
            .returning(models.AnalysisJob)
        )
        result = db.execute(stmt).scalar_one_or_none()
        if result:
            db.commit()
            print(f"❌ Recorded error for job {job_uid}: {error_message}")
            return result
        else:
            print(f"⚠️ Job {job_uid} not found for error update.")
            return None
    except Exception as e:
        print(f"❌ Error updating error message for job {job_uid}: {e}")
        db.rollback()
        return None

# --- DELETE Operations ---
# (Not typically needed for job tracking, but could be added if required)
# def delete_analysis_job(db: Session, job_uid: str): ...
