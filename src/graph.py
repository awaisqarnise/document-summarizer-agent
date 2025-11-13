"""
LangGraph workflow for the Document Summarizer Agent.

This module defines the complete RAG (Retrieval-Augmented Generation) workflow
by connecting document processing, retrieval, and generation nodes using LangGraph.

The workflow follows this sequence:
1. Process Documents: Load and chunk uploaded files
2. Retrieve: Search for relevant chunks based on user query
3. Generate: Create answer with citations using OpenAI

Example usage:
    >>> from src.graph import build_graph
    >>> from src.state import create_initial_state
    >>> from src.vector_store import VectorStoreManager
    >>>
    >>> # Build the graph
    >>> graph = build_graph()
    >>>
    >>> # Create initial state
    >>> session_id = "test_session"
    >>> vector_store = VectorStoreManager(session_id=session_id)
    >>> state = create_initial_state(
    ...     session_id=session_id,
    ...     uploaded_files=["docs/sample.pdf"],
    ...     vector_store=vector_store
    ... )
    >>>
    >>> # Step 1: Process documents (no query yet)
    >>> state["user_query"] = ""
    >>> result = graph.invoke(state)
    >>>
    >>> # Step 2: Add documents to vector store
    >>> if result.get("documents"):
    ...     vector_store.add_documents(result["documents"])
    >>>
    >>> # Step 3: Ask a question
    >>> state["user_query"] = "What is the main topic?"
    >>> result = graph.invoke(state)
    >>>
    >>> # Step 4: Display results
    >>> print(result["answer"])
    >>> print(result["sources"])
"""

import logging
from pathlib import Path
from typing import Any, List

from langgraph.graph import END, StateGraph

from src.nodes.document_processor import document_processor_node
from src.nodes.generation import generation_node
from src.nodes.retrieval import retrieval_node
from src.state import DocumentSummarizerState, create_initial_state
from src.vector_store import VectorStoreManager

# Configure logging
logger = logging.getLogger(__name__)


def process_documents_workflow(
    session_id: str,
    uploaded_files: List[str],
    vector_store: VectorStoreManager
) -> DocumentSummarizerState:
    """
    Process and embed documents once (Workflow 1 of 2).

    This workflow handles the initial document processing step:
    1. Loads files from disk
    2. Chunks them into manageable pieces
    3. Stores chunked documents in state

    This is a one-time operation. After running this workflow, call
    vector_store.add_documents() to embed and store the chunks, then
    use query_documents_workflow() for fast querying.

    Args:
        session_id: Unique session identifier
        uploaded_files: List of file paths to process (e.g., ["docs/report.pdf"])
        vector_store: VectorStoreManager instance for this session

    Returns:
        DocumentSummarizerState with processed documents ready for embedding
        - state["documents"]: List of chunked Document objects
        - state["documents_loaded"]: True (flag indicating processing complete)
        - state["error"]: None if successful, error message if failed

    Usage:
        >>> from src.vector_store import VectorStoreManager
        >>> from src.graph import process_documents_workflow
        >>>
        >>> # Step 1: Process documents
        >>> vector_store = VectorStoreManager(session_id="user_123")
        >>> state = process_documents_workflow(
        ...     session_id="user_123",
        ...     uploaded_files=["docs/report.pdf", "docs/notes.md"],
        ...     vector_store=vector_store
        ... )
        >>>
        >>> # Check for errors
        >>> if state.get("error"):
        ...     print(f"Error: {state['error']}")
        ... else:
        ...     print(f"Processed {len(state['documents'])} chunks")
        ...
        ...     # Step 2: Embed and store in vector database
        ...     vector_store.add_documents(state["documents"])
        ...     print("Documents embedded and stored")
        >>>
        >>> # Step 3: Now ready for queries (use query_documents_workflow)

    Performance:
        Processing time depends on file size:
        - Small text file (1 page): ~1-2 seconds
        - Medium PDF (50 pages): ~10-15 seconds
        - Large PDF (200+ pages): ~60-90 seconds

        This only needs to be done ONCE per session. Subsequent queries
        are instant using query_documents_workflow().
    """
    logger.info(f"Starting document processing workflow for session: {session_id}")
    logger.debug("Building processing-only graph: process -> END")

    # Build a simple graph with just the document processor
    graph = StateGraph(DocumentSummarizerState)
    graph.add_node("process", document_processor_node)
    graph.set_entry_point("process")
    graph.add_edge("process", END)
    compiled = graph.compile()
    logger.debug("Processing graph compiled successfully")

    # Create initial state
    initial_state = create_initial_state(
        session_id=session_id,
        uploaded_files=uploaded_files,
        vector_store=vector_store
    )
    initial_state["user_query"] = ""  # No query for processing-only workflow

    logger.info(f"Processing {len(uploaded_files)} file(s): {', '.join([Path(f).name for f in uploaded_files])}")
    result = compiled.invoke(initial_state)

    if result.get("error"):
        logger.error(f"Document processing failed: {result['error']}")
    else:
        num_chunks = len(result.get('documents', []))
        logger.info(f"✓ Document processing complete: {num_chunks} chunks ready for embedding")

    return result


def query_documents_workflow(
    session_id: str,
    user_query: str,
    vector_store: VectorStoreManager,
    uploaded_files: List[str]  # For state consistency
) -> DocumentSummarizerState:
    """
    Query already-processed documents (Workflow 2 of 2).

    This workflow handles fast querying of documents that have already been
    processed and embedded:
    1. Skips document processing (already done)
    2. Retrieves relevant chunks via semantic search
    3. Generates answer with citations using OpenAI

    This workflow is FAST (~2-5 seconds) because it doesn't reload files.
    Use this for all queries after initial processing.

    Args:
        session_id: Same session ID used in process_documents_workflow
        user_query: Natural language question about the documents
        vector_store: Same VectorStoreManager instance (with embedded documents)
        uploaded_files: Same file list (for state consistency, not reloaded)

    Returns:
        DocumentSummarizerState with answer and sources
        - state["answer"]: Generated answer with citations
        - state["sources"]: List of source documents with metadata
        - state["relevant_chunks"]: Retrieved document chunks
        - state["error"]: None if successful, error message if failed

    Usage:
        >>> from src.vector_store import VectorStoreManager
        >>> from src.graph import process_documents_workflow, query_documents_workflow
        >>>
        >>> # One-time setup (do this ONCE)
        >>> session_id = "user_123"
        >>> files = ["docs/report.pdf"]
        >>> vector_store = VectorStoreManager(session_id)
        >>>
        >>> state = process_documents_workflow(session_id, files, vector_store)
        >>> vector_store.add_documents(state["documents"])
        >>>
        >>> # Fast queries (do this MANY times)
        >>> result = query_documents_workflow(
        ...     session_id=session_id,
        ...     user_query="What are the key findings?",
        ...     vector_store=vector_store,
        ...     uploaded_files=files
        ... )
        >>> print(result["answer"])
        >>> print(f"Sources: {result['sources']}")
        >>>
        >>> # Another query (instant!)
        >>> result = query_documents_workflow(
        ...     session_id=session_id,
        ...     user_query="What methodology was used?",
        ...     vector_store=vector_store,
        ...     uploaded_files=files
        ... )
        >>> print(result["answer"])

    Performance:
        - Retrieval: ~1-2 seconds (semantic search)
        - Generation: ~1-3 seconds (OpenAI API call)
        - Total: ~2-5 seconds per query

        Compare to combined workflow which re-processes files every time:
        - Small files: Saves ~1-2 seconds
        - Medium files: Saves ~10-15 seconds
        - Large files: Saves ~60-90 seconds

    Notes:
        - Vector store must contain embedded documents (call add_documents first)
        - Each query is independent and stateless
        - No document reloading = instant responses
        - Perfect for interactive chat applications
    """
    logger.info(f"Starting query workflow for session: {session_id}")
    query_preview = user_query[:80] + "..." if len(user_query) > 80 else user_query
    logger.info(f"Query: \"{query_preview}\"")
    logger.debug("Building query-only graph: retrieve -> generate -> END")

    # Build a graph with just retrieval and generation
    graph = StateGraph(DocumentSummarizerState)
    graph.add_node("retrieve", retrieval_node)
    graph.add_node("generate", generation_node)
    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", END)
    compiled = graph.compile()
    logger.debug("Query graph compiled successfully")

    # Create initial state
    initial_state = create_initial_state(
        session_id=session_id,
        uploaded_files=uploaded_files,
        vector_store=vector_store
    )
    initial_state["user_query"] = user_query
    initial_state["documents_loaded"] = True  # Skip processing (already done)
    initial_state["documents"] = []  # Don't need them for query-only workflow

    logger.info("Executing query workflow: retrieval + generation...")
    result = compiled.invoke(initial_state)

    if result.get("error"):
        logger.error(f"Query workflow failed: {result['error']}")
    else:
        num_sources = len(result.get("sources", []))
        answer_len = len(result.get("answer", ""))
        logger.info(f"✓ Query complete: {answer_len} char answer with {num_sources} source(s)")
        if logger.isEnabledFor(logging.DEBUG):
            answer_preview = result.get("answer", "")[:150] + "..."
            logger.debug(f"Answer preview: {answer_preview}")

    return result


def build_graph() -> Any:
    """
    Build and compile the complete Document Summarizer Agent workflow.

    DEPRECATED: For better performance, use the separate workflows instead:
    - process_documents_workflow() - Process files once
    - query_documents_workflow() - Query multiple times (fast!)

    This combined workflow is kept for backward compatibility but processes
    documents every time it's called, which is slow for multiple queries.

    This function creates a LangGraph StateGraph that orchestrates the entire
    RAG pipeline from document processing through answer generation.

    The graph consists of three main nodes:
    1. **process_documents**: Loads and chunks uploaded files into Document objects
    2. **retrieve**: Performs semantic similarity search to find relevant chunks
    3. **generate**: Uses OpenAI to generate answers with citations

    Graph Flow:
        START -> process_documents -> retrieve -> generate -> END

    State Requirements:
        The input state must contain:
        - session_id: str - Unique identifier for the session
        - uploaded_files: List[str] - Paths to files to process
        - vector_store: VectorStoreManager - Vector store instance
        - user_query: str - User's question (can be empty for processing only)

    State Output:
        The output state will contain:
        - documents: List[Document] - Processed document chunks (after processing)
        - relevant_chunks: List[Document] - Retrieved chunks (after retrieval)
        - answer: str - Generated answer with citations (after generation)
        - sources: List[Dict] - Source information for citations (after generation)
        - error: Optional[str] - Error message if any step fails

    Returns:
        Compiled LangGraph that can be invoked with DocumentSummarizerState

    Example:
        Basic usage for processing and querying:

        >>> from src.graph import build_graph
        >>> from src.state import create_initial_state
        >>> from src.vector_store import VectorStoreManager
        >>>
        >>> # Initialize
        >>> graph = build_graph()
        >>> session_id = "user_123"
        >>> vector_store = VectorStoreManager(session_id)
        >>>
        >>> # Create state
        >>> state = create_initial_state(
        ...     session_id=session_id,
        ...     uploaded_files=["docs/report.pdf", "docs/notes.md"],
        ...     vector_store=vector_store
        ... )
        >>>
        >>> # Process documents first
        >>> state["user_query"] = ""  # Empty query for processing
        >>> result = graph.invoke(state)
        >>>
        >>> # Check for errors
        >>> if result.get("error"):
        ...     print(f"Error: {result['error']}")
        ... else:
        ...     # Add to vector store
        ...     vector_store.add_documents(result["documents"])
        ...     print(f"Processed {len(result['documents'])} chunks")
        >>>
        >>> # Now ask questions
        >>> state["user_query"] = "What are the key findings?"
        >>> result = graph.invoke(state)
        >>>
        >>> # Display answer
        >>> print("Answer:", result["answer"])
        >>> print("Sources:", result["sources"])

        Multiple queries on same session:

        >>> # Reuse the same vector store and session
        >>> state["user_query"] = "What methodology was used?"
        >>> result = graph.invoke(state)
        >>> print(result["answer"])
        >>>
        >>> state["user_query"] = "What are the recommendations?"
        >>> result = graph.invoke(state)
        >>> print(result["answer"])

    Notes:
        - The graph is stateless between invocations
        - Vector store must be populated before asking queries
        - Each node handles errors gracefully and sets state["error"]
        - The graph can be invoked multiple times with different queries
        - Documents only need to be processed and stored once per session

    Raises:
        Any exceptions from individual nodes will be caught and stored
        in state["error"] rather than propagating up.
    """
    logger.warning("build_graph() is DEPRECATED. Use process_documents_workflow() and query_documents_workflow() instead for better performance.")
    logger.info("Building combined Document Summarizer Agent graph (deprecated)")
    logger.debug("Graph structure: process_documents -> retrieve -> generate -> END")

    # Create the state graph with our state schema
    workflow = StateGraph(DocumentSummarizerState)

    # Add nodes to the graph
    # Each node is a function that takes state and returns updated state
    workflow.add_node("process_documents", document_processor_node)
    workflow.add_node("retrieve", retrieval_node)
    workflow.add_node("generate", generation_node)

    logger.debug("Added 3 nodes: process_documents, retrieve, generate")

    # Define the workflow edges (execution order)
    # Set the entry point - first node to execute
    workflow.set_entry_point("process_documents")

    # Connect nodes in sequence
    # process_documents → retrieve → generate → END
    workflow.add_edge("process_documents", "retrieve")
    workflow.add_edge("retrieve", "generate")
    workflow.add_edge("generate", END)

    logger.debug("Connected edges in sequence: process_documents -> retrieve -> generate -> END")

    # Compile the graph into an executable
    compiled_graph = workflow.compile()

    logger.info("✓ Combined graph compiled (WARNING: Will re-process documents on every query)")
    logger.warning("For better performance, use process_documents_workflow() once, then query_documents_workflow() multiple times")

    return compiled_graph


# Convenience function for quick testing
def create_and_run_graph(
    session_id: str,
    uploaded_files: list[str],
    user_query: str,
    vector_store: Any
) -> DocumentSummarizerState:
    """
    Convenience function to build graph and run complete workflow.

    This is a helper function that combines graph building and execution
    for quick testing or simple use cases.

    Args:
        session_id: Unique session identifier
        uploaded_files: List of file paths to process
        user_query: Question to ask (empty string for processing only)
        vector_store: VectorStoreManager instance

    Returns:
        Final state after graph execution

    Example:
        >>> from src.vector_store import VectorStoreManager
        >>> from src.graph import create_and_run_graph
        >>>
        >>> vector_store = VectorStoreManager("session_123")
        >>>
        >>> # Process documents
        >>> result = create_and_run_graph(
        ...     session_id="session_123",
        ...     uploaded_files=["docs/guide.pdf"],
        ...     user_query="",
        ...     vector_store=vector_store
        ... )
        >>>
        >>> # Add to vector store
        >>> vector_store.add_documents(result["documents"])
        >>>
        >>> # Ask question
        >>> result = create_and_run_graph(
        ...     session_id="session_123",
        ...     uploaded_files=["docs/guide.pdf"],
        ...     user_query="What is covered in this guide?",
        ...     vector_store=vector_store
        ... )
        >>>
        >>> print(result["answer"])
    """
    from src.state import create_initial_state

    logger.info(f"Running convenience function create_and_run_graph for session: {session_id}")
    logger.debug(f"Files: {uploaded_files}, Query: {'<processing only>' if not user_query else user_query[:50]}")

    # Build graph (will trigger deprecation warning)
    graph = build_graph()

    # Create initial state
    state = create_initial_state(
        session_id=session_id,
        uploaded_files=uploaded_files,
        vector_store=vector_store
    )

    # Set user query
    state["user_query"] = user_query

    # Run graph
    logger.info("Executing combined graph workflow...")
    result = graph.invoke(state)

    if result.get("error"):
        logger.error(f"Workflow failed: {result['error']}")
    else:
        logger.info("✓ Workflow execution complete")

    return result
