import json
import os
import time
import requests # To communicate with the Orchestrator API
import traceback # For detailed error logging

# Import necessary components from our application
from redis_client import redis_client
from config import settings
from logger import logger # Use our structured logger
from security import decrypt_token
from tools.git_tool import clone_repository, cleanup_clone
from tools.storage_tool import upload_report_to_storage
from llm_client import call_llm

# --- Configuration ---
AGENT_NAME = "RepoAnalyzerAgent"
LISTEN_QUEUE = "repo_analyzer_tasks" # The Redis list queue to pull tasks from
ORCHESTRATOR_API_BASE_URL = "http://backend:8000/api/v1" # How the agent reaches the orchestrator

def get_job_details(job_uid: str) -> dict | None:
    """Fetches job details (including token) from the orchestrator API."""
    try:
        url = f"{ORCHESTRATOR_API_BASE_URL}/analyze/{job_uid}/status" # Re-use status endpoint for simplicity
        response = requests.get(url, timeout=10) # Added timeout
        response.raise_for_status() # Raise exception for bad status codes (4xx or 5xx)
        job_data = response.json()
        
        # We need the orchestrator to provide the encrypted token via an internal API or modify the status endpoint
        # For now, let's assume the status endpoint could be enhanced or we add a new internal one.
        # Placeholder: Fetch encrypted token directly (Requires Orchestrator enhancement)
        # encrypted_token = fetch_encrypted_token_from_orchestrator(job_uid) 
        # For MVP - Fetching full job details including token (requires modification in crud/api)
        # Let's assume crud.get_analysis_job_by_uid adds encrypted_token to its response or we add a new crud function
        # For simplicity in this step, we'll try fetching it directly from DB via orchestrator (needs API endpoint)
        
        # --- TEMPORARY WORKAROUND for MVP ---
        # Fetching token requires a dedicated secure endpoint on orchestrator
        # For now, we'll skip token decryption and assume public repos
        logger.info(f"Fetched job details for {job_uid} (Token handling omitted for MVP)")
        # Ideally, response would include repo_url and encrypted_token
        # job_data['repo_url'] = response.json().get('repo_url') 
        # job_data['encrypted_token'] = fetch_encrypted_token_from_orchestrator(job_uid) # Needs orchestrator endpoint
        
        # Manually adding repo_url for now based on assumption it's in status response (needs confirmation)
        if 'repo_url' not in job_data:
             logger.warning(f"Repo URL not found in status response for job {job_uid}. Cannot proceed.")
             return None # Or fetch separately

        return job_data

    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to fetch job details for {job_uid} from orchestrator: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error fetching job details for {job_uid}: {e}")
        return None

def update_job_status_via_api(job_uid: str, status: str, report_url: str | None = None, error: str | None = None):
    """Reports status updates back to the orchestrator API."""
    try:
        # TODO: Implement this API endpoint on the orchestrator side
        url = f"{ORCHESTRATOR_API_BASE_URL}/jobs/{job_uid}/update" # Example endpoint
        payload = {"status": status}
        if report_url:
            payload["analysis_report_url"] = report_url
        if error:
            payload["error_message"] = error
            
        # response = requests.patch(url, json=payload, timeout=10) # Use PATCH for updates
        # response.raise_for_status()
        logger.info(f"Successfully reported status '{status}' for job {job_uid} (API call simulated)")
        # Replace simulation with actual API call once endpoint exists
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to report status for job {job_uid} to orchestrator: {e}")
    except Exception as e:
        logger.error(f"Unexpected error reporting status for {job_uid}: {e}")


def perform_analysis(clone_path: str) -> str:
    """Performs a basic analysis of the cloned repository."""
    logger.info(f"Performing basic analysis on repository at {clone_path}")
    analysis_results = []
    try:
        # 1. List files/directories in the root
        root_contents = os.listdir(clone_path)
        analysis_results.append(f"Root contents: {', '.join(root_contents)}")

        # 2. Check for common configuration files
        common_files = ["Dockerfile", "docker-compose.yml", "requirements.txt", "package.json", "go.mod", "pom.xml", ".gitignore"]
        found_files = [f for f in common_files if f in root_contents]
        if found_files:
            analysis_results.append(f"Found common config files: {', '.join(found_files)}")
        else:
            analysis_results.append("No common config files (Dockerfile, requirements.txt, etc.) found in root.")
            
        # 3. Check for CI/CD pipelines
        github_workflow_path = os.path.join(clone_path, ".github", "workflows")
        gitlab_ci_path = os.path.join(clone_path, ".gitlab-ci.yml")
        if os.path.exists(github_workflow_path) and os.listdir(github_workflow_path):
             analysis_results.append("Found GitHub Actions workflows.")
        elif os.path.exists(gitlab_ci_path):
             analysis_results.append("Found GitLab CI configuration.")
        else:
            analysis_results.append("No common CI/CD configurations (.github/workflows, .gitlab-ci.yml) found.")

        # Add more checks here (e.g., detect language, framework)

        analysis_summary = "\n".join(analysis_results)
        logger.info("Basic analysis complete.")
        return analysis_summary

    except Exception as e:
        logger.error(f"Error during basic analysis: {e}")
        return f"Error during analysis: {e}"


def generate_llm_report(analysis_summary: str, repo_url: str) -> str:
    """Uses LLM to generate a Markdown report based on the analysis."""
    logger.info("Generating LLM report based on analysis...")
    
    prompt = (
        f"You are an expert software architect reviewing a repository.\n"
        f"Repository URL: {repo_url}\n\n"
        f"A basic file analysis found the following:\n{analysis_summary}\n\n"
        f"Based on this limited information, generate a brief Markdown report summarizing the findings. "
        f"Suggest potential next steps, such as adding a Dockerfile if missing, implementing CI/CD, or adding observability. "
        f"Keep the report concise (2-3 paragraphs)."
    )
    
    llm_response = call_llm(prompt)
    
    if llm_response["success"]:
        logger.info("LLM report generated successfully.")
        return llm_response["response"]
    else:
        logger.error(f"LLM report generation failed: {llm_response['error']}")
        return f"# Analysis Report Generation Failed\n\nLLM Error: {llm_response['error']}"


def process_job(job_uid: str, repo_url: str):
    """Main processing logic for a single analysis job."""
    logger.info(f"Processing job {job_uid} for repository: {repo_url}")
    clone_path = None
    decrypted_token = None
    
    try:
        # Update status to running (via API ideally)
        update_job_status_via_api(job_uid, "running") # Assumes orchestrator endpoint exists
        
        # --- TODO: Fetch encrypted token from Orchestrator API ---
        # job_details = get_job_details(job_uid) # Assumes this returns encrypted token
        # if job_details and job_details.get('encrypted_token'):
        #     encrypted_token_bytes = bytes.fromhex(job_details['encrypted_token']) # Assuming hex format if fetched via JSON
        #     decrypted_token = decrypt_token(encrypted_token_bytes)
        #     if not decrypted_token:
        #         raise ValueError("Failed to decrypt token.")
        
        # Clone repository (passing decrypted token if available)
        clone_result = clone_repository(repo_url, job_uid, token=decrypted_token) # Pass token here
        if not clone_result["success"]:
            raise RuntimeError(f"Git clone failed: {clone_result['error']}")
        clone_path = clone_result["output"]
        
        # Perform basic analysis
        analysis_summary = perform_analysis(clone_path)
        
        # Generate report using LLM
        report_content = generate_llm_report(analysis_summary, repo_url)
        
        # Upload report to MinIO/S3
        upload_result = upload_report_to_storage(job_uid, report_content)
        if not upload_result["success"]:
            raise RuntimeError(f"Report upload failed: {upload_result['error']}")
        report_url = upload_result["output"]
        
        # Update status to analysis_complete with report URL (via API ideally)
        update_job_status_via_api(job_uid, "analysis_complete", report_url=report_url)
        
        logger.info(f"✅ Successfully completed job {job_uid}.")

    except Exception as e:
        logger.error(f"❌ Job {job_uid} failed: {e}")
        logger.error(traceback.format_exc()) # Log detailed traceback
        # Update status to failed with error message (via API ideally)
        update_job_status_via_api(job_uid, "failed", error=str(e))

    finally:
        # Always attempt to clean up the cloned repository
        if clone_path:
            cleanup_clone(job_uid)

def main_loop():
    """Main loop for the agent worker."""
    logger.info(f"🚀 {AGENT_NAME} worker started. Listening to queue '{LISTEN_QUEUE}'.")
    if not redis_client:
        logger.error("Redis client not available. Worker cannot start.")
        return

    while True:
        try:
            # BRPOP blocks until an item is available in the queue (or timeout)
            # Use a timeout (e.g., 60 seconds) to allow graceful shutdown checks
            result = redis_client.brpop(LISTEN_QUEUE, timeout=60)
            
            if result:
                _, task_data = result # Unpack the (queue_name, item) tuple
                logger.info(f"📩 Pulled task from '{LISTEN_QUEUE}': {task_data}")
                
                task = json.loads(task_data)
                job_uid = task.get("job_uid")
                repo_url = task.get("repo_url")

                if job_uid and repo_url:
                    process_job(job_uid, repo_url)
                else:
                    logger.error(f"Invalid task format received: {task_data}")
            else:
                # Timeout occurred, no task received. Loop continues.
                # logger.debug("No task received, continuing to listen...") # Optional debug log
                pass

        except redis.exceptions.ConnectionError as e:
            logger.error(f"Redis connection error: {e}. Retrying in 10 seconds...")
            time.sleep(10)
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding task JSON from queue: {e}. Skipping task.")
        except KeyboardInterrupt:
            logger.info("SIGINT received, shutting down worker.")
            break
        except Exception as e:
            logger.error(f"An unexpected error occurred in the main loop: {e}")
            logger.error(traceback.format_exc())
            time.sleep(5) # Avoid rapid-fire errors

if __name__ == "__main__":
    main_loop()
