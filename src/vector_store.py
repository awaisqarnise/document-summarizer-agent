"""
Vector store management for document embeddings.

This module provides a VectorStoreManager class that wraps Chroma DB operations
for storing and retrieving document embeddings using OpenAI embeddings.
"""

import logging
import os
from typing import List, Optional

# Note: Chroma telemetry may show harmless error messages like:
# "Failed to send telemetry event: capture() takes 1 positional argument..."
# These errors are due to a version mismatch in Chroma's telemetry client
# and do not affect functionality. They can be safely ignored.

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

# Configure logging
logger = logging.getLogger(__name__)


class VectorStoreManager:
    """
    Manages vector storage and similarity search using Chroma DB and OpenAI embeddings.

    This class handles:
    - Embedding documents using OpenAI's text-embedding models
    - Storing embeddings in Chroma vector database
    - Similarity search with configurable thresholds
    - Session-based collection management

    The vector store operates in-memory by default for fast access during a session.
    Each session gets its own collection to avoid cross-contamination.

    Attributes:
        session_id: Unique identifier for this session
        collection_name: Chroma collection name (f"docs_{session_id}")
        embeddings: OpenAI embeddings instance
        vectorstore: Chroma vector store instance

    Example:
        >>> # Initialize with session ID
        >>> vector_store = VectorStoreManager(session_id="session_123")
        >>>
        >>> # Add documents (automatically embeds and stores)
        >>> vector_store.add_documents(chunked_documents)
        >>>
        >>> # Search for similar documents
        >>> results = vector_store.similarity_search(
        ...     query="How does authentication work?",
        ...     k=5,
        ...     threshold=0.70
        ... )
        >>>
        >>> # Clear for new session
        >>> vector_store.clear()
    """

    def __init__(self, session_id: str):
        """
        Initialize the vector store manager.

        Sets up OpenAI embeddings and creates an in-memory Chroma collection
        for the session. The collection name is prefixed with the session ID
        to enable session isolation.

        Args:
            session_id: Unique identifier for this session. Used to create
                a unique collection name.

        Raises:
            ValueError: If OPENAI_API_KEY is not set in environment
            Exception: If initialization of embeddings or vector store fails

        Example:
            >>> vector_store = VectorStoreManager(session_id="user_abc_123")
        """
        self.session_id = session_id
        self.collection_name = f"docs_{session_id}"

        # Validate API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY not found in environment. "
                "Please set it in your .env file."
            )

        # Get embedding model from environment or use default
        embedding_model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

        logger.info(f"Initializing VectorStoreManager for session: {session_id}")
        logger.info(f"Using embedding model: {embedding_model}")

        try:
            # Initialize OpenAI embeddings
            self.embeddings = OpenAIEmbeddings(
                model=embedding_model,
                openai_api_key=api_key
            )

            # Initialize Chroma with persistent storage
            # Using cosine similarity for better semantic matching
            # Cosine range: 0-2, where lower = more similar (0 = identical, 2 = opposite)
            # After conversion to similarity: 0-1, where higher = more similar
            # Typical good matches: 0.7-0.9 after conversion

            # Set persist directory for each session
            persist_dir = f"./chroma_db_{session_id}"

            self.vectorstore: Optional[Chroma] = Chroma(
                collection_name=self.collection_name,
                embedding_function=self.embeddings,
                persist_directory=persist_dir,  # Persistent storage
                collection_metadata={"hnsw:space": "cosine"}  # Use cosine similarity
            )

            logger.info(
                f"Vector store initialized: collection='{self.collection_name}', "
                f"persist_dir='{persist_dir}'"
            )

        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}", exc_info=True)
            raise

    def add_documents(self, documents: List[Document]) -> None:
        """
        Add documents to the vector store.

        Embeds the documents using OpenAI embeddings and stores them in Chroma.
        This operation calls the OpenAI API, so it may be subject to rate limits.

        Args:
            documents: List of Document objects to embed and store. These should
                be chunked documents ready for embedding.

        Raises:
            ValueError: If documents list is empty
            Exception: If embedding or storage fails (e.g., API rate limit,
                authentication error, network issues)

        Example:
            >>> documents = [
            ...     Document(page_content="Text chunk 1", metadata={"source": "doc.pdf"}),
            ...     Document(page_content="Text chunk 2", metadata={"source": "doc.pdf"})
            ... ]
            >>> vector_store.add_documents(documents)
        """
        if not documents:
            raise ValueError("Cannot add empty documents list to vector store")

        num_docs = len(documents)
        logger.info(f"Adding {num_docs} documents to vector store...")

        try:
            # Add documents to Chroma (automatically embeds them)
            self.vectorstore.add_documents(documents)

            # Note: Chroma 0.4.x+ automatically persists documents to disk
            # No need for manual .persist() call

            logger.info(f"Added {num_docs} documents to vector store (auto-persisted)")

        except Exception as e:
            # Log detailed error information
            error_msg = str(e).lower()

            if "rate limit" in error_msg or "429" in error_msg:
                logger.error(
                    f"OpenAI API rate limit exceeded while embedding documents: {e}",
                    exc_info=True
                )
                raise Exception(
                    "Rate limit exceeded. Please wait a moment and try again."
                ) from e

            elif "authentication" in error_msg or "401" in error_msg:
                logger.error(
                    f"OpenAI API authentication failed: {e}",
                    exc_info=True
                )
                raise Exception(
                    "Authentication failed. Please check your OPENAI_API_KEY."
                ) from e

            else:
                logger.error(
                    f"Failed to add documents to vector store: {e}",
                    exc_info=True
                )
                raise

    def similarity_search(
        self,
        query: str,
        k: int = 5,
        threshold: float = 0.70
    ) -> List[Document]:
        """
        Search for documents similar to the query.

        Embeds the query using OpenAI and searches the vector store for the most
        similar documents. Results are filtered by similarity score to ensure
        relevance.

        Args:
            query: The search query string
            k: Maximum number of results to return (default: 5)
            threshold: Minimum similarity score (0-1) for results (default: 0.70).
                Only documents with similarity >= threshold are returned.

        Returns:
            List of Document objects that match the query above the threshold,
            sorted by similarity (most similar first). May be empty if no results
            meet the threshold.

        Raises:
            ValueError: If query is empty or k is invalid
            Exception: If embedding or search fails

        Example:
            >>> results = vector_store.similarity_search(
            ...     query="How to configure authentication?",
            ...     k=5,
            ...     threshold=0.70
            ... )
            >>> print(f"Found {len(results)} relevant chunks")
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")

        if k <= 0:
            raise ValueError(f"k must be positive, got {k}")

        if not (0 <= threshold <= 1):
            raise ValueError(f"threshold must be between 0 and 1, got {threshold}")

        logger.info(f"Searching vector store: query='{query[:50]}...', k={k}, threshold={threshold}")

        try:
            # Perform similarity search with scores
            results_with_scores = self.vectorstore.similarity_search_with_score(
                query=query,
                k=k
            )

            # Log all scores before filtering
            if results_with_scores:
                raw_scores = [score for _, score in results_with_scores[:k]]
                # Convert cosine distance to similarity scores for easier interpretation
                # Cosine distance: 0 = identical, 2 = opposite
                # Similarity: 1 = identical, 0 = opposite
                converted_scores = [1.0 - (score / 2.0) for score in raw_scores]
                logger.info(f"Raw similarity scores (cosine distance): {raw_scores}")
                logger.info(f"Converted to similarity (0-1): {[f'{s:.4f}' for s in converted_scores]}")
            else:
                logger.info("No results returned from vector search")

            # Filter by threshold (Chroma uses distance, lower is more similar)
            # For cosine distance: range 0-2, where 0 = identical, 2 = opposite
            # Convert to similarity: 1 - (distance / 2) gives 0-1 where 1 = identical
            filtered_results = []

            for doc, score in results_with_scores:
                # Convert cosine distance to similarity score (0-1, higher is more similar)
                # Cosine distance range: 0-2, Similarity range: 0-1
                similarity = 1.0 - (score / 2.0)

                if similarity >= threshold:
                    filtered_results.append(doc)
                    logger.debug(
                        f"  Match: similarity={similarity:.3f}, "
                        f"source={doc.metadata.get('source', 'unknown')}"
                    )

            num_results = len(filtered_results)

            if num_results == 0:
                logger.warning(
                    f"No results found above threshold {threshold} "
                    f"(searched {len(results_with_scores)} documents)"
                )
            else:
                logger.info(
                    f"Retrieved {num_results} chunks "
                    f"(k={k}, threshold={threshold})"
                )

            return filtered_results

        except Exception as e:
            error_msg = str(e).lower()

            if "rate limit" in error_msg or "429" in error_msg:
                logger.error(
                    f"OpenAI API rate limit exceeded during search: {e}",
                    exc_info=True
                )
                raise Exception(
                    "Rate limit exceeded. Please wait a moment and try again."
                ) from e

            elif "authentication" in error_msg or "401" in error_msg:
                logger.error(
                    f"OpenAI API authentication failed during search: {e}",
                    exc_info=True
                )
                raise Exception(
                    "Authentication failed. Please check your OPENAI_API_KEY."
                ) from e

            else:
                logger.error(
                    f"Failed to perform similarity search: {e}",
                    exc_info=True
                )
                raise

    def clear(self) -> None:
        """
        Clear the vector store for this session.

        Deletes the current collection and recreates an empty one. This is useful
        when starting a new session or when you want to reset the vector store.

        Note: This operation cannot be undone.

        Raises:
            Exception: If clearing or recreating the collection fails

        Example:
            >>> vector_store.clear()
            >>> # Vector store is now empty and ready for new documents
        """
        logger.info(f"Clearing vector store for session {self.session_id}")

        try:
            # Delete the collection
            self.vectorstore.delete_collection()

            # Recreate empty collection with cosine similarity
            self.vectorstore = Chroma(
                collection_name=self.collection_name,
                embedding_function=self.embeddings,
                persist_directory=None,
                collection_metadata={"hnsw:space": "cosine"}
            )

            logger.info(f" Cleared vector store for session {self.session_id}")

        except Exception as e:
            logger.error(
                f"Failed to clear vector store: {e}",
                exc_info=True
            )
            raise
