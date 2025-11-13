"""
Text document loading utilities.

This module provides a TextDocumentLoader class for loading and parsing
plain text files into Document objects with rich metadata.
"""

import logging
import os
from pathlib import Path
from typing import List

from langchain_community.document_loaders import TextLoader
from langchain_core.documents import Document

# Configure logging
logger = logging.getLogger(__name__)


class TextDocumentLoader:
    """
    Loader for plain text documents that extracts text and metadata.

    This class wraps TextLoader to provide robust text file loading with error
    handling, metadata enrichment, and validation. The entire text file is loaded
    as a single Document.

    Example:
        >>> loader = TextDocumentLoader()
        >>> documents = loader.load("notes.txt")
        >>> print(f"Loaded {len(documents)} documents")
        >>> print(documents[0].metadata)
        {'source': 'notes.txt', 'file_type': 'text'}
    """

    def load(self, file_path: str) -> List[Document]:
        """
        Load a text file and return it as a Document object.

        This method reads a plain text file, extracts its content, and creates
        a Document object with enriched metadata including filename and file type.
        It handles various error conditions gracefully.

        Args:
            file_path: Path to the text file to load. Can be absolute or relative.

        Returns:
            List containing a single Document object with:
                - page_content: Extracted text from the file
                - metadata: Dict with 'source' (filename), 'file_type' ('text')
            Returns empty list if loading fails.

        Error Handling:
            - File not found: Logs error and returns empty list
            - Encoding errors: Logs error and returns empty list
            - Empty file: Logs warning and returns empty list
            - Permission denied: Logs error and returns empty list
            - Other errors: Logs exception details and returns empty list

        Example:
            >>> loader = TextDocumentLoader()
            >>> docs = loader.load("/path/to/document.txt")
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
                logger.error(f"Text file not found: {file_path}")
                return []

            # Check if it's a file (not a directory)
            if not path_obj.is_file():
                logger.error(f"Path is not a file: {file_path}")
                return []

            # Check file permissions
            if not os.access(file_path, os.R_OK):
                logger.error(f"Permission denied reading file: {file_path}")
                return []

            # Get file size for logging
            file_size = path_obj.stat().st_size
            logger.debug(f"Loading text file: {file_path} ({file_size:,} bytes)")

            # Check if file is empty
            if file_size == 0:
                logger.warning(f"Text file is empty: {file_path}")
                return []

            # Load text using TextLoader
            # TextLoader will attempt UTF-8 by default and handle encoding issues
            loader = TextLoader(file_path)
            documents = loader.load()

            # Check if loader returned empty result
            if not documents:
                logger.warning(f"Text loader returned no documents: {file_path}")
                return []

            # Enrich metadata
            filename = path_obj.name
            enriched_documents = []

            for doc in documents:
                # Create enhanced metadata
                enhanced_metadata = {
                    "source": filename,
                    "file_type": "text",
                    "file_path": str(path_obj.absolute()),
                }

                # Preserve any additional metadata from TextLoader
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
                f"Successfully loaded text file: {filename} - "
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
                f"Unable to decode file (encoding issue): {file_path} - {e}. "
                f"File may not be plain text or uses unsupported encoding.",
                exc_info=True
            )
            return []

        except Exception as e:
            # Catch parsing errors, corrupted files, and other exceptions
            error_msg = str(e).lower()

            if any(keyword in error_msg for keyword in ['encoding', 'decode', 'codec']):
                logger.error(
                    f"Encoding error reading text file: {file_path} - {e}",
                    exc_info=True
                )
            elif any(keyword in error_msg for keyword in ['corrupt', 'damaged', 'invalid']):
                logger.error(
                    f"Corrupted or invalid text file: {file_path} - {e}",
                    exc_info=True
                )
            else:
                logger.error(
                    f"Unexpected error loading text file: {file_path} - {e}",
                    exc_info=True
                )

            return []
