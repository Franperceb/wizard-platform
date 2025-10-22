from fastapi import FastAPI, APIRouter
import threading

# Import settings, DB Base (for potential future migrations), logger, redis
from .config import settings
from .database import engine, Base # Base might be needed if using Alembic later
from .logger import logger
from .redis_client import redis_client # Assuming redis_client setup similar to previous project

# Import the API router we just created in the endpoints module
from .api.v1.endpoints import analysis

# Create the main FastAPI app instance
app = FastAPI(
    title="Wizard Platform Orchestrator",
    description="API for managing the Wizard Platform agents and workflows.",
    version="1.0.0" # Phase 1 initial version
)

# --- Include API Routers ---
# Create a main router for version 1 of our API
api_v1_router = APIRouter(prefix="/api/v1")

# Include the analysis endpoint router within the v1 router
# Add tags=["Analysis"] to group these endpoints nicely in the auto-generated API docs (e.g., at /docs)
api_v1_router.include_router(analysis.router, tags=["Analysis"])

# Include the version 1 router in the main FastAPI application
app.include_router(api_v1_router)


# --- Background Listener (Placeholder for now) ---
# This function will run in a separate thread. In later phases,
# it will listen to a Redis queue/channel for completion reports from agents.
def orchestrator_listener():
    """Background task to listen for agent reports."""
    if not redis_client:
        logger.error("Orchestrator listener cannot start: Redis not connected.")
        return
    logger.info("Orchestrator background listener started (placeholder)...")
    # In future phases, add logic here to:
    # 1. Subscribe to a Redis channel/queue (e.g., 'completion_reports').
    # 2. Process incoming messages (JSON reports from agents).
    # 3. Update the job status in the PostgreSQL database using CRUD functions.
    # 4. Potentially dispatch the next task in a workflow.
    # For Phase 1, it just needs to exist.
    pass # Placeholder loop/logic will go here

@app.on_event("startup")
def startup_event():
    """Actions to perform when the FastAPI application starts."""
    logger.info("Application starting up...")
    # Optional: You might uncomment this during initial development to ensure tables exist,
    # but using Alembic migrations is the standard practice for production.
    # try:
    #     Base.metadata.create_all(bind=engine)
    #     logger.info("Database tables checked/created.")
    # except Exception as e:
    #     logger.error(f"Error creating database tables: {e}")

    # Start background tasks
    logger.info("Starting background listener thread...")
    thread = threading.Thread(target=orchestrator_listener, daemon=True)
    thread.start()

@app.on_event("shutdown")
def shutdown_event():
    """Actions to perform when the FastAPI application shuts down."""
    logger.info("Application shutting down...")
    # Add any cleanup logic if needed (e.g., closing connections gracefully)

@app.get("/")
def read_root():
    """Root endpoint for basic health check."""
    return {"message": "Wizard Platform Orchestrator is running."}

