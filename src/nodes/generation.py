"""
Generation node for the document summarizer workflow.

This module contains the generation node that uses OpenAI's language model
to generate answers based on retrieved document chunks.
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict, List

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from src.state import DocumentSummarizerState

# Configure logging
logger = logging.getLogger(__name__)

# Maximum context size in characters
MAX_CONTEXT_CHARS = 20000


def generation_node(state: DocumentSummarizerState) -> DocumentSummarizerState:
    """
    Generate an answer to the user's query based on retrieved document chunks.

    This node uses OpenAI's language model to synthesize an answer from the
    relevant chunks retrieved by the retrieval node. It includes proper citations
    and handles cases where information is not available.

    The generation process:
    1. Gets user_query and relevant_chunks from state
    2. Checks if chunks are available (returns default message if not)
    3. Builds a structured prompt with context and citations
    4. Manages token limits (max 20,000 characters, uses top 3 if exceeded)
    5. Calls OpenAI ChatCompletion API
    6. Extracts answer and builds source citations
    7. Stores results in state["answer"] and state["sources"]

    State Fields Read:
        - user_query: str - The user's question
        - relevant_chunks: List[Document] - Retrieved document chunks

    State Fields Written:
        - answer: str - Generated answer with citations
        - sources: List[Dict] - Source information for citations
        - error: Optional[str] - Error message if generation fails

    Args:
        state: Current DocumentSummarizerState with user query and chunks

    Returns:
        Updated DocumentSummarizerState with generated answer and sources

    Example:
        >>> from src.state import create_initial_state
        >>> state = create_initial_state("session_123")
        >>> state["user_query"] = "What is Python?"
        >>> state["relevant_chunks"] = [...]  # Retrieved chunks
        >>> state = generation_node(state)
        >>> print(state["answer"])
        'Python is a programming language... [python.pdf, page 1]'
    """
    logger.info("Starting answer generation")

    try:
        # Get user query from state
        user_query = state.get("user_query", "")

        if not user_query or not user_query.strip():
            # Empty query is valid for document processing only workflow
            logger.info("No user query provided, skipping generation")
            state["error"] = None  # Not an error, just skipping
            state["answer"] = ""
            state["sources"] = []
            return state

        logger.info(f"Generating answer for query: {user_query[:100]}...")

        # Get relevant chunks from state
        relevant_chunks = state.get("relevant_chunks", [])

        # Check if we have chunks to work with
        if not relevant_chunks or len(relevant_chunks) == 0:
            logger.warning("No relevant chunks found, returning default message")
            state["answer"] = (
                "I don't have information about that in the uploaded documents. "
                "Please try rephrasing your question or upload more relevant documents."
            )
            state["sources"] = []
            state["error"] = None
            return state

        num_chunks = len(relevant_chunks)
        logger.info(f"Using {num_chunks} chunks for generation")

        # Build context from chunks
        context_parts = []
        total_chars = 0
        chunks_used = []

        for i, chunk in enumerate(relevant_chunks, 1):
            # Get metadata
            source = chunk.metadata.get("source", "unknown")
            filename = Path(source).name
            page = chunk.metadata.get("page", "N/A")
            file_type = chunk.metadata.get("file_type", "unknown")

            # Build document header
            if page != "N/A":
                doc_header = f"--- Document {i} ({filename}, page {page}) ---"
            else:
                doc_header = f"--- Document {i} ({filename}) ---"

            # Get content
            content = chunk.page_content.strip()

            # Build context section
            context_section = f"{doc_header}\n{content}\n"

            # Check token limit
            section_chars = len(context_section)
            if total_chars + section_chars > MAX_CONTEXT_CHARS:
                # Exceeded limit
                if len(chunks_used) < 3:
                    # Still under 3 chunks, add this one
                    context_parts.append(context_section)
                    chunks_used.append({
                        "file": filename,
                        "page": page,
                        "file_type": file_type
                    })
                    total_chars += section_chars
                logger.warning(
                    f"Context exceeded {MAX_CONTEXT_CHARS} characters, "
                    f"truncated to top {len(chunks_used)} chunks"
                )
                break

            # Add to context
            context_parts.append(context_section)
            chunks_used.append({
                "file": filename,
                "page": page,
                "file_type": file_type
            })
            total_chars += section_chars

        context = "\n".join(context_parts)
        logger.info(
            f"Built context with {len(chunks_used)} chunks ({total_chars} characters)"
        )

        # Build prompt
        system_message = SystemMessage(content=(
            "You are a helpful documentation assistant. Your role is to answer questions "
            "based ONLY on the provided context from uploaded documents. "
            "Always include citations in the format [filename, page X] or [filename] if no page. "
            "If the answer is not in the context, clearly state that you don't have that information."
        ))

        user_message = HumanMessage(content=f"""
Context from documents:

{context}

User query: {user_query}

Instructions:
- Answer the question using ONLY the context provided above
- Include specific citations in the format [filename, page X] after each fact
- If the information is not in the context, say "I don't have information about that in the uploaded documents."
- Be concise but comprehensive
- Use direct quotes when appropriate
""")

        # Call OpenAI API
        try:
            # Get API key
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                error_msg = "OPENAI_API_KEY not found in environment"
                logger.error(error_msg)
                state["error"] = error_msg
                state["answer"] = ""
                state["sources"] = []
                return state

            # Get chat model from environment or use default
            chat_model = os.getenv("CHAT_MODEL", "gpt-4-turbo-preview")
            logger.info(f"Using chat model: {chat_model}")

            # Initialize ChatOpenAI
            llm = ChatOpenAI(
                model=chat_model,
                temperature=0.1,  # Low temperature for more factual responses
                openai_api_key=api_key
            )

            # Generate answer
            logger.info("Calling OpenAI API...")
            response = llm.invoke([system_message, user_message])

            # Extract answer
            answer = response.content.strip()

            if not answer:
                logger.warning("Empty response from OpenAI")
                state["answer"] = (
                    "I apologize, but I couldn't generate an answer. "
                    "Please try rephrasing your question."
                )
                state["sources"] = chunks_used
                state["error"] = None
                return state

            answer_length = len(answer)
            logger.info(f"Generated answer ({answer_length} characters)")

            # Store results
            state["answer"] = answer
            state["sources"] = chunks_used
            state["error"] = None

        except Exception as e:
            error_msg = str(e).lower()

            if "rate limit" in error_msg or "429" in error_msg:
                logger.error(f"OpenAI rate limit exceeded: {e}", exc_info=True)
                state["error"] = "Rate limit exceeded. Please try again in a moment."
                state["answer"] = ""
                state["sources"] = []
            elif "authentication" in error_msg or "401" in error_msg:
                logger.error(f"OpenAI authentication failed: {e}", exc_info=True)
                state["error"] = "Authentication failed. Please check your API key."
                state["answer"] = ""
                state["sources"] = []
            else:
                logger.error(f"OpenAI API error: {e}", exc_info=True)
                state["error"] = f"Error generating answer: {e}"
                state["answer"] = ""
                state["sources"] = []

            return state

    except Exception as e:
        # Handle unexpected errors
        error_msg = f"Critical error in generation node: {e}"
        logger.error(error_msg, exc_info=True)
        state["error"] = error_msg
        state["answer"] = ""
        state["sources"] = []

    return state
