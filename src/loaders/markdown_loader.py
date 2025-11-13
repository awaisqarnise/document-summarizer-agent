"""
Markdown document loading utilities.

This module provides a MarkdownDocumentLoader class for loading and parsing
Markdown files into Document objects with rich metadata.
"""

import logging
import os
from pathlib import Path
from typing import List

from langchain_community.document_loaders import UnstructuredMarkdownLoader
from langchain_core.documents import Document

# Configure logging
logger = logging.getLogger(__name__)


class MarkdownDocumentLoader:
    """
    Loader for Markdown documents that extracts text and metadata.

    This class wraps UnstructuredMarkdownLoader to provide robust Markdown loading
    with error handling, metadata enrichment, and validation. The entire Markdown
    file is loaded as a single Document.

    Example:
        >>> loader = MarkdownDocumentLoader()
        >>> documents = loader.load("README.md")
        >>> print(f"Loaded {len(documents)} documents")
        >>> print(documents[0].metadata)
        {'source': 'README.md', 'file_type': 'markdown'}
    """

    def load(self, file_path: str) -> List[Document]:
        """
        Load a Markdown file and return it as a Document object.

        This method reads a Markdown file, extracts its content, and creates
        a Document object with enriched metadata including filename and file type.
        It handles various error conditions gracefully.

        Args:
            file_path: Path to the Markdown file to load. Can be absolute or relative.

        Returns:
            List containing a single Document object with:
                - page_content: Extracted text from the Markdown file
                - metadata: Dict with 'source' (filename), 'file_type' ('markdown')
            Returns empty list if loading fails.

        Error Handling:
            - File not found: Logs error and returns empty list
            - Corrupted file: Logs error and returns empty list
            - Empty file: Logs warning and returns empty list
            - Permission denied: Logs error and returns empty list
            - Other errors: Logs exception details and returns empty list

        Example:
            >>> loader = MarkdownDocumentLoader()
            >>> docs = loader.load("/path/to/document.md")
            >>> if docs:
            ...     print(f"Successfully loaded document")
            ...     print(f"Content preview: {docs[0].page_content[:100]}")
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
                logger.error(f"Markdown file not found: {file_path}")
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
            if path_obj.suffix.lower() not in ['.md', '.markdown']:
                logger.warning(
                    f"File does not have .md or .markdown extension: {file_path}. "
                    f"Attempting to load anyway..."
                )

            # Get file size for logging
            file_size = path_obj.stat().st_size
            logger.debug(f"Loading Markdown: {file_path} ({file_size:,} bytes)")

            # Check if file is empty
            if file_size == 0:
                logger.warning(f"Markdown file is empty: {file_path}")
                return []

            # Load Markdown using UnstructuredMarkdownLoader
            loader = UnstructuredMarkdownLoader(file_path)
            documents = loader.load()

            # Check if loader returned empty result
            if not documents:
                logger.warning(f"Markdown loader returned no documents: {file_path}")
                return []

            # Enrich metadata
            filename = path_obj.name
            enriched_documents = []

            for doc in documents:
                # Create enhanced metadata
                enhanced_metadata = {
                    "source": filename,
                    "file_type": "markdown",
                    "file_path": str(path_obj.absolute()),
                }

                # Preserve any additional metadata from UnstructuredMarkdownLoader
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
                f"Successfully loaded Markdown: {filename} - "
                f"{len(enriched_documents)} document(s), {total_chars:,} characters"
            )

            if logger.isEnabledFor(logging.DEBUG):
                for i, doc in enumerate(enriched_documents):
                    logger.debug(
                        f"  Document {i}: {len(doc.page_content)} chars"
                    )

            return enriched_documents

        except FileNotFoundError as e:
            logger.error(f"File not found: {file_path} - {e}")
            return []

        except PermissionError as e:
            logger.error(f"Permission denied accessing file: {file_path} - {e}")
            return []

        except UnicodeDecodeError as e:
            logger.error(
                f"Unable to decode file (encoding issue): {file_path} - {e}",
                exc_info=True
            )
            return []

        except Exception as e:
            # Catch parsing errors, corrupted files, and other exceptions
            error_msg = str(e).lower()

            if any(keyword in error_msg for keyword in ['corrupt', 'damaged', 'invalid', 'decode']):
                logger.error(
                    f"Corrupted or invalid Markdown file: {file_path} - {e}",
                    exc_info=True
                )
            else:
                logger.error(
                    f"Unexpected error loading Markdown: {file_path} - {e}",
                    exc_info=True
                )

            return []
