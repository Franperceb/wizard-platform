-- Create an ENUM type for the job status for better data integrity
DO $$ BEGIN
    CREATE TYPE job_status AS ENUM ('pending', 'running', 'analysis_complete', 'enhancement_running', 'validation_running', 'completed', 'failed');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Create the main table to track analysis and enhancement jobs
CREATE TABLE IF NOT EXISTS analysis_jobs (
    id SERIAL PRIMARY KEY,                          -- Auto-incrementing job ID
    job_uid VARCHAR(36) UNIQUE NOT NULL,             -- A unique identifier (e.g., UUID) for external reference
    status job_status NOT NULL DEFAULT 'pending',   -- Current status of the job
    repo_url VARCHAR(2048) NOT NULL,               -- URL of the repository being analyzed
    encrypted_github_token BYTEA,                  -- Encrypted GitHub token (use BYTEA for binary data)
    analysis_report_url VARCHAR(2048),             -- URL to the analysis report in MinIO/S3
    error_message TEXT,                            -- Store error details if the job fails
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP, -- When the job was created
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP  -- When the job status last changed
);

-- Optional: Create an index on status for faster querying of jobs by status
CREATE INDEX IF NOT EXISTS idx_analysis_jobs_status ON analysis_jobs (status);

-- Optional: Create a function to automatically update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
   NEW.updated_at = NOW();
   RETURN NEW;
END;
$$ language 'plpgsql';

-- Optional: Create a trigger to call the function when a row is updated
DO $$ BEGIN
    CREATE TRIGGER update_analysis_jobs_updated_at
    BEFORE UPDATE ON analysis_jobs
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
EXCEPTION
    WHEN duplicate_object THEN null; -- Ignore if trigger already exists
END $$;

-- Add any other necessary initialization commands here
-- e.g., CREATE EXTENSION IF NOT EXISTS "uuid-ossp"; (if using UUID generation in DB)
