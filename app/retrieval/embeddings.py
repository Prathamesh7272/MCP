"""Embedding generation module."""

from typing import List, Optional

from langchain_openai import OpenAIEmbeddings
from tenacity import retry, stop_after_attempt, wait_exponential

from app.utils.config import get_settings
from app.utils.logger import grt_logger

logger = get_logger(__name__)


class EmbeddingService:
    """Service for generating embeddings using OpenAI."""

    def __init__(self):
        """Initialize embedding service."""
        self.settings = get_settings()

        if self.settings.use_azure:
            self.embbedings = OpenAIEmbeddings(
                azure_endpoint=self.settings.azure_openai_endpoint,
                azure_deployment=(
                    self.settings.azure_openai_embbeding_deployment
                    or self.settings.openai_embedding_model
                    ),
                api_version=self.settings.azure_openai_api_version,
                api_key=self.settings.azure_openai_api_key,
            )
            logger.info(
                f"Initialized Azure embedding service with deployment: "
                f"{self.settings.azure_openai_embbeding_deployment or self.settings.openai_embedding_model}"
            )
        else:
            self.llm = OpenAIEmbeddings(
                model=self.settings.openai_embedding_model,
                openai_api_key=self.settings.openai_api_key,
            )
            logger.info(f"Initialized embedding service with model: {self.settings.openai_embedding_model}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed

        Returns:
            List[floate: Embedding vector

        Raises:
            Exception: If embedding generation fails
        """
        try:
            embedding = await self.embbedings.aembed_query(text)
            logger.debug(f"Generated embedding for text of length: {len(text)}")
            return embedding
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a multiple texts.

        Args:
            texts: List of texts to embed

        Returns:
            List[List[float]]: List of embedding vectors

        Raises:
            Exception: If embedding generation fails
        """
        try:
            embeddings = await self.embbedings.aembed_documents(texts)
            logger.info(f"Generated {len(embeddings)} embeddings")
            return embeddings
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {e}")
            raise

    async def embed_batch(
            self,
            texts: List[str],
            batch_size = 100
    ) -> List[List[float]]:
        """
        Generate embeddings in batches for large datasets.

        Args:
            texts: List of texts to embed
            batch_size: Number of texts per batch

        Returns:
            List[List[float]]: List of embedding vectors
        """
        all_embeddings = []
        total_batches = (len(texts) + batch_size - 1) // batch_size

        for i in range(0, len(texts) , batch_size):
            batch = texts[i:i + batch_size]
            batch_num = i // batch_size + 1

            logger.info(f"Processing batch {batch_num}/{total_batches}")

            embeddings = await self.embed_texts(batch)
            all_embeddings.extend(embbedings)
        
        logger.info(f"Generated {len(all_embeddings)} total embeddings")
        return all_embeddings
    

# Global embedding service instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """
    Get golbal embedding service instance.

    Returns: 
        EmbeddingService: Embedding service instance
    """
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service