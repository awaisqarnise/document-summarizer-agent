# Architecture Overview

## 1. System Overview

**Document Summarizer Agent** is a smart assistant that helps you find answers from your own documents.

You can upload three types of files:
- PDF
- Markdown
- Text

Instead of reading long documents, you can ask a question in plain language. The system will read through your uploaded files, find the most relevant parts, and summarize the answer with proper citations showing exactly where that information came from.

**In simple terms:** It lets you query your own data like Google, but with more accuracy and traceability.

### Data Flow

1. User uploads files
2. Document Processor loads and chunks them
3. Vector Store converts those chunks into embeddings and stores them
4. User asks a question
5. Retrieval node finds the most relevant chunks
6. Generation node creates the final answer with citations

```
[Upload Files]
    ↓
[Document Processor → Chunking]
    ↓
[Vector Store (Chroma)]
    ↓
[Retrieval → Generation → Answer + Citations]
```

---

## 2. Component Deep Dive

### A. Document Loaders

We use **separate loaders** for PDF, Markdown, and Text files because each file type has a different structure. It is easier to manage, debug, and maintain separate loaders rather than mixing everything in one file.

#### What PyPDFLoader does
It reads each page of a PDF, extracts the text, and creates a `Document` object for every page.

#### Metadata we store
- Filename
- File type
- Page number

This helps when citing sources later, for example: `[report.pdf, page 4]`.

#### If a PDF is corrupted
The system logs an error message such as "Corrupted or invalid PDF file" and skips that file without crashing.

---

### B. Chunking Strategy

Large documents are broken into smaller pieces called **chunks** to make processing faster and retrieval more accurate.

Each chunk is **1,000 characters long** with **200 characters overlapping** to keep context between chunks.

#### Why 1,000 characters?
- **1,000 characters** is a balanced size
- **5,000** would be too large and slow to embed
- **100** would be too small and lose meaning

#### Why 200-character overlap?
The 200-character overlap helps preserve context between chunks so that no sentence is cut in half.

**Example:**
```
Chunk 1: "...Authentication uses JWT tokens for"
Chunk 2: "JWT tokens for security and session management..."
```

The phrase "JWT tokens for" appears in both chunks, keeping continuity.

---

### C. Vector Store (Chroma)

The **vector store** is a semantic database that stores document embeddings.

An **embedding** is a way to turn text into numbers so computers can understand meaning instead of words.

#### Why cosine similarity?
- **L2 distance** measures straight-line distance, which is affected by vector size
- **Cosine similarity** measures the angle between two meanings, making it better for text comparisons

#### When we call `add_documents()`:
1. Validate documents
2. Embed each chunk using OpenAI embeddings
3. Store embeddings, text, and metadata in Chroma
4. Handle exceptions such as:
   - Rate limits (429)
   - Authentication errors (401)
   - General failures

#### When we call `similarity_search()`:
1. Validate query, k, and threshold
2. Get results with distances from Chroma
3. Convert distances to similarity:
   ```
   similarity = 1 - (distance / 2)
   ```
   Here, `1.0` means identical, `0` means completely different
4. Keep results with similarity above threshold (0.70)
5. Return top matches for the generation step

#### Storage type
Chroma is currently **in-memory**, meaning data is lost when the app restarts.

If we want persistence, we can set a folder path and call `persist()`.

---

### D. Retrieval Node

The retrieval node handles searching for relevant document chunks based on the question.

#### Threshold 0.70
Means only results that are at least **70% semantically similar** to the query are accepted.

#### k = 5
Returns the **top 5 most relevant chunks**. Increasing to 20 brings more data but also more noise.

#### If no chunks pass the threshold
The system simply returns a message saying no information was found.

**We adjust these parameters based on:**
- Size of documents
- Quality of responses
- Lower threshold increases **recall**
- Higher threshold improves **precision**

---

### E. Generation Node

This is where the final answer is created.

#### Why we build a prompt with context
LLMs are stateless, so we provide the document chunks (context) each time along with the user's question.

#### 20K character limit
To stay within model context limits and avoid cutting off content, we restrict the total text fed into the model to around **20,000 characters**.

If it exceeds this, we only use the top few chunks.

#### Citations
Each chunk carries metadata (filename, page number).

The LLM is instructed to include citations like `[filename, page X]` in the answer.

#### Preventing hallucination
- The system message strictly tells the model to answer **only from context**
- Temperature is set low (**0.1**) to keep it factual
- If no relevant information exists, it must reply:
  > "I don't have information about that in the uploaded documents."

---

## 3. Technical Trade-offs

### Memory vs Disk

We use **in-memory Chroma** for now.

**Pros:**
- Fast and simple
- No extra configuration or persistence management

**Cons:**
- Data is lost on restart
- Not scalable across multiple sessions

**When to switch to persistent storage:**
- If we need to keep data across restarts
- For production systems where users upload once and query later
- When running on multiple servers or needing audit logs

---

### Cost vs Quality

#### Embeddings
- Use **OpenAI** ($0.02 per 1M tokens)
- **Alternatives:**
  - Open-source models like BGE or E5
  - Cohere/Voyage embeddings for custom hosting

#### Generation
- **GPT-4** for quality and reasoning
- **GPT-3.5** can be used for faster, cheaper, but less reliable answers
- **Hybrid setup:** Use 3.5 for general queries and GPT-4 for complex ones

---

### Speed vs Accuracy

#### Threshold 0.70 vs 0.50
- **0.70** gives higher precision and less noise
- **0.50** retrieves broader but less focused results
- Lower threshold means longer prompts and slower generation

#### k = 5 vs k = 10
- **k=5** is faster with fewer chunks and less token cost
- **k=10** gives more coverage but increases prompt size and processing time

---

## Summary

The architecture of this **RAG-based document summarizer** balances simplicity and performance.

It focuses on:
- Quick in-memory processing for experimentation
- Modular loaders for flexibility
- Chunking for better retrieval accuracy
- Generation with grounded citations for trustworthy answers

**Future improvements include:**
- Adding persistence
- Multi-session indexing
- Adaptive threshold tuning based on query complexity

---

## Week 2: Performance Optimization & Production Architecture

### The Problem We Discovered

During testing, we discovered a critical performance issue:
- Each query took 48 seconds
- The system was reloading and reprocessing documents on every query
- For a 264-page PDF (Art of War), this meant:
  - 45 seconds loading the file
  - 2 seconds chunking
  - 1 second querying

**Root Cause**: The monolithic graph architecture ran ALL nodes (including document processing) on every invocation, even for queries.

### The Solution: Separated Workflows

We refactored from one monolithic graph to two specialized workflows:

#### Before (Monolithic):
```
graph.invoke(state)
    |
    v
[Document Processor] <- Always runs, even for queries!
    |
    v
[Retrieval]
    |
    v
[Generation]
```

**Problem**: Document processor ran every time, reloading files unnecessarily.

#### After (Separated):
```
Upload Workflow:
process_documents_workflow()
    |
    v
[Document Processor] <- Runs ONCE
    |
    v
  END

Query Workflow:
query_documents_workflow()
    |
    v
[Retrieval] <- Starts here, no document loading!
    |
    v
[Generation]
    |
    v
  END
```

**Benefit**: Document processing happens once, queries skip directly to retrieval.

### Architectural Principles Applied

1. **Separation of Concerns**: Upload and query are fundamentally different operations
2. **Operation Lifecycle Matching**: Match architecture to operation frequency
   - Upload: Infrequent, expensive (once per document set)
   - Query: Frequent, should be fast (many times per session)
3. **State Management**: Session-based tracking with persistent vector store
4. **Performance First**: Design for the common case (queries >> uploads)

### Implementation Details

**Two Workflow Functions** (in src/graph.py):
```python
def process_documents_workflow():
    """Upload workflow - processes documents once"""
    graph = StateGraph(DocumentSummarizerState)
    graph.add_node("process", document_processor_node)
    graph.set_entry_point("process")
    graph.add_edge("process", END)
    return graph.compile()

def query_documents_workflow():
    """Query workflow - fast retrieval + generation"""
    graph = StateGraph(DocumentSummarizerState)
    graph.add_node("retrieve", retrieval_node)
    graph.add_node("generate", generation_node)
    graph.set_entry_point("retrieve")  # Starts at retrieval!
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", END)
    return graph.compile()
```

### Vector Store Persistence

Added persistent storage to ensure embeddings survive across sessions:
```python
self.vectorstore = Chroma(
    collection_name=f"docs_{session_id}",
    embedding_function=self.embeddings,
    persist_directory=f"./chroma_db_{session_id}"  # Persist to disk
)
```

**Why**: Without persistence, embeddings are lost when vector store is recreated for queries.

### Session Management

Implemented session tracking via .session file:
- Tracks uploaded files
- Stores session ID
- Remembers chunk count
- Saves last query

**Purpose**: Enables stateful interactions across multiple CLI invocations.

### Performance Results

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| First query | 48 sec | 5-7 sec | 8x faster |
| Subsequent queries | 48 sec | 5-7 sec | 8x faster |
| File reloading | Every query | Never | ∞ improvement |

### CLI Interface

Added command-line interface for better usability:
- `upload`: Process documents (uses upload workflow)
- `ask`: Query documents (uses query workflow)
- `status`: Show session info
- `clear`: Reset session

**Architecture**: Thin wrapper around workflows, handles I/O and formatting.

### Key Learnings

1. **Performance bottlenecks often stem from architecture, not code**
   - Our issue wasn't slow file loading, it was unnecessary file loading
   - Solution wasn't optimization, it was restructuring

2. **State management is critical in stateful systems**
   - Initial attempts at skip logic failed due to state handling
   - Proper solution required persistent storage and session tracking

3. **Match architecture to workload patterns**
   - Expensive operations (upload) → Run once
   - Fast operations (query) → Run many times
   - Don't mix them in one workflow

4. **Test realistic scenarios**
   - Small files (sample.md) masked the problem
   - Large files (artofwar.pdf) revealed the bottleneck
   - Always test with production-scale data

### Trade-offs Made

**Chosen**: Separate workflows
- ✅ Pro: 8x faster queries
- ✅ Pro: Cleaner separation of concerns
- ✅ Pro: Easier to scale (can put upload on background workers)
- ❌ Con: More complex API (two functions instead of one)
- ❌ Con: Users must call both workflows correctly

**Alternative Considered**: Skip logic with flags
- ✅ Pro: Simpler API (one function)
- ❌ Con: Fragile state management
- ❌ Con: Easy to misuse (pass wrong state)
- ❌ Con: Doesn't truly solve the architectural issue

**Decision**: The performance gain and architectural clarity outweigh the API complexity.

### Production Readiness

Week 2 additions made the system production-ready:
- ✅ Performance optimized for real-world use
- ✅ Persistent storage (survives restarts)
- ✅ Session management (stateful interactions)
- ✅ CLI interface (easy deployment)
- ✅ Comprehensive error handling
- ✅ Complete test coverage

### Next Steps for Week 3+

Potential improvements:
1. Web UI (Streamlit/Gradio)
2. Conversation history
3. Multi-user support
4. Cloud deployment
5. Monitoring and observability

---

