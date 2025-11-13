# Test Suite Documentation

This directory contains tests for the document summarizer components.

## Quick Start

Run all tests at once:
```bash
# Run with pytest (recommended)
pytest tests/ -v

# Or run individual test files
python tests/test_state.py
python tests/test_retrieval.py
python tests/test_document_processor_manual.py
```

## Test Files Overview

### 1. `test_state.py` - State Schema Tests
**What it tests:** The shared state object that gets passed between nodes.

**Tests:**
- ✓ Creating state with just session ID (backward compatible)
- ✓ Creating state with uploaded files
- ✓ Creating state with vector store instance
- ✓ All required fields exist
- ✓ State fields can be modified

**Run:**
```bash
python tests/test_state.py
```

**No API key required** ✓

---

### 2. `test_retrieval.py` - Retrieval Node Tests
**What it tests:** The retrieval node that searches for relevant document chunks.

**Tests:**
- ✓ Handles empty query gracefully
- ✓ Handles missing vector store
- ✓ Performs actual similarity search (requires API key)
- ✓ Preserves other state fields
- ✓ Clears previous errors on success

**Run:**
```bash
python tests/test_retrieval.py
```

**Requires:** OPENAI_API_KEY in `.env` file for full tests

---

### 3. `test_document_processor_manual.py` - Integration Test
**What it tests:** Complete workflow from document processing to vector search.

**What it does:**
1. Loads sample documents (PDF, Markdown, Text)
2. Chunks them into smaller pieces
3. Adds them to vector store with embeddings
4. Performs similarity searches
5. Shows detailed results with formatting

**Run:**
```bash
python tests/test_document_processor_manual.py
```

**Requires:** OPENAI_API_KEY in `.env` file

**Sample output:**
```
============================================================
=== Testing Document Processor Node
============================================================

Files to process: 3
  1. docs/artofwar.pdf
  2. docs/sample.md
  3. docs/sample.txt

✓ Loaded and chunked successfully
✓ Total chunks created: 771

============================================================
=== Testing Vector Store
============================================================

✓ VectorStoreManager initialized
✓ Documents added successfully

============================================================
=== Testing Similarity Search
============================================================

Query: "strategy and tactics in warfare"
Results: 5 chunks found

  Result 1:
    Content: "general will make to increase the safety..."
    Source: artofwar.pdf, Page: 85
```

---

## What Did We Build?

### Component 1: Updated State (`src/state.py`)

**Before:**
```python
state = {
    "uploaded_files": [...],
    "user_query": "...",
    "documents": [...],
    # ... other fields
}
```

**After:**
```python
state = {
    "uploaded_files": [...],
    "user_query": "...",
    "documents": [...],
    "vector_store": VectorStoreManager(...),  # NEW! Shared instance
    # ... other fields
}
```

**Why?** So all nodes can use the same vector store instance instead of creating their own.

**Benefits:**
- 🚀 Faster (no re-initialization)
- 💾 More efficient memory usage
- 🔄 Easier to share data between nodes

---

### Component 2: Retrieval Node (`src/nodes/retrieval.py`)

**What it does:**
```
User Query: "How does authentication work?"
     ↓
[Retrieval Node]
     ↓
Searches vector store for similar content
     ↓
Returns top 5 most relevant chunks (70% similarity threshold)
     ↓
Stores in state["relevant_chunks"]
```

**Code example:**
```python
from src.nodes.retrieval import retrieval_node
from src.state import create_initial_state
from src.vector_store import VectorStoreManager

# Setup
vector_store = VectorStoreManager("session_123")
state = create_initial_state("session_123", vector_store=vector_store)
state["user_query"] = "What is Python?"

# Run retrieval
state = retrieval_node(state)

# Check results
print(f"Found {len(state['relevant_chunks'])} relevant chunks")
```

---

## Running Tests

### Option 1: Run individual test files
```bash
# Test state schema
python tests/test_state.py

# Test retrieval node
python tests/test_retrieval.py

# Test full integration
python tests/test_document_processor_manual.py
```

### Option 2: Run with pytest
```bash
# All tests
pytest tests/ -v

# Specific test file
pytest tests/test_state.py -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

### Option 3: Run only tests that don't need API key
```bash
python tests/test_state.py
# Skips API-dependent tests automatically
```

---

## Troubleshooting

### "OPENAI_API_KEY not found"
**Solution:** Add your API key to `.env` file:
```bash
OPENAI_API_KEY=sk-your-key-here
```

### "ModuleNotFoundError: No module named 'langchain_openai'"
**Solution:** Install dependencies:
```bash
pip install -r requirements.txt
```

### "NumPy version incompatible"
**Solution:** Downgrade NumPy:
```bash
pip install "numpy<2"
```

---

## Test File Locations

```
tests/
├── README_TESTS.md                      # This file
├── test_state.py                        # State schema tests
├── test_retrieval.py                    # Retrieval node tests
├── test_document_processor_manual.py    # Integration test
└── __init__.py
```

---

## Next Steps

After these tests pass, you can:

1. **Add more documents** to `docs/` directory
2. **Customize queries** in `test_document_processor_manual.py`
3. **Adjust thresholds** in retrieval node (currently 0.70)
4. **Build more nodes** following the same pattern

---

## Questions?

- State tests not passing? Check `src/state.py:73`
- Retrieval tests failing? Check `src/nodes/retrieval.py:16`
- Integration test issues? Check `tests/test_document_processor_manual.py:1`
