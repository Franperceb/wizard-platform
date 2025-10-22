import boto3
from botocore.exceptions import NoCredentialsError, ClientError

# Import our application settings to get MinIO credentials and endpoint
from ..config import settings

# --- Initialize Boto3 Client for MinIO ---
# We use try-except to handle potential configuration errors gracefully
try:
    s3_client = boto3.client(
        's3',
        endpoint_url=f"http://{settings.MINIO_ENDPOINT}" if not settings.MINIO_USE_SSL else f"https://{settings.MINIO_ENDPOINT}",
        aws_access_key_id=settings.MINIO_ACCESS_KEY,
        aws_secret_access_key=settings.MINIO_SECRET_KEY,
        config=boto3.session.Config(signature_version='s3v4') # Often required for MinIO
    )
    # Check if the bucket exists, create if not
    try:
        s3_client.head_bucket(Bucket=settings.MINIO_BUCKET_NAME)
        print(f"✅ Connected to MinIO. Bucket '{settings.MINIO_BUCKET_NAME}' found.")
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            print(f"Bucket '{settings.MINIO_BUCKET_NAME}' not found. Attempting to create...")
            s3_client.create_bucket(Bucket=settings.MINIO_BUCKET_NAME)
            print(f"✅ Bucket '{settings.MINIO_BUCKET_NAME}' created successfully.")
        else:
            # Handle other potential errors during head_bucket
             raise
             
except NoCredentialsError:
    print("❌ Error initializing MinIO client: Credentials not available.")
    s3_client = None
except Exception as e:
    print(f"❌ Error initializing MinIO client: {e}")
    s3_client = None


def upload_report_to_storage(job_uid: str, report_content: str, filename: str = "analysis_report.md") -> dict:
    """
    Uploads the analysis report content to MinIO/S3 storage.

    Args:
        job_uid (str): The unique ID of the job, used as a prefix/directory.
        report_content (str): The string content of the report.
        filename (str): The name for the report file.

    Returns:
        A dictionary containing the status and the URL of the uploaded report,
        or an error message.
    """
    if not s3_client:
        return {"success": False, "error": "MinIO/S3 client not initialized."}

    # Define the object key (path within the bucket)
    object_key = f"{job_uid}/{filename}"
    bucket_name = settings.MINIO_BUCKET_NAME

    try:
        # Upload the string content as a file object
        s3_client.put_object(
            Bucket=bucket_name,
            Key=object_key,
            Body=report_content.encode('utf-8'), # Encode string to bytes
            ContentType='text/markdown' # Set appropriate content type
        )
        
        # Construct the URL (adjust if using SSL or different endpoint structure)
        report_url = f"http://{settings.MINIO_ENDPOINT}/{bucket_name}/{object_key}"
        
        print(f"✅ Successfully uploaded report for job {job_uid} to {report_url}")
        return {"success": True, "output": report_url}
        
    except ClientError as e:
        error_message = f"MinIO/S3 ClientError during upload: {e}"
        print(f"❌ {error_message}")
        return {"success": False, "error": error_message}
    except Exception as e:
        error_message = f"An unexpected error occurred during upload: {str(e)}"
        print(f"❌ {error_message}")
        return {"success": False, "error": error_message}
