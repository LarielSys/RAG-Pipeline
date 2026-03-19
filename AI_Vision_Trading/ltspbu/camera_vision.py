"""
AI Vision - General Object & Scene Identification
Real-time camera vision with GPT-4o analysis
"""

import cv2
import tkinter as tk
from tkinter import ttk, scrolledtext
from PIL import Image, ImageTk
import base64
import io
from openai import OpenAI
import threading

class CameraVisionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Vision - Object Identifier")
        self.root.geometry("1200x700")
        self.root.configure(bg="#1e1e1e")
        
        # Initialize OpenAI client
        self.client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY', ''))
        
        # Camera variables
        self.cap = cv2.VideoCapture(0)
        self.is_running = True
        self.analyzing = False
        
        # Setup GUI
        self.setup_gui()
        
        # Start video feed
        self.update_video()
        
    def setup_gui(self):
        """Create the GUI layout"""
        # Main container
        main_frame = tk.Frame(self.root, bg="#1e1e1e")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Left side - Video feed
        left_frame = tk.Frame(main_frame, bg="#2d2d2d", relief="solid", borderwidth=2)
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        # Video title
        video_title = tk.Label(left_frame, text="📹 Live Camera Feed", 
                              font=("Segoe UI", 14, "bold"), 
                              bg="#2d2d2d", fg="#ffffff")
        video_title.pack(pady=10)
        
        # Video canvas
        self.video_canvas = tk.Canvas(left_frame, width=640, height=480, 
                                     bg="#000000", highlightthickness=0)
        self.video_canvas.pack(padx=10, pady=10)
        
        # Capture button
        self.capture_btn = tk.Button(left_frame, text="📸 Capture & Analyze", 
                                    font=("Segoe UI", 12, "bold"),
                                    bg="#007acc", fg="white",
                                    activebackground="#005a9e",
                                    relief="flat", padx=20, pady=10,
                                    command=self.capture_and_analyze)
        self.capture_btn.pack(pady=10)
        
        # Status label
        self.status_label = tk.Label(left_frame, text="⚪ Ready", 
                                    font=("Segoe UI", 10),
                                    bg="#2d2d2d", fg="#00ff00")
        self.status_label.pack(pady=5)
        
        # Right side - Analysis results
        right_frame = tk.Frame(main_frame, bg="#2d2d2d", relief="solid", borderwidth=2)
        right_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))
        
        # Results title
        results_title = tk.Label(right_frame, text="🤖 AI Vision Analysis", 
                                font=("Segoe UI", 14, "bold"),
                                bg="#2d2d2d", fg="#ffffff")
        results_title.pack(pady=10)
        
        # Results text area
        self.results_text = scrolledtext.ScrolledText(
            right_frame,
            font=("Consolas", 11),
            bg="#1e1e1e",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief="flat",
            wrap="word",
            padx=10,
            pady=10
        )
        self.results_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Initial message
        self.results_text.insert("1.0", "👁️ AI Vision Ready\n\n")
        self.results_text.insert("end", "Point your camera at anything:\n")
        self.results_text.insert("end", "• Objects and items\n")
        self.results_text.insert("end", "• Documents and text\n")
        self.results_text.insert("end", "• Screens and displays\n")
        self.results_text.insert("end", "• People and scenes\n\n")
        self.results_text.insert("end", "Click 'Capture & Analyze' to identify what you're looking at!")
        self.results_text.configure(state="disabled")
        
    def update_video(self):
        """Update video feed continuously"""
        if self.is_running:
            ret, frame = self.cap.read()
            if ret:
                # Convert BGR to RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Resize to fit canvas
                frame_resized = cv2.resize(frame_rgb, (640, 480))
                
                # Convert to PhotoImage
                img = Image.fromarray(frame_resized)
                imgtk = ImageTk.PhotoImage(image=img)
                
                # Update canvas
                self.video_canvas.create_image(0, 0, anchor="nw", image=imgtk)
                self.video_canvas.image = imgtk
                
            # Schedule next update
            self.root.after(10, self.update_video)
    
    def capture_and_analyze(self):
        """Capture current frame and send to Vision API"""
        if self.analyzing:
            return
        
        # Capture frame
        ret, frame = self.cap.read()
        if not ret:
            self.update_results("❌ Error: Could not capture frame")
            return
        
        # Update UI
        self.analyzing = True
        self.status_label.config(text="🔵 Analyzing...", fg="#00ccff")
        self.capture_btn.config(state="disabled")
        
        # Run analysis in background thread
        thread = threading.Thread(target=self.analyze_frame, args=(frame,))
        thread.daemon = True
        thread.start()
    
    def analyze_frame(self, frame):
        """Send frame to GPT-4 Vision for analysis"""
        try:
            # Encode frame to base64
            _, buffer = cv2.imencode('.jpg', frame)
            img_base64 = base64.b64encode(buffer).decode('utf-8')
            
            # Call Vision API
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Describe what you see in this image. Be specific and detailed. Identify objects, text, people, or any notable elements in the scene."
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{img_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=500
            )
            
            # Extract response
            analysis = response.choices[0].message.content
            
            # Update UI
            self.root.after(0, self.update_results, analysis)
            
        except Exception as e:
            self.root.after(0, self.update_results, f"❌ Error: {str(e)}")
        
        finally:
            # Reset UI
            self.analyzing = False
            self.root.after(0, self.reset_ui)
    
    def update_results(self, text):
        """Update results text area"""
        self.results_text.configure(state="normal")
        self.results_text.delete("1.0", "end")
        self.results_text.insert("1.0", f"🤖 AI Vision Analysis:\n\n{text}")
        self.results_text.configure(state="disabled")
    
    def reset_ui(self):
        """Reset UI after analysis"""
        self.status_label.config(text="⚪ Ready", fg="#00ff00")
        self.capture_btn.config(state="normal")
    
    def on_closing(self):
        """Clean up on window close"""
        self.is_running = False
        if self.cap.isOpened():
            self.cap.release()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = CameraVisionApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
