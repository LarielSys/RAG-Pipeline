"""
RAG Engine
Handles retrieval-augmented generation for answering questions about the manual
"""

from openai import OpenAI
from vector_store import VectorStoreManager
from typing import List, Dict, Optional

class RAGEngine:
    def __init__(self, api_key: str, collection_name: str = "manual_rag"):
        self.api_key = api_key
        self.client = OpenAI(api_key=api_key)
        self.vector_store = VectorStoreManager(api_key, collection_name)
        self.conversation_history = []  # Store conversation context
        self.max_history = 10  # Keep last 10 exchanges
        
    def load_documents(self, json_path: str):
        """Load documents into vector store"""
        self.vector_store.load_from_json(json_path)
    
    def generate_answer(self, query: str, context_chunks: List[Dict], model: str = "gpt-3.5-turbo") -> str:
        """Generate answer using LLM with context and conversation history"""
        
        # Build context from retrieved chunks
        context_parts = []
        for i, chunk in enumerate(context_chunks, 1):
            context_parts.append(
                f"[Source {i} - Page {chunk['metadata']['page']}, Type: {chunk['metadata']['type']}]\n"
                f"{chunk['text']}\n"
            )
        
        context = "\n---\n".join(context_parts)
        
        # Enhanced system prompt for assistant behavior
        system_prompt = """Installation manual assistant for field technicians. Brief, technical answers only.

RULES:
1. Maximum 2-3 sentences unless it's a procedure
2. No explanations - just facts
3. Cite page numbers: "Page X"
4. For procedures: numbered list only, no fluff

FIGURES:
- When asked about figures, state key info only
- Don't explain you can show images

EXAMPLES:
❌ "This is a schematic diagram illustrating the camera field of view in relation to a vehicle, in this case a truck with..."
✅ "Schematic showing camera FOV for truck monitoring. Top-down view with directional indicators and distance lines."

❌ "The diagram is intended to detail the effective field of view..."
✅ "Shows camera FOV coverage area for vehicle positioning."

Be direct. Technicians need facts, not explanations."""
        
        # Build message history with context
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history (last few exchanges for context)
        for hist in self.conversation_history[-6:]:  # Last 3 Q&A pairs
            messages.append({"role": "user", "content": hist["question"]})
            messages.append({"role": "assistant", "content": hist["answer"]})
        
        # Add current query with context
        user_prompt = f"""Here are relevant excerpts from the installation manual:

{context}

Question: {query}

Answer naturally and conversationally, citing specific pages and details from the excerpts above."""
        
        messages.append({"role": "user", "content": user_prompt})
        
        # Generate response
        response = self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,  # Higher for more natural, conversational responses
            max_tokens=1200,
            presence_penalty=0.6,  # Encourage diverse responses
            frequency_penalty=0.3  # Reduce repetition
        )
        
        answer = response.choices[0].message.content
        
        # Store in conversation history
        self.conversation_history.append({
            "question": query,
            "answer": answer,
            "context_used": len(context_chunks)
        })
        
        # Trim history if too long
        if len(self.conversation_history) > self.max_history:
            self.conversation_history = self.conversation_history[-self.max_history:]
        
        return answer
    
    def query(self, question: str, n_results: int = 5, filter_type: Optional[str] = None) -> Dict:
        """
        Query the RAG system
        Returns answer and source chunks
        """
        # Retrieve relevant chunks
        relevant_chunks = self.vector_store.query(question, n_results=n_results, filter_type=filter_type)
        
        if not relevant_chunks:
            return {
                "answer": "I couldn't find relevant information in the manual to answer this question.",
                "sources": []
            }
        
        # Generate answer
        answer = self.generate_answer(question, relevant_chunks)
        
        return {
            "question": question,
            "answer": answer,
            "sources": relevant_chunks
        }
    
    def query_installation_steps(self, question: str) -> Dict:
        """Query specifically for installation steps"""
        return self.query(question, n_results=5, filter_type="installation_step")
    
    def query_figures(self, question: str) -> Dict:
        """Query for figures and images including visual content"""
        # Search ALL content types with higher result count for better figure matching
        results_all = self.vector_store.query(question, n_results=10, filter_type=None)
        results_fig = self.vector_store.query(question, n_results=5, filter_type="figure_reference")
        results_img = self.vector_store.query(question, n_results=3, filter_type="image_content")
        
        # Get actual image descriptions
        results_images = self.vector_store.query(question, n_results=5, filter_type="image")
        
        # Combine all results (prioritize figure_reference matches)
        combined = results_fig + results_all + results_img + results_images
        
        # Remove duplicates while preserving order
        seen = set()
        unique_combined = []
        for r in combined:
            key = (r['metadata'].get('page'), r['text'][:100])
            if key not in seen:
                seen.add(key)
                unique_combined.append(r)
        
        if not unique_combined:
            return {
                "answer": "I couldn't find relevant figures or images related to your question.",
                "sources": [],
                "images": []
            }
        
        # Separate text and image sources
        image_sources = [r for r in unique_combined if r['metadata'].get('type') == 'image']
        
        answer = self.generate_answer(question, unique_combined[:10])
        
        return {
            "question": question,
            "answer": answer,
            "sources": unique_combined[:10],
            "images": image_sources  # Include image metadata for display
        }
    
    def clear_conversation(self):
        """Clear conversation history"""
        self.conversation_history = []
    
    def get_conversation_context(self) -> str:
        """Get a summary of recent conversation"""
        if not self.conversation_history:
            return "No previous conversation."
        
        summary = "Recent conversation:\n"
        for i, hist in enumerate(self.conversation_history[-3:], 1):
            summary += f"{i}. Q: {hist['question'][:60]}...\n"
        
        return summary


if __name__ == "__main__":
    # Test RAG engine
    import os
    
    api_key = os.getenv("OPENAI_API_KEY")
    
    if api_key:
        rag = RAGEngine(api_key)
        rag.load_documents("extracted_chunks.json")
        
        # Test queries
        test_questions = [
            "What are the installation steps?",
            "Tell me about the figures in the manual",
            "What safety warnings are mentioned?"
        ]
        
        for question in test_questions:
            print(f"\nQ: {question}")
            result = rag.query(question)
            print(f"A: {result['answer']}\n")
    else:
        print("Please set OPENAI_API_KEY environment variable")
