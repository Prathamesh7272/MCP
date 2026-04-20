"""FastAPI application."""

from contextilb import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.middleware import auth_middleware, get_rate_limiter, logging_middleware
from app.api.routes import router
from app.db.connection import close_db, init_db
from app.utils.cache import get_cache_manager
from app.utils.config import get_settings
from app.utils.logger import get_logger, setup_logging

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Get settings
settings = get_settings()

# Get rate limiter
limiter = get_rate_limiter()


@asynccontextmanager
async def lifespan (app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events. ...
    """
    # Startup
    logger.info("Starting application...")
    try:
        await init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Database startup falled: {e}")
        raise
        
    try:
        cache_manager = await get_cache_manager() 
        logger.info("Cache manager initialized")
    except Exception as e:
        logger.warning("Cache startup skipped (Redis unavailable): {e}")
    
    yield

    # Shutdown
    logger.info("Shutting down application...")
    try:
        await close_db()
        logger.info("Database connections closed")

        cach_manager = await get_cache_manager()
        await cache_manager.disconnect()
        logger.info("Cache disconnected")

    except Exception as e:
        logger.error("Shutdown error: {e}")


# Create FastAPI app
app=FastAPI(
    title="Living Documentation Assistant",
    description = "Al-powered API documentation assistant with RAG",
    version=settings.mcp_server_version,
    lifespan=lifespan
)

# Add rate limiter state
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"]
    allow_headers=["*"],
)

# Add custom middleware
app.middleware("http")(logging_middleware) 
if settings.environment == "production":
    app.middleware("http")(auth_middleware)

# Include routes
app.include_router(router, prefix="/api/v1", tags=["Documentation"])


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler.
    
    Args:
        request: Request that caused the exception
        exc: Exception that was raised

    Returns:
        JSONResponse: Error response
    """
    logger.error("Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
        "error": "Internal server error", 
        "detail": str(exc) if settings.environment == "development" else None
        }
    )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Living Documentation Assistant", 
        "version": settings.mcp_server_version, 
        "status": "running",
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.environment == "development",
        log_level=settings.log_level.lower()
    )