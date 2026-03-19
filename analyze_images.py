"""
Analyze all images in extracted_images folder with Vision API
and update/create extracted_chunks.json
"""

import os
import json
from image_analyzer import ImageAnalyzer
import re

def extract_page_from_filename(filename):
    """Extract page number from filename like 'page_5_img_0.png' or 'Figure_4-2.png'"""
    # Try page_X pattern
    match = re.search(r'page[_\s](\d+)', filename, re.IGNORECASE)
    if match:
        return int(match.group(1))
    
    # Try Figure X-Y pattern (figure number as page hint)
    match = re.search(r'figure[_\s](\d+)[-_]', filename, re.IGNORECASE)
    if match:
        return int(match.group(1))
    
    return None

def extract_figure_label_from_filename(filename):
    """Extract figure label from filename like 'Figure_4-2.png'"""
    match = re.search(r'figure[_\s]([\d\-]+)', filename, re.IGNORECASE)
    if match:
        return match.group(1)
    return None

def main():
    # Get API key from user
    api_key = input("Enter your OpenAI API key: ").strip()
    
    if not api_key:
        print("Error: API key required")
        return
    
    # Initialize analyzer
    analyzer = ImageAnalyzer(api_key)
    
    # Get all images from folder
    images_folder = "extracted_images"
    if not os.path.exists(images_folder):
        print(f"Error: {images_folder} folder not found")
        return
    
    image_files = [f for f in os.listdir(images_folder) 
                   if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]
    
    if not image_files:
        print("No images found in folder")
        return
    
    print(f"\nFound {len(image_files)} images to analyze")
    print("=" * 60)
    
    # Analyze each image
    analyzed_images = []
    for idx, img_file in enumerate(sorted(image_files), 1):
        img_path = os.path.join(images_folder, img_file)
        
        # Extract metadata from filename
        page_num = extract_page_from_filename(img_file)
        figure_label = extract_figure_label_from_filename(img_file)
        
        print(f"\n[{idx}/{len(image_files)}] Analyzing: {img_file}")
        if page_num:
            print(f"    Page: {page_num}")
        if figure_label:
            print(f"    Figure: {figure_label}")
        
        # Analyze with Vision API
        analysis = analyzer.analyze_image(img_path, page_num or 0, figure_label)
        
        # Build image info
        img_info = {
            "page": page_num or 0,
            "figure_label": figure_label,
            "type": "embedded_image",
            "path": img_path,
            "analyzed": analysis.get('analyzed', False),
            "description": analysis.get('description', ''),
            "image_index": idx - 1
        }
        
        analyzed_images.append(img_info)
        
        if analysis.get('analyzed'):
            desc_preview = analysis['description'][:100]
            print(f"    ✓ {desc_preview}...")
        else:
            print(f"    ✗ Failed: {analysis.get('error', 'Unknown error')}")
    
    print(f"\n{'='*60}")
    print(f"Analysis complete: {len(analyzed_images)} images processed")
    
    # Load or create chunks data
    chunks_file = "extracted_chunks.json"
    if os.path.exists(chunks_file):
        print(f"\nLoading existing {chunks_file}...")
        with open(chunks_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"  Found {len(data.get('text_chunks', []))} text chunks")
    else:
        print(f"\nCreating new {chunks_file}...")
        data = {
            "text_chunks": [],
            "metadata": {
                "source_pdf": "Permanent Installation Manual_3902-00213-00102_B.pdf",
                "total_chunks": 0,
                "chunk_size_range": "200-300 tokens"
            }
        }
    
    # Update images
    data["images"] = analyzed_images
    data["metadata"]["total_images"] = len(analyzed_images)
    
    # Save updated data
    with open(chunks_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Saved {len(analyzed_images)} analyzed images to {chunks_file}")
    print("\nNext steps:")
    print("1. Restart the GUI")
    print("2. Click 'Initialize RAG System'")
    print("3. Try 'show figure 4-2' or ask questions about figures!")

if __name__ == "__main__":
    main()
