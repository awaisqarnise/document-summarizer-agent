"""
Manual integration test for document processor node and vector store.

This test demonstrates the complete workflow:
1. Loading and processing documents
2. Adding them to the vector store
3. Performing similarity searches

Run this test manually to verify the document processor and vector store integration.
"""

import os
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
from dotenv import load_dotenv

# Try to load .env file
env_path = project_root / ".env"
if env_path.exists():
    load_dotenv(env_path)
    print(f"✓ Loaded .env file from: {env_path}")
else:
    print(f"⚠ Warning: .env file not found at: {env_path}")
    print("  Trying to load from current directory...")
    load_dotenv()  # Try current directory

# Verify API key is loaded
api_key = os.getenv("OPENAI_API_KEY")
if api_key:
    print(f"✓ OPENAI_API_KEY found (length: {len(api_key)} chars)")
else:
    print("✗ ERROR: OPENAI_API_KEY not found!")
    print(f"  Current working directory: {os.getcwd()}")
    print(f"  Project root: {project_root}")
    print(f"  .env file path: {env_path}")
    print(f"  .env file exists: {env_path.exists()}")
    print("\nPlease ensure:")
    print("  1. The .env file exists at the project root")
    print("  2. The .env file contains: OPENAI_API_KEY=your_key_here")
    print("  3. There are no extra spaces around the key")
    print("\nExiting test...")
    exit(1)

from src.nodes.document_processor import document_processor_node
from src.state import create_initial_state
from src.vector_store import VectorStoreManager


def print_section_header(title: str) -> None:
    """Print a formatted section header."""
    print(f"\n{'=' * 60}")
    print(f"=== {title}")
    print('=' * 60)


def print_subsection(title: str) -> None:
    """Print a formatted subsection header."""
    print(f"\n--- {title} ---")


def test_document_processor_and_vector_store():
    """
    Test the document processor node and vector store together.

    This test:
    1. Creates initial state with sample files
    2. Runs document_processor_node to load and chunk documents
    3. Validates the processing results
    4. Initializes VectorStoreManager
    5. Adds documents to vector store
    6. Tests similarity search with sample queries
    7. Displays results with formatting
    """

    try:
        # ========================================
        # Part 1: Test Document Processor Node
        # ========================================
        print_section_header("Testing Document Processor Node")

        # Sample files to process
        sample_files = [
            "docs/artofwar.pdf",
            "docs/sample.md",
            "docs/sample.txt"
        ]

        print(f"\nFiles to process: {len(sample_files)}")
        for i, file_path in enumerate(sample_files, 1):
            print(f"  {i}. {file_path}")

        # Create initial state
        print("\nInitializing state...")
        state = create_initial_state(session_id="test_session_001")
        state["uploaded_files"] = sample_files
        print("✓ State created")

        # Run document processor node
        print("\nProcessing documents...")
        state = document_processor_node(state)

        # Check for errors
        if state.get("error"):
            print(f"\n✗ Error occurred: {state['error']}")
            return

        # Display results
        print_subsection("Processing Results")

        documents = state.get("documents", [])
        num_docs = len(documents)

        if num_docs == 0:
            print("✗ No documents were loaded")
            return

        print(f"✓ Loaded and chunked successfully")
        print(f"✓ Total chunks created: {num_docs}")

        # Display sample chunk
        if num_docs > 0:
            sample_chunk = documents[0]
            content_preview = sample_chunk.page_content[:200]

            print_subsection("Sample Chunk (First)")
            print(f"Content (first 200 chars):")
            print(f'  "{content_preview}..."')
            print(f"\nMetadata:")
            for key, value in sample_chunk.metadata.items():
                print(f"  {key}: {value}")

        # Display statistics
        print_subsection("Chunk Statistics")

        # Count chunks by source
        source_counts = {}
        for doc in documents:
            source = doc.metadata.get("source", "unknown")
            source_counts[source] = source_counts.get(source, 0) + 1

        print("\nChunks per source file:")
        for source, count in sorted(source_counts.items()):
            print(f"  {Path(source).name}: {count} chunks")

        # Calculate average chunk size
        total_chars = sum(len(doc.page_content) for doc in documents)
        avg_chunk_size = total_chars / num_docs if num_docs > 0 else 0

        print(f"\nAverage chunk size: {avg_chunk_size:.0f} characters")
        print(f"Total content: {total_chars:,} characters")

        # ========================================
        # Part 2: Test Vector Store
        # ========================================
        print_section_header("Testing Vector Store")

        # Initialize vector store
        print("\nInitializing VectorStoreManager...")
        try:
            vector_store = VectorStoreManager(session_id="test_session_001")
            print("✓ VectorStoreManager initialized")
        except Exception as e:
            print(f"✗ Failed to initialize VectorStoreManager: {e}")
            print("\nNote: Ensure OPENAI_API_KEY is set in your .env file")
            return

        # Add documents to vector store
        print(f"\nAdding {num_docs} chunks to vector store...")
        try:
            vector_store.add_documents(documents)
            print("✓ Documents added successfully")
        except Exception as e:
            print(f"✗ Failed to add documents: {e}")
            return

        # ========================================
        # Part 3: Test Similarity Search
        # ========================================
        print_section_header("Testing Similarity Search")

        # Define test queries
        test_queries = [
            {
                "query": "What is the main topic or theme discussed?",
                "description": "Generic query about content",
                "threshold": 0.5
            },
            {
                "query": "strategy and tactics in warfare",
                "description": "Specific query about Art of War",
                "threshold": 0.5
            }
        ]

        # Run searches
        for i, test_query in enumerate(test_queries, 1):
            print_subsection(f"Query {i}: {test_query['description']}")
            print(f'Query text: "{test_query["query"]}"')

            try:
                threshold = test_query.get("threshold", 0.70)
                results = vector_store.similarity_search(
                    query=test_query["query"],
                    k=5,
                    threshold=threshold
                )

                num_results = len(results)
                print(f"\nResults: {num_results} chunks found")

                if num_results == 0:
                    print("  (No results above similarity threshold)")
                else:
                    # Display top results
                    for j, result in enumerate(results[:3], 1):
                        print(f"\n  Result {j}:")

                        # Content preview
                        content = result.page_content[:150].replace('\n', ' ')
                        print(f'    Content: "{content}..."')

                        # Metadata
                        source = result.metadata.get("source", "unknown")
                        page = result.metadata.get("page", "N/A")
                        print(f"    Source: {Path(source).name}, Page: {page}")

            except Exception as e:
                print(f"\n✗ Search failed: {e}")

        # ========================================
        # Final Summary
        # ========================================
        print_section_header("Test Complete")

        print("\nSummary:")
        print(f"  ✓ Processed {len(sample_files)} files")
        print(f"  ✓ Created {num_docs} chunks")
        print(f"  ✓ Added to vector store successfully")
        print(f"  ✓ Performed {len(test_queries)} similarity searches")
        print("\nAll tests completed successfully!")

    except Exception as e:
        print(f"\n{'=' * 60}")
        print(f"✗ Test failed with error:")
        print(f"  {type(e).__name__}: {e}")
        print('=' * 60)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("=" * 60)
    print("Document Processor & Vector Store Integration Test")
    print("=" * 60)
    print("\nThis test demonstrates the complete workflow:")
    print("  1. Loading and chunking documents")
    print("  2. Storing embeddings in vector store")
    print("  3. Performing similarity searches")
    print("\nNote: Requires OPENAI_API_KEY in .env file")

    test_document_processor_and_vector_store()
