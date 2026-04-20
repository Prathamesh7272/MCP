"""Data access layer for database operations."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional

from qdrant_client import QdrantClient
from qdrant_client.models import (
    FieldCondition, 
    Filter, 
    MatchValue, 
    PointStruct,
)

from app.db.models import DocumentChunk, IngestionJob, QueryLog
from app.db.qdrant_client import get_qdrant_client
from app.utils.config import get_settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class DocumentRepository:
    """Repository for document chunk operations using Qdrant."""

    def __init__(self, collection_name: Optional[str] = None) -> None:
        """Initialize repository with the configured Qdrant client."""
        self._client: QdrantClient = get_qdrant_client()
        self._collection = collection_name or get_settings().qdrant_collection_name

    async def create_chunk(
        self,
        content: str,
        embedding: List[float],
        source_url: str,
        endpoint: Optional[str] = None,
        http_method: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> DocumentChunk:
        """
        Create a new document chunk in Qdrant.
        
        Args:
            content: Chunk text content
            embedding: Vector embedding
            source_url: Source URL
            endpoint: API endpoint
            http_method: HTTP method
            metadata: Additional metadata

        Returns:
            DocumentChunk: Created chunk
        """
        point_id = uuid.uuid4().hex
        now = datetime.utcnow().isoformat()

        payload = {
            "content": content,
            "source_url": source_url,
            "endpoint": endpoint,
            "http_method": http_method,
            "metadata": metadata or {},
            "created_at": now,
            "updated_at": now,
        }

        self._client.upsert(
            collection_name=self._collection,
            points=[
                PointStruct(id=point_id, vector=embedding, payload=payload)
            ],
        )

        chunk = DocumentChunk(
            id=point_id,
            content=content,
            source_url=source_url,
            endpoint=endpoint,
            http_method=http_method,
            metadata=metadata or {},
            created_at=now,
            updated_at=now,
        )
        logger.debug(f"Created chunk {point_id} for  {source_url}")
        return chunk

    async def create_chunks_batch(
        self,
        contents: List[str],
        embeddings: List[List[float]],
        source_urls: List[str],
        endpoints: List[Optional[str]],
        http_methods: List[Optional[str]],
        metadatas: List[Optional[dict]],
        batch_size: int = 100,
    ) -> int:
        """
        Create multiple document chunks in Qdrant in batches.
        
        Returns:
            int: Number of chunks created
        """
        now = datetime.utcnow().isoformat()
        total = len(contents)

        for start in range(0, total, batch_size):
            end = min(start + batch_size, total)
            points: List[PointStruct] = []
            for i in range(start, end):
                point_id = uuid.uuid4().hex
                payload = {
                    "content": contents[i],
                    "source_url": source_urls[i],
                    "endpoint": endpoints[i],
                    "http_method": http_methods[i],
                    "metadata": metadatas[i] or {},
                    "created_at": now,
                    "updated_at": now,
                }
                points.append(
                    PointStruct(id=point_id, vector=embeddings[i], payload=payload)
                )

            self._client.upsert(
                collection_name=self._collection, 
                points=points
            )
            logger.info("Upserted batch %d-%d of %d chunks", start, end, total)

        logger.info("Batch upserted %d chunks to Qdrant", total)
        return total

    async def similarity_search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        threshold: float = 0.7,
    ) -> List[DocumentChunk]:
        """
        Perform a similarity search over stored document chunks.
        
        Args:
            query_embedding: Query vector embedding
            top_k: Number of results to return
            threshold: Minimum similarity threshold (0-1)

        Returns:
            List[DocumentChunk]: List of similar chunks
        """
        results = self._client.query_points(
            collection_name=self._collection,
            query=query_embedding,
            limit=top_k,
            score_threshold=threshold,
            with_payload=True,
        )

        chunks = []
        for point in results.points:
            payload = point.payload or {}
            chunk = DocumentChunk(
                    id=point.id,
                    content=payload.get("content", ""),
                    metadata=payload.get("metadata", {}),
                    source_url=payload.get("source_url", ""),
                    endpoint=payload.get("endpoint"),
                    http_method=payload.get("http_method"),
                    similarity_score=point.score,
                    created_at=payload.get("created_at"),
                    updated_at=payload.get("updated_at"),
            )
            chunks.append(chunk)

        logger.info("Found %d similar chunks", len(chunks))
        return chunks

    async def get_by_endpoint(self, endpoint: str) -> List[DocumentChunk]:
        """
        Get all document chunks for a specific endpoint.
        
        Args:
            endpoint: API endpoint

        Returns:
            List[DocumentChunk]: Chunk for the endpoint
        """
        results, _offset = self._client.scroll(
            collection_name=self._collection,
            scroll_filter=Filter(
                must=[
                    FieldCondition(
                        key="endpoint",
                        match=MatchValue(value=endpoint),
                    )
                ]
            ),
            limit=100,
            with_payload=True,
        )

        chunks = []
        for record in results:
            payload = record.payload or {}
            chunk = DocumentChunk(
                    id=record.id,
                    content=payload.get("content", ""),
                    metadata=payload.get("metadata", {}),
                    source_url=payload.get("source_url", ""),
                    endpoint=payload.get("endpoint"),
                    http_method=payload.get("http_method"),
                    created_at=payload.get("created_at"),
                    updated_at=payload.get("updated_at"),
            )
            chunks.append(chunk)    

        logger.debug("Found %d chunks for endpoint %s", len(chunks), endpoint)
        return chunks

    async def delete_by_source(self, source_url: str) -> int:
        """
        Delete all chunks in Qdrant for a specific source URL.
        
        Args:
            source_url: Source URL to delete

        Returns:
            int: Number of points deleted (estimated)
        """
        # Count first
        results , _ = self._client.delete(
            collection_name=self._collection,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="source_url",
                        match=MatchValue(value=source_url),
                    )
                ]
            ),
            limit=1,
            with_payload=False,
        )

        self._client,delete(
            collection_name = self._collection,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="source_url",
                        match=MatchValue(value=source_url)
                    )
                ]
            )
        )

        logger.info(f"Deleted chunks from {source_url}")
        return len(results)


class IngestionJobRepository:
    """In-memory repository for ingestion job tracking."""

    _jobs: Dict[int, IngestionJob] = {}
    _next_id: int = 1

    def __init__(self) -> None:
        # Instance methods operate on shared in-memory storage.
        pass

    async def create_job(self, source_url: str) -> IngestionJob:
        """Create and store a new ingestion job."""
        job_id = IngestionJobRepository._next_id
        IngestionJobRepository._next_id += 1

        job = IngestionJob(
            id=job_id,
            source_url=source_url,
            status="pending",
            started_at=datetime.utcnow().isoformat(),
        )
        IngestionJobRepository._jobs[job_id] = job
        logger.info("Created ingestion job %d for %s", job_id, source_url)
        return job

    async def update_status(
        self,
        job_id: int,
        status: str,
        chunks_created: Optional[int] = None,
        error_message: Optional[str] = None,
    ) -> Optional[IngestionJob]:
        """Update the status of an existing ingestion job."""
        job = IngestionJobRepository._jobs.get(job_id)
        if not job:
            return None

        job.status = status
        if chunks_created is not None:
            job.chunks_created = chunks_created
        if error_message:
            job.error_message = error_message
        if status in ["completed", "failed"]:
            job.completed_at = datetime.utcnow().isoformat()

        logger.info("Updated job %d status to %s", job_id, status)
        return job


class QueryLogRepository:
    """In-memory repository for query log tracking."""

    _logs: List[QueryLog] = []
    _next_id: int = 1

    def __init__(self) -> None:
        # Instance methods operate on shared in-memory storage.
        pass

    async def log_query(
        self,
        query: str,
        top_k: int,
        results_count: int,
        response_time_ms: float,
        user_id: Optional[str] = None,
    ) -> QueryLog:
        """Record a query log entry."""
        log_id = QueryLogRepository._next_id
        QueryLogRepository._next_id += 1

        entry = QueryLog(
            id=log_id,
            query=query,
            top_k=top_k,
            results_count=results_count,
            response_time_ms=response_time_ms,
            user_id=user_id,
            created_at=datetime.utcnow().isoformat(),
        )
        QueryLogRepository._logs.append(entry)

        logger.debug("Logged query: %s", query[:50])
        return entry
