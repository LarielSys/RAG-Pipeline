"""
RAG Pipeline GUI
Simple interface with API key validation and query functionality
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from openai import OpenAI
import threading
from rag_engine import RAGEngine
from pdf_extractor import PDFExtractor
from image_analyzer import ImageAnalyzer
from pdf_viewer import PDFViewer
from openai_voice_handler import OpenAIVoiceManager
import os
import json

class RAGPipelineGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("iTHEIA Training Assistant - Interactive Learning System")
        self.root.geometry("1100x1000")
        
        self.api_key = ""
        self.rag_engine = None
        self.is_initialized = False
        self.pdf_viewer = None  # Will be initialized with PDF path
        
        # OpenAI Voice Integration (TTS/STT)
        self.voice_manager = None
        self.voice_active = False
        self.voice_recording = False
        self.conversation_loop_active = False
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="iTHEIA Training Assistant 🎓", 
                                font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, pady=10, sticky=tk.W)
        
        subtitle_label = ttk.Label(main_frame, text="Your personal coach for mastering iTHEIA installation and operation", 
                                   font=("Arial", 9, "italic"), foreground="gray")
        subtitle_label.grid(row=0, column=0, pady=(35, 10), sticky=tk.W)
        
        # API Key Section
        api_frame = ttk.LabelFrame(main_frame, text="🔑 Training System Setup", padding="10")
        api_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=10)
        api_frame.columnconfigure(1, weight=1)
        
        ttk.Label(api_frame, text="API Key:").grid(row=0, column=0, sticky=tk.W, padx=5)
        
        self.api_key_entry = ttk.Entry(api_frame, width=50, show="*")
        self.api_key_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        
        # Status buttons (Red/Green indicator)
        self.status_button = tk.Button(api_frame, text="●", font=("Arial", 20), 
                                      bg="red", fg="white", width=3, relief=tk.FLAT,
                                      state=tk.DISABLED)
        self.status_button.grid(row=0, column=2, padx=5)
        
        # Test Connection Button
        self.test_btn = ttk.Button(api_frame, text="Test Connection", 
                                   command=self.test_connection)
        self.test_btn.grid(row=0, column=3, padx=5)
        
        # Initialize System Button
        self.init_btn = ttk.Button(api_frame, text="Initialize RAG System", 
                                   command=self.initialize_system, state=tk.DISABLED)
        self.init_btn.grid(row=0, column=4, padx=5)
        
        # Status Label
        self.status_label = ttk.Label(api_frame, text="Enter API key and test connection", 
                                     foreground="gray")
        self.status_label.grid(row=1, column=0, columnspan=5, sticky=tk.W, pady=5)
        
        # Query Section
        query_frame = ttk.LabelFrame(main_frame, text="💬 Ask Your Trainer", padding="10")
        query_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=10)
        query_frame.columnconfigure(0, weight=1)
        
        ttk.Label(query_frame, text="What would you like to learn today?").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.query_entry = ttk.Entry(query_frame, width=70)
        self.query_entry.grid(row=1, column=0, sticky=(tk.W, tk.E), padx=5, pady=5)
        self.query_entry.bind("<Return>", lambda e: self.submit_query())
        
        button_frame = ttk.Frame(query_frame)
        button_frame.grid(row=2, column=0, pady=5)
        
        self.query_btn = ttk.Button(button_frame, text="💡 Get Answer", 
                                    command=self.submit_query, state=tk.DISABLED)
        self.query_btn.pack(side=tk.LEFT, padx=5)
        
        self.install_btn = ttk.Button(button_frame, text="🛠️ Learn Installation", 
                                     command=self.query_installation, state=tk.DISABLED)
        self.install_btn.pack(side=tk.LEFT, padx=5)
        
        self.figure_btn = ttk.Button(button_frame, text="🖼️ View Diagrams", 
                                    command=self.query_figures, state=tk.DISABLED)
        self.figure_btn.pack(side=tk.LEFT, padx=5)
        
        # Voice Mode Button
        self.voice_btn = ttk.Button(button_frame, text="🎤 Voice Coach", 
                                    command=self.toggle_voice_mode, state=tk.DISABLED)
        self.voice_btn.pack(side=tk.LEFT, padx=5)
        
        self.clear_btn = ttk.Button(button_frame, text="🗑️ New Session", 
                                    command=self.clear_conversation, state=tk.DISABLED)
        self.clear_btn.pack(side=tk.LEFT, padx=5)
        
        # Response Section
        response_frame = ttk.LabelFrame(main_frame, text="🎯 Training Session", padding="10")
        response_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        response_frame.columnconfigure(0, weight=1)
        response_frame.rowconfigure(0, weight=1)
        
        self.response_text = scrolledtext.ScrolledText(response_frame, wrap=tk.WORD, 
                                                       height=45, width=100)
        self.response_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure text tags for formatting
        self.response_text.tag_config("question", foreground="blue", font=("Arial", 10, "bold"))
        self.response_text.tag_config("answer", foreground="black", font=("Arial", 10))
        self.response_text.tag_config("source", foreground="gray", font=("Arial", 9, "italic"))
        self.response_text.tag_config("system", foreground="green", font=("Arial", 9, "italic"))
        
        # Quick action buttons
        quick_frame = ttk.LabelFrame(main_frame, text="🎯 Training Tools", padding="5")
        quick_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Button(quick_frame, text="📝 Sample Learning Questions", 
                  command=self.show_examples).pack(side=tk.LEFT, padx=5)
        ttk.Button(quick_frame, text="📚 Training Tips", 
                  command=self.show_tips).pack(side=tk.LEFT, padx=5)
        
        # Debug Console Section
        debug_frame = ttk.LabelFrame(main_frame, text="🎛️ Training Performance Monitor", padding="10")
        debug_frame.grid(row=5, column=0, sticky=(tk.W, tk.E), pady=10)
        debug_frame.columnconfigure(0, weight=1)
        debug_frame.rowconfigure(1, weight=1)
        
        # System Gauges (Audi-style dashboard - compact)
        gauge_frame = tk.Frame(debug_frame, bg="#0a0a0a", height=80)
        gauge_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 3))
        gauge_frame.columnconfigure(0, weight=1)
        gauge_frame.columnconfigure(1, weight=1)
        gauge_frame.columnconfigure(2, weight=1)
        
        # Create three compact Audi-style gauges
        self.gauge_canvases = []
        self.gauge_values = [0, 0, 0]
        self.gauge_value_labels = []
        self.gauge_labels = ["LEARN", "ANALYZE", "COACH"]
        self.gauge_colors = ["#FF1744", "#00E5FF", "#FFEA00"]  # Audi red, cyan, amber
        
        for i in range(3):
            gauge_container = tk.Frame(gauge_frame, bg="#0a0a0a")
            gauge_container.grid(row=0, column=i, padx=10, pady=5)
            
            # Canvas for compact Audi-style circular gauge
            canvas = tk.Canvas(gauge_container, width=90, height=90, 
                             bg="#0a0a0a", highlightthickness=0)
            canvas.pack()
            self.gauge_canvases.append(canvas)
            
            # Draw outer ring (background)
            canvas.create_oval(5, 5, 85, 85, outline="#1a1a1a", width=1)
            
            # Draw gauge background arc (darker segments)
            for seg in range(0, 270, 15):
                canvas.create_arc(12, 12, 78, 78, start=135 + seg, extent=12,
                                outline="#2a2a2a", width=4, style=tk.ARC)
            
            # Draw center circle
            canvas.create_oval(32, 32, 58, 58, fill="#0a0a0a", outline="#333333", width=1)
            
            # Value display (center of gauge)
            value_label = tk.Label(canvas, text="0", 
                                  font=("Segoe UI", 12, "bold"), 
                                  fg="#666666", bg="#0a0a0a")
            value_label.place(x=45, y=38, anchor="center")
            self.gauge_value_labels.append(value_label)
            
            # Unit label
            unit_label = tk.Label(canvas, text="%", 
                                font=("Segoe UI", 7), 
                                fg="#444444", bg="#0a0a0a")
            unit_label.place(x=45, y=52, anchor="center")
            
            # Gauge label below
            label = tk.Label(gauge_container, text=self.gauge_labels[i], 
                           font=("Segoe UI", 7, "bold"), 
                           fg="#555555", bg="#0a0a0a")
            label.pack(pady=(2, 0))
            
        self.debug_text = scrolledtext.ScrolledText(debug_frame, wrap=tk.WORD, 
                                                    height=4, width=80, 
                                                    bg="#f5f5f5", fg="#333333")
        self.debug_text.grid(row=1, column=0, sticky=(tk.W, tk.E))
        self.debug_text.config(state=tk.DISABLED)
        
        # Configure debug text tags
        self.debug_text.tag_config("info", foreground="blue")
        self.debug_text.tag_config("success", foreground="green")
        self.debug_text.tag_config("warning", foreground="orange")
        self.debug_text.tag_config("error", foreground="red")
        self.debug_text.tag_config("system", foreground="purple")
        
        self.log_debug("Debug console initialized", "system")
    
    def update_gauge(self, gauge_index: int, value: int):
        """Update compact Audi-style gauge to show a value (0-100)"""
        if gauge_index >= len(self.gauge_canvases):
            return
            
        canvas = self.gauge_canvases[gauge_index]
        color = self.gauge_colors[gauge_index]
        
        # Clear previous active segments and needle
        canvas.delete("active")
        canvas.delete("needle")
        canvas.delete("glow")
        
        # Calculate how many segments to light up (270 degrees / 15 per segment = 18 segments)
        total_segments = 18
        active_segments = int((value / 100) * total_segments)
        
        # Draw active segments with Audi glow effect
        for seg in range(active_segments):
            angle = 135 + (seg * 15)
            # Main segment
            canvas.create_arc(12, 12, 78, 78, start=angle, extent=12,
                            outline=color, width=5, style=tk.ARC, tags="active")
            # Glow effect
            canvas.create_arc(11, 11, 79, 79, start=angle, extent=12,
                            outline=color, width=1, style=tk.ARC, tags="glow")
        
        # Draw needle (Audi style - thin and precise)
        if value > 0:
            import math
            needle_angle = 135 + (value / 100) * 270
            needle_rad = math.radians(needle_angle)
            center_x, center_y = 45, 45
            needle_length = 30
            
            end_x = center_x + needle_length * math.cos(needle_rad)
            end_y = center_y + needle_length * math.sin(needle_rad)
            
            # Needle shadow
            canvas.create_line(center_x, center_y, end_x + 1, end_y + 1,
                             fill="#000000", width=1, tags="needle")
            # Needle
            canvas.create_line(center_x, center_y, end_x, end_y,
                             fill=color, width=2, tags="needle")
            # Needle center dot
            canvas.create_oval(center_x - 3, center_y - 3, center_x + 3, center_y + 3,
                             fill=color, outline=color, tags="needle")
        
        # Update center value display with color
        value_label = self.gauge_value_labels[gauge_index]
        value_label.config(text=str(value), fg=color if value > 0 else "#666666")
    
    def animate_gauge(self, gauge_index: int, target: int, duration: float = 0.5):
        """Animate a gauge to a target value"""
        if gauge_index >= len(self.gauge_values):
            return
            
        start_value = self.gauge_values[gauge_index]
        steps = 20
        step_delay = int((duration * 1000) / steps)
        
        def step(current_step):
            if current_step <= steps:
                progress = current_step / steps
                current_value = int(start_value + (target - start_value) * progress)
                self.gauge_values[gauge_index] = current_value
                self.update_gauge(gauge_index, current_value)
                self.root.after(step_delay, lambda: step(current_step + 1))
        
        step(0)
    
    def reset_gauges(self):
        """Reset all gauges to zero"""
        for i in range(len(self.gauge_canvases)):
            self.animate_gauge(i, 0, 0.3)
        
    def log_debug(self, message: str, level: str = "info"):
        """Add a debug log entry"""
        self.debug_text.config(state=tk.NORMAL)
        timestamp = __import__('datetime').datetime.now().strftime("%H:%M:%S")
        self.debug_text.insert(tk.END, f"[{timestamp}] ", "info")
        self.debug_text.insert(tk.END, f"{message}\n", level)
        self.debug_text.see(tk.END)
        self.debug_text.config(state=tk.DISABLED)
    
    def test_connection(self):
        """Test OpenAI API connection"""
        api_key = self.api_key_entry.get().strip()
        
        if not api_key:
            messagebox.showwarning("Missing API Key", "Please enter an OpenAI API key")
            self.log_debug("API key missing", "warning")
            return
        
        self.log_debug("Testing OpenAI API connection...", "info")
        self.status_label.config(text="Testing connection...", foreground="orange")
        self.test_btn.config(state=tk.DISABLED)
        
        def test():
            try:
                self.root.after(0, lambda: self.log_debug("Connecting to OpenAI API...", "info"))
                client = OpenAI(api_key=api_key)
                # Test with a simple API call
                self.root.after(0, lambda: self.log_debug("Fetching models list...", "info"))
                client.models.list()
                
                self.api_key = api_key
                self.root.after(0, lambda: self.log_debug("API connection verified successfully!", "success"))
                self.root.after(0, self.connection_success)
            except Exception as e:
                self.root.after(0, lambda: self.log_debug(f"Connection error: {str(e)}", "error"))
                self.root.after(0, lambda: self.connection_failed(str(e)))
            except Exception as e:
                self.root.after(0, lambda: self.connection_failed(str(e)))
        
        threading.Thread(target=test, daemon=True).start()
    
    def connection_success(self):
        """Handle successful connection"""
        self.status_button.config(bg="green")
        self.status_label.config(text="✓ Connection successful! Ready to initialize.", foreground="green")
        self.test_btn.config(state=tk.NORMAL)
        self.init_btn.config(state=tk.NORMAL)
    
    def connection_failed(self, error):
        """Handle failed connection"""
        self.status_button.config(bg="red")
        self.status_label.config(text=f"✗ Connection failed: {error[:50]}...", foreground="red")
        self.test_btn.config(state=tk.NORMAL)
        messagebox.showerror("Connection Failed", f"Failed to connect to OpenAI API:\n{error}")
    
    def initialize_system(self):
        """Initialize the RAG system"""
        self.log_debug("Starting RAG system initialization...", "system")
        self.status_label.config(text="Initializing RAG system... This may take a few minutes.", 
                                foreground="orange")
        self.init_btn.config(state=tk.DISABLED)
        
        def init():
            try:
                # Check if chunks already exist
                chunks_file = "extracted_chunks.json"
                
                if not os.path.exists(chunks_file):
                    self.root.after(0, lambda: self.log_debug("Chunks file not found. Starting PDF extraction...", "info"))
                    self.root.after(0, lambda: self.update_status("Extracting PDF content..."))
                    
                    # Extract PDF text chunks
                    pdf_path = "Permanent Installation Manual_3902-00213-00102_B.pdf"
                    self.root.after(0, lambda: self.log_debug(f"Opening PDF: {pdf_path}", "info"))
                    extractor = PDFExtractor(pdf_path)
                    self.root.after(0, lambda: self.log_debug("Extracting and chunking content (200-300 tokens)...", "info"))
                    chunks, _ = extractor.extract_and_chunk()  # Ignore PDF-extracted images
                    num_chunks = len(chunks)
                    self.root.after(0, lambda: self.log_debug(f"Extracted {num_chunks} text chunks", "success"))
                    
                    # Scan extracted_images folder for all images (including manually added ones)
                    images_folder = "extracted_images"
                    if os.path.exists(images_folder):
                        img_files = [f for f in os.listdir(images_folder) 
                                    if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]
                        img_count = len(img_files)
                        
                        self.root.after(0, lambda ic=img_count: self.log_debug(f"Found {ic} images in {images_folder} folder", "info"))
                        self.root.after(0, lambda: self.log_debug(f"Starting analysis with OpenAI Vision API...", "warning"))
                        self.root.after(0, lambda: self.update_status("Analyzing images with AI Vision... (this may take several minutes)"))
                        
                        # Progress callback to update GUI
                        def update_progress(status_text):
                            self.root.after(0, lambda t=status_text: self.update_status(t))
                        
                        analyzer = ImageAnalyzer(self.api_key, progress_callback=update_progress)
                        images = analyzer.scan_and_analyze_folder(images_folder)
                        
                        analyzed_count = len([img for img in images if img.get('analyzed', False)])
                        self.root.after(0, lambda ac=analyzed_count, ic=img_count: self.log_debug(f"Image analysis complete! {ac}/{ic} images analyzed successfully", "success"))
                    else:
                        self.root.after(0, lambda: self.log_debug(f"No {images_folder} folder found", "warning"))
                        images = []
                    
                    extractor.save_chunks(chunks, images)
                    self.root.after(0, lambda: self.log_debug("Chunks and images saved to extracted_chunks.json", "success"))
                else:
                    self.root.after(0, lambda: self.log_debug("Found existing chunks file, skipping extraction and image analysis", "info"))
                    self.root.after(0, lambda: self.log_debug("Images already analyzed and saved in chunks file", "success"))
                
                self.root.after(0, lambda: self.update_status("Loading vector database..."))
                self.root.after(0, lambda: self.log_debug("Initializing ChromaDB persistent vector store...", "info"))
                
                # Initialize RAG engine
                self.rag_engine = RAGEngine(self.api_key)
                self.root.after(0, lambda: self.log_debug("Loading documents into vector store (will skip if already indexed)...", "info"))
                self.rag_engine.load_documents(chunks_file)
                self.root.after(0, lambda: self.log_debug("Vector store ready (loaded from cache or generated embeddings)...", "success"))
                
                # Initialize PDF viewer for page/figure display
                pdf_path = "Permanent Installation Manual_3902-00213-00102_B.pdf"
                self.pdf_viewer = PDFViewer(pdf_path)
                self.root.after(0, lambda: self.log_debug("PDF viewer functions ready (show_page, show_figure)", "success"))
                
                self.is_initialized = True
                self.root.after(0, lambda: self.log_debug("RAG system fully initialized and ready!", "success"))
                self.root.after(0, self.initialization_complete)
                
            except Exception as e:
                error_msg = str(e)
                self.root.after(0, lambda msg=error_msg: self.log_debug(f"Initialization failed: {msg}", "error"))
                self.root.after(0, lambda msg=error_msg: self.initialization_failed(msg))
        
        threading.Thread(target=init, daemon=True).start()
    
    def update_status(self, message):
        """Update status message"""
        self.status_label.config(text=message, foreground="orange")
    
    def initialization_complete(self):
        """Handle successful initialization"""
        self.status_label.config(text="✓ Training system ready! Your personal iTHEIA coach is standing by.", 
                                foreground="green")
        self.query_btn.config(state=tk.NORMAL)
        self.install_btn.config(state=tk.NORMAL)
        self.figure_btn.config(state=tk.NORMAL)
        self.voice_btn.config(state=tk.NORMAL)
        self.clear_btn.config(state=tk.NORMAL)
        self.init_btn.config(state=tk.NORMAL)
        
        self.response_text.insert(tk.END, "👋 Welcome to your personal iTHEIA Training Session! I'm your expert coach.\n\n", "system")
        self.response_text.insert(tk.END, "I've mastered the entire manual and I'm here to help you learn:\n", "answer")
        self.response_text.insert(tk.END, "• Installation procedures: 'Walk me through mounting bracket installation'\n", "source")
        self.response_text.insert(tk.END, "• Operational concepts: 'How does lane detection work?'\n", "source")
        self.response_text.insert(tk.END, "• Best practices: 'What are common mistakes to avoid during setup?'\n", "source")
        self.response_text.insert(tk.END, "• Visual learning: 'Show me the wiring diagram'\n\n", "source")
        self.response_text.insert(tk.END, "I'll remember our conversation - ask follow-ups anytime! Let's get you trained! 🎯\n", "system")
        self.query_btn.config(state=tk.NORMAL)
        self.install_btn.config(state=tk.NORMAL)
        self.figure_btn.config(state=tk.NORMAL)
        self.voice_btn.config(state=tk.NORMAL)
        self.init_btn.config(state=tk.NORMAL)
        
        self.response_text.insert(tk.END, "System ready! Ask me anything about the installation manual.\n\n", "answer")
        self.response_text.insert(tk.END, "Try asking:\n", "answer")
        self.response_text.insert(tk.END, "- What are the installation steps?\n", "source")
        self.response_text.insert(tk.END, "- Tell me about the figures\n", "source")
        self.response_text.insert(tk.END, "- What safety precautions should I take?\n", "source")
    
    def initialization_failed(self, error):
        """Handle failed initialization"""
        self.status_label.config(text=f"✗ Initialization failed", foreground="red")
        self.init_btn.config(state=tk.NORMAL)
        messagebox.showerror("Initialization Failed", f"Failed to initialize RAG system:\n{error}")
    
    def submit_query(self):
        """Submit a general query"""
        question = self.query_entry.get().strip()
        
        if not question:
            return
        
        if not self.is_initialized:
            messagebox.showwarning("System Not Ready", "Please initialize the RAG system first")
            return
        
        # Check for direct page/figure requests
        import re
        question_lower = question.lower()
        
        # Pattern: "show page 5" or "display page 10" etc.
        page_match = re.search(r'(?:show|display|open|view)\s+page\s+(\d+)', question_lower)
        if page_match:
            page_num = int(page_match.group(1))
            self.log_debug(f"Direct page request detected: Page {page_num}", "info")
            self.show_page(page_num)
            self.response_text.insert(tk.END, f"Q: {question}\n", "question")
            self.response_text.insert(tk.END, f"A: Opening page {page_num} in popup window.\n\n", "answer")
            self.response_text.see(tk.END)
            self.query_entry.delete(0, tk.END)
            return
        
        # Pattern 1: Direct commands "show figure 4-2" or "display figure X-Y"
        figure_match = re.search(r'(?:show|display|open|view)(?:\s+me)?\s+(?:figure|fig|image)\s+([\d\-\.]+)', question_lower)
        if figure_match:
            figure_ref = figure_match.group(1)
            self.log_debug(f"Direct figure request detected: Figure {figure_ref}", "info")
            self._show_figure_from_search(figure_ref, question)
            self.query_entry.delete(0, tk.END)
            return
        
        # Pattern 2: Questions about specific figures "explain figure 4-2" or "what is figure 5-7"
        figure_question_match = re.search(r'(?:explain|describe|what|about|tell me about)\s+(?:figure|fig)\s+([\d\-\.]+)', question_lower)
        if figure_question_match:
            figure_ref = figure_question_match.group(1)
            self.log_debug(f"Figure question detected: Figure {figure_ref}", "info")
            self._show_figure_from_search(figure_ref, question, open_image=False)  # Don't open popup for explanations
            self.query_entry.delete(0, tk.END)
            return
        
        self.query_entry.delete(0, tk.END)
        self.process_query(question, "general")
    
    def query_installation(self):
        """Query for installation steps"""
        question = self.query_entry.get().strip()
        if not question:
            question = "What are the installation steps?"
        
        self.process_query(question, "installation")
    
    def query_figures(self):
        """Query for figures and images"""
        question = self.query_entry.get().strip()
        if not question:
            question = "Tell me about the figures and images in the manual"
        
        self.process_query(question, "figures")
    
    def _show_figure_from_search(self, figure_ref, question, open_image=True):
        """Search for a specific figure and display it"""
        self.response_text.insert(tk.END, f"Q: {question}\n", "question")
        self.response_text.insert(tk.END, f"Searching for Figure {figure_ref}...\n", "source")
        
        # Try to find images matching this figure reference
        try:
            # Load images from chunks file
            if os.path.exists("extracted_chunks.json"):
                with open("extracted_chunks.json", 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    images = data.get('images', [])
                
                # Search with priority: 1) Exact figure_label match, 2) Filename match, 3) Description
                exact_matches = []
                filename_matches = []
                description_matches = []
                
                for img in images:
                    img_path = img.get('path', '')
                    img_filename = os.path.basename(img_path).lower()
                    fig_label = img.get('figure_label', '')
                    desc = img.get('description', '').lower()
                    
                    # Priority 1: Exact figure_label match (e.g., "4-2" == "4-2")
                    if fig_label and fig_label == figure_ref:
                        exact_matches.append(img)
                    # Priority 2: Filename contains "Figure X-Y"
                    elif f"figure {figure_ref}" in img_filename or f"figure_{figure_ref}" in img_filename:
                        filename_matches.append(img)
                    # Priority 3: Description mentions figure
                    elif figure_ref in desc or f"figure {figure_ref}" in desc:
                        description_matches.append(img)
                
                # Use highest priority matches found
                found_images = exact_matches or filename_matches or description_matches
                
                if found_images:
                    # Optionally open image(s)
                    if open_image:
                        for idx, img in enumerate(found_images, 1):
                            img_path = img.get('path', '')
                            if os.path.exists(img_path):
                                self.log_debug(f"Opening figure image {idx}/{len(found_images)}: {img_path}", "info")
                                self.show_figure(img_path)
                    
                    # For explanations (when open_image=False), query RAG for context
                    if not open_image:
                        self.log_debug(f"Querying RAG system for Figure {figure_ref} context", "info")
                        self.process_query(question, "figures")
                    else:
                        # Just showing image - display simple confirmation
                        self.response_text.insert(tk.END, f"A: Figure {figure_ref}\n\n", "answer")
                else:
                    self.response_text.insert(tk.END, f"A: Figure {figure_ref} not found in images. Searching text references...\n\n", "answer")
                    # Fall back to RAG search
                    self.process_query(question, "figures")
            else:
                self.response_text.insert(tk.END, "A: Image database not loaded. Please initialize first.\n\n", "answer")
        except Exception as e:
            self.log_debug(f"Error searching for figure: {e}", "error")
            self.response_text.insert(tk.END, f"A: Error finding figure. Searching references...\n\n", "answer")
            self.process_query(question, "figures")
        
        self.response_text.see(tk.END)
    
    def process_query(self, question, query_type):
        """Process query in background thread"""
        self.response_text.insert(tk.END, f"\n{'='*80}\n", "source")
        self.response_text.insert(tk.END, f"Student: {question}\n\n", "question")
        self.response_text.see(tk.END)
        
        self.log_debug(f"Training query received: {question[:60]}...", "info")
        self.log_debug(f"Learning mode: {query_type}", "info")
        
        # Reset and start gauge animations
        self.reset_gauges()
        
        self.query_btn.config(state=tk.DISABLED)
        self.install_btn.config(state=tk.DISABLED)
        self.figure_btn.config(state=tk.DISABLED)
        
        def query():
            try:
                # LEARN gauge animation
                self.root.after(0, lambda: self.animate_gauge(0, 100, 0.8))
                self.root.after(0, lambda: self.log_debug("Understanding your learning objective...", "info"))
                
                if query_type == "installation":
                    self.root.after(0, lambda: self.log_debug("Accessing installation training modules", "info"))
                    result = self.rag_engine.query_installation_steps(question)
                elif query_type == "figures":
                    self.root.after(0, lambda: self.log_debug("Retrieving visual training materials", "info"))
                    result = self.rag_engine.query_figures(question)
                else:
                    self.root.after(0, lambda: self.log_debug("Searching all training resources", "info"))
                    result = self.rag_engine.query(question)
                
                # ANALYZE gauge animation
                self.root.after(0, lambda: self.animate_gauge(1, 100, 0.6))
                self.root.after(0, lambda: self.log_debug(f"Analyzing {len(result['sources'])} relevant training points", "success"))
                
                # COACH gauge animation
                self.root.after(0, lambda: self.animate_gauge(2, 100, 1.0))
                self.root.after(0, lambda: self.log_debug("Preparing personalized coaching response...", "info"))
                self.root.after(0, lambda: self.display_result(result))
                self.root.after(0, lambda: self.log_debug("Training guidance delivered successfully", "success"))
                
                # Reset gauges after completion
                self.root.after(1500, self.reset_gauges)
                
            except Exception as e:
                self.root.after(0, lambda: self.reset_gauges())
                self.root.after(0, lambda: self.log_debug(f"Query error: {str(e)}", "error"))
                self.root.after(0, lambda: self.display_error(str(e)))
        
        threading.Thread(target=query, daemon=True).start()
    
    def display_result(self, result):
        """Display query result"""
        self.response_text.insert(tk.END, f"Coach: {result['answer']}\n\n", "answer")
        
        # Display image information if available and auto-open relevant images ONLY if explicitly requested
        if result.get('images'):
            self.response_text.insert(tk.END, f"\n📚 Visual Learning Materials ({len(result['images'])}):\n", "system")
            
            # Auto-open images ONLY if question explicitly asks to show/view/display
            question_lower = result.get('question', '').lower()
            # Only open if explicitly asking to "show", "display", "open", "view" - NOT for explain/describe/what
            auto_open = any(word in question_lower for word in ['show', 'display', 'open', 'view']) and \
                        not any(word in question_lower for word in ['explain', 'describe', 'what', 'tell me', 'about'])
            images_opened = 0
            
            for i, img_source in enumerate(result['images'][:3], 1):
                img_path = img_source['metadata'].get('image_path', 'N/A')
                img_page = img_source['metadata'].get('page', 'N/A')
                self.response_text.insert(tk.END, 
                    f"  [{i}] Study Material - Page {img_page}: {os.path.basename(img_path)}\n", 
                    "source")
                # Show first few words of description
                desc = img_source['text'].replace(f"[IMAGE on Page {img_page}]", "").strip()
                self.response_text.insert(tk.END, 
                    f"      {desc[:100]}...\n", 
                    "source")
                
                # Auto-open images if relevant (max 2 images to avoid popup spam)
                if auto_open and images_opened < 2 and os.path.exists(img_path):
                    self.log_debug(f"Opening training diagram from page {img_page}...", "info")
                    self.show_figure(img_path)
                    images_opened += 1
            
            self.response_text.insert(tk.END, "\n", "source")
        
        if result['sources']:
            self.response_text.insert(tk.END, f"📖 Training References ({len(result['sources'])} sections):\n", "source")
            for i, source in enumerate(result['sources'][:3], 1):
                self.response_text.insert(tk.END, 
                    f"  [{i}] Manual Page {source['metadata']['page']} ({source['metadata']['type']})\n", 
                    "source")
        
        self.response_text.see(tk.END)
        
        self.query_btn.config(state=tk.NORMAL)
        self.install_btn.config(state=tk.NORMAL)
        self.figure_btn.config(state=tk.NORMAL)
    
    def display_error(self, error):
        """Display error message"""
        self.response_text.insert(tk.END, f"Error: {error}\n\n", "source")
        self.response_text.see(tk.END)
        
        self.query_btn.config(state=tk.NORMAL)
        self.install_btn.config(state=tk.NORMAL)
        self.figure_btn.config(state=tk.NORMAL)
    
    def clear_conversation(self):
        """Clear conversation history"""
        if self.rag_engine:
            self.rag_engine.clear_conversation()
            self.response_text.insert(tk.END, "\n" + "="*80 + "\n", "source")
            self.response_text.insert(tk.END, "🔄 Conversation cleared. Starting fresh!\n", "system")
            self.response_text.see(tk.END)
    
    def show_examples(self):
        """Show example questions"""
        self.response_text.insert(tk.END, "\n" + "="*80 + "\n", "source")
        self.response_text.insert(tk.END, "📋 Example Questions You Can Ask:\n\n", "system")
        examples = [
            "What are the main installation steps?",
            "Tell me about the safety warnings",
            "How do I mount the equipment?",
            "What tools do I need?",
            "Explain Figure 5 to me",
            "What should I do if there's an error?",
            "Can you walk me through the configuration process?",
            "What are the power requirements?",
            "How do I troubleshoot connection issues?"
        ]
        for ex in examples:
            self.response_text.insert(tk.END, f"  • {ex}\n", "source")
        self.response_text.insert(tk.END, "\n", "source")
        self.response_text.see(tk.END)
    
    def show_tips(self):
        """Show conversation tips"""
        self.response_text.insert(tk.END, "\n" + "="*80 + "\n", "source")
        self.response_text.insert(tk.END, "💬 Conversation Tips:\n\n", "system")
        tips = [
            "I remember previous questions - ask follow-ups naturally!",
            "Be specific: 'How do I install X?' works better than 'Tell me about X'",
            "I can break down complex steps into simpler instructions",
            "Ask for clarification if my answer isn't clear",
            "I'll cite page numbers so you can reference the manual",
            "Use 'Installation Steps' button for step-by-step guides",
            "Use 'Figures/Images' button when asking about diagrams",
            "Click 'Clear Conversation' to start a new topic"
        ]
        for tip in tips:
            self.response_text.insert(tk.END, f"  ✓ {tip}\n", "source")
        self.response_text.insert(tk.END, "\n", "source")
        self.response_text.see(tk.END)
    
    # PDF Viewer Functions (callable programmatically)
    
    def show_page(self, page_number: int):
        """
        Display a specific PDF page in a popup window
        
        Usage: app.show_page(5)
        """
        if not self.pdf_viewer:
            self.log_debug("PDF viewer not initialized. Please initialize the RAG system first.", "error")
            return None
        
        self.log_debug(f"Opening page {page_number} in popup window...", "info")
        return self.pdf_viewer.show_page(page_number)
    
    def show_figure(self, figure_reference):
        """
        Display a specific figure/image in a popup window
        
        Args:
            figure_reference: Can be page number (int), image path (str), or figure name (str like "4-2")
        
        Usage: 
            app.show_figure(5)         # Show page 5
            app.show_figure("4-2")     # Show figure 4-2 (searches for page)
            app.show_figure("extracted_images/page_5_img_0.png")  # Show specific image
        """
        if not self.pdf_viewer:
            self.log_debug("PDF viewer not initialized. Please initialize the RAG system first.", "error")
            return None
        
        self.log_debug(f"Opening figure/image: {figure_reference}...", "info")
        return self.pdf_viewer.show_figure(figure_reference)
    
    def toggle_voice_mode(self):
        """Toggle voice coaching mode"""
        if not self.voice_active:
            # Start voice mode
            self.start_voice_mode()
        else:
            # Stop voice mode completely
            self.stop_voice_mode()
    
    def start_voice_mode(self):
        """Start OpenAI voice coaching mode"""
        try:
            self.log_debug("🎤 Initializing voice mode...", "info")
            
            # Initialize OpenAI voice manager
            self.voice_manager = OpenAIVoiceManager(api_key=self.api_key)
            
            # Start voice session
            success = self.voice_manager.start(
                transcript_callback=None,
                rag_callback=None
            )
            
            if success:
                self.voice_active = True
                self.conversation_loop_active = True
                self.voice_btn.config(text="⏹️ Stop Voice")
                self.status_label.config(text="🔴 LIVE - Voice Coaching Active", foreground="red")
                self.log_debug("✓ Voice mode started - Continuous conversation mode", "success")
                
                # Display voice mode message
                self.response_text.insert(tk.END, "\n" + "="*80 + "\n", "source")
                self.response_text.insert(tk.END, "🎤 Voice Coach Mode ACTIVE\n", "system")
                self.response_text.insert(tk.END, "Speak your question naturally - I'm listening!\n\n", "answer")
                self.response_text.see(tk.END)
                
                # Start conversation loop
                self.start_conversation_loop()
            else:
                self.log_debug("✗ Failed to start voice mode", "error")
                messagebox.showerror("Voice Error", "Failed to start voice mode")
                
        except Exception as e:
            self.log_debug(f"✗ Voice mode error: {str(e)}", "error")
            messagebox.showerror("Voice Error", f"Failed to start voice mode:\n{str(e)}")
    
    def start_conversation_loop(self):
        """Start continuous conversation loop in background thread"""
        def conversation_loop():
            import time
            
            while self.conversation_loop_active:
                try:
                    if not self.voice_recording:
                        # Start listening
                        self.root.after(0, lambda: self.status_label.config(text="🎤 Listening...", foreground="red"))
                        self.log_debug("🎤 Listening for input...", "info")
                        
                        self.voice_recording = True
                        success = self.voice_manager.start_listening()
                        
                        if success:
                            # Record for 3 seconds in 0.5 second chunks (allows faster stop response)
                            for _ in range(6):
                                if not self.conversation_loop_active:
                                    break
                                time.sleep(0.5)
                            
                            # Stop and process
                            if self.conversation_loop_active:
                                self.process_voice_input()
                        
                        self.voice_recording = False
                        time.sleep(0.3)  # Brief pause between cycles
                    
                except Exception as e:
                    self.log_debug(f"✗ Conversation loop error: {str(e)}", "error")
                    time.sleep(1)
        
        # Start in background thread
        import threading
        self.conversation_thread = threading.Thread(target=conversation_loop, daemon=True)
        self.conversation_thread.start()
    
    def process_voice_input(self):
        """Process recorded voice input"""
        try:
            self.root.after(0, lambda: self.status_label.config(text="⏳ Processing...", foreground="orange"))
            self.log_debug("⏳ Processing speech...", "info")
            
            # Get transcription
            user_text = self.voice_manager.stop_listening()
            
            if user_text and user_text.strip():
                self.log_debug(f"🎤 Audio Input: {user_text[:50]}...", "info")
                
                # Display user question (on GUI thread)
                def display_user():
                    self.response_text.insert(tk.END, f"\n{'='*80}\n", "source")
                    self.response_text.insert(tk.END, f"Student (voice): {user_text}\n\n", "question")
                    self.response_text.see(tk.END)
                
                self.root.after(0, display_user)
                
                # Get RAG response
                self.log_debug(f"🔍 Voice RAG search: {user_text[:50]}...", "info")
                
                if self.rag_engine:
                    result = self.rag_engine.query(user_text, n_results=5)
                    
                    if result and result.get('answer'):
                        response = result['answer']
                        self.log_debug(f"📚 Retrieved {len(result.get('sources', []))} manual references", "success")
                        self.log_debug(f"🔊 Audio Output: {response[:50]}...", "success")
                        
                        # Display coach response (on GUI thread)
                        def display_response():
                            self.response_text.insert(tk.END, f"Coach (voice): {response}\n\n", "answer")
                            
                            # Show sources visually only (not read aloud)
                            # Removed to prevent TTS from reading references
                            
                            self.response_text.see(tk.END)
                        
                        self.root.after(0, display_response)
                        
                        # Speak only the answer (not the training references)
                        self.voice_manager.speak(response)
            
        except Exception as e:
            self.log_debug(f"✗ Processing error: {str(e)}", "error")
    
    def stop_voice_mode(self):
        """Stop voice conversation"""
        try:
            # Stop conversation loop
            self.conversation_loop_active = False
            
            # Stop voice manager
            if self.voice_manager:
                self.voice_manager.stop()
            
            self.voice_active = False
            self.voice_recording = False
            self.voice_btn.config(text="🎤 Voice Coach")
            self.status_label.config(text="✓ Training system ready", foreground="green")
            self.log_debug("✓ Voice coach session ended", "info")
            
            # Display end message
            self.response_text.insert(tk.END, "\nVoice Coach Mode ENDED\n", "system")
            self.response_text.insert(tk.END, "="*80 + "\n\n", "source")
            self.response_text.see(tk.END)
            
        except Exception as e:
            self.log_debug(f"✗ Voice stop error: {e}", "error")


def main():
    root = tk.Tk()
    app = RAGPipelineGUI(root)
    
    # Make app globally accessible for viewer functions
    global gui_app
    gui_app = app
    
    root.mainloop()


if __name__ == "__main__":
    main()
