"""
PDF Extractor for RAG Pipeline
Extracts content from PDF, identifies types (images, figures, installation steps, general),
and chunks into 200-300 token blocks with metadata.
"""

import fitz  # PyMuPDF
import re
import tiktoken
from pathlib import Path
from typing import List, Dict, Tuple
import json

class PDFExtractor:
    def __init__(self, pdf_path: str, chunk_size_min: int = 200, chunk_size_max: int = 300):
        self.pdf_path = pdf_path
        self.chunk_size_min = chunk_size_min
        self.chunk_size_max = chunk_size_max
        self.encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
        
    def count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        return len(self.encoding.encode(text))
    
    def identify_content_type(self, text: str, page_num: int) -> str:
        """Identify content type based on patterns"""
        text_lower = text.lower()
        
        # Check for figure references
        if re.search(r'figure\s+\d+', text_lower) or re.search(r'fig\.\s*\d+', text_lower):
            return "figure_reference"
        
        # Check for image captions
        if re.search(r'(image|photo|diagram|illustration)', text_lower):
            return "image_content"
        
        # Check for installation steps (numbered steps, bullet points, instructions)
        if re.search(r'(step\s+\d+|^\d+\.|installation|install|setup|configure)', text_lower, re.MULTILINE):
            return "installation_step"
        
        # Check for warnings, cautions, notes
        if re.search(r'(warning|caution|note|important):', text_lower):
            return "important_note"
        
        # Check for table of contents
        if re.search(r'(table of contents|contents)', text_lower) and page_num < 5:
            return "table_of_contents"
        
        # Default to general content
        return "general"
    
    def extract_images_info(self, page, doc, output_folder: str = "extracted_images") -> List[Dict]:
        """Extract actual images from page and save to disk"""
        import os
        
        # Create output folder if it doesn't exist
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
            print(f"Created image output folder: {output_folder}")
        
        images_info = []
        image_list = page.get_images(full=True)
        
        if image_list:
            print(f"  Found {len(image_list)} images on page {page.number + 1}")
        
        for img_index, img in enumerate(image_list):
            try:
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]
                
                # Create filename
                image_filename = f"page_{page.number + 1}_img_{img_index}.{image_ext}"
                image_path = os.path.join(output_folder, image_filename)
                
                # Skip very small images (likely logos/icons) - less than 10KB
                if len(image_bytes) < 10000:
                    print(f"    ⊘ Skipped small image: {image_filename} ({len(image_bytes)} bytes - likely logo/icon)")
                    continue
                
                # Get image position on page for figure matching
                img_rects = page.get_image_rects(xref)
                img_bbox = img_rects[0] if img_rects else None
                
                # Convert bbox to serializable format
                if img_bbox:
                    img_bbox = [img_bbox.x0, img_bbox.y0, img_bbox.x1, img_bbox.y1]
                
                # Save image to disk
                with open(image_path, "wb") as img_file:
                    img_file.write(image_bytes)
                
                print(f"    ✓ Saved: {image_filename} ({len(image_bytes)} bytes)")
                
                images_info.append({
                    "page": page.number + 1,
                    "image_index": img_index,
                    "xref": xref,
                    "type": "embedded_image",
                    "path": image_path,
                    "extension": image_ext,
                    "size": len(image_bytes),
                    "bbox": img_bbox  # Store position for figure matching
                })
            except Exception as e:
                print(f"    ✗ Error extracting image {img_index} from page {page.number + 1}: {e}")
                continue
        
        return images_info
    
    def chunk_text(self, text: str, content_type: str, page_num: int) -> List[Dict]:
        """Chunk text into 200-300 token blocks with metadata"""
        chunks = []
        
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        
        current_chunk = ""
        current_tokens = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            para_tokens = self.count_tokens(para)
            
            # If single paragraph exceeds max, split by sentences
            if para_tokens > self.chunk_size_max:
                # Save current chunk if exists
                if current_chunk:
                    chunks.append({
                        "text": current_chunk.strip(),
                        "tokens": current_tokens,
                        "type": content_type,
                        "page": page_num
                    })
                    current_chunk = ""
                    current_tokens = 0
                
                # Split long paragraph by sentences
                sentences = re.split(r'(?<=[.!?])\s+', para)
                for sentence in sentences:
                    sentence_tokens = self.count_tokens(sentence)
                    
                    if current_tokens + sentence_tokens > self.chunk_size_max:
                        if current_chunk:
                            chunks.append({
                                "text": current_chunk.strip(),
                                "tokens": current_tokens,
                                "type": content_type,
                                "page": page_num
                            })
                        current_chunk = sentence + " "
                        current_tokens = sentence_tokens
                    else:
                        current_chunk += sentence + " "
                        current_tokens += sentence_tokens
            
            # If adding paragraph keeps us in range, add it
            elif current_tokens + para_tokens <= self.chunk_size_max:
                current_chunk += para + "\n\n"
                current_tokens += para_tokens
            
            # If adding would exceed max and we're above min, save and start new
            elif current_tokens >= self.chunk_size_min:
                chunks.append({
                    "text": current_chunk.strip(),
                    "tokens": current_tokens,
                    "type": content_type,
                    "page": page_num
                })
                current_chunk = para + "\n\n"
                current_tokens = para_tokens
            
            # If we're below min, add anyway
            else:
                current_chunk += para + "\n\n"
                current_tokens += para_tokens
        
        # Add remaining chunk
        if current_chunk.strip():
            chunks.append({
                "text": current_chunk.strip(),
                "tokens": current_tokens,
                "type": content_type,
                "page": page_num
            })
        
        return chunks
    
    def extract_figure_label_from_text(self, text: str, page) -> Dict:
        """Extract figure labels and their text positions from page"""
        import re
        
        figures_found = []
        
        # Common figure patterns in manuals
        patterns = [
            r'Figure\s+([\d\-]+)',
            r'Fig\.\s+([\d\-]+)',
            r'FIG\.\s+([\d\-]+)',
            r'FIGURE\s+([\d\-]+)'
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                figure_num = match.group(1)
                # Try to find position of this text on page
                text_instances = page.search_for(match.group(0))
                if text_instances:
                    bbox = text_instances[0]
                    # Convert to list for JSON serialization
                    figures_found.append({
                        'label': figure_num,
                        'bbox': [bbox.x0, bbox.y0, bbox.x1, bbox.y1],
                        'text': match.group(0)
                    })
                else:
                    figures_found.append({
                        'label': figure_num,
                        'bbox': None,
                        'text': match.group(0)
                    })
        
        return figures_found
    
    def find_closest_figure_label(self, img_bbox, figures_on_page):
        """Find which figure label is closest to this image"""
        if not figures_on_page or not img_bbox:
            return None
        
        import math
        
        # Get center of image (bbox is already a list [x0, y0, x1, y1])
        img_center_x = (img_bbox[0] + img_bbox[2]) / 2
        img_center_y = (img_bbox[1] + img_bbox[3]) / 2
        
        closest_fig = None
        min_distance = float('inf')
        
        for fig in figures_on_page:
            if fig['bbox']:
                # Get center of figure text (bbox is a list)
                fig_center_x = (fig['bbox'][0] + fig['bbox'][2]) / 2
                fig_center_y = (fig['bbox'][1] + fig['bbox'][3]) / 2
                
                # Calculate distance
                distance = math.sqrt(
                    (img_center_x - fig_center_x)**2 + 
                    (img_center_y - fig_center_y)**2
                )
                
                if distance < min_distance:
                    min_distance = distance
                    closest_fig = fig['label']
        
        return closest_fig
    
    def extract_and_chunk(self) -> Tuple[List[Dict], List[Dict]]:
        """Extract all content from PDF and return chunks with metadata"""
        doc = fitz.open(self.pdf_path)
        all_chunks = []
        all_images = []
        
        print(f"Processing {len(doc)} pages...")
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            
            # Extract text
            text = page.get_text()
            
            # Find ALL figure labels on this page with their positions
            figures_on_page = self.extract_figure_label_from_text(text, page)
            
            if text.strip():
                # Identify content type
                content_type = self.identify_content_type(text, page_num + 1)
                
                # Chunk the text
                chunks = self.chunk_text(text, content_type, page_num + 1)
                all_chunks.extend(chunks)
            
            # Extract image information and save images
            images_info = self.extract_images_info(page, doc)
            
            # Match each image to its closest figure label
            for img_info in images_info:
                if figures_on_page and img_info.get('bbox'):
                    # Find closest figure label to this image
                    closest_label = self.find_closest_figure_label(img_info['bbox'], figures_on_page)
                    img_info['figure_label'] = closest_label
                    if closest_label:
                        print(f"  → Matched to Figure {closest_label} (by proximity)")
                elif figures_on_page and len(figures_on_page) == 1:
                    # Only one figure on page, assign it
                    img_info['figure_label'] = figures_on_page[0]['label']
                    print(f"  → Labeled as Figure {figures_on_page[0]['label']} (only figure on page)")
                else:
                    img_info['figure_label'] = None
            
            all_images.extend(images_info)
        
        doc.close()
        
        print(f"Extracted {len(all_chunks)} text chunks and {len(all_images)} images")
        return all_chunks, all_images
    
    def save_chunks(self, chunks: List[Dict], images: List[Dict], output_path: str = "extracted_chunks.json"):
        """Save extracted chunks to JSON file"""
        output = {
            "text_chunks": chunks,
            "images": images,
            "metadata": {
                "source_pdf": self.pdf_path,
                "total_chunks": len(chunks),
                "total_images": len(images),
                "chunk_size_range": f"{self.chunk_size_min}-{self.chunk_size_max} tokens"
            }
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        print(f"Saved chunks to {output_path}")
        return output_path


if __name__ == "__main__":
    # Test extraction
    extractor = PDFExtractor("Permanent Installation Manual_3902-00213-00102_B.pdf")
    chunks, images = extractor.extract_and_chunk()
    extractor.save_chunks(chunks, images)
    
    # Print statistics
    content_types = {}
    for chunk in chunks:
        ct = chunk['type']
        content_types[ct] = content_types.get(ct, 0) + 1
    
    print("\nContent Type Distribution:")
    for ct, count in sorted(content_types.items()):
        print(f"  {ct}: {count} chunks")
