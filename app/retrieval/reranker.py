"""Result reranking module for improving search quality."""

from typing import List, Optional

from app.db.models import DocumentChunk
from app.utils.logger import get_logger

logger = get_logger(__name__)


class Reranker:
    """Reranker search results based on additional criteria"""

    def __init__(self):
        """Initialize reranker"""
        pass

    def rerank(
        self,
        results: List[DocumentChunk],
        query: str,
        boost_endpoints: bool = True,
        boost_examples: bool = True
    ) -> List[DocumentChunk]:
        """
        Rerank search results.

        Args:
            results: Initial search results
            query: Original query
            boost_endpoints: Whether to boost results with endpoints
            boost_examples: Whether to boost results with examples

        Returns:
            List[DocumentChunk]: Reranked results
        """
        if not results:
            return results
        
        logger.info(f"Reranking {len(results)} results")

        # Calculate boosted scores
        scored_results = []
        for result in results:
            score = result.similarity_score or 0.0

            # Boost if has endpoint
            if boost_endpoints and result.endpoint:
                score *= 1.2
                logger.debug(f"Boosted result {result.id} for having endpoint")

            # Boost if has code examples
            if boost_examples and result.metadata.get("code_examples_count", 0) > 0:
                score *= 1.1
                logger.debug(f"Boosted result {result.id} for having code examples")

            # Boost if query terms appear in content
            query_terms = set(query.lower().split())
            context_terms = set(result.content.lower().split())
            overlap = len(query_terms & context_terms)
            if overlap > 0 :
                boost_factor = 1.0 + (overlap * 0.05)
                score *= boost_factor
                logger.debug(f"Boosted result {result.id} for term overlap: {overlap}")

            scored_results.append((result, score))

        # Sort by boosted score
        scored_results.sort(key=lambda x: x[1], reverse=True)

        # Update similarity scores and return
        reranked = []
        for result, score in scored_results:
            result.similarity_score = score
            reranked.append(result)

        logger.info("Reranking complete")
        return reranked
    
    def duplicate(
        self,
        results: List[DocumentChunk],
        similarity_threshold: float = 0.95
    ) -> List[DocumentChunk]:
        """
        Remove duplicate or very similar results.

        Args:
            results: Search results
            similarity_threshold: Threshold for considering results duplicates

        Returns:
            List[DocumentsChunk]: Deduplicated results
        """
        if not results:
            return results
        
        unique_results = []
        seen_content = set()

        for result in results:
            # Simple content-based deduplication
            content_hash = hash(result.content[:500])   # Hash first 500 chars

            if content_hash not in seen_content:
                unique_results.append(result)
                seen_content.add(content_hash)

        if len(unique_results) < len(results):
            logger.info(
                f"Deduplicated {len(results)} -> {len(unique_results)} results"
            )

        return unique_results
    

# Global reranker instance
_reranker: Optional[Reranker] = None


def get_reranker() -> Reranker:
    """
    Get global reranker instance.

    Returns:
        Reranker: Reranker instance
    """
    global _reranker
    if _reranker is None:
        _reranker = Reranker()
    return _reranker