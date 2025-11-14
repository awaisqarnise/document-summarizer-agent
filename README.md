# Document Summarizer Agent >

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![LangChain](https://img.shields.io/badge/LangChain->�-green.svg)](https://langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-orange.svg)](https://langchain.com/langgraph)

A production-ready Retrieval-Augmented Generation (RAG) system that processes documents and answers questions using semantic search and AI. Part of a 6-agent learning journey building towards mastery in agentic AI systems.

## Overview

This agent demonstrates a complete, optimized RAG pipeline with:
- **Multi-format document processing** (PDF, Markdown, Text, Python files)
- **Semantic search** with vector embeddings and persistent storage
- **AI-powered question answering** with source citations
- **Performance-optimized architecture** (8x faster queries)
- **Production-ready CLI interface** with session management
- **Comprehensive test suite** (6 scenarios, all passing)

## Key Features

| Feature | Description |
|---------|-------------|
| **Multi-Format Support** | Process PDF, Markdown, Text, and Python files seamlessly |
 **Semantic Search** | Vector-based similarity search using Chroma with cosine similarity |
| **AI-Powered Q&A** | GPT-4 Turbo generates answers with source citations |
| **8x Performance Boost** | Optimized workflows eliminate redundant processing |
| **CLI Interface** | Simple, user-friendly command-line tool with session persistence |
| **LangGraph Orchestration** | State machine workflow management for complex pipelines |
| **Battle-Tested** | 6 comprehensive test scenarios covering edge cases |
| **Persistent Storage** | ChromaDB persistence across sessions - no re-uploading needed |

## Architecture

The system uses **two separate workflows** for optimal performance:

### Upload Workflow (Run Once)
```
Documents -> Load -> Chunk -> Embed -> Store in Vector DB
```
*Time: ~50 seconds for 768 chunks (one-time cost)*

### Query Workflow (Run Many Times - Fast!)
```
Query -> Retrieve from Vector DB -> Generate Answer with Citations
```
*Time: ~5-7 seconds per query (8x improvement!)*

### Key Innovation

**Before optimization**: Monolithic graph reprocessed documents on every query (48 seconds)
```
[Upload + Chunk + Embed] � Retrieve � Generate  L Slow
```

**After optimization**: Separate workflows eliminate redundant processing (5-7 seconds)
```
One-time: [Upload + Chunk + Embed] 
Every query: Retrieve � Generate � Fast
```

**Result**: 8x faster queries, better architecture, production-ready performance

## Performance Benchmarks

### Real-World Results (Art of War PDF - 768 chunks)

| Operation | Old Approach | Optimized | Improvement |
|-----------|--------------|-----------|-------------|
| **First Query** | 48s | 50s (upload) + 5s (query) | N/A |
| **Second Query** | 48s | 5s | **9.6x faster** |
| **Third Query** | 48s | 5s | **9.6x faster** |
| **10 Queries** | 480s (8 min) | 50s + 50s = 100s | **4.8x faster overall** |

### Cost Savings
- **Embeddings**: Pay once vs. pay every query
- **API Calls**: 90% reduction in OpenAI API usage
- **User Experience**: Near-instant responses for follow-up questions

## Installation

### Prerequisites
- Python 3.9 or higher
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))

### Quick Setup

1. **Clone the repository**
```bash
git clone https://github.com/awaisqarnise/document-summarizer-agent.git
cd document-summarizer-agent
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
```bash
# Create .env file
echo "OPENAI_API_KEY=your_api_key_here" > .env

# Or copy from example
cp .env.example .env
# Then edit .env with your actual API key
```

5. **Verify installation**
```bash
python cli.py help
```

## Quick Start

### CLI Usage (Recommended)

#### Basic Workflow
```bash
# 1. Upload documents (one-time setup)
python cli.py upload docs/artofwar.pdf

# 2. Ask questions (fast, can ask multiple times)
python cli.py ask "What are Sun Tzu's key principles of strategy?"

# 3. Ask more questions (no re-upload needed!)
python cli.py ask "How should a general prepare for battle?"

# 4. Check session status
python cli.py status

# 5. Clear session when done
python cli.py clear
```

#### Upload Multiple Documents
```bash
python cli.py upload docs/report.pdf docs/notes.md docs/analysis.txt
```

#### Example Session
```bash
$ python cli.py upload docs/artofwar.pdf
======================================================================
Uploading and Processing Documents
======================================================================

 Created new session: cli_9b3002a6

 Processing 1 file(s)...
  [1/1] artofwar.pdf

 Embedding 768 chunks...

======================================================================
  Upload Complete
======================================================================
  Files processed: 1
  Total chunks: 768
  Session ID: cli_9b3002a6

 Tip: Use 'python cli.py ask "<question>"' to query your documents
======================================================================

$ python cli.py ask "What are the five fundamentals of war?"
======================================================================
  Querying Documents
======================================================================

  Session: cli_9b3002a6
  Documents: 1 file(s)
  Question: What are the five fundamentals of war?

 Searching for relevant information...

======================================================================
  Answer
======================================================================

According to Sun Tzu, the five fundamentals of war are:

1. **The Way (Moral Law)**: Causes people to be in harmony with their ruler
2. **Heaven**: Night, day, cold, heat, times, and seasons
3. **Earth**: Distances, danger, security, open ground, narrow passes
4. **The Commander**: Virtues of wisdom, sincerity, benevolence, courage, and strictness
5. **Method and Discipline**: Organization, control, assignment of ranks, logistics

These five fundamentals should be familiar to every general, and those who master them will be victorious. [artofwar.pdf, Page 3]

======================================================================
 Sources (3)
======================================================================

[1] artofwar.pdf (Page 3)
    "The art of war is governed by five constant factors: The Moral Law, Heaven, Earth, The Commander, and Method and discipline..."

[2] artofwar.pdf (Page 5)
    "The general who wins a battle makes many calculations in his temple ere the battle is fought..."

======================================================================
```

### =
 Python API Usage

```python
from src.graph import process_documents_workflow, query_documents_workflow
from src.vector_store import VectorStoreManager

# Initialize session
session_id = "my_research_session"
vector_store = VectorStoreManager(session_id)

# Step 1: Upload documents (one-time setup)
result = process_documents_workflow(
    session_id=session_id,
    uploaded_files=["docs/report.pdf", "docs/analysis.md"],
    vector_store=vector_store
)

# Add to vector store
vector_store.add_documents(result["documents"])
print(f"Processed {len(result['documents'])} chunks")

# Step 2: Query multiple times (fast!)
queries = [
    "What are the key findings?",
    "What methodology was used?",
    "What are the recommendations?"
]

for query in queries:
    result = query_documents_workflow(
        session_id=session_id,
        user_query=query,
        vector_store=vector_store,
        uploaded_files=["docs/report.pdf", "docs/analysis.md"]
    )

    print(f"\nQ: {query}")
    print(f"A: {result['answer']}")
    print(f"Sources: {len(result['sources'])}")
```

##  Project Structure

```
document-summarizer-agent/
|
+-- cli.py                          # Command-line interface
|
+-- src/
|   +-- graph.py                    # LangGraph workflows
|   +-- state.py                    # State management
|   +-- vector_store.py             # ChromaDB manager
|   |
|   +-- nodes/
|   |   +-- document_processor.py  # Document loading
|   |   +-- retrieval.py           # Semantic search
|   |   +-- generation.py          # Answer generation
|   |
|   +-- loaders/
|   |   +-- __init__.py            # Loader factory
|   |   +-- pdf_loader.py          # PDF loader
|   |   +-- text_loader.py         # Text/MD loader
|   |   +-- python_loader.py       # Python loader
|   |
|   +-- utils/
|       +-- chunking.py             # Text chunking
|
+-- tests/
|   +-- test_graph_manual.py       # Workflow tests
|   +-- test_optimization.py       # Performance tests
|   +-- test_*.py                  # Unit tests
|
+-- docs/
|   +-- artofwar.pdf               # Sample PDF
|   +-- sample.md                  # Sample markdown
|
+-- requirements.txt                # Dependencies
+-- .env.example                    # Env template
+-- .gitignore                      # Git ignores
+-- README.md                       # This file
```

## Configuration

### Environment Variables (.env)
```bash
# Required
OPENAI_API_KEY=your_api_key_here

# Optional (uses defaults if not set)
EMBEDDING_MODEL=text-embedding-3-small
```

### System Parameters

Located in respective modules:

#### Chunking (src/utils/chunking.py)
```python
chunk_size = 1000        # Characters per chunk
chunk_overlap = 200      # Overlap between chunks
```

#### Retrieval (src/nodes/retrieval.py)
```python
k = 5                    # Number of chunks to retrieve
threshold = 0.70         # Cosine similarity threshold (0-1)
```

#### Generation (src/nodes/generation.py)
```python
model = "gpt-4-turbo-preview"
temperature = 0.1        # Low temperature for factual answers
```

#### Embeddings (src/vector_store.py)
```python
model = "text-embedding-3-small"
similarity = "cosine"    # Cosine similarity metric
```

## Testing

### Run Full Test Suite
```bash
# Run comprehensive workflow tests
python tests/test_graph_manual.py

# Run optimization validation
python tests/test_optimization.py
```

### Test Coverage

| Test | Description | Status |
|------|-------------|--------|
| **Test 1: Complete Workflow** | Upload � Query � Answer with citations |  Passing |
| **Test 2: Multiple Queries** | Same session, different queries |  Passing |
| **Test 3: Empty Query** | Graceful handling of empty inputs |  Passing |
| **Test 4: Questions Not in Docs** | Handles out-of-scope questions |  Passing |
| **Test 5: Convenience Function** | Helper function for quick testing |  Passing |
| **Test 6: Invalid Files** | Proper error handling for missing files |  Passing |

**Result**: 6/6 tests passing 

### Sample Test Output
```bash
$ python tests/test_graph_manual.py
======================================================================
LangGraph Workflow - Comprehensive Test Suite
======================================================================

[Test 1: Complete Workflow]
 Processed 768 chunks
 Answer received (450 chars, 3 sources)
 Test 1 PASSED

[Test 2: Multiple Queries]
 Query 1: Answer received
 Query 2: Answer received
 Query 3: Answer received
 Test 2 PASSED

...

======================================================================
Final Results
======================================================================
Tests Passed: 6/6
All tests completed successfully! (
======================================================================
```

## Technical Stack

### Core Framework
- **LangChain** - Framework for LLM applications
- **LangGraph** - Workflow orchestration with state machines
- **Python 3.9+** - Modern Python with type hints

### AI & Embeddings
- **OpenAI GPT-4 Turbo** - Answer generation
- **text-embedding-3-small** - Document embeddings (1536 dimensions)

### Vector Database
- **ChromaDB** - Vector store with persistence
- **Cosine Similarity** - Semantic matching metric

### Document Processing
- **PyPDF** - PDF text extraction
- **LangChain Loaders** - Multi-format document loading
- **Recursive Character Splitter** - Intelligent text chunking

## <� RAG Pipeline Deep Dive

### 1Document Processing Node

**Input**: File paths (PDF, MD, TXT, PY)
**Process**:
```python
1. Load document using appropriate loader
2. Extract text and metadata
3. Split into chunks (1000 chars, 200 overlap)
4. Preserve source and page information
```
**Output**: List of Document objects with metadata

### 2 Retrieval Node

**Input**: User query string
**Process**:
```python
1. Embed query using text-embedding-3-small
2. Search vector store (cosine similarity)
3. Filter by threshold (0.70)
4. Return top-k chunks (k=5)
```
**Output**: Relevant document chunks with scores

### 3 Generation Node

**Input**: Query + Retrieved chunks
**Process**:
```python
1. Build context from chunks
2. Format prompt with context + query
3. Call GPT-4 Turbo (temperature=0.1)
4. Parse answer and extract citations
5. Format response with sources
```
**Output**: Answer with source citations

### Workflow Orchestration (LangGraph)

```python
# Processing Workflow
START -> document_processor -> END

# Query Workflow
START -> retrieval -> generation -> END

# State managed through DocumentSummarizerState TypedDict
```

## =� Use Cases

### 1. Research Assistant
```bash
# Upload research papers
python cli.py upload papers/*.pdf

# Ask research questions
python cli.py ask "What methodologies were used across these studies?"
python cli.py ask "What are the common findings?"
```

### 2. Technical Documentation Q&A
```bash
# Upload documentation
python cli.py upload docs/api/*.md docs/guides/*.md

# Quick reference
python cli.py ask "How do I authenticate with the API?"
python cli.py ask "What are the rate limits?"
```

### 3. Legal Document Analysis
```bash
# Upload contracts/agreements
python cli.py upload contracts/*.pdf

# Query specific clauses
python cli.py ask "What are the termination conditions?"
python cli.py ask "What are the liability limitations?"
```

### 4. Code Documentation
```bash
# Upload codebase
python cli.py upload src/**/*.py

# Ask about implementation
python cli.py ask "How is authentication implemented?"
python cli.py ask "Where are the database queries?"
```

## Current Limitations

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| **API Costs** | Requires OpenAI API key | Use efficient models; cache embeddings |
| **File Size** | Best for < 1000 pages | Chunk large documents; process in batches |
| **Language** | Optimized for English | Works with other languages but may need tuning |
| **Threshold** | May need domain tuning | Adjust threshold based on use case |
| **Embeddings** | 1536 dimensions per chunk | Efficient but has storage implications |

## Future Enhancements

### Phase 1 - Extended Formats
- [ ] DOCX support (Microsoft Word)
- [ ] XLSX/CSV support (Excel spreadsheets)
- [ ] HTML/Web page scraping
- [ ] Audio transcription (Whisper API)

### Phase 2 - Advanced Features
- [ ] Conversation history and context
- [ ] Multi-turn dialogue support
- [ ] Hybrid search (keyword + semantic)
- [ ] Reranking for better results

### Phase 3 - User Interface
- [ ] Streamlit web UI
- [ ] FastAPI REST API
- [ ] WebSocket for streaming responses
- [ ] React frontend

### Phase 4 - Production Deployment
- [ ] Docker containerization
- [ ] Kubernetes deployment
- [ ] Cloud hosting (AWS/GCP/Azure)
- [ ] Monitoring and observability
- [ ] Rate limiting and caching

### Phase 5 - Enterprise Features
- [ ] Multi-user support
- [ ] Role-based access control
- [ ] Document versioning
- [ ] Audit logging
- [ ] SSO integration

## =� Learning Journey

This is **Agent #2** in a 6-agent progression building towards mastery in agentic AI:

| Agent | Focus | Status | Key Learning |
|-------|-------|--------|--------------|
| **#1** | Basic RAG |  Complete | Core RAG concepts, embeddings, vector search |
| **#2** | Production RAG |  Complete | Performance optimization, architecture, testing |
| **#3** | Advanced Reasoning | Next | Tool use, planning, reasoning chains |
| **#4** | Multi-Agent Systems |  Upcoming | Agent coordination, delegation, specialization |
| **#5** | Memory & Context |  Upcoming | Long-term memory, context management, personalization |
| **#6** | Production Deploy |  Upcoming | Scaling, monitoring, enterprise features |

### What I Learned Building This

1. **Performance Matters**: 8x speedup by separating workflows
2. **State Management**: LangGraph state machines for complex workflows
3. **Testing is Critical**: Comprehensive tests catch edge cases
4. **User Experience**: CLI makes complex systems accessible
5. **Production Thinking**: Persistence, error handling, logging

### Deep Dive Documentation

Want to understand the technical decisions and learning process?

- **[Architecture Documentation](architecture.md)** - System design, Week 1 & 2 evolution, performance optimization
- **[Decision Log](decision.md)** - Key technical decisions, trade-offs, and reasoning
- **[Business Value](business.md)** - Real-world applications, ROI analysis, market potential

These documents show the complete learning journey, not just the final code.

##  Contributing

This is a learning project, but suggestions and feedback are welcome!

### How to Contribute

1. **Fork the repository**
2. **Create a feature branch** (`git checkout -b feature/amazing-feature`)
3. **Make your changes**
4. **Add tests** for new functionality
5. **Ensure tests pass** (`python tests/test_graph_manual.py`)
6. **Commit your changes** (`git commit -m 'Add amazing feature'`)
7. **Push to the branch** (`git push origin feature/amazing-feature`)
8. **Open a Pull Request**

### Areas for Contribution
- Additional document format loaders
- More comprehensive tests
- Performance benchmarks
- Documentation improvements
- Bug fixes

## License

MIT License - See [LICENSE](LICENSE) file for details

```
MIT License

Copyright (c) 2024 Awais Qarni

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Author

**Awais Qarni** - Building towards mastery in agentic AI systems

- **LinkedIn**: [awaisqarnise](https://www.linkedin.com/in/awaisqarnise/)
- **GitHub**: [@awaisqarnise](https://github.com/awaisqarnise)
- **Portfolio**: Coming soon

## Acknowledgments

- **LangChain Team** - For the excellent framework and documentation
- **OpenAI** - For GPT-4 and embedding APIs that power this system
- **ChromaDB** - For the fast, embeddable vector database
- **LangGraph Team** - For state machine orchestration tools
- **AI Community** - For inspiration, guidance, and open-source contributions
- **You** - For checking out this project! 

## Related Projects

- [LangChain](https://github.com/langchain-ai/langchain) - Framework for LLM apps
- [LangGraph](https://github.com/langchain-ai/langgraph) - Workflow orchestration
- [ChromaDB](https://github.com/chroma-core/chroma) - Vector database
- [OpenAI Cookbook](https://github.com/openai/openai-cookbook) - OpenAI examples

## Contact & Support

### Questions or Feedback?
- **GitHub Issues**: [Create an issue](https://github.com/awaisqarnise/document-summarizer-agent/issues)
- **LinkedIn**: [Message me](https://www.linkedin.com/in/awaisqarnise/)

### Found a Bug?
Please [open an issue](https://github.com/awaisqarnise/document-summarizer-agent/issues/new) with:
- Description of the bug
- Steps to reproduce
- Expected vs actual behavior
- System information (OS, Python version)

### Have a Feature Request?
[Open a feature request](https://github.com/awaisqarnise/document-summarizer-agent/issues/new) with:
- Description of the feature
- Use case / motivation
- Proposed implementation (optional)

---

<div align="center">

### Star this repo if you find it helpful!

**Building towards mastery in agentic AI, one agent at a time.**

[Report Bug](https://github.com/awaisqarnise/document-summarizer-agent/issues)  [Request Feature](https://github.com/awaisqarnise/document-summarizer-agent/issues)  [Documentation](https://github.com/awaisqarnise/document-summarizer-agent/wiki)

Built with passion by [Awais Qarni](https://www.linkedin.com/in/awaisqarnise/)

</div>