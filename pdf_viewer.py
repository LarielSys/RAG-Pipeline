"""
PDF Viewer Functions
Provides callable functions to display PDF pages and figures in popup windows
"""

import fitz  # PyMuPDF
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import io
import os

class PDFViewer:
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.doc = None
        self.active_windows = []  # Track open popup windows
        
    def _ensure_doc_loaded(self):
        """Lazy load PDF document"""
        if self.doc is None:
            if not os.path.exists(self.pdf_path):
                raise FileNotFoundError(f"PDF not found: {self.pdf_path}")
            self.doc = fitz.open(self.pdf_path)
    
    def show_page(self, page_number: int, zoom: float = 2.0):
        """
        Display a specific PDF page in a popup window
        
        Args:
            page_number: Page number (1-indexed, like humans use)
            zoom: Zoom factor for rendering (default 2.0 = 200%)
        """
        try:
            self._ensure_doc_loaded()
            
            # Convert to 0-indexed
            page_index = page_number - 1
            
            if page_index < 0 or page_index >= len(self.doc):
                print(f"Error: Page {page_number} does not exist. PDF has {len(self.doc)} pages.")
                return None
            
            # Get the page
            page = self.doc[page_index]
            
            # Render page to image
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            
            # Convert to PIL Image
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            
            # Create popup window
            popup = tk.Toplevel()
            popup.title(f"Page {page_number}")
            popup.geometry("900x1100")
            
            # Create scrollable canvas
            canvas = tk.Canvas(popup, bg="gray")
            scrollbar_y = ttk.Scrollbar(popup, orient="vertical", command=canvas.yview)
            scrollbar_x = ttk.Scrollbar(popup, orient="horizontal", command=canvas.xview)
            
            canvas.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
            
            scrollbar_y.pack(side="right", fill="y")
            scrollbar_x.pack(side="bottom", fill="x")
            canvas.pack(side="left", fill="both", expand=True)
            
            # Convert PIL image to PhotoImage
            photo = ImageTk.PhotoImage(img)
            
            # Add image to canvas
            canvas.create_image(0, 0, anchor="nw", image=photo)
            canvas.config(scrollregion=canvas.bbox("all"))
            
            # Keep reference to prevent garbage collection
            canvas.image = photo
            
            # Add to active windows
            self.active_windows.append(popup)
            
            # Remove from list when closed
            def on_close():
                self.active_windows.remove(popup)
                popup.destroy()
            
            popup.protocol("WM_DELETE_WINDOW", on_close)
            
            print(f"✓ Opened Page {page_number} in popup window")
            return popup
            
        except Exception as e:
            print(f"Error displaying page {page_number}: {e}")
            return None
    
    def show_figure(self, figure_reference, zoom: float = 2.0):
        """
        Display a specific figure/image in a popup window
        
        Args:
            figure_reference: Can be:
                - Page number (int): Shows that page
                - Image path (str): Shows that specific image file
                - Figure name (str like "4-2"): Searches for figure on pages
            zoom: Zoom factor for rendering
        """
        try:
            # If it's an integer, treat as page number
            if isinstance(figure_reference, int):
                return self.show_page(figure_reference, zoom)
            
            # If it's a file path to an extracted image
            if isinstance(figure_reference, str) and os.path.exists(figure_reference):
                return self._show_image_file(figure_reference)
            
            # If it's a figure reference like "4-2" or "Figure 4-2"
            if isinstance(figure_reference, str):
                # Try to extract page number from figure reference
                # Common patterns: "4-2", "Figure 4-2", "Fig 4-2"
                import re
                match = re.search(r'(\d+)[-\.](\d+)', figure_reference)
                if match:
                    page_num = int(match.group(1))
                    print(f"Figure {figure_reference} likely on page {page_num}")
                    return self.show_page(page_num, zoom)
                
                print(f"Could not determine page for figure: {figure_reference}")
                return None
        
        except Exception as e:
            print(f"Error displaying figure {figure_reference}: {e}")
            return None
    
    def _show_image_file(self, image_path: str):
        """Display an extracted image file in a popup window"""
        try:
            img = Image.open(image_path)
            
            # Create popup window
            popup = tk.Toplevel()
            popup.title(f"Image: {os.path.basename(image_path)}")
            
            # Resize if too large
            max_width, max_height = 1200, 900
            img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            
            photo = ImageTk.PhotoImage(img)
            
            # Create label to display image
            label = tk.Label(popup, image=photo, bg="gray")
            label.pack(padx=10, pady=10)
            
            # Keep reference
            label.image = photo
            
            # Add to active windows
            self.active_windows.append(popup)
            
            def on_close():
                self.active_windows.remove(popup)
                popup.destroy()
            
            popup.protocol("WM_DELETE_WINDOW", on_close)
            
            print(f"✓ Opened image: {os.path.basename(image_path)}")
            return popup
            
        except Exception as e:
            print(f"Error displaying image {image_path}: {e}")
            return None
    
    def close_all_windows(self):
        """Close all open popup windows"""
        for window in self.active_windows[:]:
            try:
                window.destroy()
            except:
                pass
        self.active_windows.clear()
    
    def __del__(self):
        """Cleanup when viewer is destroyed"""
        if self.doc:
            self.doc.close()
