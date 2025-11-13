"""
Manual test script for document loaders.

This script tests the load_document factory function with sample files
of different types (PDF, Markdown, Text) to verify that each loader
works correctly and handles the files appropriately.

Run from project root: python test_loaders_manual.py
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.loaders import load_document


def format_number(num: int) -> str:
    """Format number with thousands separator."""
    return f"{num:,}"


def test_loader(file_path: str, loader_name: str) -> None:
    """
    Test a document loader with a specific file.

    Args:
        file_path: Path to the file to load
        loader_name: Name of the loader being tested (for display)
    """
    separator = "=" * 60
    print(f"\nTesting {loader_name}")
    print(separator)

    try:
        # Check if file exists
        if not Path(file_path).exists():
            print(f"❌ Error: File not found: {file_path}")
            print(f"   Please create this file before running the test.")
            return

        # Load the document
        print(f"Loading: {file_path}")
        documents = load_document(file_path)

        if not documents:
            print(f"⚠️  Warning: No documents loaded from {file_path}")
            return

        # Calculate total characters
        total_chars = sum(len(doc.page_content) for doc in documents)

        # Print summary
        print(f"✓ Documents loaded: {len(documents)}")
        print(f"✓ Total characters: {format_number(total_chars)}")

        # Print first document details
        first_doc = documents[0]
        print(f"\n--- First Document Preview ---")

        # Show first 200 characters
        preview_text = first_doc.page_content[:200]
        if len(first_doc.page_content) > 200:
            preview_text += "..."
        print(f"Content preview:\n{preview_text}\n")

        # Show metadata
        print(f"Metadata:")
        for key, value in first_doc.metadata.items():
            # Format the value nicely
            if isinstance(value, str) and len(value) > 50:
                value = value[:50] + "..."
            print(f"  {key}: {value}")

        # Additional statistics
        if len(documents) > 1:
            print(f"\n--- Additional Statistics ---")
            avg_chars = total_chars // len(documents)
            print(f"Average characters per document: {format_number(avg_chars)}")

            # Show character counts for each document (if not too many)
            if len(documents) <= 10:
                print(f"\nCharacter count by document:")
                for i, doc in enumerate(documents):
                    print(f"  Document {i + 1}: {format_number(len(doc.page_content))} chars")

        print(f"\n✅ {loader_name} test completed successfully!")

    except ValueError as e:
        print(f"❌ ValueError: {e}")
    except FileNotFoundError as e:
        print(f"❌ File not found: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

    print(separator)


def main():
    """Run all loader tests."""
    print("=" * 60)
    print("Document Loader Manual Testing")
    print("=" * 60)
    print("\nThis script tests the document loaders with sample files.")
    print("Make sure the following files exist in the docs/ directory:")
    print("  - docs/artofwar.pdf (or any PDF)")
    print("  - docs/sample.md")
    print("  - docs/sample.txt")
    print()

    # Test files configuration
    test_cases = [
        ("docs/artofwar.pdf", "PDF Loader"),
        ("docs/sample.md", "Markdown Loader"),
        ("docs/sample.txt", "Text Loader"),
    ]

    # Run tests
    for file_path, loader_name in test_cases:
        test_loader(file_path, loader_name)

    # Final summary
    print("\n" + "=" * 60)
    print("All Tests Completed")
    print("=" * 60)

    # Test error handling
    print("\n--- Testing Error Handling ---")
    print("\nTest 1: Unsupported file extension")
    try:
        load_document("test.png")
        print("❌ Should have raised ValueError")
    except ValueError as e:
        print(f"✓ Correctly raised ValueError: {e}")

    print("\nTest 2: Empty file path")
    try:
        load_document("")
        print("❌ Should have raised ValueError")
    except ValueError as e:
        print(f"✓ Correctly raised ValueError: {e}")

    print("\nTest 3: Non-existent file")
    try:
        result = load_document("docs/nonexistent.txt")
        if not result:
            print("✓ Correctly returned empty list for non-existent file")
    except Exception as e:
        print(f"✓ Handled error: {type(e).__name__}: {e}")

    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
