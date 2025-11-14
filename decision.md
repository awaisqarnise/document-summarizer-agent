# Architecture Decisions and Scaling Notes

## Section 3.1: Decision Log

### Decision 1: Cosine Similarity vs L2

**What we chose:** Cosine similarity

**Why we chose this:**
Cosine measures the angle between two meanings, which makes it better for text comparison. L2 is a straight-line distance that doesn't capture direction or semantic closeness as well. Cosine gives better performance for embeddings where the magnitude doesn't matter.

**Alternative considered:** Using L2 distance (default in some databases)

**Trade-off:** Cosine is more accurate for text, but slightly more computationally heavy than plain L2 for very large datasets.

---

### Decision 2: Threshold = 0.70 and k = 5

**What we chose:** Threshold of 0.70 and k value of 5

**Why we chose this:**
A threshold of 0.70 gives a good balance between accuracy and noise. Anything below brings in irrelevant data, anything above makes the results too strict. k = 5 keeps the retrieved chunks small and clean.

**Alternative considered:** Threshold 0.5 (too noisy) or 0.9 (too few results). Larger k such as 20.

**Trade-off:** Lower threshold or higher k increases recall but hurts precision and adds noise.

---

### Decision 3: In-Memory Chroma

**What we chose:** In-memory Chroma vector store

**Why we chose this:**
Light-weight and fast. No setup, no external dependency, good for prototypes and single-session work.

**Alternative considered:** Persistent Chroma, pgvector, or Milvus

**Trade-off:** Loses all data on restart and cannot scale to multi-user or large volumes.

---

### Decision 4: Chunking 1000/200

**What we chose:** 1000 character chunks with 200 character overlap

**Why we chose this:**
1000 characters create a balanced chunk size that fits context windows easily. 200 overlap maintains continuity so no idea is lost between chunks.

**Alternative considered:** Smaller (100) or larger (5000) chunks, or no overlap

**Trade-off:** Small chunks increase API cost and break context; large chunks may exceed model limits; zero overlap breaks continuity.

---

### Decision 5: OpenAI Embeddings

**What we chose:** OpenAI embeddings

**Why we chose this:**
Reliable, high-quality embeddings with good semantic performance and consistent scaling.

**Alternative considered:** Local embeddings (e.g., InstructorXL, BGE)

**Trade-off:** OpenAI has cost and rate limits; local models are cheaper but need hosting and tuning.

---

### Decision 6: GPT-4 for Generation

**What we chose:** GPT-4 for answer generation

**Why we chose this:**
More consistent, better factual accuracy, and can handle complex instructions.

**Alternative considered:** GPT-3.5 or Claude Haiku

**Trade-off:** GPT-4 is slower and costlier but reduces hallucination risk.

---

## Section 3.2: When Things Go Wrong

### Problem 1: User uploads 1000-page PDF

**What breaks:**
Chunking and embedding will take a long time, may hit OpenAI rate limits or memory issues.

**How to fix:**
Stream the document, chunk in batches, and process asynchronously with progress updates.

---

### Problem 2: User asks "What is love?"

**What happens:**
The retrieval node won't find relevant chunks, generation node will reply that no information is available in uploaded documents.

**Should happen:**
Exactly that — it should politely say the data doesn't exist in the documents.

---

### Problem 3: OpenAI API is down

**What breaks:**
Embedding and generation nodes will fail.

**How to handle:**
Catch the exception (already implemented), show "Service unavailable" message, and retry later.

---

### Problem 4: Two users upload same filename

**What happens:**
Each session creates its own Chroma collection (docs_session_id), so they stay isolated.

**Problem:**
None, unless persistence is added later — then we'd need unique collection or file IDs.

---

### Problem 5: User query in Spanish

**What happens:**
The system won't translate the query before searching, so embeddings may not match English text.

**Should it work:**
Not yet. To support it, automatic translation or multilingual embeddings should be added.

---

## Section 3.3: Scaling Decisions

### 10 Users

Current design works fine. Each session is isolated with its own in-memory Chroma instance. Only risk is hitting embedding rate limits if several users upload big files at the same time.

---

### 100 Users

Add persistence for Chroma, batching and queueing for embeddings, and some form of caching or shared retrieval service. Move from local memory to a lightweight Chroma server.

---

### 1000 Users

Run persistent Chroma as a proper vector database or move to a managed vector service. Add background workers for embedding, caching for repeated queries, and monitoring for rate limits and cost.

---

### 10,000 Documents

Memory will be the first to break. In-memory Chroma will run out of RAM, and re-embedding every time will be too expensive. The system will need persistent storage, chunk deduplication, and asynchronous embedding pipelines.

---

## Section 3.4: Summary

This design works perfectly for prototypes, demos, or small internal users. It provides fast response and a clear flow: documents to chunks to embeddings to retrieval to generation.

However, to reach production or enterprise level, three things will be needed:

1. Persistent vector store
2. Background ingestion service
3. Rate-limit handling and monitoring

After these, the same architecture can easily scale to hundreds of users and thousands of documents.

---

## Week 2 Decisions: Performance & Production

### Decision 1: Separate Upload and Query Workflows

**Context**: During testing with large files (Art of War, 264 pages), discovered that queries took 48 seconds because the system was reloading files on every query.

**Options Considered**:
1. Add skip logic to document processor node
2. Add `documents_loaded` flag to state
3. Create separate workflows for upload vs query

**Decision**: Separate workflows (Option 3)

**Reasoning**:
- Options 1 & 2 treat symptoms, not root cause
- Root issue: monolithic architecture doesn't distinguish operation lifecycles
- Upload is infrequent and expensive
- Query is frequent and should be fast
- Mixing them is architectural mismatch

**Trade-offs**:
- ✅ Pro: 8x performance improvement (48s → 6s)
- ✅ Pro: Cleaner separation of concerns
- ✅ Pro: Easier to scale (e.g., background workers for upload)
- ❌ Con: More complex API (two functions vs one)
- ❌ Con: Users must understand when to use which workflow

**Outcome**: Worth it. Performance gain massive, API complexity manageable with good docs.

---

### Decision 2: Add Vector Store Persistence

**Context**: After separating workflows, queries were finding 0 documents. Embeddings weren't persisting between workflow invocations.

**Options Considered**:
1. In-memory only (fast but lost on restart)
2. Persist to local disk
3. Use external vector DB (Pinecone, Weaviate)

**Decision**: Persist to local disk (Option 2)

**Reasoning**:
- In-memory doesn't work with separate workflows
- External DB adds complexity and cost
- Local persistence sufficient for learning project
- Can upgrade to external DB for production later

**Implementation**:
```python
persist_directory=f"./chroma_db_{session_id}"
```

**Trade-offs**:
- ✅ Pro: Embeddings survive across invocations
- ✅ Pro: No external dependencies
- ✅ Pro: Free (no API costs)
- ❌ Con: Not suitable for multi-user production
- ❌ Con: Disk space grows with sessions

**Outcome**: Perfect for Agent #2. Would need external DB for Agent #6 (production).

---

### Decision 3: Build CLI Interface

**Context**: Python API works but requires users to write code. Need easier way to demo and use the system.

**Options Considered**:
1. Web UI (Streamlit/Gradio)
2. Command-line interface
3. REST API
4. Keep Python API only

**Decision**: CLI (Option 2)

**Reasoning**:
- Web UI is overkill for learning project (would take 2-3 hours)
- REST API unnecessary without multiple clients
- CLI is quick to build (1 hour) and easy to demo
- Can add Web UI later if needed

**Implementation**:
- Simple argparse-based CLI
- Four commands: upload, ask, status, clear
- Session management via .session file
- Clean formatted output

**Trade-offs**:
- ✅ Pro: Easy to demo (simple commands)
- ✅ Pro: Fast to build (1 hour)
- ✅ Pro: Good for terminal users
- ❌ Con: Not as user-friendly as Web UI
- ❌ Con: No visual elements

**Outcome**: Right choice for Agent #2. CLI sufficient for learning/demo, can add Web UI for Agent #6.

---

### Decision 4: Session Management Approach

**Context**: Need to track which documents are uploaded and maintain state across CLI invocations.

**Options Considered**:
1. No persistence (start fresh each time)
2. Database (SQLite)
3. JSON file (.session)
4. Environment variables

**Decision**: JSON file (Option 3)

**Reasoning**:
- Database is overkill for simple session tracking
- JSON is human-readable and easy to debug
- Single file, easy to clear
- No additional dependencies

**Structure**:
```json
{
  "session_id": "cli_abc123",
  "uploaded_files": ["docs/artofwar.pdf"],
  "chunk_count": 768,
  "last_query": "What is strategy?"
}
```

**Trade-offs**:
- ✅ Pro: Simple, no dependencies
- ✅ Pro: Human-readable
- ✅ Pro: Easy to clear (delete file)
- ❌ Con: Not suitable for multi-user
- ❌ Con: No concurrent access control

**Outcome**: Perfect for single-user learning project.

---

### Decision 5: Keep Tests as Manual Script

**Context**: Have comprehensive test file. Should we convert to pytest/unittest?

**Options Considered**:
1. Keep as manual script
2. Convert to pytest
3. Convert to unittest

**Decision**: Keep as manual script (Option 1)

**Reasoning**:
- Current script works well and is comprehensive
- Converting to pytest takes time (1+ hour)
- Learning focus is on RAG, not testing frameworks
- Manual script easier to read for learning
- Can convert for Agent #6 if needed

**Trade-offs**:
- ✅ Pro: Works well now
- ✅ Pro: Easy to understand
- ✅ Pro: No time spent on refactoring
- ❌ Con: Can't integrate with CI/CD easily
- ❌ Con: No test discovery/parallelization

**Outcome**: Right priority. Focus on RAG learning, not test infrastructure.

---

### Decision 6: Logging Level in CLI

**Context**: CLI shows lots of INFO logs. Should we suppress them?

**Options Considered**:
1. Keep INFO level (show everything)
2. Set to WARNING (hide INFO logs)
3. Add --verbose flag

**Decision**: Set to WARNING (Option 2)

**Reasoning**:
- Users don't need to see internal processing details
- Cleaner CLI output
- Errors still visible
- Can still see logs in Python API if needed

**Implementation**:
```python
logging.basicConfig(level=logging.WARNING)
```

**Outcome**: Much cleaner CLI experience.

---

### Decision 7: Similarity Threshold Value

**Context**: Need to set threshold for filtering retrieved chunks. Too low = irrelevant results, too high = no results.

**Options Considered**:
1. 0.60 (more permissive)
2. 0.70 (balanced)
3. 0.80 (strict)

**Decision**: 0.70 (Option 2)

**Reasoning**:
- Tested with various queries on Art of War
- 0.60 returned some marginally relevant chunks
- 0.70 gave good balance
- 0.80 sometimes returned no results for valid queries

**Test Results**:
- Related questions: scores 0.73-0.82 (pass threshold ✅)
- Unrelated questions: scores 0.53-0.58 (fail threshold ✅)

**Trade-offs**:
- ✅ Pro: Good precision (relevant results)
- ✅ Pro: Good recall (doesn't miss valid queries)
- ❌ Con: Domain-specific, may need tuning for other docs

**Outcome**: Works well for general documents. Note in docs that it may need tuning.

---

### Key Decision-Making Lessons

1. **Performance issues often require architectural solutions, not code optimization**
   - Tried skip logic (code fix) - didn't work
   - Tried flags (code fix) - didn't work
   - Separated workflows (architecture fix) - worked perfectly

2. **Choose solutions that match project phase**
   - CLI (not Web UI) - right for learning
   - JSON (not database) - right for single-user
   - Manual tests (not pytest) - right for learning focus

3. **Test with realistic data**
   - Small files didn't reveal performance problem
   - Large files (Art of War) exposed the bottleneck
   - Always test at production scale

4. **Document trade-offs explicitly**
   - Every decision has pros and cons
   - Being explicit helps future decisions
   - Shows thoughtful engineering

---

