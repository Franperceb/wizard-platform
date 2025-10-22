import subprocess
import os
import shutil

# Define a base directory where repositories will be cloned temporarily
CLONE_BASE_DIR = "/app/workspace/clones" # Make sure 'workspace' exists

def clone_repository(repo_url: str, job_uid: str, token: str | None = None) -> dict:
    """
    Clones a Git repository into a temporary directory specific to the job.
    Handles basic authentication using a token if provided.

    Args:
        repo_url (str): The HTTPS URL of the repository to clone.
        job_uid (str): The unique ID of the job, used for the clone directory name.
        token (str | None): Optional GitHub token for private repositories.

    Returns:
        A dictionary containing the status and the local path to the cloned repo,
        or an error message.
    """
    clone_dir = os.path.join(CLONE_BASE_DIR, job_uid)
    
    # Clean up any previous clone for this job UID, just in case
    if os.path.exists(clone_dir):
        try:
            shutil.rmtree(clone_dir)
        except Exception as e:
            return {"success": False, "error": f"Failed to clean up existing clone directory: {e}"}

    try:
        os.makedirs(clone_dir, exist_ok=True)
        
        # Modify URL for token authentication if needed
        if token and repo_url.startswith("https://github.com"):
            # Simple token insertion for HTTPS, works for GitHub, GitLab, etc.
            # Assumes URL is like https://github.com/user/repo.git
            repo_url_with_token = repo_url.replace("https://", f"https://oauth2:{token}@")
        else:
            repo_url_with_token = repo_url
            
        # Construct the git clone command
        # --depth 1 performs a shallow clone (faster, less data)
        command = ["git", "clone", "--depth", "1", repo_url_with_token, clone_dir]
        
        print(f"Executing Git clone for job {job_uid}...")
        # Run the command
        result = subprocess.run(command, capture_output=True, text=True, check=False)

        if result.returncode == 0:
            print(f"✅ Successfully cloned repository for job {job_uid} to {clone_dir}")
            return {"success": True, "output": clone_dir}
        else:
            error_message = f"Git clone failed: {result.stderr or result.stdout}"
            print(f"❌ {error_message}")
            # Clean up failed clone attempt
            if os.path.exists(clone_dir):
                shutil.rmtree(clone_dir)
            return {"success": False, "error": error_message}
            
    except Exception as e:
        error_message = f"An unexpected error occurred during cloning: {str(e)}"
        print(f"❌ {error_message}")
        if os.path.exists(clone_dir):
            shutil.rmtree(clone_dir)
        return {"success": False, "error": error_message}

def cleanup_clone(job_uid: str):
    """Removes the temporary clone directory for a job."""
    clone_dir = os.path.join(CLONE_BASE_DIR, job_uid)
    if os.path.exists(clone_dir):
        try:
            shutil.rmtree(clone_dir)
            print(f"🧹 Cleaned up clone directory for job {job_uid}")
        except Exception as e:
            print(f"⚠️ Failed to clean up clone directory for job {job_uid}: {e}")
