# RAG Pipeline - Installation Manual Assistant

A Retrieval-Augmented Generation (RAG) system that intelligently processes and answers questions about installation manuals using OpenAI's API and vector search.

## Features

- **Smart PDF Extraction**: Automatically identifies and labels content types:
  - Installation steps
  - Figures and image references
  - Important notes/warnings
  - General content
  - Table of contents

- **Intelligent Chunking**: Text is chunked into 200-300 token blocks optimized for LLM context

- **Vector Search**: Uses ChromaDB with OpenAI embeddings for accurate retrieval

- **RAG Query System**: Combines vector search with GPT-4 for accurate, contextual answers

- **Simple GUI**: 
  - API key validation with visual status (red/green indicator)
  - Easy query interface
  - Specialized buttons for installation steps and figures
  - Source attribution with page numbers
  - Debug console for system visibility

- **Image RAG**: Uses OpenAI Vision API to analyze and describe images
  - Semantic search across images and figures
  - Visual content understanding

- **PDF Viewer Functions**: Programmatic functions to display pages and figures
  - `show_page(page_number)` - Opens PDF page in popup window
  - `show_figure(figure_reference)` - Opens figure/image in popup window
  - See `VIEWER_FUNCTIONS.md` for detailed usage

## Files

- `pdf_extractor.py` - Extracts and chunks PDF content with metadata
- `vector_store.py` - Manages vector embeddings and ChromaDB storage
- `rag_engine.py` - RAG pipeline for question answering
- `image_analyzer.py` - Vision API integration for image analysis
- `pdf_viewer.py` - Programmatic PDF page/figure display functions
- `gui.py` - Tkinter GUI interface
- `requirements.txt` - Python dependencies
- `VIEWER_FUNCTIONS.md` - Documentation for show_page/show_figure functions

## Installation

Packages are already installed:
- pypdf2
- pymupdf
- openai
- chromadb
- tiktoken
- pillow
- python-dotenv

## Usage

1. **Launch the GUI**:
   ```bash
   python gui.py
   ```

2. **Enter your OpenAI API Key**:
   - Paste your API key in the text field
   - Click "Test Connection"
   - Wait for green indicator (●)

3. **Initialize the System**:
   - Click "Initialize RAG System"
   - The system will:
     - Extract all 37 pages from the PDF
     - Identify content types
     - Chunk into 200-300 token blocks
     - Generate embeddings
     - Build vector store
   - This takes 2-3 minutes on first run

4. **Ask Questions**:
   - Type your question in the query field
   - Click "Ask Question" for general queries
   - Click "Installation Steps" for installation-specific questions
   - Click "Figures/Images" for figure-related queries

## How It Works

1. **Extraction**: PDF is parsed page by page, text and images extracted
2. **Content Classification**: Smart regex patterns identify content types
3. **Chunking**: Text divided into optimal token ranges (200-300)
4. **Embedding**: Each chunk converted to vector embedding
5. **Storage**: Vectors stored in ChromaDB with metadata
6. **Query**: User question embedded and similar chunks retrieved
7. **Generation**: GPT-4 generates answer using retrieved context

## Content Type Labels

- `installation_step` - Step-by-step instructions
- `figure_reference` - Figure captions and references
- `image_content` - Image descriptions
- `important_note` - Warnings, cautions, notes
- `table_of_contents` - TOC pages
- `general` - Other content

## Example Questions

- "What are the installation steps?"
- "Tell me about Figure 3"
- "What safety warnings are mentioned?"
- "How do I configure the system?"
- "What tools do I need for installation?"

## Architecture

```
PDF → Extractor → Chunks (JSON) → Embeddings → Vector DB → RAG Engine → GUI
                     ↓
              Content Labels
              Token Counts
              Page Numbers
```

## Expansion Capabilities

The system is designed to expand:
- ✅ Add more PDFs to the vector store
- ✅ Support multiple manuals
- ✅ Add voice interface (future)
- ✅ Real-time conversation mode (future)
- ✅ Multi-language support (future)

## Technical Details

- **Embedding Model**: text-embedding-3-small (OpenAI)
- **LLM Model**: gpt-4o-mini (configurable)
- **Vector DB**: ChromaDB (local, persistent)
- **Token Counter**: tiktoken (GPT-3.5-turbo encoding)
- **PDF Parser**: PyMuPDF (fitz)

## Data Flow

1. User enters API key → Validated via OpenAI API
2. Click Initialize → Extract PDF → Generate chunks
3. Chunks → Generate embeddings → Store in ChromaDB
4. User query → Embed query → Vector search → Top 5 chunks
5. Chunks + Query → GPT-4 → Formatted answer
6. Display answer + sources in GUI

## Notes

- First initialization takes 2-3 minutes
- Subsequent launches are instant (uses cached data)
- All data stored locally in ChromaDB
- Token usage: ~0.02 tokens per chunk for embeddings
- Query cost: ~500-1000 tokens per answer

Enjoy using the RAG Pipeline! 🚀
