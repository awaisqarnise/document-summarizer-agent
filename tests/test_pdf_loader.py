import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.loaders.pdf_loader import PDFDocumentLoader

loader = PDFDocumentLoader()

# Test 1: Load a real PDF (put a sample PDF in docs/ folder)
docs = loader.load("docs/artofwar.pdf")
print(f"Loaded {len(docs)} pages")
print(f"First page preview: {docs[0].page_content[:100]}")
print(f"Metadata: {docs[0].metadata}")

# Test 2: Try loading non-existent file (should handle gracefully)
try:
    docs = loader.load("nonexistent.pdf")
except FileNotFoundError:
    print("✅ Correctly raised FileNotFoundError")