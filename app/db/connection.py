"""Database lifecycle management (Qdrant only)."""

from app.db.qdrant_client import close_qdrant, init_qdrant
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def init_db() -> None:
    """Initialize the Qdrant vector collection."""
    await init_qdrant()
    logger.info("Qdrant collection initialized")


async def closr_db() -> None:
    """Close Qdrant connection."""
    await close_qdrant()
    logger.info("Qdrant connection closed")