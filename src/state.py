"""
State schema for the Document Summarizer agent.

This module defines the state structure used throughout the document summarization
workflow, tracking documents, queries, retrieval results, and generated answers.
"""

from typing import TYPE_CHECKING, Any, Dict, List, Optional, TypedDict

from langchain_core.documents import Document

# Using TYPE_CHECKING to avoid circular import issues
# VectorStoreManager imports state for type hints, so we only import it for type checking
if TYPE_CHECKING:
    from src.vector_store import VectorStoreManager


class DocumentSummarizerState(TypedDict):
    """
    State schema for the document summarization agent workflow.

    This TypedDict defines all the information tracked during a document
    summarization session, from file upload through retrieval to answer generation.

    Attributes:
        uploaded_files: List of file paths for documents uploaded by the user.
            These are the raw file paths that need to be processed and loaded.

        user_query: The user's natural language question or request about the documents.
            This drives the retrieval and summarization process.

        documents: List of loaded Document objects from the uploaded files.
            Each Document contains text content and metadata (source, page numbers, etc.).
            These are the full documents before chunking.

        relevant_chunks: List of Document chunks retrieved as relevant to the user_query.
            These are the specific passages that will be used to generate the answer.
            Populated by the retrieval step based on semantic similarity.

        answer: The generated natural language answer to the user's query.
            This is the final output synthesized from the relevant_chunks.

        sources: List of source citations for the generated answer.
            Each dict contains:
                - file: Source document filename
                - page: Page number (if applicable)
                - excerpt: Relevant text snippet from the source
            Enables users to verify and explore the answer's provenance.

        error: Optional error message if something goes wrong during processing.
            None indicates successful execution. If set, contains a descriptive
            error message for debugging or user feedback.

        session_id: Unique identifier for this summarization session.
            Used to track workflow execution and potentially manage state persistence.

        vector_store: Vector store instance for this session. Shared across all nodes.
            This allows nodes to access the same vector store for adding and retrieving
            document embeddings without reinitializing it each time.

        documents_loaded: Flag indicating if documents have been processed in this session.
            Set to True after initial document processing to prevent reloading.
            This optimization saves significant time on subsequent queries.
    """

    uploaded_files: List[str]
    user_query: str
    documents: List[Document]
    relevant_chunks: List[Document]
    answer: str
    sources: List[Dict[str, Any]]
    error: Optional[str]
    session_id: str
    vector_store: Optional[Any]  # VectorStoreManager instance (using Any to avoid runtime resolution issues)
    documents_loaded: bool


def create_initial_state(
    session_id: str,
    uploaded_files: Optional[List[str]] = None,
    vector_store: Optional[Any] = None,  # VectorStoreManager instance
) -> DocumentSummarizerState:
    """
    Create an initial state object for a new document summarization session.

    This helper function initializes all state fields with appropriate default values,
    ensuring a consistent starting point for the workflow.

    Args:
        session_id: Unique identifier for this session
        uploaded_files: Optional list of file paths to initialize with (defaults to empty list)
        vector_store: Optional VectorStoreManager instance to share across nodes.
            If provided, nodes will use this instance instead of creating their own.

    Returns:
        A DocumentSummarizerState dict with all fields initialized to empty/default values

    Example:
        >>> from src.vector_store import VectorStoreManager
        >>> vector_store = VectorStoreManager("session_123")
        >>> state = create_initial_state(
        ...     session_id="session_123",
        ...     uploaded_files=["docs/sample.pdf"],
        ...     vector_store=vector_store
        ... )
        >>> state["session_id"]
        'session_123'
        >>> state["vector_store"] is not None
        True
    """
    return DocumentSummarizerState(
        uploaded_files=uploaded_files if uploaded_files is not None else [],
        user_query="",
        documents=[],
        relevant_chunks=[],
        answer="",
        sources=[],
        error=None,
        session_id=session_id,
        vector_store=vector_store,
        documents_loaded=False,
    )
