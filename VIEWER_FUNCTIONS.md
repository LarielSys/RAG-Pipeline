# PDF Viewer Functions

## Overview
Two callable functions for displaying PDF pages and figures in popup windows.

## Functions

### 1. `show_page(page_number)`
Displays a specific PDF page in a popup window.

**Parameters:**
- `page_number` (int): Page number (1-indexed, like normal page numbers)

**Returns:**
- Popup window object (or None if error)

**Example:**
```python
app.show_page(5)  # Opens page 5
app.show_page(15) # Opens page 15
```

---

### 2. `show_figure(figure_reference)`
Displays a specific figure or image in a popup window.

**Parameters:**
- `figure_reference`: Can be:
  - **int**: Page number (same as show_page)
  - **str**: Figure name like "4-2" (automatically finds page)
  - **str**: Image file path like "extracted_images/page_5_img_0.png"

**Returns:**
- Popup window object (or None if error)

**Examples:**
```python
app.show_figure(5)                  # Shows page 5
app.show_figure("4-2")              # Shows figure 4-2 (finds page 4)
app.show_figure("Figure 4-2")       # Same as above
app.show_figure("extracted_images/page_10_img_0.png")  # Shows specific image
```

---

## Usage Patterns

### From Python Console (after GUI starts):
```python
# Get reference to the GUI app
# (if running from gui.py, the app instance is available)

app.show_page(1)      # First page
app.show_figure("4-2") # Figure 4-2
```

### From Within GUI Code:
```python
# Inside GUI class methods
self.show_page(5)
self.show_figure("3-1")
```

### Multiple Windows:
```python
# Open multiple pages simultaneously
app.show_page(1)
app.show_page(5)
app.show_page(10)
# All three stay open independently
```

---

## Features

- **Scrollable**: Large pages have scrollbars
- **High Quality**: 2x zoom (200%) by default for clarity
- **Independent Windows**: Multiple popups can be open at once
- **Auto-cleanup**: Windows tracked and cleaned up properly
- **Error Handling**: Validates page numbers and file paths

---

## Technical Details

- Uses PyMuPDF (fitz) to render PDF pages
- Renders pages to PNG images at configurable zoom
- PIL/Pillow for image display
- Tkinter Toplevel windows for popups
- Canvas widget with scrollbars for large images

---

## Notes

- These are **programmatic functions**, not GUI buttons
- Must initialize RAG system first (loads PDF)
- Figure references like "4-2" use pattern matching to find pages
- Zoom level can be adjusted by modifying the PDFViewer class
