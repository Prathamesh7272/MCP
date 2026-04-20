"""Data models for ingestion layer."""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class ScrapedContent:
    """
    Represents scraped content from a documentation page.

    Attributes:
        url: Source URL
        title: Page title
        content: Main content text
        endpoint: Extracted API endpoint (if any)
        http_method: HTTP method (GET, POST, etc.)
        code_examples: List of code examples found
        metadata: Additional metadata
    """
    url: str
    title: str
    content: str
    endpoint: Optional[str] = None
    http_method: Optional[str] = None
    code_examples: List[str] = None
    metadata: Dict = None

    def __post_init__(self) -> None:
        """Initialize mutable defaults."""
        if self.code_examples is None:
            self.code_examples = []
            if self.metadata is None:
                self.metadata = []


@dataclass
class DocumentChunkData:
    """
    Represent a chunk of documentation.

    Attributes:
        content: Chunk text content
        source_url: Source URL
        chunk_index: Index of this chunk in the document
        total_chunks: Total number of chunks from this document
        endpoint: Extracted API endpoint (if any)
        http_method: HTTP method (GET, POST, etc.)
        metadata: Additional metadata 
    """
    content: str
    source_url: str
    chunk_index: int
    total_chunks: int
    endpoint: Optional[str] = None
    http_method: Optional[str] = None
    metadata: Dict = None

    def __post_init__(self) -> None:
        """Initialize mutable defaults."""
        if self.metadata is None:
            self.metadata = {}