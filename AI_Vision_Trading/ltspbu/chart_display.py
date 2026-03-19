"""
Chart Display Window - Shows real candlestick charts for camera testing
Uses yfinance to download market data and mplfinance to render candlesticks
"""

import yfinance as yf
import mplfinance as mpf
import tkinter as tk
from tkinter import ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import pandas as pd
from datetime import datetime, timedelta
import threading

class ChartDisplayApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chart Display - Point Camera Here")
        self.root.geometry("900x700")
        self.root.configure(bg="#1e1e1e")
        
        # Chart variables
        self.current_symbol = "BTC-USD"
        self.current_interval = "1h"
        self.chart_data = None
        
        # Setup GUI
        self.setup_gui()
        
        # Load initial chart
        self.load_chart()
    
    def setup_gui(self):
        """Create the GUI layout"""
        # Control panel at top
        control_frame = tk.Frame(self.root, bg="#2d2d2d", relief="solid", borderwidth=2)
        control_frame.pack(fill="x", padx=10, pady=10)
        
        # Symbol selection
        tk.Label(control_frame, text="Symbol:", font=("Segoe UI", 10), 
                bg="#2d2d2d", fg="#ffffff").pack(side="left", padx=10)
        
        self.symbol_var = tk.StringVar(value="BTC-USD")
        symbol_combo = ttk.Combobox(control_frame, textvariable=self.symbol_var, 
                                    values=["BTC-USD", "ETH-USD", "AAPL", "TSLA", 
                                           "GOOGL", "MSFT", "SPY", "QQQ"],
                                    width=12, state="readonly")
        symbol_combo.pack(side="left", padx=5)
        
        # Interval selection
        tk.Label(control_frame, text="Interval:", font=("Segoe UI", 10),
                bg="#2d2d2d", fg="#ffffff").pack(side="left", padx=10)
        
        self.interval_var = tk.StringVar(value="1h")
        interval_combo = ttk.Combobox(control_frame, textvariable=self.interval_var,
                                     values=["5m", "15m", "30m", "1h", "1d"],
                                     width=8, state="readonly")
        interval_combo.pack(side="left", padx=5)
        
        # Load button
        self.load_btn = tk.Button(control_frame, text="📊 Load Chart",
                                 font=("Segoe UI", 10, "bold"),
                                 bg="#007acc", fg="white",
                                 activebackground="#005a9e",
                                 relief="flat", padx=15, pady=5,
                                 command=self.load_chart)
        self.load_btn.pack(side="left", padx=10)
        
        # Status label
        self.status_label = tk.Label(control_frame, text="Ready",
                                     font=("Segoe UI", 9),
                                     bg="#2d2d2d", fg="#00ff00")
        self.status_label.pack(side="left", padx=10)
        
        # Instructions
        tk.Label(control_frame, text="👁️ Point camera at this chart →",
                font=("Segoe UI", 10, "bold"),
                bg="#2d2d2d", fg="#ffaa00").pack(side="right", padx=10)
        
        # Chart container
        self.chart_frame = tk.Frame(self.root, bg="#ffffff", relief="solid", borderwidth=2)
        self.chart_frame.pack(fill="both", expand=True, padx=10, pady=10)
    
    def load_chart(self):
        """Load and display chart in background thread"""
        self.status_label.config(text="Loading data...", fg="#ffaa00")
        self.load_btn.config(state="disabled")
        
        thread = threading.Thread(target=self._load_chart_thread)
        thread.daemon = True
        thread.start()
    
    def _load_chart_thread(self):
        """Background thread to download and render chart"""
        try:
            symbol = self.symbol_var.get()
            interval = self.interval_var.get()
            
            # Download data
            if interval == "1d":
                period = "60d"
            else:
                period = "5d"
            
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period, interval=interval)
            
            if df.empty:
                raise Exception("No data available")
            
            # Prepare data for mplfinance
            df.index.name = 'Date'
            
            # Update UI in main thread
            self.root.after(0, self._display_chart, df, symbol, interval)
            
        except Exception as e:
            self.root.after(0, self._show_error, str(e))
    
    def _display_chart(self, df, symbol, interval):
        """Display the chart on canvas"""
        try:
            # Clear previous chart
            for widget in self.chart_frame.winfo_children():
                widget.destroy()
            
            # Create figure
            fig = Figure(figsize=(8, 6), dpi=100, facecolor='white')
            ax = fig.add_subplot(111)
            
            # Plot candlestick chart
            mpf.plot(df, type='candle', ax=ax, style='charles',
                    volume=False, show_nontrading=False)
            
            # Set title
            ax.set_title(f'{symbol} - {interval} Candlesticks', 
                        fontsize=14, fontweight='bold', pad=10)
            
            # Embed in tkinter
            canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            
            # Update status
            self.status_label.config(text=f"✅ Loaded {len(df)} candles", fg="#00ff00")
            self.load_btn.config(state="normal")
            
        except Exception as e:
            self._show_error(str(e))
    
    def _show_error(self, error_msg):
        """Show error message"""
        self.status_label.config(text=f"❌ Error: {error_msg}", fg="#ff0000")
        self.load_btn.config(state="normal")

def main():
    root = tk.Tk()
    app = ChartDisplayApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
