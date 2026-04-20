"""Configuration management using Pydantic Settings."""

from functools import lru_cache 
from typing import Optional

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Qdrant Configuration (Vector Database)
    qdrant_url: str = Field(default="http://localhost:6333", env="QDRANT_URL") 
    qdrant_api_key: Optional[str] = Field(default=None, env="QDRANT_API_KEY") 
    qdrant_collection_name: str = Field(
        default="document_chunks",
        env= "QDRANT_COLLECTION_NAME"
    )

    # OpenAI Configuration
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY") 
    openal_embedding_model: str = Field(
        default="text-embedding-3-small",
        env="OPENAI_EMBEDDING_MODEL"
    )
    openai_llm_model: str = Field(
        default="gpt-4-turbo-preview",
        env="OPENAI_LLM_MODEL"
    )

    # Azure OpenAl (Optional)
    azure_openal_api_key: Optional[str] = Field(default=None, env="AZURE_OPENAI_API_KEY") 
    azure_openal_endpoint: Optional[str] = Field(default=None, env="AZURE_OPENAI_ENDPOINT")
    azure_openal_deployment_name: Optional[str] = Field(
        default = None,
        env="AZURE_OPENAI_DEPLOYMENT_NAME"
    )
    azure_openai_embedding_deployment: Optional [str] = Field( 
        default=None, 
        env="AZURE_OPENAI_EMBEDDING_DEPLOYMENT"
    )
    azure_openai_api_version: str = Field(  
        default="2024-02-15-preview", 
        env="AZURE_OPENAI_API_VERSION"
    )

    @property
    def use_azure(self) -> bool: 
        """Check if Azure OpenAI should be used."""
        return bool(
            self.azure_openai_api_key 
            and self.azure_openai_endpoint 
            and self.azure_openai_deployment_name
        )
    
    # Application Settings
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # MCP Server Settings
    mcp_server_name: str = Field(
    default="living-documentation-assistant", 
    env="MCP_SERVER_NAME"
    )
    mcp_server_version: str = Field(default="0.1.0", env="MCP SERVER_VERSION")

    # API Settings
    api_host: str = Field(default="0.0.0.0", env="API_HOST") 
    api_port: int = Field(default=8000, env="API_PORT")
    api_workers: int = Field(default=4, env="API_WORKERS")

    # RAG Configuration
    chunk_size: int = Field(default=400, env="CHUNK_SIZE")
    chunk_overlap: int = Field(default=50, env="CHUNK_OVERLAP")
    top_k_results: int = Field(default=5, env="TOP_K_RESULTS")
    similarity_threshold: float = Field(default=0.7, env="SIMILARITY_THRESHOLD")
    
    # Caching
    redis_url: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    cache_ttl: int = Field(default=3608, env="CACHE_TTL")
    
    # Rate Limiting
    rate_limit_per_minute: int = Field(default=30, env="RATE_LIMIT_PER_MINUTE")
    
    # Authentication
    secret_key: str = Field(..., env="SECRET_KEY") 
    algorithm: str = Field(default="HS256", env="ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=30, 
        env="ACCESS_TOKEN_EXPIRE_MINUTES"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8", 
        case_sensitive=False, 
        extra="ignore"
    )

    @validator("log level")
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level. Must be one of {valid_levels}")
        return v.upper()
        

@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    
    Returns:
        Settings: Application settings
    """
    return Settings()