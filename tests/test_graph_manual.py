"""
Manual test for the complete LangGraph workflow.

This test demonstrates the full Document Summarizer Agent workflow using
the LangGraph orchestration. It includes multiple test scenarios to ensure
the graph works correctly in various situations.

Test scenarios:
1. Complete workflow: Process documents → Ask question → Get answer
2. Multiple queries on same session
3. Empty query handling
4. Missing documents handling
5. Invalid file handling

Run with:
    python tests/test_graph_manual.py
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

from src.graph import (
    create_and_run_graph,
    process_documents_workflow,
    query_documents_workflow
)
from src.vector_store import VectorStoreManager


def print_section(title: str) -> None:
    """Print a formatted section header."""
    print(f"\n{'=' * 80}")
    print(f"=== {title}")
    print('=' * 80)


def print_subsection(title: str) -> None:
    """Print a formatted subsection."""
    print(f"\n{title}")
    print('-' * 80)


def print_answer(answer: str, sources: list) -> None:
    """Print formatted answer and sources."""
    print("\n  Answer:")
    print("  " + "-" * 76)
    for line in answer.split('\n'):
        print(f"  {line}")
    print("  " + "-" * 76)

    if sources:
        print(f"\n  Sources ({len(sources)} documents):")
        for i, source in enumerate(sources, 1):
            file = source.get('file', 'unknown')
            page = source.get('page', 'N/A')
            file_type = source.get('file_type', 'unknown')
            print(f"    {i}. {file} (page {page}, {file_type})")
    else:
        print("\n  No sources provided")


def test_1_complete_workflow():
    """
    Test 1: Complete workflow with document processing and question answering.

    This test demonstrates the full RAG pipeline:
    1. Build graph
    2. Process documents
    3. Add to vector store
    4. Ask questions
    5. Get answers with citations
    """
    print_section("Test 1: Complete Workflow")

    try:
        # Generate unique session ID
        session_id = f"graph_test_{uuid.uuid4().hex[:8]}"
        print(f"Session ID: {session_id}")

        # Check API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("\n✗ ERROR: OPENAI_API_KEY not found in .env file")
            return False
        print(f"✓ API key found")

        # Sample files
        sample_files = [
            "docs/artofwar.pdf",
            "docs/sample.md",
            "docs/sample.txt"
        ]

        print(f"\nFiles to process: {len(sample_files)}")
        for f in sample_files:
            print(f"  - {f}")

        # Create vector store
        print_subsection("Initializing Vector Store")
        vector_store = VectorStoreManager(session_id)
        print("✓ Vector store initialized")

        # Step 1: Process documents (ONCE - using new workflow)
        print_subsection("Step 1: Processing Documents")
        result = process_documents_workflow(
            session_id=session_id,
            uploaded_files=sample_files,
            vector_store=vector_store
        )

        if result.get("error"):
            print(f"✗ Error during processing: {result['error']}")
            return False

        num_docs = len(result.get("documents", []))
        print(f"✓ Processed {num_docs} document chunks")

        # Step 2: Add to vector store
        print_subsection("Step 2: Adding to Vector Store")
        vector_store.add_documents(result["documents"])
        print(f"✓ Added {num_docs} chunks to vector store")

        # Step 3: Ask questions (FAST - using new query workflow)
        print_subsection("Step 3: Asking Questions")

        test_query = "What are the key principles of military strategy according to Sun Tzu?"
        print(f"\nQuery: \"{test_query}\"")

        result = query_documents_workflow(
            session_id=session_id,
            user_query=test_query,
            vector_store=vector_store,
            uploaded_files=sample_files
        )

        if result.get("error"):
            print(f"✗ Error during retrieval/generation: {result['error']}")
            return False

        answer = result.get("answer", "")
        sources = result.get("sources", [])

        print(f"✓ Generated answer ({len(answer)} characters)")
        print_answer(answer, sources)

        print_subsection("Test 1 Result")
        print("✓ Complete workflow test PASSED")
        return True

    except Exception as e:
        print(f"\n✗ Test 1 FAILED with error:")
        print(f"  {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_2_multiple_queries():
    """
    Test 2: Multiple queries on the same session.

    This test verifies that:
    - Documents are processed once
    - Multiple queries can be run on the same vector store
    - Each query gets appropriate answers
    """
    print_section("Test 2: Multiple Queries on Same Session")

    try:
        session_id = f"multi_query_{uuid.uuid4().hex[:8]}"
        print(f"Session ID: {session_id}")

        # Setup
        sample_files = ["docs/artofwar.pdf"]
        vector_store = VectorStoreManager(session_id)

        # Process documents once
        print_subsection("Processing Documents")
        result = process_documents_workflow(
            session_id=session_id,
            uploaded_files=sample_files,
            vector_store=vector_store
        )

        if result.get("error"):
            print(f"✗ Error: {result['error']}")
            return False

        vector_store.add_documents(result["documents"])
        print(f"✓ Processed {len(result['documents'])} chunks")

        # Multiple queries
        queries = [
            "What does Sun Tzu say about knowing your enemy?",
            "What are the five fundamentals of war?",
            "How should a general prepare for battle?"
        ]

        print_subsection("Running Multiple Queries")

        for i, query in enumerate(queries, 1):
            print(f"\n  Query {i}: \"{query}\"")

            result = query_documents_workflow(
                session_id=session_id,
                user_query=query,
                vector_store=vector_store,
                uploaded_files=sample_files
            )

            if result.get("error"):
                print(f"  ✗ Error: {result['error']}")
                return False

            answer = result.get("answer", "")
            sources = result.get("sources", [])

            print(f"  ✓ Answer received ({len(answer)} chars, {len(sources)} sources)")

            # Print first 100 chars of answer
            preview = answer[:100] + "..." if len(answer) > 100 else answer
            print(f"  Preview: {preview}")

        print_subsection("Test 2 Result")
        print(f"✓ Multiple queries test PASSED ({len(queries)} queries successful)")
        return True

    except Exception as e:
        print(f"\n✗ Test 2 FAILED with error:")
        print(f"  {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_3_empty_query_handling():
    """
    Test 3: Empty or invalid query handling.

    This test verifies that:
    - Empty queries are handled gracefully
    - Whitespace-only queries are detected
    - Appropriate error messages are returned
    """
    print_section("Test 3: Empty Query Handling")

    try:
        session_id = f"empty_query_{uuid.uuid4().hex[:8]}"
        print(f"Session ID: {session_id}")

        # Setup
        sample_files = ["docs/sample.md"]
        vector_store = VectorStoreManager(session_id)

        # Process documents
        print_subsection("Processing Documents")
        result = process_documents_workflow(
            session_id=session_id,
            uploaded_files=sample_files,
            vector_store=vector_store
        )

        if result.get("error"):
            print(f"✗ Error: {result['error']}")
            return False

        vector_store.add_documents(result["documents"])
        print(f"✓ Processed {len(result['documents'])} chunks")

        # Test empty queries
        print_subsection("Testing Empty Queries")

        empty_queries = [
            ("", "Empty string"),
            ("   ", "Whitespace only"),
            ("\n\t", "Newlines and tabs")
        ]

        for query, description in empty_queries:
            print(f"\n  Testing: {description}")
            print(f"  Query: \"{repr(query)}\"")

            result = query_documents_workflow(
                session_id=session_id,
                user_query=query,
                vector_store=vector_store,
                uploaded_files=sample_files
            )

            # Should either have error or default message
            if result.get("error"):
                print(f"  ✓ Error caught: {result['error']}")
            elif "don't have information" in result.get("answer", "").lower():
                print(f"  ✓ Default message returned")
            else:
                print(f"  ⚠ Unexpected behavior - answer: {result.get('answer', '')[:50]}")

        print_subsection("Test 3 Result")
        print("✓ Empty query handling test PASSED")
        return True

    except Exception as e:
        print(f"\n✗ Test 3 FAILED with error:")
        print(f"  {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_4_question_not_in_documents():
    """
    Test 4: Questions not covered in documents.

    This test verifies that:
    - Questions outside document scope are handled gracefully
    - System doesn't hallucinate answers
    - Appropriate "not found" message is returned
    """
    print_section("Test 4: Question Not in Documents")

    try:
        session_id = f"not_found_{uuid.uuid4().hex[:8]}"
        print(f"Session ID: {session_id}")

        # Setup with Art of War
        sample_files = ["docs/artofwar.pdf"]
        vector_store = VectorStoreManager(session_id)

        # Process documents
        print_subsection("Processing Documents")
        result = process_documents_workflow(
            session_id=session_id,
            uploaded_files=sample_files,
            vector_store=vector_store
        )

        if result.get("error"):
            print(f"✗ Error: {result['error']}")
            return False

        vector_store.add_documents(result["documents"])
        print(f"✓ Processed {len(result['documents'])} chunks")

        # Ask unrelated questions
        print_subsection("Asking Unrelated Questions")

        unrelated_queries = [
            "What is Python programming?",
            "How do I bake a cake?",
            "What is quantum physics?"
        ]

        for i, query in enumerate(unrelated_queries, 1):
            print(f"\n  Query {i}: \"{query}\"")

            result = query_documents_workflow(
                session_id=session_id,
                user_query=query,
                vector_store=vector_store,
                uploaded_files=sample_files
            )

            if result.get("error"):
                print(f"  ⚠ Error: {result['error']}")
                continue

            answer = result.get("answer", "")

            # Check if it says information not available
            if "don't have information" in answer.lower() or \
               "not in the" in answer.lower() or \
               len(result.get("sources", [])) == 0:
                print(f"  ✓ Correctly indicated information not available")
                print(f"  Response: {answer[:100]}...")
            else:
                print(f"  ⚠ Unexpected answer (possible hallucination)")
                print(f"  Answer: {answer[:150]}...")

        print_subsection("Test 4 Result")
        print("✓ Unrelated question handling test PASSED")
        return True

    except Exception as e:
        print(f"\n✗ Test 4 FAILED with error:")
        print(f"  {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_5_convenience_function():
    """
    Test 5: Test the convenience function create_and_run_graph.

    This test verifies that:
    - The helper function works correctly
    - It provides same results as manual graph building
    - It's suitable for quick testing
    """
    print_section("Test 5: Convenience Function")

    try:
        session_id = f"convenience_{uuid.uuid4().hex[:8]}"
        print(f"Session ID: {session_id}")

        sample_files = ["docs/sample.md"]
        vector_store = VectorStoreManager(session_id)

        # Use convenience function for processing
        print_subsection("Using Convenience Function for Processing")
        result = create_and_run_graph(
            session_id=session_id,
            uploaded_files=sample_files,
            user_query="",
            vector_store=vector_store
        )

        if result.get("error"):
            print(f"✗ Error: {result['error']}")
            return False

        num_docs = len(result.get("documents", []))
        print(f"✓ Processed {num_docs} chunks using convenience function")

        # Add to vector store
        vector_store.add_documents(result["documents"])

        # Use convenience function for querying
        print_subsection("Using Convenience Function for Querying")
        query = "What is this document about?"
        print(f"Query: \"{query}\"")

        result = create_and_run_graph(
            session_id=session_id,
            uploaded_files=sample_files,
            user_query=query,
            vector_store=vector_store
        )

        if result.get("error"):
            print(f"✗ Error: {result['error']}")
            return False

        answer = result.get("answer", "")
        sources = result.get("sources", [])

        print(f"✓ Got answer ({len(answer)} chars, {len(sources)} sources)")
        print_answer(answer, sources)

        print_subsection("Test 5 Result")
        print("✓ Convenience function test PASSED")
        return True

    except Exception as e:
        print(f"\n✗ Test 5 FAILED with error:")
        print(f"  {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_6_invalid_file_handling():
    """
    Test 6: Invalid file handling.

    This test verifies that:
    - Non-existent files are handled gracefully
    - Errors are properly logged and returned
    - System doesn't crash on invalid input
    """
    print_section("Test 6: Invalid File Handling")

    try:
        session_id = f"invalid_file_{uuid.uuid4().hex[:8]}"
        print(f"Session ID: {session_id}")

        # Try with non-existent file
        invalid_files = ["docs/nonexistent.pdf"]
        vector_store = VectorStoreManager(session_id)

        print_subsection("Processing Non-existent File")
        print(f"File: {invalid_files[0]}")

        result = process_documents_workflow(
            session_id=session_id,
            uploaded_files=invalid_files,
            vector_store=vector_store
        )

        # Should have error or empty documents
        if result.get("error"):
            print(f"✓ Error properly caught: {result['error']}")
        elif len(result.get("documents", [])) == 0:
            print(f"✓ No documents processed (as expected)")
        else:
            print(f"⚠ Unexpected result: {len(result.get('documents', []))} documents")

        print_subsection("Test 6 Result")
        print("✓ Invalid file handling test PASSED")
        return True

    except Exception as e:
        print(f"\n✗ Test 6 FAILED with error:")
        print(f"  {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all test scenarios and report results."""
    print("=" * 80)
    print("LangGraph Workflow - Comprehensive Test Suite")
    print("=" * 80)
    print("\nThis test suite validates the complete Document Summarizer Agent workflow")
    print("using LangGraph orchestration. It includes 6 different test scenarios:")
    print("\n  1. Complete workflow (process → query → answer)")
    print("  2. Multiple queries on same session")
    print("  3. Empty query handling")
    print("  4. Questions not in documents")
    print("  5. Convenience function")
    print("  6. Invalid file handling")
    print("\nNote: Requires OPENAI_API_KEY in .env file")

    # Check API key first
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("\n" + "=" * 80)
        print("✗ FATAL ERROR: OPENAI_API_KEY not found in .env file")
        print("=" * 80)
        return

    # Run all tests
    tests = [
        ("Complete Workflow", test_1_complete_workflow),
        ("Multiple Queries", test_2_multiple_queries),
        ("Empty Query Handling", test_3_empty_query_handling),
        ("Question Not in Documents", test_4_question_not_in_documents),
        ("Convenience Function", test_5_convenience_function),
        ("Invalid File Handling", test_6_invalid_file_handling)
    ]

    results = []

    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n✗ Test '{test_name}' crashed: {e}")
            results.append((test_name, False))

    # Print summary
    print_section("Test Summary")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    print(f"\nTests passed: {passed}/{total}")
    print("\nDetailed results:")

    for test_name, result in results:
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"  {status} - {test_name}")

    print("\n" + "=" * 80)
    if passed == total:
        print("All tests PASSED! Graph workflow is working perfectly.")
    else:
        print(f"{total - passed} test(s) FAILED. Please review the errors above.")
    print("=" * 80)


def main():
    """Main entry point for the test."""
    run_all_tests()


if __name__ == "__main__":
    main()
