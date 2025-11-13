"""
Document chunking utilities for splitting documents into manageable pieces.

This module provides a ChunkingStrategy class that splits documents into smaller
chunks while preserving metadata and maintaining semantic coherence.
"""

import logging
import os
from typing import List

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# Configure logging
logger = logging.getLogger(__name__)


class ChunkingStrategy:
    """
    Strategy for splitting documents into chunks for embedding and retrieval.

    This class uses RecursiveCharacterTextSplitter to intelligently split documents
    at natural boundaries (paragraphs, sentences, etc.) while maintaining configurable
    chunk sizes and overlaps. Metadata from original documents is preserved in all chunks.

    Attributes:
        chunk_size: Maximum size of each chunk in characters
        chunk_overlap: Number of overlapping characters between consecutive chunks
        separators: List of delimiters to try when splitting, in order of preference
        splitter: The configured RecursiveCharacterTextSplitter instance
    """

    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None,
        separators: List[str] = None,
    ):
        """
        Initialize the chunking strategy with configuration.

        Args:
            chunk_size: Maximum characters per chunk. Defaults to CHUNK_SIZE env var or 1000.
            chunk_overlap: Overlapping characters between chunks. Defaults to CHUNK_OVERLAP env var or 200.
            separators: List of split delimiters in priority order. Defaults to
                ["\n\n", "\n", ". ", " ", ""] for natural text boundaries.
        """
        # Load configuration from environment or use defaults
        self.chunk_size = chunk_size or int(os.getenv("CHUNK_SIZE", "1000"))
        self.chunk_overlap = chunk_overlap or int(os.getenv("CHUNK_OVERLAP", "200"))
        self.separators = separators or ["\n\n", "\n", ". ", " ", ""]

        # Validate configuration
        if self.chunk_size <= 0:
            raise ValueError(f"chunk_size must be positive, got {self.chunk_size}")
        if self.chunk_overlap < 0:
            raise ValueError(f"chunk_overlap must be non-negative, got {self.chunk_overlap}")
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError(
                f"chunk_overlap ({self.chunk_overlap}) must be less than "
                f"chunk_size ({self.chunk_size})"
            )

        # Initialize the text splitter
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=self.separators,
            length_function=len,
            is_separator_regex=False,
        )

        logger.info(
            f"Initialized ChunkingStrategy with chunk_size={self.chunk_size}, "
            f"chunk_overlap={self.chunk_overlap}"
        )

    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split a list of documents into smaller chunks while preserving metadata.

        This method processes each document through the text splitter, maintaining
        all original metadata (filename, page numbers, etc.) in the resulting chunks.
        It provides logging for transparency and handles empty or invalid documents.

        Args:
            documents: List of Document objects to chunk. Each should have page_content
                and metadata fields.

        Returns:
            List of Document chunks, each with preserved metadata from the source document.
            Returns empty list if input is empty.

        Raises:
            ValueError: If documents list contains invalid Document objects
            TypeError: If documents parameter is not a list

        Example:
            >>> strategy = ChunkingStrategy(chunk_size=500, chunk_overlap=50)
            >>> docs = [Document(page_content="Long text...", metadata={"source": "file.pdf"})]
            >>> chunks = strategy.chunk_documents(docs)
            >>> len(chunks) > len(docs)  # More chunks than original documents
            True
        """
        if not isinstance(documents, list):
            raise TypeError(f"documents must be a list, got {type(documents)}")

        if not documents:
            logger.warning("chunk_documents called with empty document list")
            return []

        # Validate all documents
        for i, doc in enumerate(documents):
            if not isinstance(doc, Document):
                raise ValueError(
                    f"Document at index {i} is not a Document object, got {type(doc)}"
                )
            if not hasattr(doc, "page_content") or not isinstance(doc.page_content, str):
                raise ValueError(
                    f"Document at index {i} has invalid or missing page_content"
                )

        try:
            # Split documents into chunks
            logger.debug(f"Chunking {len(documents)} documents...")
            chunks = self.splitter.split_documents(documents)

            # Log chunking statistics
            total_chars_before = sum(len(doc.page_content) for doc in documents)
            total_chars_after = sum(len(chunk.page_content) for chunk in chunks)

            logger.info(
                f"Split {len(documents)} documents ({total_chars_before:,} chars) "
                f"into {len(chunks)} chunks ({total_chars_after:,} chars)"
            )

            # Log per-document statistics
            if logger.isEnabledFor(logging.DEBUG):
                for doc in documents:
                    source = doc.metadata.get("source", "unknown")
                    doc_chunks = [
                        c for c in chunks
                        if c.metadata.get("source") == doc.metadata.get("source")
                    ]
                    logger.debug(
                        f"  {source}: {len(doc.page_content):,} chars -> {len(doc_chunks)} chunks"
                    )

            return chunks

        except Exception as e:
            logger.error(f"Error during document chunking: {e}", exc_info=True)
            raise RuntimeError(f"Failed to chunk documents: {e}") from e
