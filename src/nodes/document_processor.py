"""
Document processing node for the document summarizer workflow.

This module contains the document processor node that loads, validates, and chunks
documents from uploaded files using the factory function approach.
"""

import logging
from pathlib import Path
from typing import List

from src.loaders import load_document
from src.state import DocumentSummarizerState
from src.utils.chunking import ChunkingStrategy

# Configure logging
logger = logging.getLogger(__name__)


def document_processor_node(state: DocumentSummarizerState) -> DocumentSummarizerState:
    """
    Process uploaded files by loading and chunking documents.

    This node processes uploaded files through the following steps:
    1. Retrieves uploaded_files from state
    2. Loads each file using the load_document factory function
       (automatically selects the right loader based on file extension)
    3. Handles failures gracefully - continues with other files if one fails
    4. Chunks all successfully loaded documents
    5. Stores chunked documents in state["documents"]
    6. Sets state["error"] only if ALL files fail to load

    The node supports partial failures. If some files load successfully and others
    fail, it processes what it can and logs the failures without setting an error.

    State Fields Read:
        - uploaded_files: List[str] - Paths to files to be processed

    State Fields Written:
        - documents: List[Document] - Chunked documents ready for embedding
        - error: Optional[str] - Error message only if all files failed

    Args:
        state: Current DocumentSummarizerState containing uploaded_files list

    Returns:
        Updated DocumentSummarizerState with processed documents and error status

    Example:
        >>> from src.state import create_initial_state
        >>> state = create_initial_state("session_1")
        >>> state["uploaded_files"] = ["docs/api.pdf", "docs/readme.md"]
        >>> state = document_processor_node(state)
        >>> # After execution:
        >>> # state["documents"] = [Document(...), Document(...), ...]  # Chunked
        >>> # state["error"] = None  # No error if any files loaded successfully
        >>> len(state["documents"]) > 0
        True
    """
    # Performance optimization: Skip document processing if already done
    # This prevents re-loading and re-chunking files on every query (saves ~3 seconds per query)
    # Check if documents already loaded in this session
    if state.get("documents_loaded", False):
        logger.info("Documents already loaded in this session, skipping reload...")
        logger.info(f"Using existing {len(state.get('documents', []))} chunks")
        return state

    logger.info("Document processing started")

    try:
        # Get uploaded files from state
        uploaded_files = state.get("uploaded_files", [])

        if not uploaded_files:
            error_msg = "No files uploaded for processing"
            logger.warning(error_msg)
            state["error"] = error_msg
            state["documents"] = []
            return state

        num_files = len(uploaded_files)
        logger.info(f"Processing {num_files} uploaded files")

        # Initialize empty list for all documents
        all_documents: List = []
        failed_count = 0

        # For each file in uploaded_files
        for file_path in uploaded_files:
            try:
                filename = Path(file_path).name
                logger.info(f"Loading {filename}...")

                # Try to load using load_document(file_path)
                documents = load_document(file_path)

                # If successful, add to all_documents
                if documents:
                    all_documents.extend(documents)
                    num_pages = len(documents)
                    logger.info(f" Loaded {filename}: {num_pages} pages/sections")
                else:
                    # If fails, log error but continue with other files
                    logger.error(f"✗ Failed to load {filename}: No documents returned")
                    failed_count += 1

            except ValueError as e:
                # Handle unsupported file types
                logger.error(f"✗ Failed to load {Path(file_path).name}: {e}")
                failed_count += 1

            except Exception as e:
                # If fails, log error but continue with other files
                logger.error(f"✗ Failed to load {Path(file_path).name}: {e}")
                failed_count += 1

        # If no documents loaded successfully
        if not all_documents:
            error_msg = "Failed to load any documents"
            logger.error(error_msg)
            state["error"] = error_msg
            state["documents"] = []
            return state

        logger.info(
            f"Document loading summary: {len(all_documents)} documents loaded, "
            f"{failed_count}/{num_files} files failed"
        )

        # Initialize ChunkingStrategy
        chunking_strategy = ChunkingStrategy()

        # Chunk all documents
        try:
            chunked_documents = chunking_strategy.chunk_documents(all_documents)

            if not chunked_documents:
                error_msg = "Chunking produced no results"
                logger.error(error_msg)
                state["error"] = error_msg
                state["documents"] = []
                return state

            num_docs = len(all_documents)
            num_chunks = len(chunked_documents)
            logger.info(f"Chunked {num_docs} documents into {num_chunks} chunks")

            # Store chunked documents in state["documents"]
            state["documents"] = chunked_documents

            # Set flag to indicate documents have been loaded
            # This prevents re-processing on subsequent queries
            state["documents_loaded"] = True

            # Clear any previous errors (state["error"] = None)
            state["error"] = None

            logger.info("Document processing complete")

        except Exception as e:
            error_msg = f"Error during chunking: {e}"
            logger.error(error_msg, exc_info=True)
            state["error"] = error_msg
            state["documents"] = []
            return state

    except Exception as e:
        # Handle unexpected errors
        error_msg = f"Critical error in document processor: {e}"
        logger.error(error_msg, exc_info=True)
        state["error"] = error_msg
        state["documents"] = []

    # Return state
    return state
