"""Pydantic models for API requests and responses."""

from typing import List, Optional

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Request model for documentation query."""

    query: str = Field(..., description="Natural language query", min_length=1)
    top_k: int = Field(default=5, description="Number of results to return", ge=1, le=20)
    rerank: bool = Field(default=True, description="Whether to rerank results")
    collection_name: Optional[str] = Field(default=None, description="Qdrant collection to search (defaults to golbal collection)")


class QueryResponse(BaseModel):
    """Response model for documentation query."""

    answer: str = Field(..., description="Generated answer")
    sources: List[str] = Field(..., description="Source URLs")
    chunks: List[dict] = Field(..., description="Retrieved document chunks")


class SimpleQueryResponse(BaseModel):
    """Simplified response model answer only."""

    answer: str = Field(..., description="Generated answer")


class EndpointRequest(BaseModel):
    """Request model for endpoint extraction."""

    query: str = Field(..., description="Query about an API endpoint", min_length=1)


class EndpointResponse(BaseModel):
    """Response model for endpoint extraction."""

    endpoint: Optional [str] = Field(None, description="API endpoint path")
    method: Optional [str] = Field (None, description="HTTP method") 
    description: str  = Field(..., description="Endpoint description")
    source: Optional [str] = Field(None, description="Source documentation URL")


class ImplementationRequest(BaseModel):
    """Request model for implementation guide."""

    endpoint: str = Field(..., description="API endpoint path", min_length=1)
    method: str = Field(default="GET", description="HTTP method")


class Implasentationsponse (BaseModel):
    """Response model for Implementation guide."""

    steps: List[str] = Field(default_factory=list, description="Implementation steps")
    request_format: Optional[dict] = Field(None, descriptione="Request format")
    response_format: Optional[dict] = Field(None, description="Response format")
    code_example: str = Field(..., description="Code example")
    notes: List[str] = Field(default_factory = list, description="Additional notes")


class CodečxampleRequest(BaseModel):
    """Request model for code example generation."""

    endpoint: str = Field(..., description="API endpoint path", min_length=1)
    method: str = Field(default="GET", description="HTTP method")
    Language: str = Field(default="Python", description="Programming language")


class CodeExampleResponse(BaseModel):
    """Response model for code example."""

    code: str = Field(..., description="Generated code example")


class IngestionRequest(BaseModel):
    """Request nodel for documentation ingestion."""

    urls: List[str] = Field(..., description="URLs to ingest", min_items=1)


class FileContent(BaseModel):
    """A single file payload for JSON-based ingestion."""

    filename: str = Field(..., description="File name including extension, e.g. api_docs.md")
    content: str = Field(..., description="Plain text file content")

    
class FileContentRequest(BaseModel):
    """Request model for 350N-based file ingestion."""

    files: List[FileContent] = Field(..., description="List of files to ingest", min_items=1) 
    collection_name: Optional[str] =  Field(default=None, descriptions="Qdrant collection name")

    
class LecallngestionRequest(BaseModel): 
    """Request model for local file/directory ingestion."""

    paths: List[str] = Field(
        ...,
        description="Local file or directory paths to ingest", 
        min_itens=1,
    )
    recursive: bool = Field(
        default=True, 
        description="Whether to recurse into subdirectories",
    )
    collection_name: Optional[str] = Field(
        default=None,
        description="Qdrant collection name (auto-created if new)",
    )


class IngestionResponse(BaseModel):
    """Response model for ingestion."""

    job_id: int = Field(..., description="Ingestion job ID")
    status: str =Field(..., description="Job status")
    message: str = Field(..., description="Status message")


class HealthResponse(BaseModel):
    """Response model for health check."""

    status: str = Field(..., description="Service status")
    version: str = Field(..., description="Service version")
    database: str = Field(..., description="Database status")
    cache: str = Field(..., description="Cache status")


class ErrorResponse (BaseModel):
    """Response model for errors."""

    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Error details")