"""Local file reader module for documentation ingestion."""

import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.ingestion.models import ScrapedContent
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Supported file extensions
SUPPORTED_EXTENSIONS = { ".md", ".txt", ".html", ".htm", ".pdf", ".docx", ".pptx", ".rst", ".py", ".yaml", ".yml", }


class LocalFileReader:
    """Reader for local documentation and code files."""

    HTTP_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]

    def read_file(self, file_path: str) -> ScrapedContent:
        """
        Read a single local file and return a structured ScrapedContent object.
        
        Args:
            file_path: Path to the file

        Returns:
            ScrapedContent with extracted text

        Raises:
            FileNotFoundError: If file does not exist
            ValueError: If file type is not suppoerted
        """
        path = Path(file_path).resolve()

        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        ext = path.suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type '{ext}'. Supported extensions: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            )

        logger.info(f"Reading local file: {path}")

        if ext in {".html", ".htm"}:
            content = self._read_html(path)
        elif ext == ".pdf":
            content = self._read_pdf(path)
        elif ext == ".docx":
            content = self._read_docx(path)
        elif ext == ".pptx":
            content = self._read_pptx(path)
        elif ext in {".md", ".rst"}:
            content = self._read_markdown(path)
        elif ext in {".txt", ".py", ".yaml", ".yml"}:
            content = self._read_text(path)
        else:
            raise ValueError(f"No reader implemented for file type '{ext}'.")

        title = self._extract_title(content, path)
        endpoint, http_method = self._extract_endpoint(content)
        code_examples = self._extract_code_examples(content, ext)

        metadata = {
            "title": title,
            "file_path": str(path),
            "file_type": ext,
            "content_length": len(content),
        }

        scraped = ScrapedContent(
            url=str(path),
            title=title,
            content=content,
            endpoint=endpoint,
            http_method=http_method,
            code_examples=code_examples,
            metadata=metadata,
        )

        logger.info(f"Read {path}: {len(content)} chars")
        return scraped

    def read_directory(
            self,
            dir_path: str, 
            recursive: bool = True
        ) -> List[ScrapedContent]:
        """
        Read all supported files from a directory.
        
        Args:
            dir_path: Path to the directory
            recursive: Whether to traverse subdirectories

        Returns:
            List of ScrapedContent from all readable files
        """
        root = Path(dir_path).resolve()
        if not root.is_dir():
            raise NotADirectoryError(f"Not a directory: {root}")

        results: List[ScrapedContent] = []
        pattern = "**/*" if recursive else "*"

        for path in sorted(root.glob(pattern)):
            if not path.is_file():
                continue
            if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            try:
                results.append(self.read_file(str(path)))
            except Exception as e:
                logger.error(f"Failed to read {path}: {e}")

        logger.info(
            f"Read {len(results)} files from {root}"
        )
        return results
    
    # -- private helpers --------------------------------

    def _read_text(self, path: Path) -> str:
        """Read plain text from a file using UTF-8 with replacement for invalid bytes."""
        return path.read_text(encoding="utf-8", errors="replace")

    def _read_markdown(self, path: Path) -> str:
        """Read plain text from a file using UTF-8 with replacement for invalid bytes."""
        return path.read_text(encoding="utf-8", errors="replace")

    def _read_html(self, path: Path) -> str:
        """Extract text from HTML, removing scripts, styles, and navigation content."""
        try:
            from bs4 import BeautifulSoup
        except ImportError as e:
            raise RuntimeError("BeautifulSoup is required to parse HTML files") from e

        html = self._read_text(path)
        soup = BeautifulSoup(html, "html.parser")

        for tag_name in ("script", "style", "nav", "footer", "header", "aside"):
            for tag in soup.find_all(tag_name):
                tag.decompose()

        body = soup.body or soup
        parts: List[str] = []

        for element in body.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "pre", "li"]):
            text = element.get_text(separator=" ", strip=True)
            if text:
                parts.append(text)

        return "\n\n".join(parts).strip()

    def _read_pdf(self, path: Path) -> str:
        """Extract text from a PDF file using PyPDF2."""
        try:
            from PyPDF2 import PdfReader
        except ImportError as exc:
            raise RuntimeError("PyPDF2 is required to parse PDF files") from exc

        reader = PdfReader(str(path))
        pages: List[str] = []

        for page in reader.pages:
            text = page.extract_text() or ""
            if text.strip():
                pages.append(text.strip())

        return "\n\n".join(pages).strip()

    def _read_docx(self, path: Path) -> str:
        """Extract text from a DOCX file using python-docx."""
        try:
            from docx import Document
        except ImportError as exc:
            raise RuntimeError("python-docx is required to parse DOCX files") from exc

        doc = Document(str(path))
        parts: List[str] = []

        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                parts.append(text)

        for table in doc.tables:
            for row in table.rows:
                row_text = "\t".join(cell.text.strip() for cell in row.cells)
                if row_text.strip():
                    parts.append(row_text)

        return "\n\n".join(parts).strip()

    def _read_pptx(self, path: Path) -> str:
        """Extract text from a PowerPoint file using python-pptx."""
        try:
            from pptx import Presentation
        except ImportError as exc:
            raise RuntimeError("python-pptx is required to parse PPTX files") from exc

        presentation = Presentation(str(path))
        parts: List[str] = []

        for slide_index, slide in enumerate(presentation.slides, start=1):
            slide_parts: List[str] = []

            for shape in slide.shapes:
                if hasattr(shape, "has_text_frame") and shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        text = paragraph.text.strip()
                        if text:
                            slide_parts.append(text)

                if hasattr(shape, "has_table") and shape.has_table:
                    for row in shape.table.rows:
                        row_text = "\t".join(cell.text.strip() for cell in row.cells)
                        if row_text.strip():
                            slide_parts.append(row_text)

            if slide_parts:
                parts.append(f"Slide {slide_index}\n" + "\n".join(slide_parts))

        return "\n\n".join(parts).strip()

    def _extract_title(self, content: str, path: Path) -> str:
        """Attempt to derive a title from the file content or filename."""
        match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
        if match:
            return match.group(1).strip()

        return path.stem.replace("_", " ").replace("-", " ").title()

    def _extract_endpoint(self, content: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract a likely API endpoint and HTTP method from text."""
        pattern = (
            r"\b(" + "|".join(self.HTTP_METHODS) + r")\s+(/[\w\-/{}:]+)"
        )
        matches = re.findall(pattern, content, re.IGNORECASE)
        if matches:
            http_method, endpoint = matches[0]
            return endpoint, http_method.upper()

        path_pattern = r"/(api|v\d+)/[\w\-/():]+"
        path_matches = re.findall(path_pattern, content)
        if path_matches:
            return f"/{path_matches[0]}", None

        return None, None

    def _extract_code_examples(self, content: str, ext: str) -> List[str]:
        """Collect code examples from fenced blocks or common HTTP snippets."""
        examples: List[str] = []
        if ext in (".md", ",rst"):
            # Fetch code blocks: ˙˙˙...˙˙˙ 
            blocks = re.findall(
                r"˙˙˙[\w]*\n(.*?)˙˙˙", content, re.DOTALL
            )
            for block in blocks:
                block = block.strip()
                if block and len(block) > 10:
                    examples.append(block)
        return examples[:10]
