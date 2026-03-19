"""
Retrain RAG System with Smart Extractor Output
Uses smart_pdf_extractor.py for images + original pdf_extractor.py for text
"""

import os
import json
from smart_pdf_extractor import SmartPDFExtractor
from pdf_extractor import PDFExtractor
from image_analyzer import ImageAnalyzer
import shutil

def retrain_rag_system(pdf_path, output_dir="extracted_output", min_image_size_kb=20, 
                       analyze_images=True, openai_api_key=None):
    """
    Complete RAG system retraining with smart extractor
    
    Args:
        pdf_path: Path to PDF file
        output_dir: Output directory for extraction
        min_image_size_kb: Minimum image size threshold
        analyze_images: Whether to run Vision API analysis (costs money)
        openai_api_key: OpenAI API key (required if analyze_images=True)
    """
    
    print("="*60)
    print("RAG SYSTEM RETRAINING - SMART EXTRACTOR")
    print("="*60)
    
    # Step 1: Extract PDF with smart extractor
    print("\n[1/5] Running Smart PDF Extractor...")
    extractor = SmartPDFExtractor(output_dir)
    metadata = extractor.extract_pdf(pdf_path, min_image_size_kb)
    
    if "error" in metadata:
        print(f"ERROR: Extraction failed - {metadata['error']}")
        return False
    
    print(f"✓ Extracted {metadata['statistics']['images_extracted']} images")
    print(f"✓ Smart labels: {metadata['statistics']['figures_labeled']}")
    print(f"✓ Pages processed: {metadata['statistics']['total_pages']}")
    
    # Step 2: Extract text chunks using original PDFExtractor (better chunking)
    print("\n[2/5] Extracting text chunks with original PDFExtractor...")
    pdf_extractor = PDFExtractor(pdf_path)
    text_chunks, _ = pdf_extractor.extract_and_chunk()  # Ignore PDF-extracted images
    
    print(f"✓ Extracted {len(text_chunks)} properly chunked text segments")
    
    # Step 3: Convert to unified chunks format
    print("\n[3/5] Creating unified chunks format...")
    chunks_data = create_unified_chunks(text_chunks, metadata, output_dir)
    
    # Save to extracted_chunks.json
    chunks_file = "extracted_chunks_smart.json"
    with open(chunks_file, 'w', encoding='utf-8') as f:
        json.dump(chunks_data, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Created {chunks_file}")
    print(f"  - Text chunks: {len(chunks_data['text_chunks'])}")
    print(f"  - Images: {len(chunks_data['images'])}")
    
    # Step 4: Optionally analyze images with Vision API
    if analyze_images:
        if not openai_api_key:
            print("\n[4/5] SKIPPING Image Analysis - No API key provided")
            print("  Images will use filename-based descriptions only")
        else:
            print("\n[4/5] Analyzing images with Vision API...")
            print("  WARNING: This will cost approximately $0.15-0.20")
            
            response = input("  Continue? (y/n): ")
            if response.lower() != 'y':
                print("  Skipping Vision API analysis")
            else:
                analyzer = ImageAnalyzer(openai_api_key)
                
                # Analyze all images
                analyzed_images = analyzer.analyze_all_images(chunks_data['images'])
                
                # Replace images with analyzed versions
                chunks_data['images'] = analyzed_images
                
                # Save updated chunks
                with open(chunks_file, 'w', encoding='utf-8') as f:
                    json.dump(chunks_data, f, indent=2, ensure_ascii=False)
                
                successful = len([img for img in analyzed_images if img.get('analyzed')])
                print(f"✓ Analyzed {successful}/{len(analyzed_images)} images")
    else:
        print("\n[4/5] SKIPPING Image Analysis (analyze_images=False)")
        print("  Using smart labels as descriptions")
    
    # Step 5: Vector database will be rebuilt on GUI launch
    print("\n[5/5] Vector database setup...")
    print("  Note: Vector database will be automatically rebuilt when GUI loads")
    print("  The GUI will detect the new extracted_chunks.json and re-index")
    
    if os.path.exists("chroma_db"):
        response = input("\n  Clear old vector database now? (y/n): ")
        if response.lower() == 'y':
            shutil.rmtree("chroma_db")
            print("  ✓ Cleared old database (will rebuild on GUI launch)")
    
    # Step 6: Backup and replace old files
    print("\n[6/6] Updating system files...")
    
    # Backup old files
    if os.path.exists("extracted_chunks.json"):
        if not os.path.exists("extracted_chunks_backup.json"):
            shutil.copy("extracted_chunks.json", "extracted_chunks_backup.json")
            print("  ✓ Backed up old extracted_chunks.json")
    
    # Ask user if they want to replace
    print("\n  New files ready:")
    print(f"    - {chunks_file} → extracted_chunks.json")
    print(f"    - {output_dir}/ (new image structure)")
    print("    - chroma_db/ will auto-rebuild on GUI launch")
    
    response = input("\n  Replace old extracted_chunks.json? (y/n): ")
    if response.lower() == 'y':
        # Replace chunks file
        shutil.copy(chunks_file, "extracted_chunks.json")
        print("  ✓ Replaced extracted_chunks.json")
        
        print("\n✓ RAG system retrained successfully!")
        print(f"  GUI will now use images from: {output_dir}/images/")
        print("  Launch GUI to rebuild vector database automatically")
    else:
        print("\n  Files preserved. You can manually copy later:")
        print(f"    copy {chunks_file} extracted_chunks.json")
    
    print("\n" + "="*60)
    print("RETRAINING COMPLETE")
    print("="*60)
    
    return True


def create_unified_chunks(text_chunks, smart_metadata, output_dir):
    """
    Combine properly-chunked text from PDFExtractor with smart-labeled images
    
    Args:
        text_chunks: List of text chunks from pdf_extractor.py (with proper 200-300 token chunking)
        smart_metadata: Metadata from smart_pdf_extractor.py (with flat image structure)
        output_dir: Output directory for smart extractor
    
    Returns:
        Unified chunks_data dictionary
    """
    chunks_data = {
        "text_chunks": text_chunks,  # Use original text chunks (already perfect)
        "images": []
    }
    
    # Process images from smart extractor
    for img_info in smart_metadata.get('image_index', []):
        img_filename = img_info.get('filename', '')
        img_path = os.path.join(output_dir, img_filename) if img_filename else None
        
        if img_path and os.path.exists(img_path):
            # Extract figure label from smart_label or filename
            smart_label = img_info.get('smart_label', '')
            figure_label = None
            
            if smart_label:
                # Extract figure number (e.g., "Figure_4-2" → "4-2")
                if smart_label.startswith("Figure_"):
                    parts = smart_label[7:].split("_")
                    if parts:
                        figure_label = parts[0]  # "4-2"
            
            # Create description from smart label if no Vision API description
            if smart_label and not img_info.get('analyzed'):
                # Use smart label as description
                description = smart_label.replace("_", " ")
            else:
                description = img_info.get('description', 'No description available')
            
            chunks_data['images'].append({
                "path": img_path,
                "page": img_info.get('page', 0),
                "figure_label": figure_label,
                "type": "embedded_image",
                "image_index": img_info.get('index', 0),
                "image_path": img_path,
                "description": description,
                "analyzed": img_info.get('analyzed', False),
                "smart_label": smart_label,
                "size_kb": img_info.get('size_kb', 0)
            })
    
    return chunks_data


def convert_metadata_to_chunks(metadata, output_dir):
    """Convert smart extractor metadata to RAG chunks format"""
    
    chunks_data = {
        "text_chunks": [],
        "images": []
    }
    
    # Process text chunks from pages
    for page_data in metadata['pages']:
        page_num = page_data['page_number']
        text_file = page_data.get('text_file')
        
        if text_file:
            text_path = os.path.join(output_dir, text_file)
            if os.path.exists(text_path):
                with open(text_path, 'r', encoding='utf-8') as f:
                    text_content = f.read()
                
                # Create chunk (simple approach - full page as one chunk)
                # Could be enhanced with better chunking strategy
                if text_content.strip():
                    chunks_data['text_chunks'].append({
                        "text": text_content,
                        "tokens": len(text_content.split()),  # Rough estimate
                        "type": "general",
                        "page": page_num
                    })
    
    # Process images
    for img_info in metadata.get('image_index', []):
        # Build image entry
        img_filename = img_info.get('filename', '')
        img_path = os.path.join(output_dir, img_filename) if img_filename else None
        
        if img_path and os.path.exists(img_path):
            # Extract figure label from smart_label or filename
            smart_label = img_info.get('smart_label', '')
            figure_label = None
            
            if smart_label:
                # Extract figure number (e.g., "Figure_4-2" → "4-2")
                if smart_label.startswith("Figure_"):
                    parts = smart_label[7:].split("_")
                    if parts:
                        figure_label = parts[0]  # "4-2"
            
            # Create description from smart label if no Vision API description
            if smart_label and not img_info.get('analyzed'):
                # Use smart label as description
                description = smart_label.replace("_", " ")
            else:
                description = img_info.get('description', 'No description available')
            
            chunks_data['images'].append({
                "path": img_path,
                "page": img_info.get('page', 0),
                "figure_label": figure_label,
                "type": "embedded_image",
                "image_index": img_info.get('index', 0),
                "image_path": img_path,
                "description": description,
                "analyzed": img_info.get('analyzed', False),
                "smart_label": smart_label,
                "size_kb": img_info.get('size_kb', 0)
            })
    
    return chunks_data


def main():
    """Command line interface"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Retrain RAG system with smart PDF extractor"
    )
    parser.add_argument("pdf_file", help="Path to PDF file")
    parser.add_argument("-o", "--output", default="extracted_output",
                       help="Output directory (default: extracted_output)")
    parser.add_argument("--min-size", type=int, default=20,
                       help="Minimum image size in KB (default: 20)")
    parser.add_argument("--analyze", action="store_true",
                       help="Run Vision API analysis (costs money)")
    parser.add_argument("--api-key", help="OpenAI API key (required if --analyze)")
    
    args = parser.parse_args()
    
    success = retrain_rag_system(
        pdf_path=args.pdf_file,
        output_dir=args.output,
        min_image_size_kb=args.min_size,
        analyze_images=args.analyze,
        openai_api_key=args.api_key
    )
    
    return 0 if success else 1


if __name__ == "__main__":
    exit(main())
