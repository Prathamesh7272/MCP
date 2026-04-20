"""Qdrant vector database client management."""

from typing import Optional

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from app.utils.config import get_settings
from app.utils.logger import get_logger


logger = get_logger(__name__)
# Global Qdrant client instance
_qdrant_client: Optional["QdrantClient"] = None

EMBEDDING_DIMENSION = 1536    # OpenAI text-embedding-3-small


def get_qdrant_client() -> QdrantClient:
    """
    Get or create Qdrant client singleton.

    Supports three modes based on QDRANT_URL:
    - "memory:" ephemeral in-memory store (single process only)
    - A filesystem path (starts with . or /) - persistent local disk store
    - An http(s)://URL remote Qdrant server

    Returns:
        QdrantClient: Qdrant client instance
    """
    global _qdrant_client
    if _qdrant_client is None:
        settings = get_settings()
        url = settings.qdrant_url

        if url == ":memory:":
            _qdrant_client = QdrantClient(":memory:")
            logger.info("Qdrant client created in-memory (ephemeral)")
        elif url.startswith(".") or url.startswith("/"):
            _qdrant_client = QdrantClient(path=url)
            logger.info(f"Qdrant client created with local persistence at {url}")
        else:
            # Explicitly pass https=False when URL uses http:// to prevent
            # the client from auto-upgrading to HTTPS when an API key is set.
            use_https = url.startswith("https://")
            _qdrant_client = QdrantClient(
                url=url,
                api_key=settings.qdrant_api_key,
                https=use_https,
                check_compatibility=False,
            )
            logger.info(f"Qdrant client created for (url) (https=(use_https))")
    return _qdrant_client


async def init_qdrant() -> None:
    """
    Initialize Qdrant collection if it does not exist.

    Creates the collection with cosine distance and the correct 
    embedding dimension for OpenAI text-embedding-3-small.
    """
    settings = get_settings()
    client = get_qdrant_client()
    collection_name = settings.qdrant_collection_name

    if not client.collection_exists(collection_name):
        client.create_collection( 
            collection_name=collection_name, 
            vectors_config=VectorParams( 
                size=EMBEDDING_DIMENSION, 
                distance=Distance.COSINE,
            ),
        )
        logger.info(f"Created Qdrant collection '{collection_name}'")
    else:
        logger.info(f"Qdrant collection '{collection_name}' already exists")


def ensure_collection(collection_name: str) -> None:
    """
    Create a Qdrant collection if it does not already exist.
    
    Args:
        collection_name: Name of the collection to ensure exists
    """
    client = get_qdrant_client()
    if not client.collection_exists(collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams( 
                size=EMBEDDING_DIMENSION,
                distance=Distance.COSINE
            ),
        )
        logger.info(f"Created Qdrant collection '{collection_name}'")
    else:
        logger.info(f"Qdrant collection '{collection_name}' already exists")


async def close_qdrant() -> None:
    """Close Qdrant client connection."""
    global _qdrant_client
    if _qdrant_client is not None:
        _qdrant_client.close()
        _qdrant_client = None
        logger.info("Qdrant client closed")