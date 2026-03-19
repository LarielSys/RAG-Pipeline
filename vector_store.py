"""
Vector Store Manager
Handles embedding generation and vector database operations using ChromaDB
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional
import json
from openai import OpenAI

class VectorStoreManager:
    def __init__(self, api_key: str, collection_name: str = "manual_rag"):
        self.api_key = api_key
        self.client = OpenAI(api_key=api_key)
        
        # Initialize ChromaDB with persistent storage
        self.chroma_client = chromadb.PersistentClient(
            path="./chroma_db",
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Create or get collection
        self.collection = self.chroma_client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "Installation Manual RAG Pipeline"}
        )
        
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding using OpenAI API"""
        response = self.client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        return response.data[0].embedding
    
    def add_chunks_to_store(self, chunks: List[Dict], batch_size: int = 100):
        """Add chunks to vector store with embeddings"""
        # Check if collection already has data
        existing_count = self.collection.count()
        if existing_count > 0:
            print(f"Vector store already contains {existing_count} items. Skipping indexing.")
            return
        
        print(f"Adding {len(chunks)} chunks to vector store...")
        
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            
            texts = [chunk['text'] for chunk in batch]
            embeddings = [self.generate_embedding(text) for text in texts]
            
            ids = [f"chunk_{i+j}" for j in range(len(batch))]
            
            metadatas = [{
                "type": chunk['type'],
                "page": chunk['page'],
                "tokens": chunk['tokens']
            } for chunk in batch]
            
            self.collection.add(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            print(f"  Processed {min(i + batch_size, len(chunks))}/{len(chunks)} chunks")
        
        print("Vector store populated successfully!")
    
    def query(self, query_text: str, n_results: int = 5, filter_type: Optional[str] = None) -> List[Dict]:
        """Query vector store for relevant chunks"""
        query_embedding = self.generate_embedding(query_text)
        
        where_filter = {"type": filter_type} if filter_type else None
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter
        )
        
        # Format results
        formatted_results = []
        if results['documents'] and results['documents'][0]:
            for i in range(len(results['documents'][0])):
                formatted_results.append({
                    "text": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "distance": results['distances'][0][i] if 'distances' in results else None
                })
        
        return formatted_results
    
    def add_images_to_store(self, images: List[Dict], batch_size: int = 50):
        """Add image descriptions to vector store with embeddings"""
        if not images:
            print("No images to add to vector store")
            return
        
        # Check if we already have image entries
        try:
            existing_images = self.collection.get(where={"content_type": "image"})
            if existing_images and len(existing_images['ids']) > 0:
                print(f"Vector store already contains {len(existing_images['ids'])} images. Skipping image indexing.")
                return
        except:
            pass  # Collection might be empty, continue
        
        print(f"Adding {len(images)} image descriptions to vector store...")
        
        for i in range(0, len(images), batch_size):
            batch = images[i:i + batch_size]
            
            # Create searchable text from image descriptions
            texts = []
            for img in batch:
                if img.get('description'):
                    text = f"[IMAGE on Page {img['page']}] {img['description']}"
                    texts.append(text)
                else:
                    texts.append(f"Image on page {img['page']}")
            
            embeddings = [self.generate_embedding(text) for text in texts]
            
            ids = [f"image_{i+j}" for j in range(len(batch))]
            
            metadatas = [{
                "type": "image",
                "content_type": "image",  # For easy filtering
                "page": img['page'],
                "image_path": img.get('path', ''),
                "analyzed": img.get('analyzed', False)
            } for img in batch]
            
            self.collection.add(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            print(f"  Processed {min(i + batch_size, len(images))}/{len(images)} images")
        
        print("Image descriptions added to vector store!")
    
    def load_from_json(self, json_path: str, include_images: bool = True):
        """Load chunks and images from JSON and add to vector store"""
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        chunks = data['text_chunks']
        self.add_chunks_to_store(chunks)
        
        # Add images if available and requested
        if include_images and 'images' in data and data['images']:
            images = data['images']
            # Filter for images that have been analyzed
            analyzed_images = [img for img in images if img.get('description')]
            if analyzed_images:
                self.add_images_to_store(analyzed_images)
    
    def get_collection_stats(self) -> Dict:
        """Get statistics about the collection"""
        count = self.collection.count()
        return {
            "total_chunks": count,
            "collection_name": self.collection.name
        }


if __name__ == "__main__":
    # Test vector store
    import os
    api_key = os.getenv("OPENAI_API_KEY")
    
    if api_key:
        vsm = VectorStoreManager(api_key)
        vsm.load_from_json("extracted_chunks.json")
        
        # Test query
        results = vsm.query("installation steps")
        print("\nTest Query Results:")
        for i, result in enumerate(results, 1):
            print(f"{i}. Type: {result['metadata']['type']}, Page: {result['metadata']['page']}")
            print(f"   Text: {result['text'][:100]}...")
    else:
        print("Please set OPENAI_API_KEY environment variable")
