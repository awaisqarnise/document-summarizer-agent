"""
Retrieval node for the document summarizer workflow.

This module contains the retrieval node that performs semantic similarity search
to find relevant document chunks based on the user's query.
"""

import logging

from src.state import DocumentSummarizerState

# Configure logging
logger = logging.getLogger(__name__)


def retrieval_node(state: DocumentSummarizerState) -> DocumentSummarizerState:
    """
    Retrieve relevant document chunks based on the user's query.

    This node performs semantic similarity search using the vector store to find
    the most relevant document chunks for answering the user's query.

    The retrieval process:
    1. Gets the user_query from state
    2. Gets the vector_store instance from state
    3. Performs similarity search with configured parameters (k=5, threshold=0.70)
    4. Stores the retrieved chunks in state["relevant_chunks"]
    5. Handles the case when no results are found above the threshold

    State Fields Read:
        - user_query: str - The user's question or request
        - vector_store: VectorStoreManager - Vector store instance for similarity search

    State Fields Written:
        - relevant_chunks: List[Document] - Retrieved document chunks relevant to the query
        - error: Optional[str] - Error message if retrieval fails

    Args:
        state: Current DocumentSummarizerState containing user_query and vector_store

    Returns:
        Updated DocumentSummarizerState with relevant_chunks populated

    Example:
        >>> from src.state import create_initial_state
        >>> from src.vector_store import VectorStoreManager
        >>>
        >>> # Setup state with vector store
        >>> vector_store = VectorStoreManager("session_123")
        >>> state = create_initial_state("session_123", vector_store=vector_store)
        >>> state["user_query"] = "How does authentication work?"
        >>>
        >>> # Run retrieval
        >>> state = retrieval_node(state)
        >>> len(state["relevant_chunks"]) > 0
        True
    """
    logger.info("Starting retrieval process")

    try:
        # Get user query from state
        user_query = state.get("user_query", "")

        if not user_query or not user_query.strip():
            # Empty query is valid for document processing only workflow
            logger.info("No user query provided, skipping retrieval")
            state["error"] = None  # Not an error, just skipping
            state["relevant_chunks"] = []
            return state

        logger.info(f"Retrieving chunks for query: {user_query[:100]}...")

        # Get vector store from state
        vector_store = state.get("vector_store")

        if vector_store is None:
            error_msg = "Vector store not initialized in state"
            logger.error(error_msg)
            state["error"] = error_msg
            state["relevant_chunks"] = []
            return state

        # Perform similarity search
        try:
            relevant_chunks = vector_store.similarity_search(
                query=user_query,
                k=5,
                threshold=0.70  # With cosine similarity, 0.70+ indicates good semantic match
            )

            # Check if we got results
            num_chunks = len(relevant_chunks)

            if num_chunks == 0:
                logger.warning("No chunks above threshold 0.70")
                state["relevant_chunks"] = []
            else:
                logger.info(f"Found {num_chunks} relevant chunks")
                state["relevant_chunks"] = relevant_chunks

            # Clear any previous errors
            state["error"] = None

        except Exception as e:
            error_msg = f"Similarity search failed: {e}"
            logger.error(error_msg, exc_info=True)
            state["error"] = error_msg
            state["relevant_chunks"] = []
            return state

    except Exception as e:
        # Handle unexpected errors
        error_msg = f"Critical error in retrieval node: {e}"
        logger.error(error_msg, exc_info=True)
        state["error"] = error_msg
        state["relevant_chunks"] = []

    return state
