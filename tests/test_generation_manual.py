"""
Manual test for generation node with full workflow.

This test demonstrates the complete RAG (Retrieval-Augmented Generation) workflow:
1. Process documents
2. Add to vector store
3. Retrieve relevant chunks
4. Generate answer with citations

Run with:
    python tests/test_generation_manual.py
"""

import logging
import os
import sys
import uuid
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s'
)

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(project_root / ".env")

from src.nodes.document_processor import document_processor_node
from src.nodes.retrieval import retrieval_node
from src.nodes.generation import generation_node
from src.state import create_initial_state
from src.vector_store import VectorStoreManager


def print_section(title: str) -> None:
    """Print a formatted section header."""
    print(f"\n{'=' * 70}")
    print(f"=== {title}")
    print('=' * 70)


def print_subsection(title: str) -> None:
    """Print a formatted subsection."""
    print(f"\n{title}")
    print('-' * 70)


def test_generation_full_workflow():
    """
    Test the complete RAG workflow including generation.

    Flow:
    1. Process documents
    2. Add to vector store
    3. Retrieve relevant chunks
    4. Generate answer with OpenAI
    5. Display results with citations
    """

    try:
        print_section("Setup")

        # Generate unique session ID
        session_id = f"generation_test_{uuid.uuid4().hex[:8]}"
        print(f"Session ID: {session_id}")

        # Check API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("\n✗ ERROR: OPENAI_API_KEY not found in .env file")
            return

        print(f"✓ API key found")

        # Create vector store
        print("\nInitializing vector store...")
        vector_store = VectorStoreManager(session_id)
        print("✓ Vector store initialized")

        # Sample files
        sample_files = [
            "docs/artofwar.pdf",
            "docs/sample.md",
            "docs/sample.txt"
        ]

        print(f"\nFiles to process: {len(sample_files)}")

        # ========================================
        # Step 1: Process Documents
        # ========================================
        print_section("Step 1: Document Processing")

        state = create_initial_state(
            session_id=session_id,
            uploaded_files=sample_files,
            vector_store=vector_store
        )

        state = document_processor_node(state)

        if state.get("error"):
            print(f"✗ Error: {state['error']}")
            return

        num_docs = len(state.get("documents", []))
        print(f"✓ Processed {num_docs} chunks")

        # ========================================
        # Step 2: Add to Vector Store
        # ========================================
        print_section("Step 2: Add to Vector Store")

        vector_store.add_documents(state["documents"])
        print(f"✓ Added {num_docs} chunks to vector store")

        # ========================================
        # Step 3 & 4: Test Queries with Generation
        # ========================================
        print_section("Step 3-4: Retrieval + Generation")

        # Test queries
        test_queries = [
            {
                "query": "What are the key principles of military strategy according to Sun Tzu?",
                "description": "Specific question about Art of War"
            },
            {
                "query": "Tell me about Python programming",
                "description": "Question not in documents (should handle gracefully)"
            }
        ]

        for i, test_query in enumerate(test_queries, 1):
            query_text = test_query["query"]
            description = test_query["description"]

            print_subsection(f"Query {i}: \"{query_text}\"")
            print(f"Description: {description}")

            # Set query
            state["user_query"] = query_text

            # Run retrieval
            print("\n  [Retrieval Phase]")
            state = retrieval_node(state)

            if state.get("error"):
                print(f"  ✗ Retrieval error: {state['error']}")
                continue

            chunks = state.get("relevant_chunks", [])
            print(f"  ✓ Retrieved {len(chunks)} chunks")

            # Run generation
            print("\n  [Generation Phase]")
            state = generation_node(state)

            if state.get("error"):
                print(f"  ✗ Generation error: {state['error']}")
                continue

            # Display results
            answer = state.get("answer", "")
            sources = state.get("sources", [])

            print(f"  ✓ Generated answer ({len(answer)} characters)")

            print("\n  Answer:")
            print("  " + "-" * 66)
            # Print answer with proper indentation
            for line in answer.split('\n'):
                print(f"  {line}")
            print("  " + "-" * 66)

            if sources:
                print(f"\n  Sources ({len(sources)} documents):")
                for j, source in enumerate(sources, 1):
                    file = source.get('file', 'unknown')
                    page = source.get('page', 'N/A')
                    file_type = source.get('file_type', 'unknown')
                    print(f"    {j}. {file} (page {page}, {file_type})")

        # ========================================
        # Summary
        # ========================================
        print_section("Test Summary")

        print(f"\n✓ Session ID: {session_id}")
        print(f"✓ Processed files: {len(sample_files)}")
        print(f"✓ Total chunks: {num_docs}")
        print(f"✓ Queries tested: {len(test_queries)}")
        print(f"\nComplete RAG workflow test finished!")

    except Exception as e:
        print(f"\n{'=' * 70}")
        print("✗ Test failed with error:")
        print(f"  {type(e).__name__}: {e}")
        print('=' * 70)
        import traceback
        traceback.print_exc()


def main():
    """Main entry point for the test."""
    print("=" * 70)
    print("Generation Node + Full RAG Workflow Test")
    print("=" * 70)
    print("\nThis test demonstrates the complete RAG workflow:")
    print("  1. Document processing (load and chunk)")
    print("  2. Vector store (embed and store)")
    print("  3. Retrieval (semantic search)")
    print("  4. Generation (answer with citations)")
    print("\nNote: Requires OPENAI_API_KEY in .env file")

    test_generation_full_workflow()


if __name__ == "__main__":
    main()
