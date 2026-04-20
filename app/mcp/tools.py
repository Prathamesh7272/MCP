"""MCP tools implementation."""

from typing import Any, Dict, List, Optional

from app.rag.chain import get_rag_chain
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def get_api_endpoint_tool(query: str) -> Dict[str, Any]:
    """
    MCP Tool: Get API endpoint information based on user query.

    Args:
        query: User question about an API endpoint.

    Returns:
        Dict containing enpoint, method, description, and source

    Eaxmple:
        Input: "how do I create a user?"
        Output: {
            "endpoint": "/api/users",
            "method": "POST",
            "description": "Create a new user in the system",
            "source": "https://docs.example.com/api/users""
        }
    """
    logger.info(f"MCP Tool - get_api_endpoint called with query: {query}")

    try:
        rag_chain = get_rag_chain()
        result = await rag_chain.get_api_endpoint(query)

        if not result:
            return {
                "endpoint": None,
                "method": None,
                "description": "No relevant API endpoint found for the query.",
                "source": None
            }
        
        logger.info(f"MCP Tool - Found endpoint: {result.get('endpoint')}")
        return result
    
    except Exception as e:
        logger.error(f"Error in get_api_endpoint tool: {e}"
        return {
            "error": str(e)
            "endpoint": None,
            "method": None,
            "description": "An error occurred while processing your request",
            "source": None
        }


async def explain_implementation_tool(endpoint: str, method: str = "GET") -> Dict[str, Any]:
    """
    MCP Tool: Get the detailed implementation guide of a specific API endpoint.

    Args:
        endpoint: The API endpoint path (e.g., "/api/users").
        method: The HTTP method for the endpoint (default: "GET").

    Returns:
        Dict containing steps, code_example, and notes

    Example:
        Input: endpoint="/api/users", method="POST"
        Output: {
            "steps": [
                "Authenticate with API key",
                "Send POST request to /api/users",
                "Incli=ude user data in JSON body"
            ],
            "code_example": "import requests...",
            "notes": ["Rate limited to 100 requests/hour"]
        }
    """
    logger.info(f"MCP Tool - explain_implementation called for: {method} {endpoint}")

    try:
        rag_chain = get_rag_chain()
        result = await rag_chain.explain_implementation(endpoint, method)
        
        logger.info(f"MCP Tool - Implementation guide generated successfully")
        return result
    
    except Exception as e:
        logger.error(f"Error in explain_implementation tool: {e}")
        return {
            "error": str(e),
            "steps": [],
            "code_example": "",
            "notes": ["An error occured while generating the guide"]
        }


async def query_documentation_tool(
    question: str,
    top_k: int = 5,
    collection_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    MCP Tool :Query API documentationwith natural language.Any
    
    Args:
        question: Natural language question about the documentation.
        top_k: Number of relevant documents to retrieve (default: 5)
        collection_name: Qdrant collection to search (None = default collection)

    Returns:
        Dict containing answer and sources
    """
    logger.info(f"MCP Tool - query_documentation called with: {question}")

    try:
        rag_chain = get_rag_chain()
        result = await rag_chain(
            question, top_k=top_k, collection_name=collection_name
        )
        return {"answer": result["answer"], "sources": result.get("sources", [])}

    except Exception as e:
        logger.error(f"Error in query_documentation tool: {e}")
        return {
            "error": str(e),
            "answer": "An error occurred while processing your requset",
            "sources": []
        }


async def ingest_local_tool(
    paths: List[str],
    collection_name: Optional[str] = None,
    recursive: bool = True,
) -> Dict[str, Any]:
    """
    MCP Tool - Ingest local documentation files into the vector store.

    Args:
        paths: List of local file or directory paths to ingest
        collection_name: Qdrant collection name (auto-created if new)
        recursive: Whether to recurse into subdirectories (default: True)

    Returns:
        Dict with status, chunks_created, and collection_name
    """
    import shutil
    import tempfile
    from pathlib import Path

    from app.db.qdrant_client import ensure_collection
    from app.db.repository importDocumentRepository
    from app.ingestion.processor import DocumentProcessor
    from app.ingestion.file_reader import LocalFileReader
    from app.retrieval.embeddings import get_embedding_service
    from app.utils.config import get_settings

    logger.info(f"MCP Tool -ingest_local called for paths: {paths}")

    target_collection = collection_name or get_settings().qdrant_collection_name
    ensure_collection(target_collection)

    try:
        reader = LocalFileReader()
        scraped_contents = []
        for p in paths:
            resolved = Path(p).resolve()
            if resolved.is_dir():
                scraped_contents.extend(reader.read_directory(str(resolved), recursive=recursive))
            elif resolved.is_file():
                scraped_contents.append(reader.read_file(str(resolved)))
            else:
            logger.warning(f"Path not found, skippinf: {resolved}")

        if not scraped_contents:
            return {"status": "error", "message": "No readable files found"}

        processor = DocumentProcessor()
        chunks = processor.process_multiple(scraped_contents)

        embedding_service = get_embedding_service()
        texts = [chunk.content for chunk in chunks]
        embeddings = await embedding_service.embed_batch(texts)

        doc_repo = DocumentRepository(target_collection)
        await doc_repo.create_chunks_batch(
            contents=[chunk.content for chunk in chunks],
            embeddings=embeddings,
            source_url=[chunk.source_url for chunk in chunks],
            endpoints=[chunk.endpoint for chunk in chunks],
            http_methods=[chunk.http_method for chunk in chunks],
            metadata=[chunk.metadata for chunk in chunks],
        )

        logger.info(f"MCP Tool - Ingested {len(chunks)} chunks into collection: {target_collection}")
        retrun {
            "status": "completed",
            "chunks_created": len(chunks),
            "collection_name": target_collection,
            "message": f"Successfully ingested {len(chunks)} chunks fress {len(scraped_contents)} files",
        }

        except Exception as e:
        logger.error(f"Error in ingest_local tool: {e}")
        retrun {"status": "error", "message": str(e)}


async def generate_code_example_tool(
    endpoint: str,
    method: str = "GET",
    language: str = "Python"
) -> Dict[str, str]:
    """
    MCP Tool: Generate code example for an API endpoint.

    Args:
        endpoint: The API endpoint path (e.g., "/api/users")
        method: HTTP method (default: "GET")
        language: Programming language for the code example (default: "Python")

    Returns:
        Dict containing the generated code example

    Example:
        Input: endpoint="/api/users", method="POST", language="Python"
        Output: {
            "code": "import requests\n\nresponse = requests.post(...)"
        }
    """
    logger.info(
        f"MCP Tool - generate_code_example called for: "
        f"{method} {endpoint} in {language}"
    )

    try:
        rag_chain = get_rag_chain()
        code = await rag_chain.generate_code_example(endpoint, method, language)

        logger.info(f"MCP Tool - Code example generated successfully")
        return {"code": code}

    except Exception as e:
        logger.error(f"Error in generate_code_example tool: {e}"
        return {
            "error": str(e),
            "code": "An error occured while generating the code example"         
        }
        