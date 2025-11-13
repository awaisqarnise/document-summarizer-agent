#!/usr/bin/env python3
"""
Command-line interface for the Document Summarizer Agent.

This CLI provides an interactive way to upload documents, ask questions,
and manage sessions for the RAG-based document summarization system.

Usage:
    python cli.py upload <files...>     # Process and embed documents
    python cli.py ask "<question>"      # Query documents
    python cli.py status                # Show session info
    python cli.py clear                 # Reset session
    python cli.py help                  # Show help

Example:
    $ python cli.py upload docs/artofwar.pdf
    $ python cli.py ask "What are Sun Tzu's key principles?"
    $ python cli.py status
    $ python cli.py clear
"""

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(project_root / ".env")

from src.graph import process_documents_workflow, query_documents_workflow
from src.vector_store import VectorStoreManager

# Configure logging
logging.basicConfig(
    level=logging.WARNING,  # Only show warnings and errors in CLI
    format='%(levelname)s - %(message)s'
)

# Session file location
SESSION_FILE = project_root / ".session"


class SessionManager:
    """Manages persistent session state for the CLI."""

    def __init__(self, session_file: Path = SESSION_FILE):
        """
        Initialize session manager.

        Args:
            session_file: Path to session state file
        """
        self.session_file = session_file

    def load(self) -> Optional[Dict[str, Any]]:
        """
        Load session from file.

        Returns:
            Session data dict or None if no session exists
        """
        if not self.session_file.exists():
            return None

        try:
            with open(self.session_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠ Warning: Could not load session file: {e}")
            return None

    def save(self, session_data: Dict[str, Any]) -> None:
        """
        Save session to file.

        Args:
            session_data: Session data to persist
        """
        try:
            with open(self.session_file, 'w') as f:
                json.dump(session_data, f, indent=2)
        except Exception as e:
            print(f"⚠ Warning: Could not save session: {e}")

    def clear(self) -> None:
        """Delete session file."""
        if self.session_file.exists():
            self.session_file.unlink()

    def exists(self) -> bool:
        """Check if session file exists."""
        return self.session_file.exists()


class DocumentSummarizerCLI:
    """Command-line interface for Document Summarizer Agent."""

    def __init__(self):
        """Initialize CLI with session manager."""
        self.session_manager = SessionManager()

    def check_api_key(self) -> bool:
        """
        Check if OPENAI_API_KEY is set.

        Returns:
            True if API key exists, False otherwise
        """
        if not os.getenv("OPENAI_API_KEY"):
            print(" Error: OPENAI_API_KEY not found in environment")
            print("  Please set it in .env file or export it:")
            print("  export OPENAI_API_KEY='your-key-here'")
            return False
        return True

    def upload_documents(self, file_paths: List[str]) -> int:
        """
        Upload and process documents.

        Args:
            file_paths: List of file paths to upload

        Returns:
            Exit code (0 for success, 1 for error)
        """
        if not self.check_api_key():
            return 1

        if not file_paths:
            print(" Error: No files specified")
            print("  Usage: python cli.py upload <files...>")
            return 1

        # Validate files exist
        missing_files = []
        for file_path in file_paths:
            if not Path(file_path).exists():
                missing_files.append(file_path)

        if missing_files:
            print(f" Error: The following files were not found:")
            for file_path in missing_files:
                print(f"  - {file_path}")
            return 1

        print(f"\n{'='*70}")
        print("📤 Uploading and Processing Documents")
        print(f"{'='*70}\n")

        # Load or create session
        session_data = self.session_manager.load()
        if session_data:
            session_id = session_data["session_id"]
            print(f" Using existing session: {session_id}")
            existing_files = set(session_data.get("uploaded_files", []))
        else:
            session_id = f"cli_{uuid.uuid4().hex[:8]}"
            print(f" Created new session: {session_id}")
            existing_files = set()

        # Initialize vector store
        vector_store = VectorStoreManager(session_id)

        # Process documents
        print(f"\n Processing {len(file_paths)} file(s)...")
        for i, file_path in enumerate(file_paths, 1):
            print(f"  [{i}/{len(file_paths)}] {Path(file_path).name}")

        try:
            # Use process_documents_workflow
            result = process_documents_workflow(
                session_id=session_id,
                uploaded_files=file_paths,
                vector_store=vector_store
            )

            if result.get("error"):
                print(f"\n Error: {result['error']}")
                return 1

            # Add to vector store
            documents = result.get("documents", [])
            if not documents:
                print("\n Error: No documents were processed")
                return 1

            print(f"\n Embedding {len(documents)} chunks...")
            vector_store.add_documents(documents)

            # Update session
            all_files = list(existing_files.union(set(file_paths)))
            session_data = {
                "session_id": session_id,
                "uploaded_files": all_files,
                "chunk_count": len(documents),
                "last_query": session_data.get("last_query") if session_data else None
            }
            self.session_manager.save(session_data)

            print(f"\n{'='*70}")
            print("✓ Upload Complete")
            print(f"{'='*70}")
            print(f"  Files processed: {len(file_paths)}")
            print(f"  Total chunks: {len(documents)}")
            print(f"  Session ID: {session_id}")
            print(f"\n Tip: Use 'python cli.py ask \"<question>\"' to query your documents")
            print(f"{'='*70}\n")

            return 0

        except Exception as e:
            print(f"\n✗ Error during upload: {e}")
            logging.exception("Upload failed")
            return 1

    def ask_question(self, question: str) -> int:
        """
        Ask a question about uploaded documents.

        Args:
            question: User's question

        Returns:
            Exit code (0 for success, 1 for error)
        """
        if not self.check_api_key():
            return 1

        if not question or not question.strip():
            print(" Error: Empty question")
            print("  Usage: python cli.py ask \"<your question>\"")
            return 1

        # Check if session exists
        session_data = self.session_manager.load()
        if not session_data:
            print("  Error: No documents uploaded")
            print("  Please upload documents first:")
            print("  python cli.py upload <files...>")
            return 1

        session_id = session_data["session_id"]
        uploaded_files = session_data.get("uploaded_files", [])

        if not uploaded_files:
            print("  Error: No documents in session")
            print("  Please upload documents first:")
            print("  python cli.py upload <files...>")
            return 1

        print(f"\n{'='*70}")
        print("... Querying Documents")
        print(f"{'='*70}\n")
        print(f"  Session: {session_id}")
        print(f"  Documents: {len(uploaded_files)} file(s)")
        print(f"  Question: {question}\n")

        # Initialize vector store
        vector_store = VectorStoreManager(session_id)

        try:
            print(" Searching for relevant information...")

            # Use query_documents_workflow
            result = query_documents_workflow(
                session_id=session_id,
                user_query=question,
                vector_store=vector_store,
                uploaded_files=uploaded_files
            )

            if result.get("error"):
                print(f"\n Error: {result['error']}")
                return 1

            answer = result.get("answer", "")
            sources = result.get("sources", [])

            # Update session with last query
            session_data["last_query"] = question
            self.session_manager.save(session_data)

            # Display results
            print(f"\n{'='*70}")
            print("  Answer")
            print(f"{'='*70}\n")
            print(answer)

            if sources:
                print(f"\n{'='*70}")
                print(f" Sources ({len(sources)})")
                print(f"{'='*70}\n")
                for i, source in enumerate(sources, 1):
                    file_name = source.get("file", "Unknown")
                    page = source.get("page", "N/A")
                    excerpt = source.get("excerpt", "")

                    print(f"[{i}] {file_name} (Page {page})")
                    if excerpt:
                        # Truncate long excerpts
                        excerpt_preview = excerpt[:150] + "..." if len(excerpt) > 150 else excerpt
                        print(f"    \"{excerpt_preview}\"")
                    print()

            print(f"{'='*70}\n")

            return 0

        except Exception as e:
            print(f"\n Error during query: {e}")
            logging.exception("Query failed")
            return 1

    def show_status(self) -> int:
        """
        Show current session status.

        Returns:
            Exit code (0 for success)
        """
        session_data = self.session_manager.load()

        print(f"\n{'='*70}")
        print("  Session Status")
        print(f"{'='*70}\n")

        if not session_data:
            print("No active session")
            print("\n Tip: Use 'python cli.py upload <files...>' to start")
        else:
            session_id = session_data.get("session_id", "Unknown")
            uploaded_files = session_data.get("uploaded_files", [])
            chunk_count = session_data.get("chunk_count", 0)
            last_query = session_data.get("last_query")

            print(f"Session ID: {session_id}")
            print(f"Files uploaded: {len(uploaded_files)}")
            if uploaded_files:
                print("\nUploaded files:")
                for file_path in uploaded_files:
                    print(f"  - {Path(file_path).name}")
            print(f"\nTotal chunks: {chunk_count}")

            if last_query:
                query_preview = last_query[:60] + "..." if len(last_query) > 60 else last_query
                print(f"Last query: \"{query_preview}\"")

        print(f"\n{'='*70}\n")
        return 0

    def clear_session(self) -> int:
        """
        Clear current session.

        Returns:
            Exit code (0 for success)
        """
        if not self.session_manager.exists():
            print("\n No active session to clear\n")
            return 0

        self.session_manager.clear()
        print(f"\n{'='*70}")
        print("✓ Session Cleared")
        print(f"{'='*70}")
        print("All session data has been removed.")
        print("\n Tip: Use 'python cli.py upload <files...>' to start a new session")
        print(f"{'='*70}\n")
        return 0

    def show_help(self) -> int:
        """
        Show help message.

        Returns:
            Exit code (0 for success)
        """
        help_text = """
╔══════════════════════════════════════════════════════════════════════╗
║           Document Summarizer Agent - Command Line Interface         ║
╚══════════════════════════════════════════════════════════════════════╝

USAGE:
    python cli.py <command> [arguments]

COMMANDS:
    upload <files...>    Upload and process documents for querying
    ask "<question>"     Ask a question about uploaded documents
    status               Show current session information
    clear                Clear session and start fresh
    help                 Show this help message

EXAMPLES:
    # Upload single document
    python cli.py upload docs/report.pdf

    # Upload multiple documents
    python cli.py upload docs/report.pdf docs/notes.md docs/guide.txt

    # Ask a question
    python cli.py ask "What are the key findings?"

    # Check session status
    python cli.py status

    # Clear session and start over
    python cli.py clear

WORKFLOW:
    1. Upload documents (one-time setup)
       $ python cli.py upload docs/artofwar.pdf

    2. Ask questions (fast, can ask multiple times)
       $ python cli.py ask "What are Sun Tzu's principles?"
       $ python cli.py ask "How should a general prepare?"

    3. Upload more documents (adds to existing session)
       $ python cli.py upload docs/additional.pdf

    4. Clear when done
       $ python cli.py clear

SUPPORTED FILE TYPES:
    - PDF (.pdf)
    - Text (.txt)
    - Markdown (.md)
    - Python (.py)

REQUIREMENTS:
    - OPENAI_API_KEY must be set in .env file or environment
    - Documents are processed using OpenAI embeddings
    - Answers are generated using GPT-4

NOTES:
    - Session data is stored in .session file
    - Each session has a unique ID
    - Documents are embedded once and can be queried many times
    - Use 'clear' to reset and start a new session

For more information, see: docs/README.md
"""
        print(help_text)
        return 0


def main() -> int:
    """
    Main CLI entry point.

    Returns:
        Exit code (0 for success, 1 for error)
    """
    parser = argparse.ArgumentParser(
        description="Document Summarizer Agent CLI",
        add_help=False  # We'll handle help ourselves
    )
    parser.add_argument(
        "command",
        nargs='?',
        choices=["upload", "ask", "status", "clear", "help"],
        help="Command to execute"
    )
    parser.add_argument(
        "args",
        nargs='*',
        help="Command arguments"
    )

    # Parse arguments
    args = parser.parse_args()

    # Initialize CLI
    cli = DocumentSummarizerCLI()

    # Handle commands
    if not args.command or args.command == "help":
        return cli.show_help()

    elif args.command == "upload":
        return cli.upload_documents(args.args)

    elif args.command == "ask":
        if not args.args:
            print(" Error: Question required")
            print("  Usage: python cli.py ask \"<your question>\"")
            return 1
        # Join all args to handle questions without quotes
        question = " ".join(args.args)
        return cli.ask_question(question)

    elif args.command == "status":
        return cli.show_status()

    elif args.command == "clear":
        return cli.clear_session()

    else:
        print(f"✗ Unknown command: {args.command}")
        print("  Use 'python cli.py help' for usage information")
        return 1


if __name__ == "__main__":
    sys.exit(main())
