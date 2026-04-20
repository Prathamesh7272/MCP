"""Data models."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class DocumentChunk:
    """
    Data model for document chunks stored in Qdrant.

    Attributes:
        id: Unique identifier (Qdgant point ID)
        content: Chunk text content
        metadata: JSON metadata (source_url, endpoint, section title, etc.)
        source_url: URL of the source documentation
        endpoint: API endpoint (if applicable)
        http_method: HTTP method (GET, POST, etc.)
        similarity_score: Cosine similarity score from search
        created_at: Timestamp when chunk was created
        updated_at: Timestamp when chunk was last updated
    """

    id: Optional[int] = None
    content: str = ""
    metadata: dict = field(default_factory=dict)
    source_url: str = ""
    endpoint: Optional[str] = None
    http_method: Optional[str] = None
    similarity_score: Optional[float] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def _repr_(self) -> str:
        return (
            f"<DocumentChunk(id={self.id},"
            f"endpoint={self.endpoint}, "
            f"source_url={self.source_url})>"
        )
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "content": self.content,
            "metadata": self.metadata,
            "source_url": self.source_url, 
            "endpoint": self.endpoint,
            "http_method": self.http_method,
            "similarity_score": self.similarity_score,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
    

@dataclass
class IngestionJob:
    """In-memory model for tracking ingestion jobs."""

    id: int = 0
    source_url: str = ""
    status: str = "pending"
    chunks_created: int = 0
    error_message: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


@dataclass
class QueryLog:
    """In-memory model for logging queries."""

    id: int = 0
    query: str = ""
    top_k: int = 5
    results_count: int = 0
    response_time_ms: float = 0.0
    user_id: Optional[str] = None
    created_at: Optional [str] = None