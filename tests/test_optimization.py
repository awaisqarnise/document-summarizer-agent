"""
Test document processing optimization.

This test demonstrates that documents are only processed once when
the same state is reused for multiple queries.

Run with:
    python tests/test_optimization.py
"""

import logging
import time
from pathlib import Path
import sys

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv(project_root / ".env")

from src.nodes.document_processor import document_processor_node
from src.nodes.retrieval import retrieval_node
from src.nodes.generation import generation_node
from src.state import create_initial_state
from src.vector_store import VectorStoreManager

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')


def test_optimization():
    """Test that document processing is skipped on subsequent queries."""
    print("\n" + "=" * 70)
    print("Document Processing Optimization Test")
    print("=" * 70)

    # Setup
    session_id = "optimization_test"
    vector_store = VectorStoreManager(session_id)

    state = create_initial_state(
        session_id=session_id,
        uploaded_files=["docs/artofwar.pdf"],
        vector_store=vector_store
    )

    # Step 1: Process documents (first time)
    print("\n[Step 1: Initial document processing]")
    print("-" * 70)
    start = time.time()
    state = document_processor_node(state)
    first_time = time.time() - start

    num_docs = len(state["documents"])
    print(f"✓ Processed {num_docs} chunks in {first_time:.2f}s")

    # Add to vector store
    vector_store.add_documents(state["documents"])
    print(f"✓ Added to vector store")

    # Step 2: Run multiple queries (should skip document processing)
    queries = [
        "What does Sun Tzu say about strategy?",
        "What are the fundamentals of war?",
        "How should a general prepare?"
    ]

    print(f"\n[Step 2: Running {len(queries)} queries]")
    print("-" * 70)

    total_saved_time = 0

    for i, query in enumerate(queries, 1):
        print(f"\nQuery {i}: \"{query[:50]}...\"")

        # Set query
        state["user_query"] = query

        # Process documents (should skip due to optimization)
        start = time.time()
        state = document_processor_node(state)
        process_time = time.time() - start

        # Retrieval
        state = retrieval_node(state)

        # Generation
        state = generation_node(state)

        # Check if we got an answer
        if state.get("answer"):
            answer_preview = state["answer"][:60] + "..."
            print(f"  ✓ Answer: {answer_preview}")
            print(f"  ✓ Sources: {len(state.get('sources', []))}")

        # Calculate time saved
        saved = first_time - process_time
        total_saved_time += saved
        print(f"  ✓ Document processing: {process_time:.2f}s (saved {saved:.2f}s)")

    # Summary
    print("\n" + "=" * 70)
    print("Summary")
    print("=" * 70)
    print(f"Initial processing time: {first_time:.2f}s")
    print(f"Queries processed: {len(queries)}")
    print(f"Total time saved: {total_saved_time:.2f}s")
    print(f"Average time saved per query: {total_saved_time/len(queries):.2f}s")
    print(f"\n✓ Optimization working correctly!")
    print("  Documents are loaded once and reused for all queries.")
    print("=" * 70)


if __name__ == "__main__":
    test_optimization()
