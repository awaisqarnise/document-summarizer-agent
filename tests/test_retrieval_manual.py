"""
Manual test for retrieval node with full document processing workflow.

This test demonstrates the complete flow:
1. Process documents (load and chunk)
2. Add to vector store
3. Perform retrieval with queries
4. Display results

Run with:
    python tests/test_retrieval_manual.py
"""

import logging
import os
import sys
import uuid
from pathlib import Path

# Setup logging to see similarity scores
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


def test_retrieval_with_full_flow():
    """
    Test retrieval node with complete document processing workflow.

    Flow:
    1. Generate session ID
    2. Create vector store manager
    3. Process documents (load and chunk)
    4. Add documents to vector store
    5. Run retrieval with test queries
    6. Display results
    """

    try:
        # ========================================
        # Setup
        # ========================================
        print_section("Setup")

        # Generate unique session ID
        session_id = f"retrieval_test_{uuid.uuid4().hex[:8]}"
        print(f"Session ID: {session_id}")

        # Check API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("\n✗ ERROR: OPENAI_API_KEY not found in .env file")
            print("Please add your OpenAI API key to the .env file")
            return

        print(f"✓ API key found (length: {len(api_key)} chars)")

        # Create vector store manager
        print("\nInitializing vector store...")
        try:
            vector_store = VectorStoreManager(session_id)
            print("✓ Vector store initialized")
        except Exception as e:
            print(f"✗ Failed to initialize vector store: {e}")
            return

        # Sample files to process
        sample_files = [
            "docs/artofwar.pdf",
            "docs/sample.md",
            "docs/sample.txt"
        ]

        print(f"\nFiles to process: {len(sample_files)}")
        for i, file_path in enumerate(sample_files, 1):
            print(f"  {i}. {file_path}")

        # ========================================
        # Step 1: Document Processing
        # ========================================
        print_section("Document Processing")

        # Create initial state
        state = create_initial_state(
            session_id=session_id,
            uploaded_files=sample_files,
            vector_store=vector_store
        )

        # Process documents
        print("Processing documents...")
        state = document_processor_node(state)

        # Check for errors
        if state.get("error"):
            print(f"✗ Error during processing: {state['error']}")
            return

        num_docs = len(state.get("documents", []))
        if num_docs == 0:
            print("✗ No documents were processed")
            return

        print(f"✓ Processed {len(sample_files)} files, {num_docs} chunks created")

        # ========================================
        # Step 2: Add to Vector Store
        # ========================================
        print_section("Adding to Vector Store")

        print(f"Adding {num_docs} chunks to vector store...")
        try:
            vector_store.add_documents(state["documents"])
            print(f"✓ Added {num_docs} chunks to vector store")
        except Exception as e:
            print(f"✗ Failed to add documents: {e}")
            return

        # ========================================
        # Step 3: Test Queries
        # ========================================
        print_section("Testing Retrieval Queries")

        # Define test queries
        test_queries = [
            {
                "query": "strategy and tactics in warfare",
                "description": "Specific query about Art of War content"
            },
            {
                "query": "What is the main topic?",
                "description": "Generic query about main topic"
            },
            {
                "query": "Sun Tzu art of war military",
                "description": "Direct query using document keywords"
            }
        ]

        # Run each query
        for i, test_query in enumerate(test_queries, 1):
            query_text = test_query["query"]
            description = test_query["description"]

            print_subsection(f"Query {i}: \"{query_text}\"")
            print(f"Description: {description}")

            # Set query in state
            state["user_query"] = query_text

            # Run retrieval
            try:
                state = retrieval_node(state)

                # Check for errors
                if state.get("error"):
                    print(f"\n✗ Retrieval error: {state['error']}")
                    continue

                # Get results
                chunks = state.get("relevant_chunks", [])
                num_chunks = len(chunks)

                print(f"\nFound: {num_chunks} chunks")

                if num_chunks == 0:
                    print("  (No results above similarity threshold 0.70)")
                    print("  Tip: Try lowering the threshold in src/nodes/retrieval.py")
                    print("       or use more specific keywords from your documents")
                else:
                    # Display each chunk
                    for j, chunk in enumerate(chunks, 1):
                        print(f"\n  Chunk {j}:")

                        # Content preview (first 150 chars)
                        content = chunk.page_content[:150].replace('\n', ' ').strip()
                        print(f"    Content: \"{content}...\"")

                        # Metadata
                        source = chunk.metadata.get("source", "unknown")
                        page = chunk.metadata.get("page", "N/A")
                        file_name = Path(source).name

                        print(f"    Source: {file_name}, Page: {page}")

                        # Show other metadata if available
                        if "file_type" in chunk.metadata:
                            print(f"    Type: {chunk.metadata['file_type']}")

            except Exception as e:
                print(f"\n✗ Error during retrieval: {e}")
                import traceback
                traceback.print_exc()

        # ========================================
        # Summary
        # ========================================
        print_section("Test Summary")

        print(f"\n✓ Session ID: {session_id}")
        print(f"✓ Processed files: {len(sample_files)}")
        print(f"✓ Total chunks: {num_docs}")
        print(f"✓ Queries tested: {len(test_queries)}")
        print(f"\nTest completed successfully!")

    except Exception as e:
        print(f"\n{'=' * 70}")
        print("✗ Test failed with unexpected error:")
        print(f"  {type(e).__name__}: {e}")
        print('=' * 70)
        import traceback
        traceback.print_exc()


def main():
    """Main entry point for the test."""
    print("=" * 70)
    print("Retrieval Node Manual Test")
    print("=" * 70)
    print("\nThis test demonstrates the complete retrieval workflow:")
    print("  1. Process documents (load and chunk)")
    print("  2. Add to vector store with embeddings")
    print("  3. Perform similarity search with queries")
    print("  4. Display results")
    print("\nNote: Requires OPENAI_API_KEY in .env file")

    test_retrieval_with_full_flow()


if __name__ == "__main__":
    main()
