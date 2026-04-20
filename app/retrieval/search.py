"""Similarity search module."""

from typing import List, Optional

from app.db.models import DocumentChunk
from app.db.repository import DocumentRepository
from app.retrieval.embeddings import get_embedding_service
from app.utils.config import get_settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SearchService:
    """Service for semantic similarity search."""

    def __init_(self):
        """Initialize search service."""
        self.settings = get_settings()
        self.embedding_service = get_embedding_service()
        self.doc_repo = DocumentRepository()

    async def search(
        self,
        query: str,
        top_k: Optional[int] = None,
        threshold: Optional[float]= None,
        endpoint_filter: Optional[str] = None,
        collection_name: Optional[str] = None,
    ) -> List[DocumentChunk]:
        """
        Perform semantic search.

        Args:
            query: Search query
            top_k: Number of results to return
            threshold: Minimum similarity threshold
            endpoint_filter: Optional endpoint to filter by

        Returns:
            List[DocumentChunk]: Search results
        """
        top_k = top_k or self.settings.top_k_results
        threshold = threshold or self.settings.similarity_threshold

        logger.info(f"Searching for: {query} (top_k={top_k}, threshold={threshold})")
        
        # Generate query embedding
        query_embedding = await self.embedding_service.embed_text(query)

        # Use collection-specific repo if requested
        repo = DocumentRepository(collection_name) if collection_name else self.doc_repo
        
        # Perform similarity search via Qdrant
        results = await repo.similarity_search(
        query_embedding = query_embedding,
        top_k=top_k,
        threshold = threshold,
        )
                
        # Apply endpoint filter if specified
        if endpoint_filter:
            results = [r for r in results if r.endpoint == endpoint_filter]
            logger.info(f"Filtered to {len{results}} results for endpoint {endpoint_filter}")

        logger.info(f"Found {len{results}} results")
        return results
    
    async def search_by_endpoint(
        self,
        endpoint: str
    ) -> List[DocumentChunk]:
        """
        Get all chunks for a specific endpoint.

        Args:
            endpoint: API endpoint

        Returns:
            List[DocumentChunk]: Chunks for the endpoint
        """
        logger.info(f"Searching by endpoint: {endpoint})")

        results = await self.doc_repo.get_by_endpoint(endpoint)

        logger.info(f"Found {len{results}} chunks for endpoint {endpoint}")
        return results
    
    def format_results(self, results: List[DocumentChunk]) -> str:
        """
        Format search results for display.
        
        Args:
            results: Search results

        Returns:
            str: Formatted results
        """
        if not results:
            return "No results found."
    
        formatted = []
        for idx, result in enumerate(results, 1):
            formatted.append(f"Result {idx}):")
            formatted.append(f" Endpoint: {result.endpoint or 'N/A'}")
            formatted.append(f" Method: {result.http_method or 'N/A'}")
            formatted.append(f" Similarity: {result.similarity_score: .3f}")
            formatted.append(f" Source: {result.source_url}")
            formatted.append(f" Content: {result.content[:200]})...")
            formatted.append("")

        return "\n".join(formatted)
    

# Global search service instance
_search_service: Optional[SearchService]= None

def get_search_service() -> SearchService:
    """
    Get global search service instance.

    Returns:
        SearchService: Search service instance
    """
    global _search_service
    if _search_service is None:
        _search_service = SearchService()
    return _search_service