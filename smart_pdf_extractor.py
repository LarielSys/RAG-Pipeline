"""
Smart PDF Extractor with Intelligent Figure Labeling
Extracts images and text with smart naming based on content proximity
Designed for clean, flat folder structure and efficient 174+ page processing
"""

import os
import json
import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import logging

try:
    import fitz  # PyMuPDF
except ImportError:
    print("ERROR: PyMuPDF required. Install with: pip install PyMuPDF")
    exit(1)

class SmartPDFExtractor:
    """
    Intelligent PDF extractor with smart figure labeling
    - Single images/ folder for all figures
    - Single text/ folder for all text files
    - Smart figure naming from nearby text
    - Filters out icons/buttons/spacers
    - Handles 174+ pages efficiently
    """
    
    def __init__(self, output_dir: str = "extracted_output"):
        self.output_dir = Path(output_dir)
        self.images_dir = self.output_dir / "images"
        self.text_dir = self.output_dir / "text"
        
        # Create directories
        self.images_dir.mkdir(parents=True, exist_ok=True)
        self.text_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
        # Statistics
        self.stats = {
            "total_pages": 0,
            "images_extracted": 0,
            "images_skipped": 0,
            "figures_labeled": 0,
            "pages_with_text": 0
        }
    
    def extract_pdf(self, pdf_path: str, min_image_size_kb: int = 20) -> Dict:
        """
        Extract all content from PDF with smart labeling
        
        Args:
            pdf_path: Path to PDF file
            min_image_size_kb: Minimum image size in KB (filters out icons/buttons)
        
        Returns:
            Metadata dictionary with extraction results
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            self.logger.error(f"PDF not found: {pdf_path}")
            return {"error": "File not found"}
        
        self.logger.info(f"Starting extraction: {pdf_path.name}")
        self.logger.info(f"Output directory: {self.output_dir}")
        self.logger.info(f"Min image size: {min_image_size_kb}KB")
        
        try:
            doc = fitz.open(pdf_path)
            total_pages = len(doc)
            self.stats["total_pages"] = total_pages
            
            self.logger.info(f"Total pages: {total_pages}")
            
            metadata = {
                "source_pdf": str(pdf_path),
                "total_pages": total_pages,
                "pages": [],
                "image_index": [],
                "extraction_settings": {
                    "min_image_size_kb": min_image_size_kb
                }
            }
            
            # Collect all images for batch saving
            all_images_to_save = []
            
            # Process each page
            for page_num in range(total_pages):
                if (page_num + 1) % 10 == 0 or page_num == 0:
                    self.logger.info(f"Processing page {page_num + 1}/{total_pages}")
                
                page_data = self._process_page(doc, page_num, min_image_size_kb)
                
                # Extract raw image data before adding to metadata
                for img_info in page_data.get("images", []):
                    all_images_to_save.append(img_info.copy())
                    # Remove raw data from metadata
                    if "raw_data" in img_info:
                        del img_info["raw_data"]
                
                metadata["pages"].append(page_data)
            
            # Save all images (this adds filenames to all_images_to_save)
            if all_images_to_save:
                self._save_images(all_images_to_save)
            
            # Now build image index with filenames
            for img_with_filename in all_images_to_save:
                # Remove raw_data if it's still there
                if "raw_data" in img_with_filename:
                    del img_with_filename["raw_data"]
                metadata["image_index"].append(img_with_filename)
            
            doc.close()
            
            # Save full text (all pages combined)
            self._save_full_text(metadata["pages"])
            
            # Add statistics
            metadata["statistics"] = self.stats
            
            # Save metadata
            metadata_path = self.output_dir / "metadata.json"
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            self.logger.info("="*60)
            self.logger.info("EXTRACTION COMPLETE")
            self.logger.info(f"Pages processed: {self.stats['total_pages']}")
            self.logger.info(f"Images extracted: {self.stats['images_extracted']}")
            self.logger.info(f"Images skipped (too small): {self.stats['images_skipped']}")
            self.logger.info(f"Figures with smart labels: {self.stats['figures_labeled']}")
            self.logger.info(f"Text files created: {self.stats['pages_with_text'] + 1}")  # +1 for full_text.txt
            self.logger.info(f"Metadata saved: {metadata_path}")
            self.logger.info("="*60)
            
            return metadata
            
        except Exception as e:
            self.logger.error(f"Extraction failed: {e}")
            return {"error": str(e)}
    
    def _process_page(self, doc, page_num: int, min_size_kb: int) -> Dict:
        """Process a single page - extract text and images"""
        page = doc[page_num]
        page_number = page_num + 1
        
        page_data = {
            "page_number": page_number,
            "text_file": None,
            "page_image": None,
            "images": []
        }
        
        # Extract text
        text_content = page.get_text()
        if text_content.strip():
            text_file = self.text_dir / f"page_{page_number:03d}.txt"
            with open(text_file, 'w', encoding='utf-8') as f:
                f.write(text_content)
            page_data["text_file"] = str(text_file.relative_to(self.output_dir))
            self.stats["pages_with_text"] += 1
        
        # Save full page as image
        try:
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom
            page_image = self.images_dir / f"Page_{page_number:03d}.png"
            pix.save(str(page_image))
            page_data["page_image"] = str(page_image.relative_to(self.output_dir))
        except Exception as e:
            self.logger.warning(f"Could not save page {page_number} image: {e}")
        
        # Extract and label figures
        figures_on_page = self._find_figure_labels(page, text_content, page_number)
        images_info = self._extract_images(doc, page, page_number, min_size_kb)
        
        # Match images to figure labels by proximity
        for img_info in images_info:
            label = self._match_image_to_label(img_info, figures_on_page, text_content, page_number)
            
            if label:
                img_info["smart_label"] = label
                img_info["label_source"] = "figure_match"
                self.stats["figures_labeled"] += 1
            
            page_data["images"].append(img_info)
        
        return page_data
    
    def _find_figure_labels(self, page, text: str, page_num: int) -> List[Dict]:
        """Find all figure labels on page with their positions"""
        figures = []
        
        # Common patterns for figures
        patterns = [
            r'Figure\s+(\d+[-\.]\d+)',  # Figure 4-2, Figure 5.7
            r'Fig\.\s*(\d+[-\.]\d+)',    # Fig. 4-2
            r'FIGURE\s+(\d+[-\.]\d+)',   # FIGURE 4-2
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                figure_number = match.group(1)
                figure_text = match.group(0)
                
                # Get position on page
                text_instances = page.search_for(figure_text)
                if text_instances:
                    bbox = text_instances[0]  # First occurrence
                    # Calculate center point
                    center_x = (bbox.x0 + bbox.x1) / 2
                    center_y = (bbox.y0 + bbox.y1) / 2
                    
                    figures.append({
                        "number": figure_number,
                        "text": figure_text,
                        "position": {
                            "x": center_x,
                            "y": center_y,
                            "bbox": [bbox.x0, bbox.y0, bbox.x1, bbox.y1]
                        }
                    })
        
        return figures
    
    def _extract_images(self, doc, page, page_num: int, min_size_kb: int) -> List[Dict]:
        """Extract images from page with size filtering"""
        images = []
        image_list = page.get_images()
        
        for img_index, img in enumerate(image_list):
            try:
                xref = img[0]
                
                # Get image info
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]
                image_size_kb = len(image_bytes) / 1024
                
                # Filter out small images (icons, buttons, spacers)
                if image_size_kb < min_size_kb:
                    self.stats["images_skipped"] += 1
                    continue
                
                # Get image position on page
                img_rects = page.get_image_rects(xref)
                if img_rects:
                    bbox = img_rects[0]
                    center_x = (bbox.x0 + bbox.x1) / 2
                    center_y = (bbox.y0 + bbox.y1) / 2
                else:
                    center_x = center_y = 0
                    bbox = None
                
                images.append({
                    "page": page_num + 1,
                    "index": img_index,
                    "size_kb": round(image_size_kb, 2),
                    "format": image_ext,
                    "position": {
                        "x": center_x,
                        "y": center_y,
                        "bbox": [bbox.x0, bbox.y0, bbox.x1, bbox.y1] if bbox else None
                    },
                    "raw_data": image_bytes
                })
                
            except Exception as e:
                self.logger.warning(f"Error extracting image {img_index} from page {page_num + 1}: {e}")
        
        return images
    
    def _match_image_to_label(self, img_info: Dict, figures: List[Dict], 
                             text: str, page_num: int) -> Optional[str]:
        """Match image to nearest figure label or extract caption"""
        
        # If no figures found, try to extract nearby text as caption
        if not figures:
            return None
        
        # Find closest figure by Euclidean distance
        img_x = img_info["position"]["x"]
        img_y = img_info["position"]["y"]
        
        closest_figure = None
        min_distance = float('inf')
        
        for figure in figures:
            fig_x = figure["position"]["x"]
            fig_y = figure["position"]["y"]
            
            distance = ((img_x - fig_x)**2 + (img_y - fig_y)**2)**0.5
            
            if distance < min_distance:
                min_distance = distance
                closest_figure = figure
        
        # If closest figure is within reasonable distance (half page height)
        if closest_figure and min_distance < 400:  # Approximately half page
            figure_num = closest_figure["number"]
            
            # Try to extract descriptive text near the figure
            caption = self._extract_caption_near_figure(text, closest_figure["text"])
            
            if caption:
                # Sanitize caption for filename
                caption_clean = self._sanitize_filename(caption)
                return f"Figure_{figure_num}_{caption_clean}"
            else:
                return f"Figure_{figure_num}"
        
        return None
    
    def _extract_caption_near_figure(self, text: str, figure_text: str) -> Optional[str]:
        """Extract caption text near figure reference"""
        # Find figure text in content
        idx = text.find(figure_text)
        if idx == -1:
            return None
        
        # Get text after figure reference (next 100 characters)
        caption_text = text[idx + len(figure_text):idx + len(figure_text) + 100]
        
        # Extract until newline or period
        lines = caption_text.split('\n')
        if lines:
            caption = lines[0].strip()
            # Remove special characters and limit length
            caption = re.sub(r'[^\w\s-]', '', caption)
            caption = ' '.join(caption.split()[:5])  # Max 5 words
            return caption if caption else None
        
        return None
    
    def _sanitize_filename(self, text: str) -> str:
        """Sanitize text for use in filename"""
        # Remove special characters
        text = re.sub(r'[^\w\s-]', '', text)
        # Replace spaces with underscores
        text = re.sub(r'\s+', '_', text)
        # Limit length
        text = text[:50]
        return text
    
    def _save_images(self, images_data: List[Dict]):
        """Save all extracted images with smart naming"""
        for img_data in images_data:
            page_num = img_data["page"]
            img_index = img_data["index"]
            img_format = img_data["format"]
            raw_data = img_data.pop("raw_data")  # Remove from metadata
            
            # Determine filename
            if img_data.get("smart_label"):
                filename = f"{img_data['smart_label']}.{img_format}"
            else:
                # Fallback naming
                filename = f"Page_{page_num:03d}_Image_{img_index + 1}.{img_format}"
            
            # Save image
            image_path = self.images_dir / filename
            
            # Handle duplicate names
            counter = 1
            while image_path.exists():
                name_base = image_path.stem
                filename = f"{name_base}_{counter}.{img_format}"
                image_path = self.images_dir / filename
                counter += 1
            
            with open(image_path, "wb") as f:
                f.write(raw_data)
            
            # Update metadata with final filename
            img_data["filename"] = str(image_path.relative_to(self.output_dir))
            self.stats["images_extracted"] += 1
    
    def _save_full_text(self, pages_data: List[Dict]):
        """Combine all page text into single file"""
        full_text = []
        
        for page_data in pages_data:
            page_num = page_data["page_number"]
            text_file = page_data.get("text_file")
            
            if text_file:
                text_path = self.output_dir / text_file
                if text_path.exists():
                    with open(text_path, 'r', encoding='utf-8') as f:
                        text_content = f.read()
                    
                    full_text.append(f"\n{'='*60}")
                    full_text.append(f"PAGE {page_num}")
                    full_text.append(f"{'='*60}\n")
                    full_text.append(text_content)
        
        if full_text:
            full_text_path = self.text_dir / "full_text.txt"
            with open(full_text_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(full_text))
            self.logger.info(f"Full text saved: {full_text_path}")


def main():
    """Command line interface"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Smart PDF Extractor with intelligent figure labeling"
    )
    parser.add_argument("pdf_file", help="Path to PDF file")
    parser.add_argument("-o", "--output", default="extracted_output",
                       help="Output directory (default: extracted_output)")
    parser.add_argument("--min-size", type=int, default=20,
                       help="Minimum image size in KB (default: 20)")
    
    args = parser.parse_args()
    
    extractor = SmartPDFExtractor(args.output)
    result = extractor.extract_pdf(args.pdf_file, args.min_size)
    
    if "error" in result:
        print(f"ERROR: {result['error']}")
        return 1
    
    print("\n✓ Extraction complete!")
    print(f"  Images: {extractor.stats['images_extracted']}")
    print(f"  Smart labels: {extractor.stats['figures_labeled']}")
    print(f"  Output: {extractor.output_dir}")
    
    return 0


if __name__ == "__main__":
    exit(main())
