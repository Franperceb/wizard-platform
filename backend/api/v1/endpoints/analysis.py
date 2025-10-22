import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

# Import CRUD functions, schemas, database dependency, models, and Redis client
from .... import crud, schemas, models
from ....database import get_db
from ....redis_client import redis_client # Assuming redis_client setup similar to previous project

# Create the API router for these endpoints
router = APIRouter()

# --- Endpoint 1: Start a New Analysis Job ---
@router.post("/analyze", response_model=schemas.JobStatusResponse, status_code=status.HTTP_202_ACCEPTED)
def create_new_analysis_job(
    job_in: schemas.AnalysisJobCreate, # Request body validated by Pydantic
    db: Session = Depends(get_db)      # Database session dependency
):
    """
    Accepts a repository URL and optional GitHub token.
    Creates a new analysis job record in the database, encrypts the token,
    queues a task for the repo-analyzer-agent, and returns the initial job status.
    """
    # Use CRUD function to create the job (handles encryption)
    db_job = crud.create_analysis_job(
        db=db, 
        repo_url=str(job_in.repo_url), # Ensure URL is passed as string
        github_token=job_in.github_token
    )

    if db_job is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="Failed to create analysis job record in database."
        )

    # Prepare task payload for the agent
    task_payload = {
        "job_uid": str(db_job.job_uid), # Pass the unique job ID
        "repo_url": str(db_job.repo_url) 
        # Token is NOT sent here; agent will fetch it securely if needed
    }
    
    # Define the Redis queue for this agent type
    queue_name = "repo_analyzer_tasks" 
    
    # Push the task to the Redis queue (using LPUSH for simple list queue)
    try:
        if not redis_client:
             raise ConnectionError("Redis client not available")
        redis_client.lpush(queue_name, json.dumps(task_payload))
        print(f"✅ Queued task for job {db_job.job_uid} in '{queue_name}'")
    except Exception as e:
        # If queuing fails, we should ideally mark the DB job as failed
        crud.update_job_error(db, str(db_job.job_uid), f"Failed to queue task: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"Failed to queue analysis task: {e}"
        )

    # Return the initial status response using the JobStatusResponse schema
    return schemas.JobStatusResponse(
        job_uid=db_job.job_uid,
        status=db_job.status,
        updated_at=db_job.updated_at
    )

# --- Endpoint 2: Get Job Status ---
@router.get("/analyze/{job_uid}/status", response_model=schemas.JobStatusResponse)
def get_job_status(
    job_uid: uuid.UUID,           # Path parameter validated as UUID
    db: Session = Depends(get_db) # Database session dependency
):
    """
    Retrieves the current status and results (if available) for a given analysis job UID.
    Used by the frontend for polling.
    """
    db_job = crud.get_analysis_job_by_uid(db, str(job_uid))

    if db_job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"Analysis job with UID {job_uid} not found."
        )

    # Return the status response using the JobStatusResponse schema
    return schemas.JobStatusResponse(
        job_uid=db_job.job_uid,
        status=db_job.status,
        analysis_report_url=db_job.analysis_report_url if db_job.status == models.JobStatus.completed else None,
        error_message=db_job.error_message if db_job.status == models.JobStatus.failed else None,
        updated_at=db_job.updated_at
    )
