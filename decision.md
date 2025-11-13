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

