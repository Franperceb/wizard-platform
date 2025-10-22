from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    Uses pydantic-settings for validation and type hinting.
    """
    # --- PostgreSQL Configuration ---
    # The default values assume Docker Compose service names
    POSTGRES_USER: str = "wizard"
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str = "wizard_platform"
    POSTGRES_SERVER: str = "postgres" # Service name in docker-compose.yml
    POSTGRES_PORT: int = 5432
    # Construct the SQLAlchemy database URL from components
    SQLALCHEMY_DATABASE_URL: str | None = None

    # --- MinIO Configuration ---
    MINIO_ENDPOINT: str = "minio:9000" # Service name and port
    MINIO_ACCESS_KEY: str # Reads MINIO_ROOT_USER from .env
    MINIO_SECRET_KEY: str # Reads MINIO_ROOT_PASSWORD from .env
    MINIO_BUCKET_NAME: str = "wizard-reports" # Default bucket name
    MINIO_USE_SSL: bool = False # Typically false for local MinIO

    # --- Redis Configuration ---
    REDIS_HOST: str = "redis" # Service name
    REDIS_PORT: int = 6379

    # --- Application Secret Key ---
    APP_SECRET_KEY: str # Must be set for encryption

    # --- Google Gemini API Key ---
    GOOGLE_API_KEY: str # Must be set

    # Model configuration for pydantic-settings
    model_config = SettingsConfigDict(
        env_file='.env',         # Load from .env file (primarily for dev)
        env_file_encoding='utf-8',
        case_sensitive=False,    # Allow lowercase env vars
        # Map specific env vars if names differ
        alias_mapping={
            "MINIO_ACCESS_KEY": "MINIO_ROOT_USER",
            "MINIO_SECRET_KEY": "MINIO_ROOT_PASSWORD",
        }
    )

    # Calculate database URL after loading other variables
    def model_post_init(self, __context):
        self.SQLALCHEMY_DATABASE_URL = (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

# Use lru_cache to create a singleton instance of the settings
# This ensures settings are loaded only once.
@lru_cache()
def get_settings() -> Settings:
    """Returns the application settings instance."""
    return Settings()

# Make settings accessible globally (use with caution, dependency injection is preferred)
settings = get_settings()
