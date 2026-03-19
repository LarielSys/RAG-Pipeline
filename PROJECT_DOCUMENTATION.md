# RAG Pipeline - Installation Manual Assistant

## Project Overview
A Retrieval-Augmented Generation (RAG) system that enables natural language queries against PDF installation manuals. Combines PDF text extraction, image analysis with OpenAI Vision API, vector embeddings, and conversational AI to provide accurate, concise technical support for field technicians.

## Current Status
**Phase 1: COMPLETE** - Functional RAG system with multimodal support
- ✅ PDF text extraction with intelligent chunking (200-300 tokens)
- ✅ Image extraction and Vision API analysis (148 images)
- ✅ ChromaDB persistent vector storage
- ✅ Conversational AI with context memory
- ✅ Tkinter GUI with debug console
- ✅ Programmatic PDF/image viewer functions
- ✅ Direct figure display commands ("show figure 4-2")
- ✅ Concise responses optimized for technicians

**Phase 2: COMPLETE** - PDF Extraction Protocol Refinement
- ✅ Smart PDF extractor with intelligent figure labeling
- ✅ Flat folder structure (single images/ and text/ folders)
- ✅ Aggressive filtering (>20KB to skip icons/buttons)
- ✅ Spatial caption extraction from nearby text
- ✅ Tested on 38-page installation manual (67% auto-labeled)
- ✅ Ready for 174-page operator manual

**Phase 3: COMPLETE** - RAG System Integration & Optimization
- ✅ Hybrid extraction approach (Smart extractor for images + Original extractor for text)
- ✅ 47 properly-chunked text segments (200-300 tokens each)
- ✅ 30 smart-labeled images with figure_label metadata
- ✅ Expanded vector search scope (10 all-types + 5 figure-specific results)
- ✅ Separated "show" vs "explain" commands (popup vs text-only)
- ✅ Fixed image auto-open logic (only on explicit "show/display/view/open" commands)
- ✅ Full system tested and validated on 38-page installation manual

**Phase 4: COMPLETE** - Production Operator Manual Deployment
- ✅ Processed 174-page operator manual (OperatorsManual3902-00213-00108_G-1.pdf)
- ✅ Extracted 259 text chunks (200-300 tokens each)
- ✅ Extracted 166 figures with smart labels (67% auto-labeled)
- ✅ Vision API analysis completed (166 images, ~$4.24 cost)
- ✅ Vector database rebuilt with 425 total items (259 text + 166 images)
- ✅ GUI updated with training-focused vocabulary
- ✅ Audi-style performance gauges implemented
- ✅ System validated and deployed for production use

**Phase 5: COMPLETE** - User Experience Enhancement & Voice Integration
- ✅ Training vocabulary system-wide ("Student/Coach" terminology)
- ✅ Compact Audi dashboard gauges (LEARN/ANALYZE/COACH)
- ✅ Optimized layout (45-row response area, 4-row debug console)
- ✅ Premium visual feedback with animated performance metrics
- ✅ Removed temporary status messages for TTS readiness
- ✅ **OpenAI Voice Integration (TTS + STT)**
- ✅ Continuous conversation mode (auto-listen loop)
- ✅ Whisper speech-to-text transcription
- ✅ OpenAI TTS voice synthesis (alloy voice)
- ✅ PyGame audio playback (no popup windows)
- ✅ Clean voice output (answers only, no references read aloud)

**Phase 6: READY** - Multi-Manual Support
- ⏳ Switch between Installation and Operator manuals
- ⏳ Export conversation history to PDF/text
- ⏳ Batch query testing framework

## Architecture

### Core Components

#### 1. PDF Extractor (`pdf_extractor.py`)
**Purpose**: Extract and chunk PDF content with metadata
**Key Functions**:
- `extract_figure_label_from_text()` - Finds "Figure X-Y" patterns with spatial coordinates
- `find_closest_figure_label()` - Matches images to figure labels by proximity (Euclidean distance)
- `extract_images_info()` - Extracts images >10KB with bounding boxes
- `extract_and_chunk()` - Main orchestrator, creates 200-300 token chunks
- `save_chunks()` - Saves to JSON with UTF-8 encoding

**Dependencies**: PyMuPDF (fitz), tiktoken
**Output**: `extracted_chunks.json` with text chunks and image metadata

#### 1b. Smart PDF Extractor (`smart_pdf_extractor.py`) - NEW
**Purpose**: Intelligent PDF extraction with flat folder structure and smart figure labeling
**Key Features**:
- **Flat Architecture**: Single `images/` and `text/` folders (no per-page folders)
- **Smart Labeling**: Matches images to figure captions using spatial proximity
- **Aggressive Filtering**: Skips images <20KB (buttons, icons, spacers)
- **Caption Extraction**: Pulls descriptive text near figure references
- **Scalability**: Designed for 174+ page documents

**Key Functions**:
- `extract_pdf()` - Main orchestrator, processes entire PDF
- `_process_page()` - Per-page extraction (text, images, page screenshot)
- `_find_figure_labels()` - Regex search for "Figure X-Y" patterns with positions
- `_match_image_to_label()` - Euclidean distance matching between images and labels
- `_extract_caption_near_figure()` - Extracts caption text (up to 5 words)
- `_extract_images()` - Filters images by size, extracts positions
- `_save_images()` - Saves with smart or fallback naming

**Smart Naming Logic**:
1. Find all "Figure X-Y" text on page with coordinates
2. Calculate distance from each image to each figure label
3. If closest label within 400 pixels → extract caption text
4. Sanitize caption: `Figure_5-10_Camera_Network_Port.png`
5. Fallback if no match: `Page_XXX_Image_Y.png`

**Output Structure**:
```
extracted_output/
├── images/                     # All figures in one folder
│   ├── Page_001.png           # Full page screenshots
│   ├── Figure_4-2.png         # Auto-labeled figure
│   └── Figure_5-10_Camera_Network_Port.png  # With caption
├── text/
│   ├── page_001.txt           # Individual page text
│   └── full_text.txt          # Combined text
└── metadata.json              # Complete index with positions, sizes, labels
```

**Performance** (38-page test):
- Processing time: 2.4 seconds
- Figures extracted: 30
- Images skipped: 112 (too small)
- Smart labels: 20/30 (67%)
- Output size: ~3 MB (images), 150 KB (text)

**CLI Usage**:
```bash
python smart_pdf_extractor.py "manual.pdf" --output extracted_output --min-size 20
```

**Dependencies**: PyMuPDF (fitz)
**Output**: Flat folder structure with metadata.json index

#### 2. Image Analyzer (`image_analyzer.py`)
**Purpose**: Analyze images with OpenAI Vision API
**Key Functions**:
- `scan_and_analyze_folder()` - Scans extracted_images folder for all images (manual + PDF-extracted)
- `analyze_image()` - GPT-4o-mini Vision API analysis with figure label context
- `analyze_all_images()` - Batch processing with progress callbacks

**API Model**: GPT-4o-mini
**Prompt Strategy**: Concise 2-3 sentence descriptions for technicians
**Pattern Recognition**: Extracts figure numbers and page numbers from filenames
**Output**: Image metadata with AI-generated descriptions

#### 3. Vector Store (`vector_store.py`)
**Purpose**: ChromaDB persistent storage with embeddings
**Key Functions**:
- `__init__()` - Creates PersistentClient at `./chroma_db/`
- `add_chunks_to_store()` - Embeds text chunks, skips if already indexed
- `add_images_to_store()` - Embeds image descriptions, skips if exists
- `query()` - Semantic search with optional content type filtering

**Storage**: Disk-based at `./chroma_db/` (survives restarts)
**Embedding Model**: OpenAI text-embedding-3-small
**Caching**: Automatic detection of existing data to avoid re-indexing

#### 4. RAG Engine (`rag_engine.py`)
**Purpose**: Retrieval-augmented generation with conversation memory
**Key Functions**:
- `generate_answer()` - GPT-3.5-turbo with enhanced prompts
- `query()` - General queries with semantic search
- `query_installation_steps()` - Filtered for installation_step content
- `query_figures()` - Combined text + image search

**Model**: GPT-3.5-turbo (configurable)
**System Prompt**: Ultra-concise technician-focused responses (2-3 sentences max)
**Memory**: Last 10 conversation exchanges
**Temperature**: 0.7 with presence/frequency penalties

#### 5. GUI Application (`gui.py`)
**Purpose**: Tkinter interface with debug console
**Key Features**:
- API key validation with visual indicator (green/red)
- "Initialize RAG System" button - triggers extraction/analysis
- Query entry with specialized buttons (Ask Question, Installation Steps, Figures/Images)
- Response area (30x100) with color-coded text
- Debug console with timestamps and log levels (info, success, warning, error, system)
- Clear Conversation button

**Window Size**: 1100x900
**Threading**: Non-blocking initialization and queries (daemon threads)
**Color Coding**: Blue=info, Green=success, Orange=warning, Red=error, Purple=system

**Smart Query Detection**:
- "show page X" → Opens PDF page directly
- "show figure 4-2" → Opens image popup with description
- "explain figure 4-2" → Shows description only (no popup)
- General queries → Full RAG pipeline

#### 6. PDF Viewer (`pdf_viewer.py`)
**Purpose**: Programmatic PDF/image display (not GUI buttons)
**Key Functions**:
- `show_page(page_number, zoom=2.0)` - Renders PDF page in popup window
- `show_figure(figure_reference)` - Smart routing for page numbers, figure names, or image paths
- `_show_image_file()` - Opens extracted PNG/JPEG with PIL

**Display**: Tkinter Toplevel windows with scrollbars
**Zoom**: 2.0x default for readability
**Window Management**: Tracks all popups for cleanup

### Data Flow

```
1. USER INPUT
   └─> Query Entry (gui.py)
       └─> Regex Detection
           ├─> "show page X" → PDFViewer.show_page()
           ├─> "show figure X-Y" → Search chunks → PDFViewer.show_figure() + description
           ├─> "explain figure X-Y" → Search chunks → description only
           └─> General query → RAG pipeline

2. RAG PIPELINE
   └─> RAGEngine.query()
       └─> VectorStore.query() - semantic search
           └─> Retrieve top N chunks
               └─> Generate answer with context + conversation history
                   └─> Display in GUI with sources

3. INITIALIZATION FLOW
   └─> Check for extracted_chunks.json
       ├─> NOT EXISTS:
       │   └─> PDFExtractor.extract_and_chunk() - text extraction
       │   └─> ImageAnalyzer.scan_and_analyze_folder() - analyze all images
       │   └─> Save to extracted_chunks.json
       └─> EXISTS:
           └─> Load from file (skip extraction)
   └─> VectorStore.load_documents()
       └─> Check collection.count()
           ├─> > 0: Use cached embeddings
           └─> = 0: Generate embeddings (one-time cost)
```

## File Structure

```
RAG Pipeline/
├── gui.py                          # Main Tkinter application (31,963 bytes)
├── pdf_extractor.py                # PDF extraction with spatial matching (10,958 bytes)
├── image_analyzer.py               # Vision API integration (6,878 bytes)
├── rag_engine.py                   # RAG orchestration (8,062 bytes)
├── vector_store.py                 # ChromaDB wrapper (7,396 bytes)
├── pdf_viewer.py                   # PDF/image display (6,926 bytes)
├── smart_pdf_extractor.py          # NEW: Smart extractor with flat folders (18,543 bytes)
├── extracted_chunks.json           # Text chunks + image metadata (UTF-8)
├── chroma_db/                      # Persistent vector database
├── extracted_images/               # 148 image files (original extraction)
│   ├── Figure 4-2 Camera Field of View.png
│   ├── Figure 5-7 Camera Arm Cable Routing.png
│   ├── Page 1.png
│   └── ... (full pages + individual figures)
├── test_extraction/                # NEW: Smart extractor test output
│   ├── images/                     # 68 files (30 figures + 38 page images)
│   │   ├── Figure_4-2.png
│   │   ├── Figure_5-10_Camera_Network_Port.png
│   │   ├── Figure_5-22_Connecting_Power.png
│   │   └── Page_001.png through Page_038.png
│   ├── text/                       # 39 text files
│   │   ├── full_text.txt          # Combined text from all pages
│   │   └── page_001.txt through page_038.txt
│   └── metadata.json               # Complete extraction index (1,309 lines)
├── Permanent Installation Manual_3902-00213-00102_B.pdf  # Source PDF (3.9 MB)
└── RAG Pipeline Assistant.bat     # Desktop shortcut launcher
```

## Installation & Setup

### Prerequisites
- Python 3.13.7 (D:/python.exe)
- OpenAI API key with access to:
  - GPT-3.5-turbo (chat)
  - GPT-4o-mini (vision)
  - text-embedding-3-small (embeddings)

### Required Packages
```bash
pip install openai chromadb pymupdf pillow tiktoken
```

### Setup Steps
1. **Clone/Create Project Directory**
   ```bash
   mkdir "C:\Users\sales\Desktop\RAG Pipeline"
   cd "C:\Users\sales\Desktop\RAG Pipeline"
   ```

2. **Place Source Files**
   - Copy all `.py` files to project directory
   - Add PDF manual to root directory
   - Create `extracted_images/` folder with image files

3. **Launch Application**
   ```bash
   python gui.py
   ```

4. **Initialize System**
   - Enter OpenAI API key
   - Click "Test Connection" (green button = success)
   - Click "Initialize RAG System"
   - Wait 5-10 minutes for image analysis (first run only)
   - System ready when status shows "Ready to answer questions"

### Desktop Shortcut
Create `RAG Pipeline Assistant.bat`:
```batch
@echo off
cd /d "C:\Users\sales\Desktop\RAG Pipeline"
D:\python.exe gui.py
pause
```

## Usage Guide

### Query Types

**1. Direct Commands**
- `show page 15` - Opens PDF page 15
- `show figure 4-2` - Opens Figure 4-2 image + description
- `show me figure 5-7` - Same as above

**2. Figure Explanations (no popup)**
- `explain figure 4-2` - Shows description only
- `what is figure 5-7` - Shows description only
- `describe figure 2-1` - Shows description only

**3. General Questions**
- `what are the installation steps?`
- `what tools do I need?`
- `how do I mount the camera?`

**4. Specialized Queries**
- Click "Installation Steps" - Filters for installation_step content
- Click "Figures/Images" - Searches figures + image descriptions

### Response Format
- **Answer**: 2-3 sentences max (technician-focused)
- **Sources**: Page numbers and content types
- **Images**: Auto-opens up to 2 relevant images for visual queries

### Conversation Memory
- Remembers last 10 Q&A exchanges
- Reference previous answers naturally
- Click "Clear Conversation" to reset context

## Technical Details

### Content Type Classification
Text chunks are classified as:
- `installation_step` - Step-by-step procedures
- `figure_reference` - References to figures/diagrams
- `image_content` - Descriptions of visual content
- `important_note` - Warnings, cautions, notes
- `general` - Other technical information

### Chunking Strategy
- **Token Range**: 200-300 tokens per chunk
- **Tokenizer**: tiktoken with gpt-3.5-turbo encoding
- **Overlap**: Maintains paragraph boundaries
- **Metadata**: Page number, content type, figure labels

### Image Processing
- **Size Filter**: >10KB (excludes logos/icons) in test, >20KB for production manuals
- **Spatial Matching**: Euclidean distance between figure text and image centers
- **Formats Supported**: PNG, JPEG, GIF, BMP
- **Vision API**: GPT-4o-mini for AI-generated descriptions (~$0.025 per image actual cost)
- **Smart Labeling**: 67% auto-match rate for figure captions

### Vision API Integration (Phase 4)

**Implementation**:
- Tool: `image_analyzer.py` with `ImageAnalyzer` class
- Model: GPT-4o-mini (multimodal)
- Processing: Base64 image encoding + structured prompts
- Batch: Processes all images sequentially with progress tracking

**Cost Analysis**:
- **Initial Estimate**: $0.003 per image
- **Actual Cost**: ~$0.025 per image (includes image tokens + prompt tokens)
- **38-page manual**: 30 images × $0.025 = ~$0.75
- **174-page manual**: 166 images × $0.025 = ~$4.24
- **Token Usage**: ~29.9M input tokens for 166 images (1,337 API requests)

**Process Flow**:
1. Extract images with SmartPDFExtractor
2. Run `retrain_with_smart_extractor.py` with `--analyze` flag
3. Pass OpenAI API key via `--api-key` parameter
4. Analyzer encodes each image to base64
5. Sends to GPT-4o-mini with technical analysis prompt
6. Receives 2-3 sentence technical description
7. Updates image metadata in extracted_chunks.json
8. Rebuilds vector database with Vision descriptions

**Error Handling**:
- AttributeError fix in retrain_with_smart_extractor.py (line 85)
- Changed from non-existent `scan_and_analyze_folder()` method
- Now uses correct `analyze_all_images()` method that returns analyzed list

**Example Vision Descriptions**:
- "Figure 2-1: Screenshot showing header alert details interface"
- "Figure 2-96: MS2 Push API configuration panel"
- "Figure 5-10: Camera network port connection diagram"

### GUI Architecture (Phase 5 - Training Focus)

**Training Vocabulary System**:
- Window Title: "iTHEIA Training Assistant 🎓"
- Subtitle: "Your personal coach for mastering iTHEIA installation and operation"
- Query Section: "💬 Ask Your Trainer"
- Response Area: "🎯 Training Session"
- Buttons: 
  - 💡 Get Answer
  - 🛠️ Learn Installation
  - 🖼️ View Diagrams
  - 🗑️ New Session
- Training Tools: 📝 Sample Learning Questions, 📚 Training Tips
- Performance Monitor: 🎛️ Training Performance Monitor

**Conversation Format**:
- **Student**: User questions (blue, bold)
- **Coach**: AI responses (black, standard)
- **Visual Learning Materials**: Image references (📚)
- **Training References**: Source citations (📖)

**Status Messages**:
- "Training system ready! Your personal iTHEIA coach is standing by"
- "Understanding your learning objective..."
- "Accessing installation training modules"
- "Retrieving visual training materials"
- "Analyzing X relevant training points"
- "Preparing personalized coaching response..."
- "Training guidance delivered successfully"

**Audi-Style Performance Gauges**:
- **Design**: Circular gauges with segmented arcs (90x90px compact)
- **Gauges**:
  1. **LEARN** (Red #FF1744): Query understanding & embedding generation
  2. **ANALYZE** (Cyan #00E5FF): Context retrieval & processing
  3. **COACH** (Amber #FFEA00): Response generation with GPT-4o-mini
- **Animation**: 
  - 18 segments per gauge (15° spacing)
  - Smooth sweep from 0-100%
  - Sequential activation (LEARN → ANALYZE → COACH)
  - Auto-reset after 1.5 seconds
- **Visual Effects**:
  - Glow on active segments
  - Precision needle with shadow
  - Center digital readout (color-matched)
  - Dark dashboard background (#0a0a0a)

**Layout Optimization**:
- Response text area: 45 rows (increased from 30)
- Debug console: 4 rows (reduced from 8)
- Gauge frame: 80px height (reduced from 120px)
- Result: 50% more space for training conversations
- **Vision Analysis**: 2-3 sentence technical descriptions

### Vector Search
- **Embedding Dimension**: 1536 (text-embedding-3-small)
- **Distance Metric**: Cosine similarity
- **Default Results**: 5 chunks per query
- **Filtering**: By content_type when needed

### Cost Optimization
- **Persistent Storage**: Embeddings saved to disk (./chroma_db/)
- **Caching**: Skips re-extraction and re-indexing on restart
- **One-Time Analysis**: Vision API called once per image
- **Token Limits**: 500 tokens max per Vision API call

## Configuration

### Model Selection
Edit `rag_engine.py`:
```python
model = "gpt-3.5-turbo"  # Options: gpt-4, gpt-4o-mini, gpt-3.5-turbo
```

### Response Length
Edit system prompt in `rag_engine.py`:
```python
"1. Maximum 2-3 sentences unless it's a procedure"
```

### Chunk Size
Edit `pdf_extractor.py`:
```python
MIN_TOKENS = 200
MAX_TOKENS = 300
```

### Image Size Threshold
Edit `pdf_extractor.py`:
```python
if size > 10240:  # 10KB minimum
```

## Development History

### Phase 1: Basic RAG (Completed)
1. Built PDF extractor with 200-300 token chunking
2. Implemented ChromaDB vector storage
3. Created basic RAG query engine
4. Added Tkinter GUI with API key validation

### Phase 2: Multimodal Enhancement (Completed)
1. Integrated OpenAI Vision API for image analysis
2. Added spatial figure matching (proximity-based)
3. Implemented image embeddings and vector storage
4. Created debug console for visibility

### Phase 3: User Experience (Completed)
1. Built programmatic viewer functions (show_page, show_figure)
2. Added regex-based command detection
3. Implemented conversation memory (10 exchanges)
4. Optimized response style for technicians (concise)
5. Added persistent storage to avoid re-extraction

### Phase 4: Refinement (Completed)
1. Fixed figure label detection (exact match > filename > description)
2. Separated "show" vs "explain" behavior (popup vs text-only)
3. Shortened Vision API prompts for concise descriptions
4. Prepared for 174-page operator manual processing

### Phase 5: Smart Extractor Development (Completed)
1. Built `smart_pdf_extractor.py` with flat folder architecture
2. Implemented spatial text matching for figure captions
3. Added aggressive image filtering (>20KB threshold)
4. Tested extraction with 38-page installation manual
   - **Results**: 30 figures extracted, 112 tiny images skipped
   - **Smart Labeling**: 20/30 figures (67%) auto-labeled
   - **Speed**: 2.4 seconds total processing time
   - **Examples**: `Figure_5-10_Camera_Network_Port.png`, `Figure_5-22_Connecting_Power.png`
5. Verified flat structure works correctly (68 images in single folder)

### Phase 6: Next Steps (Planned)
1. Integrate smart extractor with RAG system
2. Process operator manual (174 pages) with smart extractor
3. Re-analyze images with shortened Vision prompts
4. Update GUI to use new extracted_output/ structure
5. Potentially add speech-to-text for voice queries

## Known Issues & Solutions

### Issue: Wrong Figures Displayed
**Cause**: Multiple images near figure captions, spatial matching ambiguous
**Solution**: Manual image replacement in extracted_images/ folder with proper naming
**Status**: Resolved with filename-based exact matching

### Issue: JSON Encoding Errors
**Cause**: Windows default cp1252 vs UTF-8 content from Vision API
**Solution**: Explicit `encoding='utf-8'` in all file operations
**Status**: Fixed in pdf_extractor.py

### Issue: PyMuPDF Rect Not Serializable
**Cause**: Rect objects can't be JSON serialized
**Solution**: Convert to lists `[x0, y0, x1, y1]` before saving
**Status**: Fixed in extract_images_info()

### Issue: Lambda Closure Errors
**Cause**: Variable scope in threaded GUI updates
**Solution**: Explicit variable capture `lambda msg=error_msg:`
**Status**: Fixed in gui.py

## Performance Metrics

### Smart Extractor Performance (New)
**Test Document**: 38-page installation manual
- **Processing Time**: 2.4 seconds (15.8 pages/second)
- **Figures Extracted**: 30 meaningful images
- **Images Filtered**: 112 icons/buttons/spacers (<20KB)
- **Smart Labels**: 20/30 figures (67% success rate)
- **Storage**: 68 total images (30 figures + 38 page screenshots)

**Naming Examples**:
- `Figure_4-2.png` - Basic figure label
- `Figure_5-10_Camera_Network_Port.png` - With caption
- `Figure_5-22_Connecting_Power.png` - With caption
- `Figure_5-18_Mounting_Illuminator_Power_Supply.png` - Full caption
- `Page_001_Image_1.png` - Fallback naming

**Flat Structure Benefits**:
- No nested folders (eliminated 38 individual page folders)
- Single images/ directory for easy browsing
- Metadata.json provides complete indexing
- Scalable to 174+ pages without filesystem clutter

### Initial Setup (First Run)
- PDF Text Extraction: ~5 seconds
- Image Analysis (148 images): ~8-12 minutes
- Embedding Generation: ~30 seconds
- Total: ~15 minutes

### Subsequent Runs (Cached)
- Load from disk: ~2 seconds
- Ready to query: ~3 seconds total

### Query Performance
- Semantic search: ~200ms
- Answer generation: ~1-2 seconds
- Total response time: ~2-3 seconds

### Storage Requirements
- PDF: 3.9 MB
- Extracted images: ~85 MB (148 files)
- Vector database: ~12 MB
- Chunks JSON: ~120 KB
- Total: ~100 MB

## API Costs (Estimated)

### One-Time Setup
- Image Analysis (148 images × 500 tokens): $0.15
- Initial Embeddings (47 chunks + 148 images): $0.005
- **Total Setup**: ~$0.16

### Per Query
- Embedding generation: $0.0001
- GPT-3.5-turbo response: $0.001
- **Average Query Cost**: ~$0.001

### Monthly Estimate (100 queries/day)
- 3,000 queries × $0.001 = $3.00/month

## Troubleshooting

### GUI Won't Start
1. Check Python version: `python --version` (need 3.13+)
2. Verify packages: `pip list | findstr -i "openai chromadb pymupdf"`
3. Check working directory: Must run from project root

### API Connection Failed
1. Verify API key has correct permissions
2. Check network/firewall settings
3. Test with: `curl https://api.openai.com/v1/models -H "Authorization: Bearer YOUR_KEY"`

### Images Not Loading
1. Verify extracted_images/ folder exists
2. Check file permissions (read access required)
3. Ensure filenames contain "Figure X-Y" or "Page X" patterns

### Slow Query Performance
1. Check ChromaDB folder exists (persistent storage)
2. Verify not re-indexing on every startup (watch debug console)
3. Reduce n_results in query if needed (default 5)

### Out of Memory
1. Process PDF in sections if very large
2. Reduce chunk size or max_tokens
3. Clear old vector collections: `rm -rf chroma_db/`

## Key Issues Resolved

### Phase 3 Integration Issues (December 3, 2025)

**Problem 1: Figure Explanations Not Working**
- **Symptom**: "explain figure 4-2" returned "Figure 4-2 is not detailed in the excerpts provided"
- **Root Cause**: Insufficient vector search scope in `query_figures()` method
  - Original: Only 3 results from "figure_reference" type, 3 from "image_content"
  - Issue: Short queries like "explain figure 4-2" didn't rank relevant text chunk high enough
- **Solution**: 
  - Expanded to 10 results from ALL content types (no filter)
  - Increased figure_reference to 5 results
  - Added deduplication logic
  - Passing top 10 chunks to AI (vs 7 previously)
- **Result**: Figure explanations now work perfectly with full context retrieval

**Problem 2: Unwanted Image Popups**
- **Symptom**: Images opened on "explain" commands when user only wanted text
- **Root Cause**: Auto-open logic triggered on any query containing words like "figure", "image"
- **Solution**: 
  - Modified logic to only open on explicit action words: "show", "display", "open", "view"
  - Added exclusion for explanation words: "explain", "describe", "what", "tell me", "about"
- **Result**: Clear separation between "show figure 4-2" (popup) vs "explain figure 4-2" (text only)

**Problem 3: Stale Vector Database**
- **Symptom**: System returning old results after updating chunks file
- **Root Cause**: ChromaDB persists data, GUI was skipping re-indexing if collection existed
- **Solution**: Deleted chroma_db/ folder and forced full rebuild with new chunks
- **Prevention**: Always clear vector DB when changing extraction approach

**Problem 4: Hybrid Extraction Integration**
- **Challenge**: Combining smart image labels with high-quality text chunking
- **Solution**: 
  - retrain_with_smart_extractor.py runs both extractors
  - SmartPDFExtractor for images (flat structure, smart labels, 67% auto-labeling)
  - Original PDFExtractor for text (proper 200-300 token chunks with content_type)
  - Unified format: 47 text chunks + 30 smart-labeled images
- **Result**: Best of both worlds - quality text chunking + smart image organization

**Problem 5: Vision API Bug in Production Deployment**
- **Symptom**: Vision analysis completed (678 images) but crashed with AttributeError at line 85
- **Error**: `'ImageAnalyzer' object has no attribute 'analyzed_images'`
- **Root Cause**: Code calling non-existent method `scan_and_analyze_folder()` and accessing non-existent `analyzed_images` attribute
- **Technical Details**: ImageAnalyzer class uses `analyze_all_images()` which returns analyzed list directly, not storing in instance attribute
- **Solution**: 
  - Replaced buggy code section (lines 75-93 in retrain_with_smart_extractor.py)
  - Changed from manual loop with non-existent attribute access
  - Now calls `analyze_all_images()` which returns complete analyzed list
  - Replaces entire images array with analyzed versions
- **Result**: Vision API analysis successful (166/166 images), descriptions saved correctly

**Problem 6: Production Manual Scale**
- **Challenge**: 174-page operator manual vs 38-page test manual (4.6x larger)
- **Considerations**:
  - More images = higher Vision API cost (~$4.24 vs ~$0.75)
  - Larger vector database (425 items vs 77 items)
  - Longer initial indexing time (~3-4 minutes)
- **Solutions Applied**:
  - Verified system handles large datasets efficiently
  - ChromaDB persistence prevents re-indexing on restart
  - Vision API one-time cost acceptable for production deployment
  - Hybrid extraction scales linearly with page count
- **Result**: Production manual processed successfully with no performance degradation

**Problem 7: Temporary Messages Interfering with TTS**
- **Symptom**: Gray italic "Consulting training materials..." text appearing in response area
- **Root Cause**: Temporary status message inserted during query processing (line 593) with incomplete cleanup logic (lines 645-647)
- **Issue**: Message would be read aloud by text-to-speech, creating poor user experience
- **Solution**:
  - Removed insertion of "Consulting training materials..." temporary message (line 593)
  - Removed cleanup logic that was no longer needed (lines 645-647)
  - Clean output: Student question → Coach answer (no intermediate messages)
- **Result**: Response text ready for TTS integration - only actual conversation content visible
- **Note**: Training References section kept for now, pending TTS testing to determine if citations should be read aloud

**Problem 8: Voice Integration - Hume API Authentication Failures**
- **Symptom**: HTTP 401 "Websocket initialized with invalid credentials" on all Hume EVI connection attempts
- **Root Cause**: Multiple authentication attempts with Hume Empathic Voice Interface API all failed
- **Attempts Made**:
  1. AsyncHumeClient(api_key, secret_key) → TypeError (secret_key not parameter)
  2. AsyncHumeClient(api_key) only → 401 Unauthorized
  3. AsyncHumeClient(secret_key as api_key) → 401 Unauthorized
  4. Combined format "api_key:secret_key" → 401 Unauthorized
  5. Environment variables + combined → 401 Unauthorized
### Short Term
- [ ] Multi-manual support (switch between Installation and Operator manuals)
- [ ] Export conversation history to PDF/text
- [ ] Batch query testing framework
- [ ] Performance metrics dashboard (query times, cache hits)
- [ ] Voice activity detection (stop on silence instead of fixed 3-second recording)
- [ ] Custom TTS voice selection (alloy, echo, fable, onyx, nova, shimmer)

### Medium Term
- [ ] Multi-manual support (switch between manuals)
- [ ] Export conversation history
- [ ] Voice emotion/tone analysis for training effectiveness
- [ ] Background noise filtering for STT accuracye 5-second `time.sleep()`, blocking stop signal
  2. Used `os.system('start {tmp_path}')` which launches system media player
  3. Changed method signature but forgot to update call site
  4. Training References section still displayed and spoken by TTS
- **Solutions**:
  1. Split recording into 6 × 0.5-second intervals with stop checking between each
  2. Implemented PyGame mixer for silent audio playback (no windows)
  3. Changed `query_type="general"` to `query(user_text, n_results=5)` (correct signature)
  4. Removed Training References from voice response display (visual only in text mode)
- **Results**:
  - ✅ Stop button responds within 0.5 seconds
  - ✅ Audio plays silently through speakers with no popup windows
  - ✅ RAG queries execute successfully
  - ✅ Clean voice output: answers only, no references/citations read aloud
  - ✅ 3-second recording intervals (fast response time)
  - ✅ Continuous conversation loop until manual stop

## Voice Integration Architecture

### OpenAI Voice Handler (`openai_voice_handler.py`)
**Purpose**: Manage speech-to-text, text-to-speech, and continuous conversation mode

**Classes**:
1. **OpenAIVoiceHandler**
   - `speak(text)` - Generate and play TTS using OpenAI API + PyGame
   - `start_recording()` - Capture microphone input via PyAudio
   - `stop_recording()` - Stop capture and transcribe with Whisper API
   - Audio settings: 16kHz, mono, 1024 chunk size

2. **OpenAIVoiceManager** (GUI wrapper)
   - `start(callbacks)` - Initialize voice session
   - `stop()` - Clean shutdown
   - `start_conversation()` - Begin auto-listen loop
   - `stop_conversation()` - End loop
   - `is_conversing()` - Check active state

**GUI Integration** (`gui.py`):
- **Voice Coach Button**: Toggles continuous conversation mode
- **Conversation Loop**: Background thread with 3-second listen cycles
- **Status Updates**: 🎤 Listening → ⏳ Processing → 🔊 Speaking
- **RAG Integration**: Automatic query → retrieve → generate → speak pipeline
- **Stop Control**: Responsive stop checking every 0.5 seconds

**Voice Workflow**:
```
[Click Voice Coach]
    ↓
[Start Background Thread]
    ↓
[🎤 3-second recording] ← Check stop flag every 0.5s
    ↓
[Whisper STT Transcription]
    ↓
[Display: Student (voice): {text}]
    ↓
[RAG Query → 5 results]
    ↓
[GPT-3.5 Generate Answer]
    ↓
[Display: Coach (voice): {answer}]
    ↓
[🔊 OpenAI TTS + PyGame Playback]
    ↓
[Loop back to recording] → [Until Stop Voice clicked]
```

**Dependencies**:
- `openai` - TTS (tts-1, alloy voice) and STT (whisper-1)
- `pyaudio` - Microphone capture
- `pygame` - Silent audio playback (mixer.music)
- `wave` - WAV file handling for Whisper API

**Voice Settings**:
- **TTS Model**: tts-1 (fast, low latency)
- **Voice**: alloy (neutral, clear)
- **STT Model**: whisper-1 (accurate, multi-language)
- **Recording**: 3 seconds per cycle, 16kHz mono
- **Stop Response**: <0.5 seconds (6 × 0.5s check intervals)

## Future Enhancements

### Completed Features
- ✅ Vision API integration with GPT-4o-mini
- ✅ Production operator manual processing (174 pages)
- ✅ Training-focused interface redesign
- ✅ Audi-style performance dashboard
- ✅ Compact, space-optimized layout

### Short Term
- [ ] Multi-manual support (switch between Installation and Operator manuals)
- [ ] Export conversation history to PDF/text
- [ ] Batch query testing framework
- [ ] Performance metrics dashboard (query times, cache hits)

### Medium Term
- [ ] Speech-to-text integration (whisper API)
- [ ] Text-to-speech for responses
- [ ] Multi-manual support (switch between manuals)
- [ ] Export conversation history

### Long Term
- [ ] Web-based interface (FastAPI + React)
- [ ] Mobile app version
- [ ] Offline mode (local embeddings)
- [ ] Multi-language support

## Credits & References

**Built by**: [User] with GitHub Copilot assistance
**Key Libraries**:
- OpenAI Python SDK (TTS/STT/Embeddings/Chat)
- ChromaDB (vector storage)
- PyMuPDF (fitz) (PDF extraction)
- Tkinter (built-in GUI)
- Pillow (PIL) (image handling)
- tiktoken (token counting)
- PyAudio (microphone input)
- PyGame (audio playback)

**Model Attribution**:
- GPT-3.5-turbo (OpenAI) - Conversational responses
- GPT-4o-mini (OpenAI Vision) - Image analysis
- text-embedding-3-small (OpenAI) - Vector embeddings
- whisper-1 (OpenAI) - Speech-to-text transcription
- tts-1 (OpenAI) - Text-to-speech synthesis (alloy voice)
- GPT-4o-mini (OpenAI Vision)
- text-embedding-3-small (OpenAI)

---

**Document Version**: 4.0
**Last Updated**: December 3, 2025
**Status**: Phase 5 Complete - Voice Integration Deployed, Phase 6 Ready

**Production Statistics**:
- Manual: OperatorsManual3902-00213-00108_G-1.pdf (174 pages)
- Text Chunks: 259 (200-300 tokens each)
- Images Processed: 166 figures with AI descriptions
- Vector Database: 425 total items (259 text + 166 images)
- Vision API Cost: $4.24 (29.9M tokens, 1,337 requests)
- Processing Time: ~20 minutes (extraction + Vision analysis)
- Auto-Label Success: 67% (111/166 images with smart labels)

**Voice Integration Statistics**:
- TTS Model: tts-1 (OpenAI, alloy voice)
- STT Model: whisper-1 (OpenAI)
- Recording Cycle: 3 seconds per question
- Stop Response Time: <0.5 seconds
- Audio Playback: PyGame (silent, no popups)
- Voice Output: Clean (answers only, no citations))
- Text Chunks: 259 (200-300 tokens each)
- Images Processed: 166 figures with AI descriptions
- Vector Database: 425 total items (259 text + 166 images)
- Vision API Cost: $4.24 (29.9M tokens, 1,337 requests)
- Processing Time: ~20 minutes (extraction + Vision analysis)
- Auto-Label Success: 67% (111/166 images with smart labels)
