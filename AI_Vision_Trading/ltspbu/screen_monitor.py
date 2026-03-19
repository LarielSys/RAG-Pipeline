"""
Screen Monitor - AI watches your trading window and analyzes patterns
Captures specific windows or regions, sends to Vision API for analysis
Uses DXGI Desktop Duplication API for reliable capture (like AnyDesk)
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import pyautogui
import pygetwindow as gw
from PIL import Image, ImageTk
import base64
import io
from openai import OpenAI
import threading
import time
import win32gui
import win32ui
import win32con

# Import dxcam for reliable screen capture (DXGI Desktop Duplication API)
try:
    import dxcam
    DXCAM_AVAILABLE = True
except ImportError:
    DXCAM_AVAILABLE = False
    print("⚠️ dxcam not available, using fallback methods")

class ScreenMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Screen Monitor - Trading Pattern Analyzer")
        self.root.geometry("900x800")
        self.root.configure(bg="#1e1e1e")
        
        # Make window resizable and set minimum size
        self.root.minsize(700, 600)
        
        # Initialize OpenAI client
        self.client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY', ''))
        
        # Monitor variables
        self.monitoring = False
        self.selected_window = None
        self.interval = 5  # seconds
        self.last_screenshot = None
        self.analysis_history = []
        
        # Preview window
        self.preview_window = None
        self.preview_image = None  # Keep reference to prevent garbage collection
        
        # Initialize DXGI capture camera (persistent for better performance)
        self.dxcam_camera = None
        if DXCAM_AVAILABLE:
            try:
                self.dxcam_camera = dxcam.create()
                print("✓ DXGI capture initialized (reliable capture mode)")
            except Exception as e:
                print(f"⚠️ DXGI init failed: {e}, will use fallback")
        
        # Setup GUI
        self.setup_gui()
        
        # Load available windows
        self.refresh_windows()
    
    def setup_gui(self):
        """Create the GUI layout"""
        # Top control panel
        control_frame = tk.Frame(self.root, bg="#2d2d2d", relief="solid", borderwidth=2)
        control_frame.pack(fill="x", padx=10, pady=10)
        
        # Window selection
        tk.Label(control_frame, text="Target Window:", font=("Segoe UI", 10, "bold"),
                bg="#2d2d2d", fg="#ffffff").pack(side="left", padx=10)
        
        self.window_var = tk.StringVar(value="Select window...")
        self.window_combo = ttk.Combobox(control_frame, textvariable=self.window_var,
                                        width=40, state="readonly")
        self.window_combo.pack(side="left", padx=5)
        
        # Refresh button
        tk.Button(control_frame, text="🔄", font=("Segoe UI", 10),
                 bg="#404040", fg="white", relief="flat", padx=8,
                 command=self.refresh_windows).pack(side="left", padx=5)
        
        # Interval selection
        tk.Label(control_frame, text="Check Interval:", font=("Segoe UI", 10),
                bg="#2d2d2d", fg="#ffffff").pack(side="left", padx=10)
        
        self.interval_var = tk.IntVar(value=5)
        interval_scale = tk.Scale(control_frame, from_=1, to=30, orient="horizontal",
                                 variable=self.interval_var, bg="#2d2d2d", fg="#ffffff",
                                 highlightthickness=0, length=150)
        interval_scale.pack(side="left", padx=5)
        
        tk.Label(control_frame, text="sec", font=("Segoe UI", 9),
                bg="#2d2d2d", fg="#888888").pack(side="left")
        
        # Auto-update preview checkbox
        self.auto_preview_var = tk.BooleanVar(value=False)
        preview_check = tk.Checkbutton(control_frame, text="Auto-update preview",
                                      variable=self.auto_preview_var,
                                      bg="#2d2d2d", fg="#ffffff",
                                      selectcolor="#404040",
                                      activebackground="#2d2d2d",
                                      activeforeground="#ffffff",
                                      font=("Segoe UI", 9))
        preview_check.pack(side="left", padx=15)
        
        # Start/Stop button
        self.monitor_btn = tk.Button(control_frame, text="▶ Start Monitoring",
                                     font=("Segoe UI", 11, "bold"),
                                     bg="#00aa00", fg="white",
                                     activebackground="#008800",
                                     relief="flat", padx=20, pady=8,
                                     command=self.toggle_monitoring)
        self.monitor_btn.pack(side="right", padx=10)
        
        # Status label
        self.status_label = tk.Label(control_frame, text="⚪ Idle",
                                     font=("Segoe UI", 10),
                                     bg="#2d2d2d", fg="#888888")
        self.status_label.pack(side="right", padx=10)
        
        # Main content area - Analysis results only
        content_frame = tk.Frame(self.root, bg="#2d2d2d", relief="solid", borderwidth=2)
        content_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        tk.Label(content_frame, text="🤖 AI Pattern Analysis", font=("Segoe UI", 12, "bold"),
                bg="#2d2d2d", fg="#ffffff").pack(pady=10)
        
        self.analysis_text = scrolledtext.ScrolledText(
            content_frame,
            font=("Consolas", 10),
            bg="#1e1e1e",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief="flat",
            wrap="word",
            padx=10,
            pady=10
        )
        self.analysis_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Initial message
        self.analysis_text.insert("1.0", "👁️ AI Screen Monitor Ready\n\n")
        self.analysis_text.insert("end", "1. Select a window from the dropdown\n")
        self.analysis_text.insert("end", "2. Choose check interval (1-30 seconds)\n")
        self.analysis_text.insert("end", "3. Click 'Start Monitoring'\n\n")
        self.analysis_text.insert("end", "AI will analyze patterns and predict trends based on candlestick formations.\n")
        self.analysis_text.configure(state="disabled")
    
    def refresh_windows(self):
        """Get list of open windows"""
        try:
            windows = gw.getAllTitles()
            # Filter out empty titles and system windows
            windows = [w for w in windows if w.strip() and w not in ["", "Program Manager"]]
            
            self.window_combo['values'] = windows
            if windows:
                self.window_combo.current(0)
        except Exception as e:
            self.update_status(f"❌ Error getting windows: {str(e)}", "#ff0000")
    
    def toggle_monitoring(self):
        """Start or stop monitoring"""
        if not self.monitoring:
            # Start monitoring
            window_title = self.window_var.get()
            if window_title == "Select window..." or not window_title:
                self.update_status("⚠️ Please select a window first", "#ffaa00")
                return
            
            # Get selected window
            try:
                windows = gw.getWindowsWithTitle(window_title)
                if not windows:
                    self.update_status("❌ Window not found", "#ff0000")
                    return
                
                self.selected_window = windows[0]
                
            except Exception as e:
                self.update_status(f"❌ Error: {str(e)}", "#ff0000")
                return
            
            self.monitoring = True
            self.interval = self.interval_var.get()
            
            # Create preview window
            self.create_preview_window()
            
            # Update UI
            self.monitor_btn.config(text="⏸ Stop Monitoring", bg="#ff4444")
            self.update_status("🟢 Monitoring...", "#00ff00")
            
            # Start monitoring thread
            thread = threading.Thread(target=self.monitor_loop, daemon=True)
            thread.start()
        else:
            # Stop monitoring
            self.monitoring = False
            self.monitor_btn.config(text="▶ Start Monitoring", bg="#00aa00")
            self.update_status("⚪ Stopped", "#888888")
            
            # Close preview window
            if self.preview_window:
                self.preview_window.destroy()
                self.preview_window = None
    
    def capture_window_win32(self, hwnd):
        """Capture window content directly using Win32 API - always captures the actual window"""
        try:
            # Get window dimensions
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            width = right - left
            height = bottom - top
            
            if width <= 0 or height <= 0:
                print(f"Invalid window size: {width}x{height}")
                return None
            
            # Get window device context
            hwnd_dc = win32gui.GetWindowDC(hwnd)
            mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
            save_dc = mfc_dc.CreateCompatibleDC()
            
            # Create bitmap
            bitmap = win32ui.CreateBitmap()
            bitmap.CreateCompatibleBitmap(mfc_dc, width, height)
            save_dc.SelectObject(bitmap)
            
            # Use PrintWindow instead of BitBlt - works better with modern browsers
            # PW_RENDERFULLCONTENT = 0x00000002 forces complete rendering
            import ctypes
            result = ctypes.windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 2)
            
            if not result:
                print("PrintWindow failed, trying BitBlt")
                # Fallback to BitBlt
                result = save_dc.BitBlt((0, 0), (width, height), mfc_dc, (0, 0), win32con.SRCCOPY)
                if not result:
                    print("BitBlt also failed")
                    # Cleanup
                    win32gui.DeleteObject(bitmap.GetHandle())
                    save_dc.DeleteDC()
                    mfc_dc.DeleteDC()
                    win32gui.ReleaseDC(hwnd, hwnd_dc)
                    return None
            
            # Convert to PIL Image
            bmp_info = bitmap.GetInfo()
            bmp_str = bitmap.GetBitmapBits(True)
            img = Image.frombuffer(
                'RGB',
                (bmp_info['bmWidth'], bmp_info['bmHeight']),
                bmp_str, 'raw', 'BGRX', 0, 1
            )
            
            # Cleanup
            win32gui.DeleteObject(bitmap.GetHandle())
            save_dc.DeleteDC()
            mfc_dc.DeleteDC()
            win32gui.ReleaseDC(hwnd, hwnd_dc)
            
            print(f"Successfully captured window: {width}x{height}")
            
            # Debug: Save captured image to verify content
            # img.save("debug_capture.png")
            # print("Saved debug_capture.png")
            
            return img
            
        except Exception as e:
            print(f"Win32 capture error: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def capture_window_region_dxgi(self, hwnd):
        """
        Capture window using DXGI Desktop Duplication API (like AnyDesk)
        This method can capture windows even when obscured/hidden!
        Falls back to Win32 if DXGI is unavailable
        """
        if not self.dxcam_camera:
            print("DXGI not available, falling back to Win32")
            return self.capture_window_win32(hwnd)
        
        try:
            # Get window position and size (refreshed each time)
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            width = right - left
            height = bottom - top
            
            if width <= 0 or height <= 0:
                print(f"Invalid window size: {width}x{height}")
                return None
            
            print(f"Window position: left={left}, top={top}, right={right}, bottom={bottom}")
            
            # Capture the region using DXGI
            # grab() captures the entire screen, then we crop to window region
            frame = self.dxcam_camera.grab()
            
            if frame is None:
                print("DXGI grab returned None, falling back to Win32")
                return self.capture_window_win32(hwnd)
            
            # Convert numpy array to PIL Image
            img = Image.fromarray(frame)
            screen_width, screen_height = img.size
            print(f"Screen captured: {screen_width}x{screen_height}")
            
            # Clip bounds to screen dimensions to prevent errors
            left = max(0, min(left, screen_width - 1))
            top = max(0, min(top, screen_height - 1))
            right = max(left + 1, min(right, screen_width))
            bottom = max(top + 1, min(bottom, screen_height))
            
            # Crop to window region
            img_cropped = img.crop((left, top, right, bottom))
            
            print(f"✓ DXGI captured window: {img_cropped.width}x{img_cropped.height} at ({left},{top})")
            
            return img_cropped
            
        except Exception as e:
            print(f"DXGI capture error: {e}, falling back to Win32")
            import traceback
            traceback.print_exc()
            return self.capture_window_win32(hwnd)
    
    def monitor_loop(self):
        """Main monitoring loop"""
        while self.monitoring:
            try:
                # Get window handle for direct capture
                try:
                    window_title = self.window_var.get()
                    windows = gw.getWindowsWithTitle(window_title)
                    if not windows:
                        self.root.after(0, self.update_status, "⚠️ Window not found", "#ffaa00")
                        time.sleep(self.interval)
                        continue
                    
                    self.selected_window = windows[0]
                    
                    # Get Win32 window handle - try multiple methods
                    hwnd = None
                    if hasattr(self.selected_window, '_hWnd'):
                        hwnd = self.selected_window._hWnd
                    elif hasattr(self.selected_window, 'hWnd'):
                        hwnd = self.selected_window.hWnd
                    else:
                        # Fallback: search for window by exact title
                        hwnd = win32gui.FindWindow(None, window_title)
                    
                    # Refresh window position every time
                    try:
                        # Force refresh the window object to get current position
                        windows = gw.getWindowsWithTitle(window_title)
                        if windows:
                            self.selected_window = windows[0]
                    except:
                        pass
                    
                    print(f"Capturing window: {window_title}, HWND: {hwnd}")
                    print(f"Window position: x={self.selected_window.left}, y={self.selected_window.top}, w={self.selected_window.width}, h={self.selected_window.height}")
                    
                    # Try DXGI capture first (works even when window is obscured!)
                    if hwnd and hwnd != 0:
                        print("Using DXGI capture (works with obscured windows)")
                        screenshot = self.capture_window_region_dxgi(hwnd)
                    else:
                        # Fallback: Bring window to front and use screen capture
                        print("HWND not found, falling back to screen capture")
                        try:
                            self.selected_window.activate()
                            print("✅ Activated target window - bringing to front")
                            time.sleep(0.3)  # Give it time to come to front
                        except Exception as e:
                            print(f"⚠️ Could not activate window: {e}")
                        
                        left, top = self.selected_window.left, self.selected_window.top
                        width, height = self.selected_window.width, self.selected_window.height
                        screenshot = pyautogui.screenshot(region=(left, top, width, height))
                    
                    if screenshot is None:
                        self.root.after(0, self.update_status, "⚠️ Capture failed", "#ffaa00")
                        time.sleep(self.interval)
                        continue
                        
                except Exception as e:
                    self.root.after(0, self.update_status, f"⚠️ Capture error: {str(e)}", "#ffaa00")
                    time.sleep(self.interval)
                    continue
                
                self.last_screenshot = screenshot
                
                # Update preview window only if auto-preview is enabled
                if self.auto_preview_var.get():
                    self.root.after(0, self.update_preview_window, screenshot)
                
                # Analyze with Vision API
                self.root.after(0, self.update_status, "🔵 Analyzing...", "#00ccff")
                self.analyze_screenshot(screenshot)
                
                # Wait for next interval
                self.root.after(0, self.update_status, "🟢 Monitoring...", "#00ff00")
                time.sleep(self.interval)
                
            except Exception as e:
                self.root.after(0, self.update_status, f"❌ Error: {str(e)}", "#ff0000")
                time.sleep(self.interval)
    
    def analyze_screenshot(self, screenshot):
        """Send screenshot to Vision API for analysis"""
        try:
            # Encode to base64
            buffer = io.BytesIO()
            screenshot.save(buffer, format="PNG")
            img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            # Call Vision API with pattern recognition prompt
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": """Analyze this trading chart image. Look for:

1. **Candlestick Patterns**: Identify any recognizable patterns (doji, hammer, engulfing, morning star, etc.)
2. **Trend Direction**: Is it bullish, bearish, or ranging?
3. **Support/Resistance**: Any visible levels?
4. **Volume**: If visible, what's the volume trend?
5. **Prediction**: Based on the patterns, what's the likely next move? (bullish continuation, bearish reversal, consolidation, etc.)

Be specific and concise. Focus on actionable insights."""
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{img_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=600
            )
            
            analysis = response.choices[0].message.content
            timestamp = time.strftime("%H:%M:%S")
            
            # Add to history
            self.analysis_history.append((timestamp, analysis))
            
            # Update UI
            self.root.after(0, self.display_analysis, timestamp, analysis)
            
        except Exception as e:
            self.root.after(0, self.update_status, f"❌ Analysis error: {str(e)}", "#ff0000")
    
    def display_analysis(self, timestamp, analysis):
        """Display analysis in text area"""
        self.analysis_text.configure(state="normal")
        self.analysis_text.insert("1.0", f"\n{'='*60}\n")
        self.analysis_text.insert("1.0", f"\n{analysis}\n")
        self.analysis_text.insert("1.0", f"[{timestamp}] 🤖 AI Analysis:\n")
        self.analysis_text.configure(state="disabled")
    
    def create_preview_window(self):
        """Create popup window for live preview"""
        self.preview_window = tk.Toplevel(self.root)
        self.preview_window.title("📺 Live Screen Capture")
        # Move preview window off-screen to the right (won't appear in captures)
        self.preview_window.geometry("800x600+3000+100")  # Way off to the right
        self.preview_window.configure(bg="#000000")
        # Don't make it topmost - let it stay behind target window
        
        # Canvas for preview
        self.preview_window_canvas = tk.Canvas(self.preview_window, 
                                              bg="#000000", 
                                              highlightthickness=0)
        self.preview_window_canvas.pack(fill="both", expand=True)
        
        # Info label
        info_label = tk.Label(self.preview_window, 
                             text="Live capture updates every interval",
                             font=("Segoe UI", 9),
                             bg="#000000", fg="#888888")
        info_label.pack(side="bottom", pady=5)
        
        # Force window update to ensure canvas size is ready
        self.preview_window.update_idletasks()
    
    def update_preview_window(self, screenshot):
        """Update preview window with new screenshot"""
        if not self.preview_window or not self.preview_window.winfo_exists():
            print("Preview window doesn't exist")
            return
        
        try:
            # Get canvas size
            canvas_width = self.preview_window_canvas.winfo_width()
            canvas_height = self.preview_window_canvas.winfo_height()
            
            print(f"Canvas size: {canvas_width}x{canvas_height}, Screenshot size: {screenshot.size}")
            
            if canvas_width <= 1 or canvas_height <= 1:
                print("Canvas too small")
                return
            
            # Resize to fit canvas while maintaining aspect ratio
            screenshot_copy = screenshot.copy()
            screenshot_copy.thumbnail((canvas_width, canvas_height), Image.Resampling.LANCZOS)
            
            print(f"Thumbnail size: {screenshot_copy.size}")
            
            # Create PhotoImage and keep reference
            self.preview_image = ImageTk.PhotoImage(screenshot_copy)
            
            # Update canvas
            self.preview_window_canvas.delete("all")
            x = canvas_width // 2
            y = canvas_height // 2
            self.preview_window_canvas.create_image(x, y, image=self.preview_image)
            
            print(f"Updated canvas with image at ({x}, {y})")
            self.preview_window_canvas.image = imgtk
            
        except Exception as e:
            pass  # Ignore errors if window is closing
    
    def update_preview(self, screenshot):
        """Update screenshot preview"""
        # Resize to fit canvas
        screenshot = screenshot.copy()
        screenshot.thumbnail((600, 450), Image.Resampling.LANCZOS)
        
        imgtk = ImageTk.PhotoImage(screenshot)
        self.preview_canvas.create_image(300, 225, image=imgtk)
        self.preview_canvas.image = imgtk
    
    def update_status(self, text, color):
        """Update status label"""
        self.status_label.config(text=text, fg=color)
    
    def cleanup(self):
        """Cleanup resources on exit"""
        if self.dxcam_camera:
            try:
                self.dxcam_camera.release()
                print("✓ DXGI camera released")
            except:
                pass

def main():
    root = tk.Tk()
    app = ScreenMonitorApp(root)
    
    # Cleanup on close
    def on_closing():
        app.cleanup()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
