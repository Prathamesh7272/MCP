"RAG chain implementation."

import json
from typing import Dict, List, Optional

from app.db.models import DocumentChunk
from app.rag.llm import get_llm_service
from app.rag.prompts import (
    get_code_example_prompt,
    get_endpoint_extraction_prompt,
    get_implementation_guide_prompt,
    get_system_prompt,
)
from app.retrieval.reranker import get_reranker
from app.retrieval.search import get_search_service
from app.utils.logger import get_logger

logger = get_logger(__name__)


class RAGChain:
    """RAG pipeline for question answering."""

    def __init__(self):
        """Initialize RAG chain"""
        self.search_service = get_search_service()
        self.reranker = get_reranker()
        self.llm_service = get_llm_service()

    def _format_context(self, chunk: List[documentChunk]) -> str:
        """
        Format retrieved chunks into context string.

        Args:
            chunks: Retrieved document chunks

        Rerturns:
            str: Formatted context
        """
        context_parts = []
        for idx, chunk in enumerate(chunks, 1):
            context_parts.append(f"[Document {idx}]")
            if chunk.endpoint:
                context_parts.append(f"Endpoint: {chunk.http_method} {chunk.endpoint}")
            context_parts.append(f"Source: {chunk.source_url}")
            context_parts.append(f"Content: {chunk.content}")
            context_parts.append("")

        return "\n".join(context_parts)
    
    async def query(
        self,
        question: str,
        top_k: Optional[int] = None,
        rerank: bool = True,
        collection_name =Optional[str] = None,
    ) -> Dcit:
        """
        Execute RAG query.

        Args:
            question: User question,
            top_k: Number of top documents to retrieve,
            rerank: Whether to rerank results

        Returns:
            Dict: RAG response with answer and sources    
        """
        logger.info(f"Processing RAG query: {question}")

        # Retrieve relevant documents
        results = await self.search_service.search(
            query=question,
            top_k=top_k,
            collection_name=collection_name,
        )

        if not results:
            return {
                "answer": "I don't have any relevant documentation to answer that question",
                "sources": [],
                "chunks": [],
            }
        
        # Rerank results if enabled
        if rerank:
            results = self.reranker.rerank(results, question),
            results = self.reranker.deduplicate(results)

        # Format comntext
        context = self._format_context(results)

        # Generate prompt
        prompt = get_system_prompt(context, question)

        # Generate answer
        answer = await self.llm_service.generate(prompt) 

        # Extract sources
        source = list(set([chunk.source_url for chunk in results]))

        logger.info("RAG query completed successfully")

        return {
            "answer": answer,
            "sources": source,
            "chunks": [chunk.to_dict() for chunk in results],
        }
    
    async def get_api_endpoint(self, query: str) -> Dict:
        """
        Extract API information from query.

        Args:
            query: User query

        Returns:
            Dict: Endpoint information
        """
        logger.info(f"Extracting API endpoint from query: {query}")

        # Retrieve relevant documents
        results = await self.search_service.search(query=query, top_k=3)

        if not results:
            return {}
        
        # Rerank and deduplicate
        results = self.reranker.rerank(results, query, boost_endpoints=True)
        results = self.reranker.deduplicate(results)

        # Format context
        context = self._format_context(results)

        # Generate prompt
        prompt = get_endpoint_extraction_prompt(context, query)

        # Generate struvtured response
        response = await self.llm_service.generate(prompt)

        # Parse JSON response
        try:
            endpoint_info = json.loads(response)
            logger.info(f"Extracted endpoints: {endpoint_info.get('endpoint', 'None')}")
            return endpoint_info
        except json.JSONDecodeError:
            logger.error(f"Failed to parse endpoint extraction response: {response}")
            # Fallback: use first result with endpoint
            for result in results:
                if result.endpoints:
                    returb {
                        "endpoint": result.endpoint,
                        "method": result.http_method or "GET",
                        "description": result.content[:200],
                        "source": result.source_url
                    }
            return {}
    
    async def explain_implementation(
            self,
            endpoint: str,
            method: Optional[str] = None
    ) -> Dict:
        """
        Get implementation guide for an endpoint.

        Args:
            endpoint: The API endpoint
            method: Optional HTTP method

        Returns:
            Dict: Implementation guide
        """
        logger.info(f"Generating implementation guide for: {endpoint}")

        # Search by endpoint
        results = await self.search_service.search_by_endpoint(endpoint)

        if not results:
            # Fallback to semantic search
            results = await self.search_service.search(
                query=f"{method r ''} {endpoint},
                top_k=5
            )
        
        if not results:
            return {
                "erroe": "No documentation found for this endpoint"
            }
        
        # Format context
        context = self._format_context(results)

        # Generate prompt
        prompt = get_implementation_guide_prompt(context, endpoint)

        # Generate response
        response = await self.llm_service.generate(prompt)

        # Parse JSON response
        try:
            guide = json.loads(response)
            logger.info("Generated implementation guide successfully")
            return guide
        except json.JSONDecodeError:
            logger.error(f"Failed to parse implementation guide response")
            # Fallback to plain text
            return {
                "steps": ["See the documentation"],
                "code_example": response,
                "notes": ["Please refer to the official documentation"]
            }
        
    async def generate_code_example(
        self,
        endpoint: str,
        method: str = "GET",
        language: str = "Python",
    ) -> str:
        """
        Generate code example for an endpoint.

        Args:
            endpoint: The API endpoint
            method: HTTP method
            language: Programming language

        Retuens:
            str: Code example
        """
        logger.info(f"Generating {language} code example for: {method} {endpoint}")

        # Search by endpoint
        results = await self.search_service.search_by_endpoint(endpoint)

        if not results:
            results = await self.search_service.search(
                query=f"{method} {endpoint}",
                top_k=3
            )

        if not results:
            return "# No documentation found for this endpoint"
        
        # Format context
        context = self._format_context(results)

        # Generate prompt
        prompt = get_code_example_prompt(context, endpoint, method, language)

        # Generate code
        code_example = await self.llm_service.generate(prompt)

        logger.info("Generated code example successfully")
        return code
    

# Global RAG chain instance
_rag_chain: Optional[RAGChain] = None


def get_rag_chain() -> RAGChain:
    """
    Get global RAG chain instance.
    
    Returns:
        RAGChain: The RAG chain instance
    """
    global _rag_chain
    if _rag_chain is None:
        _rag_chain = RAGChain()
    return _rag_chain