"""MCP server implementation using FastMCP."""

import asyncio
from contextlib import asynccontextmanager

from fastmcp import FastMCP

from app.db.connection import closr_db, init_db
from app.mcp.tools import (
    explain_implementation_tool,
    generate_code_example_tool,
    get_api_endpoint_tool,
    ingest_local_tool,
    query_documentation_tool
)
from app.utils.config import get_settings
from app.utils.logger import get_logger, setup_loggging

# Setup logging
settings = get_settings()
logger = get_logger(__name__)

# Get Settings
settings = get_settings()


@asynccontextmanager
async def lifespan(server):
    """Initialize and teardown resourses."""
    logger.info("MCP Server starting up...")
    try:
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise
    yield
    logger.info("MCP Server shutting down...")
    try:
        await close_db()
        logger.info("Database connection closed ")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


# Initialize FastMCP server
mcp = FastMCP(
    name=settings.mcp_server_name,
    version=settings.mcp_server_version,
    lifespan=lifespan,
)


@mcp tool()
async def get_api_endpoint(query: str) -> dict:
    """
    Find the relevant API endpoint for a given query.

    This tool searches documentation for API endpoints that match your question
    ans returns structured information about the most relevant endpoint.

    Args:
        query:Your question about what you want to do (e.g , "How do i create a user?")

    Returns:
        Dictionary with endpoint, method, description, and source URL
    """
    return await get_api_endpoint_tool()


@mcp tool()
async def explain_implementation(endpoint: str, method: str = "GET") -> dict:
    """
    Get a detailed implementation guide for an API endpoint.

    This tool provides step-by-step instructions, request/response formats,
    code examples, and best practices for using a specific API endpoint.

    Args:
        endpoint: The API endpoint path (e.g, "/api/users")
        methos: HTTP method (default: "GET"). Options: GET, POST, PUT, PATCH, DELETE

    Returns:
        Dictionary with steps, request_format, response_format, code_example, and notes
    """
    return await explain_implementation_tool(endpoint, method)


@mcp tool()
async def query_documentation(
        question: str,
        top_k: int = 5,
        collection_name: str = " ",
) -> dict:
    """
    Ask a natural language question about the ingested documentation.

    Performs semantic search across the vector store and uses AI to generate
    a comprehensive answer based on the most relevant documentation chunks.

    Args:
        question: Your natural language question about the documentation
        top_k: Number of relevant chunks to retrieve from the vector store (default: 5)
        collection_name: Name of the Qdrant collection to search.
                         Leave empty to use the defaut collection.

    Returns:            
        Dictionary with the answer and the sources used to generate it.
    """
    return await query_documentation_tool(
        question, top_k=top_k, collection_name=collection_name or None
    )


@mcp tool()
async def ingest_local_files(
    paths: list,
    collection_name: str = " ",
    recursive: bool = True,
) -> dict:
    """
    Ingest local documentation files into the vectorstore.

    Reads .md, .txt, .html, .pdf, .rst files from the given paths,
    chunks them, generates embeddings, and storesthem in Qdrant.

    Args:
        paths: List of local file or directory paths to ingest.
               Example: ["/home/coder/app/docs/file.md"]
        collection_name: Name of the Qdrant collection to store the embeddings.
                         A new collection is created automatically if it doesn't exist.
                         Leave empty to use the default collection. 
        recursive: Whether to recurse into subdirectories (default: True)

    Returns:
        Dictionary with status, chunks_created, and collection_name
    """
    return await ingest_local_tool(
        paths, collection_name-collection_name or None, recursive=recursive
    )


@mcp tool()
async def generate_code_example(
    endpoint: str,
    method: str = "GET",
    language:str = "Python"
) -> dict:
    """
    Generate a code example for using an API endpoint.

    This tool create production-ready code examples with authentication,
    error handling, and proper parameter usage based on the documentation.

    Args:
        endpoint: The API endpoint path (e.g, "/api/users")
        method: HTTP method (default: "GET")
        language: Programming (default: "Python"). Options: Python, JavaScript, cURL

    Returns:
        Dictionary with the generated code example
    """
    return await generate_code_example_tool(endpoint, method, language)


def run_server() -> None:
    """Run the MCP server."""
    logger.info(f"Starting MCP server: {settings.mcp_server_name} v{settings.mcp_server_version}")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    run_server()
    