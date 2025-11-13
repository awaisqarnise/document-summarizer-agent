# Setup Instructions for Document Summarizer

This guide will help you set up the document summarizer project.

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

## Installation Steps

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

This will install all required packages including:
- LangChain components (core, community, OpenAI integration)
- Document loaders (PDF, Markdown, Text)
- Vector store (ChromaDB)
- NLTK for natural language processing
- And more...

### 2. Download NLTK Data (Required for Markdown Loader)

After installing the requirements, run the NLTK setup script:

```bash
python setup_nltk.py
```

This script downloads the necessary NLTK resources needed by the Markdown document loader. It will download:
- punkt (tokenizer)
- punkt_tab (tokenizer tables)
- averaged_perceptron_tagger (POS tagger)
- averaged_perceptron_tagger_eng (English POS tagger)

**Note:** If you only need PDF and Text loaders, you can skip this step. The Markdown loader will only work after running this setup.

### 3. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=your_actual_api_key_here
```

### 4. Test the Installation

Run the manual test script to verify everything works:

```bash
python test_loaders_manual.py
```

You should see:
- ✅ PDF Loader test completed successfully
- ✅ Markdown Loader test completed successfully (if NLTK data is set up)
- ✅ Text Loader test completed successfully

## Troubleshooting

### Error: "No module named 'unstructured'"

Run: `pip install unstructured==0.11.8`

### Error: "Resource punkt_tab not found"

Run: `python setup_nltk.py`

### Error: "ModuleNotFoundError: No module named 'src'"

Make sure you're running scripts from the project root directory.

### Dependency Conflicts

If you encounter version conflicts, try:

```bash
pip install --upgrade -r requirements.txt
```

## What Each Package Does

- **langchain-***: Framework for building LLM applications
- **unstructured**: Handles complex document formats (Markdown, HTML, etc.)
- **nltk**: Natural language processing toolkit (required by unstructured)
- **pypdf**: Loads and parses PDF files
- **chromadb**: Vector database for storing document embeddings
- **pydantic**: Data validation and settings management
- **python-dotenv**: Loads environment variables from .env files

## Next Steps

After setup is complete, you can:
1. Load documents using the loaders in `src/loaders/`
2. Process documents with the document processor node
3. Run tests with `pytest`

For more information, see the main README.md (if available).
