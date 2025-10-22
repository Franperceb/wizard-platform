# ---- Stage 1: Build Dependencies ----
# Use a specific Python version for reproducibility
FROM python:3.11-slim as builder

# Set working directory
WORKDIR /app

# --- ADD THIS LINE ---
# Install git and potentially other build tools if needed
# Use --no-install-recommends to keep the image smaller
# Clean up apt cache afterwards
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker cache
COPY requirements.txt .
# Use --no-cache-dir to reduce image size
RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt


# ---- Stage 2: Production Image ----
# Use the same slim base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Create a non-root user and group for security
RUN addgroup --system app && adduser --system --group app

# --- ADD THIS LINE ---
# Install git in the final image as well, since the tool needs it at runtime
# Clean up apt cache afterwards
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

# Copy installed Python dependencies from the builder stage
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
# Copy any executables installed by pip (like uvicorn, alembic)
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy the application code into the final image
COPY . .

# Change ownership of the app directory to the non-root user
RUN chown -R app:app /app

# Switch to the non-root user
USER app

# Expose the port the app runs on (though it's the CMD that actually binds)
EXPOSE 8000

# Default command to run the application in production using Uvicorn workers
# This will be overridden in docker-compose.override.yml for development
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

