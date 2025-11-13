"""
PDF document loading utilities.

This module provides a PDFDocumentLoader class for loading and parsing PDF files
into Document objects with rich metadata.
"""

import logging
import os
from pathlib import Path
from typing import List

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

# Configure logging
logger = logging.getLogger(__name__)


class PDFDocumentLoader:
    """
    Loader for PDF documents that extracts text and metadata.

    This class wraps PyPDFLoader to provide robust PDF loading with error handling,
    metadata enrichment, and validation. Each page is loaded as a separate Document
    with page numbers and source information.

    Example:
        >>> loader = PDFDocumentLoader()
        >>> documents = loader.load("research_paper.pdf")
        >>> print(f"Loaded {len(documents)} pages")
        >>> print(documents[0].metadata)
        {'source': 'research_paper.pdf', 'page': 0, 'file_type': 'pdf'}
    """

    def load(self, file_path: str) -> List[Document]:
        """
        Load a PDF file and return its pages as Document objects.

        This method reads a PDF file, extracts text from each page, and creates
        Document objects with enriched metadata including filename, page numbers,
        and file type. It handles various error conditions gracefully.

        Args:
            file_path: Path to the PDF file to load. Can be absolute or relative.

        Returns:
            List of Document objects, one per page. Each Document contains:
                - page_content: Extracted text from the page
                - metadata: Dict with 'source' (filename), 'page' (0-indexed), 'file_type'
            Returns empty list if loading fails.

        Error Handling:
            - File not found: Logs error and returns empty list
            - Corrupted PDF: Logs error and returns empty list
            - Empty PDF: Logs warning and returns empty list
            - Permission denied: Logs error and returns empty list
            - Other errors: Logs exception details and returns empty list

        Example:
            >>> loader = PDFDocumentLoader()
            >>> docs = loader.load("/path/to/document.pdf")
            >>> if docs:
            ...     print(f"Successfully loaded {len(docs)} pages")
            ...     print(f"First page preview: {docs[0].page_content[:100]}")
        """
        try:
            # Validate file path
            if not file_path:
                logger.error("load() called with empty file_path")
                return []

            file_path = str(file_path).strip()
            path_obj = Path(file_path)

            # Check if file exists
            if not path_obj.exists():
                logger.error(f"PDF file not found: {file_path}")
                return []

            # Check if it's a file (not a directory)
            if not path_obj.is_file():
                logger.error(f"Path is not a file: {file_path}")
                return []

            # Check file permissions
            if not os.access(file_path, os.R_OK):
                logger.error(f"Permission denied reading file: {file_path}")
                return []

            # Check file extension
            if path_obj.suffix.lower() != '.pdf':
                logger.warning(
                    f"File does not have .pdf extension: {file_path}. "
                    f"Attempting to load anyway..."
                )

            # Get file size for logging
            file_size = path_obj.stat().st_size
            logger.debug(f"Loading PDF: {file_path} ({file_size:,} bytes)")

            # Load PDF using PyPDFLoader
            loader = PyPDFLoader(file_path)
            documents = loader.load()

            # Check if PDF is empty
            if not documents:
                logger.warning(f"PDF file is empty (0 pages): {file_path}")
                return []

            # Enrich metadata for each page
            filename = path_obj.name
            enriched_documents = []

            for doc in documents:
                # Create enhanced metadata
                enhanced_metadata = {
                    "source": filename,
                    "page": doc.metadata.get("page", 0),
                    "file_type": "pdf",
                    "file_path": str(path_obj.absolute()),
                }

                # Preserve any additional metadata from PyPDFLoader
                for key, value in doc.metadata.items():
                    if key not in enhanced_metadata:
                        enhanced_metadata[key] = value

                # Create new document with enhanced metadata
                enriched_doc = Document(
                    page_content=doc.page_content,
                    metadata=enhanced_metadata
                )
                enriched_documents.append(enriched_doc)

            # Log success
            total_chars = sum(len(doc.page_content) for doc in enriched_documents)
            logger.info(
                f"Successfully loaded PDF: {filename} - "
                f"{len(enriched_documents)} pages, {total_chars:,} characters"
            )

            # Log per-page statistics at debug level
            if logger.isEnabledFor(logging.DEBUG):
                for i, doc in enumerate(enriched_documents):
                    logger.debug(
                        f"  Page {i}: {len(doc.page_content)} chars"
                    )

            return enriched_documents

        except FileNotFoundError as e:
            logger.error(f"File not found: {file_path} - {e}")
            return []

        except PermissionError as e:
            logger.error(f"Permission denied accessing file: {file_path} - {e}")
            return []

        except Exception as e:
            # Catch PDF parsing errors, corrupted files, and other exceptions
            error_msg = str(e).lower()

            if any(keyword in error_msg for keyword in ['corrupt', 'damaged', 'invalid', 'decrypt']):
                logger.error(
                    f"Corrupted or invalid PDF file: {file_path} - {e}",
                    exc_info=True
                )
            else:
                logger.error(
                    f"Unexpected error loading PDF: {file_path} - {e}",
                    exc_info=True
                )

            return []
