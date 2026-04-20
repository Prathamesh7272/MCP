"""API middleware for authentication, rate limiting, and logging."""

import time
from typing import Callable

from fastapi import Request, Response, status 
from fastapi.responses import JSONResponse 
from slowapi.util import get_remote_address
from slowapi import Limiter

from app.utils.auth import decode_access_token 
from app.utils.cache import get_cache_manager 
from app.utils.config import get_settings 
from app.utils.logger import clear_request_id, get_logger, set_request_id

logger = get_logger(__name__)
settings = get_settings()

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


async def logging_middleware(request: Request, call_next: Callable) -> Response:
    """
    Middleware for request/response logging.

    Args:
        request: Incoming request
        call_next: Next middleware/route handler

    Returns:
        Response: Response from next handler
    """
    # Set request ID
    request_id = request.headers.get("X-Request-ID") 
    set_request_id(request_id)

    # Log request
    logger.info(
        f"Request: {request.method} {request.url.path}"
        f"from {request.client.host if request.client else 'unknown'}" 
    )

    # Process request
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time

    #Log response
    logger.info(
        f"Response: {response.status_code}"
        f"Duration: {duration:.3f}s"
    )

    # Add request ID to response headers
    if request_id:
        response.headers["X-Request-ID"] = request_id

    # Clear request ID
    clear_request_id()

    return response


async def auth_middleware(request:Request, call_next: Callable) ->Response:
    """
    Middleware for authentication.

    Args:
        request: Incoming request
        call_next: Next middleware/route handler

    Returns:
        Response: Response from next handler
    """
    # Skip auth for health check and docs
    excluded_paths = ["/health", "/docs", "/openapi.json", "/redoc"]
    if request.url.path in excluded_paths:
        return await call_next(request)
    
    # For development, skip auth
    if settings.environment == "development": 
        return await call_next(request)
    
    # Check for Authorization header
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return JSONResponse(
            status code=status.HTTP_401_UNAUTHORIZED, 
            contents={"error": "Missing or invalid Authorization header"}
        )
    
    # Extract and verify token
    token = auth_header.split(" ")[1]
    payload = decode_access_token(token)

    if not payload:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            content={"error": "Invalid or expired token"}
        )
    
    # Add user info to request state
    request.state.user = payload

    return await call_next(request)
    

def get_rate_limiter() -> Limiter:
    """
    Get rate limiter instance.

    Returns:
        Limiter: Rate limiter
    """
    return limiter