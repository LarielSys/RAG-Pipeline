"""
Image Analyzer using OpenAI Vision API
Generates detailed descriptions of images for RAG
"""

from openai import OpenAI
import base64
from typing import Dict, List
import os

class ImageAnalyzer:
    def __init__(self, api_key: str, progress_callback=None):
        self.api_key = api_key
        self.client = OpenAI(api_key=api_key)
        self.progress_callback = progress_callback  # Callback for GUI updates
    
    def encode_image_to_base64(self, image_path: str) -> str:
        """Encode image to base64 for Vision API"""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    
    def analyze_image(self, image_path: str, page_number: int, figure_label: str = None) -> Dict:
        """
        Use GPT-4 Vision to analyze and describe an image
        Returns detailed description suitable for RAG
        """
        try:
            # Encode image
            base64_image = self.encode_image_to_base64(image_path)
            
            # Create vision prompt with figure label context
            if figure_label:
                prompt = f"""This is Figure {figure_label} from an installation manual. Provide a brief technical description in 2-3 sentences max:
- What type of diagram (wiring, assembly, schematic, photo)
- Key components visible
- Main purpose/information

Keep it concise for field technicians."""
            else:
                prompt = """Brief technical description in 2-3 sentences max:
- Diagram type
- Key components
- Main purpose

Keep it concise for field technicians."""

            # Call Vision API
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=500
            )
            
            description = response.choices[0].message.content
            
            return {
                "image_path": image_path,
                "page": page_number,
                "figure_label": figure_label,
                "description": description,
                "analyzed": True
            }
            
        except Exception as e:
            print(f"Error analyzing image {image_path}: {e}")
            return {
                "image_path": image_path,
                "page": page_number,
                "figure_label": figure_label,
                "description": f"Image on page {page_number} (analysis failed)",
                "analyzed": False,
                "error": str(e)
            }
    
    def scan_and_analyze_folder(self, folder_path: str = "extracted_images") -> List[Dict]:
        """
        Scan a folder for all images and analyze them
        This allows using manually added images, not just PDF-extracted ones
        """
        import re
        
        if not os.path.exists(folder_path):
            print(f"Folder {folder_path} not found")
            return []
        
        # Get all image files
        image_extensions = ('.png', '.jpg', '.jpeg', '.gif', '.bmp')
        image_files = [f for f in os.listdir(folder_path) 
                      if f.lower().endswith(image_extensions)]
        
        print(f"\n{'='*60}")
        print(f"SCANNING FOLDER: {folder_path}")
        print(f"Found {len(image_files)} image files")
        print(f"{'='*60}\n")
        
        # Build image info list
        images_info = []
        for img_file in sorted(image_files):
            img_path = os.path.join(folder_path, img_file)
            
            # Try to extract metadata from filename
            # Pattern 1: "Figure 4-2 Camera Field of View.png"
            fig_match = re.search(r'[Ff]igure[_\s]+([\d\-]+)', img_file)
            figure_label = fig_match.group(1) if fig_match else None
            
            # Pattern 2: "Page 15.png" or "page_15_img_2.png"
            page_match = re.search(r'[Pp]age[_\s]+(\d+)', img_file)
            page_num = int(page_match.group(1)) if page_match else 0
            
            images_info.append({
                "path": img_path,
                "page": page_num,
                "figure_label": figure_label,
                "type": "embedded_image",
                "image_index": len(images_info)
            })
        
        # Now analyze all images
        return self.analyze_all_images(images_info)
    
    def analyze_all_images(self, images_info: List[Dict]) -> List[Dict]:
        """
        Analyze all extracted images
        Returns list of image descriptions with metadata
        """
        analyzed_images = []
        total = len(images_info)
        
        print(f"\n{'='*60}")
        print(f"IMAGE ANALYSIS STARTING")
        print(f"Total images to analyze: {total}")
        print(f"{'='*60}\n")
        
        for idx, img_info in enumerate(images_info, 1):
            # Update progress via callback
            if self.progress_callback:
                progress_pct = int((idx / total) * 100)
                self.progress_callback(f"Analyzing images: {idx}/{total} ({progress_pct}%)")
            
            if "path" in img_info and os.path.exists(img_info["path"]):
                # Show progress every 10 images or on first/last
                figure_label = img_info.get('figure_label')
                if idx == 1 or idx == total or idx % 10 == 0:
                    fig_text = f" [Figure {figure_label}]" if figure_label else ""
                    print(f"[{idx}/{total}] Analyzing: {img_info['path']} (Page {img_info['page']}){fig_text}")
                
                analysis = self.analyze_image(
                    img_info["path"],
                    img_info["page"],
                    figure_label
                )
                
                # Merge with existing image info
                combined = {**img_info, **analysis}
                analyzed_images.append(combined)
                
                if not analysis.get('analyzed') and (idx == 1 or idx == total or idx % 10 == 0):
                    print(f"           ✗ Failed - {analysis.get('error', 'Unknown error')}")
            else:
                if idx == 1 or idx == total or idx % 10 == 0:
                    print(f"[{idx}/{total}] ✗ Skipping - No file path or file missing")
        
        print(f"\n{'='*60}")
        print(f"IMAGE ANALYSIS COMPLETE")
        print(f"Successfully analyzed: {len([img for img in analyzed_images if img.get('analyzed')])} / {total}")
        print(f"{'='*60}\n")
        
        return analyzed_images


if __name__ == "__main__":
    # Test image analysis
    import os
    import json
    
    api_key = os.getenv("OPENAI_API_KEY")
    
    if api_key and os.path.exists("extracted_chunks.json"):
        with open("extracted_chunks.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if data.get("images"):
            analyzer = ImageAnalyzer(api_key)
            analyzed = analyzer.analyze_all_images(data["images"][:3])  # Test first 3
            
            print("\nSample Analysis:")
            for img in analyzed:
                print(f"\nPage {img['page']}:")
                print(f"Description: {img['description'][:200]}...")
    else:
        print("Please set OPENAI_API_KEY and run pdf extraction first")
