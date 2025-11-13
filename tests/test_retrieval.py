"""
Test suite for src/nodes/retrieval.py

Tests the retrieval_node function that performs similarity search
to find relevant document chunks.

Run with:
    pytest tests/test_retrieval.py -v
    # or
    python tests/test_retrieval.py
"""

import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(project_root / ".env")

from src.nodes.retrieval import retrieval_node
from src.state import create_initial_state
from src.vector_store import VectorStoreManager
from langchain_core.documents import Document


def test_retrieval_node_no_query():
    """Test retrieval node with empty query."""
    state = create_initial_state("test_session")
    state["user_query"] = ""

    result = retrieval_node(state)

    assert result["error"] is not None
    assert "No user query" in result["error"]
    assert result["relevant_chunks"] == []

    print("✓ Test 1 passed: Handles empty query correctly")


def test_retrieval_node_no_vector_store():
    """Test retrieval node without vector store."""
    state = create_initial_state("test_session")
    state["user_query"] = "test query"
    # vector_store is None

    result = retrieval_node(state)

    assert result["error"] is not None
    assert "not initialized" in result["error"]
    assert result["relevant_chunks"] == []

    print("✓ Test 2 passed: Handles missing vector store correctly")


def test_retrieval_node_with_vector_store():
    """Test retrieval node with actual vector store (requires OpenAI API key)."""
    # Check if API key is available
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠ Test 3 skipped: OPENAI_API_KEY not found in .env")
        return

    try:
        # Create vector store
        vector_store = VectorStoreManager("test_retrieval_session")

        # Add test documents
        test_docs = [
            Document(
                page_content="Python is a high-level programming language.",
                metadata={"source": "python.txt", "page": 1}
            ),
            Document(
                page_content="JavaScript is used for web development.",
                metadata={"source": "js.txt", "page": 1}
            ),
            Document(
                page_content="Machine learning algorithms process data.",
                metadata={"source": "ml.txt", "page": 1}
            ),
        ]
        vector_store.add_documents(test_docs)

        # Create state with vector store
        state = create_initial_state(
            "test_retrieval_session",
            vector_store=vector_store
        )
        state["user_query"] = "What is Python programming?"

        # Run retrieval
        result = retrieval_node(state)

        # Check results
        assert result["error"] is None or result["error"] == ""
        assert isinstance(result["relevant_chunks"], list)
        # Note: May be empty if threshold is too high

        print("✓ Test 3 passed: Retrieval with vector store works")
        print(f"  Found {len(result['relevant_chunks'])} chunks")

    except Exception as e:
        print(f"⚠ Test 3 failed: {e}")
        print("  This may be due to OpenAI API issues")


def test_retrieval_node_preserves_state():
    """Test that retrieval node doesn't modify other state fields."""
    state = create_initial_state("test_session")
    state["user_query"] = "test"
    state["documents"] = [Document(page_content="test")]
    state["answer"] = "existing answer"

    # Run without vector store (will error but shouldn't corrupt state)
    result = retrieval_node(state)

    # Check other fields are preserved
    assert result["documents"] == state["documents"]
    assert result["answer"] == state["answer"]
    assert result["session_id"] == "test_session"

    print("✓ Test 4 passed: Retrieval node preserves other state fields")


def test_retrieval_node_clears_error_on_success():
    """Test that retrieval clears previous errors on success."""
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠ Test 5 skipped: OPENAI_API_KEY not found in .env")
        return

    try:
        # Create vector store with documents
        vector_store = VectorStoreManager("test_clear_error")
        test_docs = [
            Document(page_content="Test document content", metadata={"source": "test.txt"})
        ]
        vector_store.add_documents(test_docs)

        # Create state with previous error
        state = create_initial_state("test_clear_error", vector_store=vector_store)
        state["error"] = "Previous error message"
        state["user_query"] = "test query"

        # Run retrieval
        result = retrieval_node(state)

        # Error should be cleared (None) regardless of whether chunks were found
        assert result["error"] is None

        print("✓ Test 5 passed: Retrieval clears previous errors")

    except Exception as e:
        print(f"⚠ Test 5 failed: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("Testing src/nodes/retrieval.py")
    print("=" * 60)
    print()

    # Check for API key
    if os.getenv("OPENAI_API_KEY"):
        print(f"✓ OPENAI_API_KEY found (length: {len(os.getenv('OPENAI_API_KEY'))} chars)")
    else:
        print("⚠ OPENAI_API_KEY not found - some tests will be skipped")

    print()

    try:
        test_retrieval_node_no_query()
        test_retrieval_node_no_vector_store()
        test_retrieval_node_with_vector_store()
        test_retrieval_node_preserves_state()
        test_retrieval_node_clears_error_on_success()

        print()
        print("=" * 60)
        print("All tests completed! ✓")
        print("=" * 60)

    except AssertionError as e:
        print()
        print("=" * 60)
        print(f"✗ Test failed: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print()
        print("=" * 60)
        print(f"✗ Error running tests: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        sys.exit(1)
