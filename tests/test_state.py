"""
Test suite for src/state.py

Tests the DocumentSummarizerState schema and create_initial_state function,
including the new vector_store field.

Run with:
    pytest tests/test_state.py -v
    # or
    python tests/test_state.py
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.state import create_initial_state, DocumentSummarizerState


def test_create_initial_state_basic():
    """Test creating initial state with just session_id (backward compatible)."""
    state = create_initial_state("session_123")

    # Check all required fields exist
    assert state["session_id"] == "session_123"
    assert state["uploaded_files"] == []
    assert state["user_query"] == ""
    assert state["documents"] == []
    assert state["relevant_chunks"] == []
    assert state["answer"] == ""
    assert state["sources"] == []
    assert state["error"] is None
    assert state["vector_store"] is None

    print("✓ Test 1 passed: Basic state creation works")


def test_create_initial_state_with_files():
    """Test creating initial state with uploaded_files parameter."""
    files = ["doc1.pdf", "doc2.txt"]
    state = create_initial_state("session_456", uploaded_files=files)

    assert state["session_id"] == "session_456"
    assert state["uploaded_files"] == files
    assert state["vector_store"] is None

    print("✓ Test 2 passed: State creation with uploaded_files works")


def test_create_initial_state_with_vector_store():
    """Test creating initial state with vector_store parameter."""
    # We can't create a real VectorStoreManager without OpenAI API key in tests,
    # so we'll use a mock object
    mock_vector_store = "mock_vector_store_instance"

    state = create_initial_state(
        "session_789",
        uploaded_files=["doc.pdf"],
        vector_store=mock_vector_store
    )

    assert state["session_id"] == "session_789"
    assert state["uploaded_files"] == ["doc.pdf"]
    assert state["vector_store"] == mock_vector_store

    print("✓ Test 3 passed: State creation with vector_store works")


def test_state_has_all_fields():
    """Test that state has all expected fields."""
    state = create_initial_state("test_session")

    expected_fields = {
        "uploaded_files",
        "user_query",
        "documents",
        "relevant_chunks",
        "answer",
        "sources",
        "error",
        "session_id",
        "vector_store"
    }

    actual_fields = set(state.keys())

    assert actual_fields == expected_fields, f"Missing fields: {expected_fields - actual_fields}"

    print("✓ Test 4 passed: State has all required fields")


def test_state_mutability():
    """Test that state fields can be modified."""
    state = create_initial_state("test_session")

    # Modify various fields
    state["user_query"] = "test query"
    state["error"] = "test error"
    state["uploaded_files"].append("new_file.pdf")

    assert state["user_query"] == "test query"
    assert state["error"] == "test error"
    assert "new_file.pdf" in state["uploaded_files"]

    print("✓ Test 5 passed: State fields are mutable")


if __name__ == "__main__":
    print("=" * 60)
    print("Testing src/state.py")
    print("=" * 60)
    print()

    try:
        test_create_initial_state_basic()
        test_create_initial_state_with_files()
        test_create_initial_state_with_vector_store()
        test_state_has_all_fields()
        test_state_mutability()

        print()
        print("=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)

    except AssertionError as e:
        print()
        print("=" * 60)
        print(f"✗ Test failed: {e}")
        print("=" * 60)
        sys.exit(1)
    except Exception as e:
        print()
        print("=" * 60)
        print(f"✗ Error running tests: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        sys.exit(1)
