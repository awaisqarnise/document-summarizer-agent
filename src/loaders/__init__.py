"""
Document loaders for various file formats.

This module provides individual loader classes for different document types
and a factory function for automatic loader selection based on file extension.
"""

import logging
from pathlib import Path
from typing import List

from langchain_core.documents import Document

from .markdown_loader import MarkdownDocumentLoader
from .pdf_loader import PDFDocumentLoader
from .text_loader import TextDocumentLoader

# Configure logging
logger = logging.getLogger(__name__)

__all__ = [
    "PDFDocumentLoader",
    "MarkdownDocumentLoader",
    "TextDocumentLoader",
    "load_document",
]


def load_document(file_path: str) -> List[Document]:
    """
    Load a document using the appropriate loader based on file extension.

    This factory function automatically selects and instantiates the correct
    loader class based on the file's extension, providing a unified interface
    for loading documents of different types.

    Supported file types:
        - PDF (.pdf): Uses PDFDocumentLoader
        - Markdown (.md, .markdown): Uses MarkdownDocumentLoader
        - Text (.txt, .log): Uses TextDocumentLoader

    Args:
        file_path: Path to the document file to load. Can be absolute or relative.

    Returns:
        List of Document objects loaded from the file. The structure depends on
        the file type:
            - PDF: One Document per page
            - Markdown: Typically one Document for the entire file
            - Text: One Document for the entire file

    Raises:
        ValueError: If the file extension is not supported or if the file path
            is empty/invalid.
        FileNotFoundError: If the file does not exist (propagated from loaders).
        Other exceptions: May propagate from the underlying loader implementations.

    Example:
        >>> # Load a PDF document
        >>> docs = load_document("api_guide.pdf")
        >>> print(f"Loaded {len(docs)} pages")

        >>> # Load a Markdown document
        >>> docs = load_document("README.md")
        >>> print(docs[0].page_content[:100])

        >>> # Load a text file
        >>> docs = load_document("notes.txt")

        >>> # Unsupported format raises ValueError
        >>> try:
        ...     docs = load_document("image.png")
        ... except ValueError as e:
        ...     print(f"Error: {e}")
        Error: Unsupported file extension '.png'. Supported: .pdf, .md, .markdown, .txt, .log
    """
    if not file_path:
        raise ValueError("file_path cannot be empty")

    file_path = str(file_path).strip()
    path_obj = Path(file_path)
    filename = path_obj.name
    extension = path_obj.suffix.lower()

    # Define supported extensions and their corresponding loaders
    EXTENSION_LOADER_MAP = {
        ".pdf": (PDFDocumentLoader, "PDFDocumentLoader"),
        ".md": (MarkdownDocumentLoader, "MarkdownDocumentLoader"),
        ".markdown": (MarkdownDocumentLoader, "MarkdownDocumentLoader"),
        ".txt": (TextDocumentLoader, "TextDocumentLoader"),
        ".log": (TextDocumentLoader, "TextDocumentLoader"),
    }

    # Check if extension is supported
    if extension not in EXTENSION_LOADER_MAP:
        supported_extensions = sorted(set(EXTENSION_LOADER_MAP.keys()))
        raise ValueError(
            f"Unsupported file extension '{extension}' for file '{filename}'. "
            f"Supported extensions: {', '.join(supported_extensions)}"
        )

    # Get the appropriate loader class and its name
    loader_class, loader_name = EXTENSION_LOADER_MAP[extension]

    # Log which loader is being used
    logger.info(f"Using {loader_name} for {filename}")

    # Instantiate loader and load the document
    loader = loader_class()
    documents = loader.load(file_path)

    return documents
