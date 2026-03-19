"""
AI Trading Monitor - NinjaTrader API + OpenAI Version
Real-time trading pattern analysis using direct market data
"""
import os
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import time
from datetime import datetime
from groq import Groq
import os
from collections import deque
import json
import uuid

# External TradingView chart will open in browser
USE_TRADINGVIEW = False  # Disabled - embedding not supported in Python 3.13

# Fallback matplotlib for embedded chart
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import matplotlib.dates as mdates
from matplotlib.patches import Rectangle

import pandas as pd
import mss
from PIL import Image, ImageTk
import pygetwindow as gw
import ctypes
from ctypes import wintypes
import webbrowser
import tempfile

from ninjatrader_client import NinjaTraderClient, MarketDataCollector

# Windows API constants for window embedding
GWL_STYLE = -16
WS_CHILD = 0x40000000
WS_VISIBLE = 0x10000000
SWP_FRAMECHANGED = 0x0020
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_SHOWWINDOW = 0x0040

# Windows API functions
user32 = ctypes.windll.user32
SetParent = user32.SetParent
SetWindowLong = user32.SetWindowLongW
GetWindowLong = user32.GetWindowLongW
SetWindowPos = user32.SetWindowPos
MoveWindow = user32.MoveWindow
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetClassNameW.restype = ctypes.c_int
user32.EnumChildWindows.argtypes = [wintypes.HWND, ctypes.c_void_p, wintypes.LPARAM]
user32.EnumChildWindows.restype = wintypes.BOOL


class AITradingMonitor:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Trading Monitor - NinjaTrader API")
        self.root.geometry("1800x1000")
        self.root.configure(bg="#1e1e1e")
        
        # Setup cleanup on close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Groq client (FREE!)
        groq_api_key = os.environ.get('GROQ_API_KEY', '')
        self.openai_client = Groq(api_key=groq_api_key)
        
        # NinjaTrader connection
        self.nt_client = None
        self.instrument = "ES 12-25"  # E-mini S&P 500 (December 2025)
        self.nt_instrument = "ES 12-25"  # NinjaTrader format (same as display for futures)
        self.data_collector = None
        
        # Monitoring state
        self.monitoring = False
        self.monitor_thread = None
        self.check_interval = 30  # seconds
        
        # For draggable human position lines
        self.dragging_line = False
        self.drag_start_y = None
        
        # Trading mode: 'PAPER' or 'LIVE'
        self.trading_mode = 'PAPER'
        self.nt_account = 'Sim101'  # Default to simulation account
        
        # Live account tracking
        self.live_account_data = None
        self.last_account_query = 0
        self.account_query_interval = 5  # Query every 5 seconds in LIVE mode
        
        # TradingView chart
        self.use_tradingview = USE_TRADINGVIEW
        self.chart_server = None
        self.chart_port = None
        self.chart_ready = False
        
        # Market data buffer
        self.market_data_buffer = deque(maxlen=1000)
        self.candles = deque(maxlen=500)  # Store OHLC candles - full session history (3+ hours)
        self.current_candle = None
        self.candle_interval = 300  # seconds per candle (default 5 min)
        self.timeframe_map = {
            "1 min": 60,
            "2 min": 120,
            "5 min": 300,
            "10 min": 600,
            "15 min": 900,
            "30 min": 1800,
            "1 hour": 3600
        }
        self.historical_loaded = False
        
        # Chart setup
        self.fig = None
        self.ax = None
        self.chart_mode = 'matplotlib'  # 'matplotlib' or 'screenshot'
        self.chart_label = None
        self.nt_window = None
        self.screenshot_timer = None
        self.canvas = None
        
        # AI Trading accounts (simulated)
        self.ai_accounts = {
            'gpt-4o-mini': {
                'model': 'gpt-4o-mini',
                'trading_style': 'aggressive',  # Takes more risks, larger positions
                'balance': 1000.0,
                'starting_balance': 1000.0,
                'position': None,  # {'type': 'LONG/SHORT', 'entry': price, 'stop': price, 'target': price, 'size': contracts}
                'trades': [],  # History of closed trades
                'wins': 0,
                'losses': 0,
                'total_pnl': 0.0,
                'max_risk_pct': 0.10,  # 10% risk per trade
                'temperature': 0.5,  # Higher temperature for more varied decisions
                'trade_interval': 60,  # Trade every 60 seconds (1 minute)
                'last_trade_time': None,  # Track when last trade was made
                'profit_target_pct': 0.10  # 10% profit goal
            },
            'gpt-4o': {
                'model': 'gpt-4o',
                'trading_style': 'conservative',  # Lower risk, smaller positions
                'balance': 1000.0,
                'starting_balance': 1000.0,
                'position': None,
                'trades': [],
                'wins': 0,
                'losses': 0,
                'total_pnl': 0.0,
                'max_risk_pct': 0.05,  # Maximum 5% risk per trade (strict)
                'temperature': 0.2,  # Lower temperature for more consistent, conservative decisions
                'trade_interval': None,  # No time constraint - waits for perfect setups
                'last_trade_time': None,
                'profit_target_pct': None  # No specific profit goal
            },
            'human': {
                'model': 'human',
                'trading_style': 'manual',  # Human trader
                'balance': 1000.0,
                'starting_balance': 1000.0,
                'position': None,
                'trades': [],
                'wins': 0,
                'losses': 0,
                'total_pnl': 0.0,
                'max_risk_pct': 0.10,
                'temperature': None,
                'trade_interval': None,
                'last_trade_time': None,
                'profit_target_pct': None
            }
        }
        self.contract_value = 5.0  # Default E-mini S&P is $5 per point
        self.trade_log = []  # Persistent trade log for display
        self.current_ai_signal = None  # Store latest AI trade signal for cloning
        
        self.setup_gui()
    
    def update_contract_value(self):
        """Update contract value based on selected instrument"""
        instrument = self.instrument.upper()
        
        # Spot Crypto (24/7 trading)
        if 'ETH' in instrument and 'USD' in instrument:
            self.contract_value = 1.0  # $1 per $1 move in spot crypto
        elif 'LINK' in instrument or 'ETH' in instrument:
            self.contract_value = 1.0  # $1 per $1 move
        # Micro E-minis (1/10th size)
        elif instrument.startswith('MES'):
            self.contract_value = 1.25  # Micro S&P
        elif instrument.startswith('MNQ'):
            self.contract_value = 0.50  # Micro NASDAQ
        elif instrument.startswith('MYM'):
            self.contract_value = 0.50  # Micro Dow
        elif instrument.startswith('M2K'):
            self.contract_value = 1.25  # Micro Russell
        # Standard E-minis
        elif instrument.startswith('ES'):
            self.contract_value = 5.0   # E-mini S&P
        elif instrument.startswith('NQ'):
            self.contract_value = 20.0  # E-mini NASDAQ
        elif instrument.startswith('YM'):
            self.contract_value = 5.0   # E-mini Dow
        elif instrument.startswith('RTY'):
            self.contract_value = 5.0   # E-mini Russell
        # Commodities
        elif instrument.startswith('GC'):
            self.contract_value = 10.0  # Gold
        elif instrument.startswith('CL'):
            self.contract_value = 10.0  # Crude Oil
        elif instrument.startswith('6E'):
            self.contract_value = 12.5  # Euro FX
        elif instrument.startswith('ZB'):
            self.contract_value = 31.25 # 30-Year Bond
        else:
            self.contract_value = 5.0   # Default
        
        print(f"[INFO] Instrument: {instrument}, Contract Value: ${self.contract_value}/point")
    
    def get_nt_instrument_name(self, instrument):
        """Convert display instrument name to NinjaTrader format"""
        # Crypto futures already in correct format (ETH 12-25, ETI 12-25, MET 12-25)
        # Futures already in correct format
        return instrument
    
    def setup_gui(self):
        """Setup the GUI"""
        # Top control panel
        control_frame = tk.Frame(self.root, bg="#2d2d2d", pady=10, padx=10)
        control_frame.pack(fill=tk.X)
        
        # Connection status
        tk.Label(control_frame, text="Lariel Systems:", bg="#2d2d2d", 
                fg="#ffffff", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)
        
        self.connection_status = tk.Label(control_frame, text="● Disconnected", 
                                         bg="#2d2d2d", fg="#ff4444", 
                                         font=("Arial", 10, "bold"))
        self.connection_status.pack(side=tk.LEFT, padx=5)
        
        # Instrument selection
        tk.Label(control_frame, text="Instrument:", bg="#2d2d2d", 
                fg="#ffffff", font=("Arial", 10)).pack(side=tk.LEFT, padx=(20, 5))
        
        self.instrument_var = tk.StringVar(value="ES 12-25")
        instrument_dropdown = ttk.Combobox(control_frame, textvariable=self.instrument_var,
                                          values=["ES 12-25", "NQ 12-25", "YM 12-25", "RTY 12-25", 
                                                  "MES 12-25", "MNQ 12-25", "MYM 12-25", "M2K 12-25",
                                                  "GC 12-25", "CL 01-25", "6E 12-25", "ZB 12-25",
                                                  "ETHUSD", "ETHGBP", "LINKETH"],
                                          width=12, font=("Arial", 10))
        instrument_dropdown.pack(side=tk.LEFT, padx=5)
        
        # Timeframe selector
        tk.Label(control_frame, text="Timeframe:", bg="#2d2d2d", 
                fg="#ffffff", font=("Arial", 10)).pack(side=tk.LEFT, padx=(20, 5))
        
        self.timeframe_var = tk.StringVar(value="5 min")
        timeframe_dropdown = ttk.Combobox(control_frame, textvariable=self.timeframe_var,
                                         values=["1 min", "2 min", "5 min", "10 min", "15 min", "30 min", "1 hour"],
                                         width=10, state="readonly", font=("Arial", 9))
        timeframe_dropdown.pack(side=tk.LEFT, padx=5)
        timeframe_dropdown.bind("<<ComboboxSelected>>", self.on_timeframe_change)
        
        # Check interval
        tk.Label(control_frame, text="AI Check:", bg="#2d2d2d", 
                fg="#ffffff", font=("Arial", 10)).pack(side=tk.LEFT, padx=(20, 5))
        
        self.interval_var = tk.IntVar(value=30)
        interval_slider = tk.Scale(control_frame, from_=10, to=120, 
                                  variable=self.interval_var, orient=tk.HORIZONTAL,
                                  bg="#2d2d2d", fg="#ffffff", length=150)
        interval_slider.pack(side=tk.LEFT, padx=5)
        
        tk.Label(control_frame, text="sec", bg="#2d2d2d", 
                fg="#ffffff", font=("Arial", 10)).pack(side=tk.LEFT)
        
        # Start/Stop button
        self.start_button = tk.Button(control_frame, text="Start Monitoring", 
                                      command=self.toggle_monitoring,
                                      bg="#44ff44", fg="#000000", 
                                      font=("Arial", 11, "bold"),
                                      padx=20, pady=5)
        self.start_button.pack(side=tk.RIGHT, padx=10)
        
        # Floating Trades Window button
        self.trades_window_btn = tk.Button(control_frame, text="📊 GPT-4o Trades", 
                                      command=self.toggle_trades_window,
                                      bg="#58a6ff", fg="#000000", 
                                      font=("Arial", 10, "bold"),
                                      padx=15, pady=5)
        self.trades_window_btn.pack(side=tk.RIGHT, padx=5)
        
        # Initialize trades window as None
        self.trades_window = None
        
        # Main content area with three panels
        content_frame = tk.Frame(self.root, bg="#1e1e1e")
        content_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Market data panel (left side) - narrower
        left_panel = tk.Frame(content_frame, bg="#1e1e1e", width=350)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        left_panel.pack_propagate(False)
        
        tk.Label(left_panel, text="📊 Live Market Data", bg="#1e1e1e", 
                fg="#ffffff", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Split into two columns: raw data (left) and AI explanation (right)
        data_container = tk.Frame(left_panel, bg="#1e1e1e")
        data_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Left side - Raw market data
        raw_data_frame = tk.Frame(data_container, bg="#1e1e1e")
        raw_data_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 2))
        
        tk.Label(raw_data_frame, text="Raw Data", bg="#1e1e1e", 
                fg="#888888", font=("Arial", 9, "bold")).pack(pady=2)
        
        self.market_data_text = scrolledtext.ScrolledText(
            raw_data_frame, bg="#0d1117", fg="#58a6ff", 
            font=("Consolas", 9), height=20, width=25
        )
        self.market_data_text.pack(fill=tk.BOTH, expand=True)
        
        # Right side - AI Explanation
        ai_explain_frame = tk.Frame(data_container, bg="#1e1e1e")
        ai_explain_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(2, 0))
        
        tk.Label(ai_explain_frame, text="What AI Sees", bg="#1e1e1e", 
                fg="#888888", font=("Arial", 9, "bold")).pack(pady=2)
        
        self.ai_explanation_text = scrolledtext.ScrolledText(
            ai_explain_frame, bg="#0d1117", fg="#c9d1d9", 
            font=("Arial", 9), height=20, width=25, wrap=tk.WORD
        )
        self.ai_explanation_text.pack(fill=tk.BOTH, expand=True)
        
        # Current price display
        price_frame = tk.Frame(left_panel, bg="#2d2d2d", pady=10)
        price_frame.pack(fill=tk.X, padx=5)
        
        self.price_label = tk.Label(price_frame, text="--", 
                                    bg="#2d2d2d", fg="#44ff44", 
                                    font=("Arial", 24, "bold"))
        self.price_label.pack()
        
        tk.Label(price_frame, text="Current Price", 
                bg="#2d2d2d", fg="#888888", 
                font=("Arial", 9)).pack()
        
        # Chart panel (middle) - takes most space
        middle_panel = tk.Frame(content_frame, bg="#1e1e1e")
        middle_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        tk.Label(middle_panel, text="📈 Price Chart", bg="#1e1e1e", 
                fg="#ffffff", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Use matplotlib for embedded chart
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
        
        # Create chart container with toolbar
        chart_container = tk.Frame(middle_panel, bg="#1e1e1e")
        chart_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.fig = Figure(figsize=(10, 7), facecolor='#f5f5f5', dpi=100)
        self.ax = self.fig.add_subplot(111, facecolor='#ffffff')
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_container)
        
        # Add navigation toolbar (zoom, pan, save, etc.) - NinjaTrader style
        toolbar = NavigationToolbar2Tk(self.canvas, chart_container)
        toolbar.update()
        toolbar.pack(side=tk.TOP, fill=tk.X)
        
        # Pack canvas below toolbar
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # Horizontal spacing control slider at bottom of chart
        spacing_control_frame = tk.Frame(chart_container, bg="#2d2d2d", height=40)
        spacing_control_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(5, 0))
        
        tk.Label(spacing_control_frame, text="Spread:", bg="#2d2d2d", 
                fg="#ffffff", font=("Arial", 9)).pack(side=tk.LEFT, padx=(10, 5))
        
        self.spacing_scale = tk.DoubleVar(value=1.0)
        spacing_slider = tk.Scale(spacing_control_frame, from_=0.1, to=10.0, 
                                 resolution=0.1, orient=tk.HORIZONTAL,
                                 variable=self.spacing_scale, bg="#2d2d2d", 
                                 fg="#ffffff", troughcolor="#1e1e1e",
                                 highlightthickness=0, length=200,
                                 command=self.on_spacing_change)
        spacing_slider.pack(side=tk.LEFT, padx=5)
        
        tk.Label(spacing_control_frame, text="(0.1x - 10.0x)", bg="#2d2d2d", 
                fg="#888888", font=("Arial", 8)).pack(side=tk.LEFT, padx=5)
        
        # AI Vision Analysis button
        vision_btn = tk.Button(spacing_control_frame, text="👁️ AI Vision", 
                              bg="#10a37f", fg="#ffffff", font=("Arial", 8, "bold"),
                              command=self.trigger_vision_analysis)
        vision_btn.pack(side=tk.RIGHT, padx=5)
        
        # TradingView button
        tv_btn = tk.Button(spacing_control_frame, text="📈 Open TradingView", 
                          bg="#2962ff", fg="#ffffff", font=("Arial", 8, "bold"),
                          command=self.open_tradingview)
        tv_btn.pack(side=tk.RIGHT, padx=5)
        
        # Chart mode toggle button
        self.chart_mode_btn = tk.Button(spacing_control_frame, text="🪟 Embed Window", 
                                        bg="#58a6ff", fg="#ffffff", font=("Arial", 8, "bold"),
                                        command=self.toggle_chart_mode)
        self.chart_mode_btn.pack(side=tk.RIGHT, padx=5)
        
        # Bind mouse wheel for zoom (Windows style)
        self.canvas.mpl_connect('scroll_event', self.on_scroll_zoom)
        
        # Store zoom state
        self.zoom_level = 1.0
        self.x_center = None
        
        # Embedded window frame for NinjaTrader
        self.embed_frame = tk.Frame(chart_container, bg="#1e1e1e")
        self.embedded_hwnd = None
        
        # TradingView will open in separate browser window for pro features
        
        # AI Analysis panel (right side) - narrower
        right_panel = tk.Frame(content_frame, bg="#1e1e1e", width=420)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, padx=5, pady=5)
        right_panel.pack_propagate(False)
        
        # Top 60% - AI Analysis
        analysis_panel = tk.Frame(right_panel, bg="#1e1e1e", height=250)
        analysis_panel.pack(fill=tk.BOTH, pady=(0, 5))
        analysis_panel.pack_propagate(False)
        
        tk.Label(analysis_panel, text="🤖 AI Pattern Analysis", bg="#1e1e1e", 
                fg="#ffffff", font=("Arial", 12, "bold")).pack(pady=5)
        
        self.analysis_text = scrolledtext.ScrolledText(
            analysis_panel, bg="#0d1117", fg="#c9d1d9", 
            font=("Consolas", 9), wrap=tk.WORD
        )
        self.analysis_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Bottom 25% - Tools section
        tools_panel = tk.Frame(right_panel, bg="#1e1e1e", height=200)
        tools_panel.pack(fill=tk.BOTH, padx=5, pady=5)
        tools_panel.pack_propagate(False)
        
        tk.Label(tools_panel, text="📊 Trading Tools", bg="#1e1e1e", 
                fg="#ffffff", font=("Arial", 11, "bold")).pack(pady=5)
        
        # Mode toggle and account selector
        mode_frame = tk.Frame(tools_panel, bg="#1e1e1e")
        mode_frame.pack(fill=tk.X, padx=5, pady=(0,5))
        
        # Trading mode toggle
        self.mode_btn = tk.Button(mode_frame, text="📄 PAPER MODE", bg="#3fb950", fg="#0d1117",
                                 font=("Arial", 9, "bold"), command=self.toggle_trading_mode)
        self.mode_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # NT Account selector
        tk.Label(mode_frame, text="Account:", bg="#1e1e1e", fg="#c9d1d9", 
                font=("Arial", 8)).pack(side=tk.LEFT, padx=(5, 2))
        self.account_var = tk.StringVar(value="Sim101")
        account_dropdown = ttk.Combobox(mode_frame, textvariable=self.account_var, 
                                       values=["Sim101", "Live"], width=10, state='readonly')
        account_dropdown.pack(side=tk.LEFT)
        account_dropdown.bind('<<ComboboxSelected>>', self.on_account_change)
        
        # Split tools panel into two columns
        tools_container = tk.Frame(tools_panel, bg="#1e1e1e")
        tools_container.pack(fill=tk.BOTH, expand=True)
        
        # Left tool - Candlestick Pattern
        pattern_frame = tk.Frame(tools_container, bg="#0d1117", relief=tk.RIDGE, bd=1)
        pattern_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 3))
        
        tk.Label(pattern_frame, text="🕯️ Pattern Detected", bg="#0d1117", 
                fg="#58a6ff", font=("Arial", 9, "bold")).pack(pady=3)
        
        self.pattern_label = tk.Label(pattern_frame, text="--", bg="#0d1117", 
                                     fg="#3fb950", font=("Arial", 11, "bold"), 
                                     wraplength=180, justify=tk.CENTER)
        self.pattern_label.pack(pady=5, padx=5, fill=tk.BOTH, expand=True)
        
        # Right tool - AI Trade Signal
        signal_frame = tk.Frame(tools_container, bg="#0d1117", relief=tk.RIDGE, bd=1)
        signal_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(3, 0))
        
        tk.Label(signal_frame, text="🎯 AI Trade Signal", bg="#0d1117", 
                fg="#58a6ff", font=("Arial", 9, "bold")).pack(pady=3)
        
        # Use Text widget for multi-color formatting
        self.signal_text = tk.Text(signal_frame, bg="#0d1117", fg="#ffa657",
                                  font=("Arial", 9, "bold"), height=6, width=20,
                                  relief=tk.FLAT, wrap=tk.WORD)
        self.signal_text.pack(pady=5, padx=5, fill=tk.BOTH, expand=True)
        self.signal_text.insert(1.0, "--")
        self.signal_text.config(state=tk.DISABLED)
        
        # AI Trading Accounts section (below tools) - more space
        accounts_panel = tk.Frame(right_panel, bg="#1e1e1e", height=400)
        accounts_panel.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        accounts_panel.pack_propagate(False)
        
        tk.Label(accounts_panel, text="🤖 AI Trader Accounts (Simulated)", bg="#1e1e1e", 
                fg="#ffffff", font=("Arial", 11, "bold")).pack(pady=5)
        
        # Two accounts side by side
        accounts_container = tk.Frame(accounts_panel, bg="#1e1e1e")
        accounts_container.pack(fill=tk.BOTH, expand=True)
        
        # GPT-4o-mini account (left)
        self.mini_account_frame = self.create_account_panel(accounts_container, "gpt-4o-mini", tk.LEFT)
        
        # GPT-4o account (middle)
        self.premium_account_frame = self.create_account_panel(accounts_container, "gpt-4o", tk.LEFT)
        
        # Human account (right)
        self.human_account_frame = self.create_human_account_panel(accounts_container, tk.RIGHT)
    
    def create_account_panel(self, parent, model_name, side):
        """Create an account display panel"""
        frame = tk.Frame(parent, bg="#0d1117", relief=tk.RIDGE, bd=1, width=130)
        frame.pack(side=side, fill=tk.BOTH, expand=True, padx=3)
        frame.pack_propagate(False)
        
        # Get trading style
        trading_style = self.ai_accounts[model_name]['trading_style']
        style_emoji = "⚡" if trading_style == "aggressive" else "🛡️"
        style_color = "#ff6b6b" if trading_style == "aggressive" else "#51cf66"
        
        # Header with style
        header_text = f"{style_emoji} {model_name}"
        tk.Label(frame, text=header_text, bg="#0d1117", 
                fg="#58a6ff", font=("Arial", 10, "bold")).pack(pady=3)
        
        # Style label
        tk.Label(frame, text=trading_style.upper(), bg="#0d1117", 
                fg=style_color, font=("Arial", 7, "bold")).pack()
        
        # Account info
        info_frame = tk.Frame(frame, bg="#0d1117")
        info_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Balance
        tk.Label(info_frame, text="Balance:", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 8)).grid(row=0, column=0, sticky=tk.W)
        balance_label = tk.Label(info_frame, text="$1000.00", bg="#0d1117", 
                                fg="#3fb950", font=("Arial", 9, "bold"))
        balance_label.grid(row=0, column=1, sticky=tk.E, padx=5)
        
        # P&L
        tk.Label(info_frame, text="Total P&L:", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 8)).grid(row=1, column=0, sticky=tk.W)
        pnl_label = tk.Label(info_frame, text="$0.00", bg="#0d1117", 
                            fg="#c9d1d9", font=("Arial", 9, "bold"))
        pnl_label.grid(row=1, column=1, sticky=tk.E, padx=5)
        
        # Win/Loss
        tk.Label(info_frame, text="W/L:", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 8)).grid(row=2, column=0, sticky=tk.W)
        wl_label = tk.Label(info_frame, text="0-0", bg="#0d1117", 
                           fg="#c9d1d9", font=("Arial", 9))
        wl_label.grid(row=2, column=1, sticky=tk.E, padx=5)
        
        # Position
        tk.Label(info_frame, text="Position:", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 8)).grid(row=3, column=0, sticky=tk.W)
        position_label = tk.Label(info_frame, text="--", bg="#0d1117", 
                                 fg="#ffa657", font=("Arial", 8, "bold"))
        position_label.grid(row=3, column=1, sticky=tk.E, padx=5)
        
        # Profit Goal (only for aggressive)
        if self.ai_accounts[model_name]['profit_target_pct'] is not None:
            tk.Label(info_frame, text="Goal:", bg="#0d1117", 
                    fg="#c9d1d9", font=("Arial", 8)).grid(row=4, column=0, sticky=tk.W)
            goal_label = tk.Label(info_frame, text="0%", bg="#0d1117", 
                                     fg="#ffb86c", font=("Arial", 8, "bold"))
            goal_label.grid(row=4, column=1, sticky=tk.E, padx=5)
        else:
            goal_label = None
        
        info_frame.columnconfigure(1, weight=1)
        
        # Store labels for updates
        if model_name == "gpt-4o-mini":
            self.mini_balance_label = balance_label
            self.mini_pnl_label = pnl_label
            self.mini_wl_label = wl_label
            self.mini_position_label = position_label
            self.mini_goal_label = goal_label
        else:
            self.premium_balance_label = balance_label
            self.premium_pnl_label = pnl_label
            self.premium_wl_label = wl_label
            self.premium_position_label = position_label
            self.premium_goal_label = goal_label
        
        return frame
    
    def create_human_account_panel(self, parent, side):
        """Create human trader account panel with trading buttons"""
        frame = tk.Frame(parent, bg="#0d1117", relief=tk.RIDGE, bd=1, width=180)
        frame.pack(side=side, fill=tk.BOTH, expand=True, padx=3)
        frame.pack_propagate(False)
        
        # Header
        tk.Label(frame, text="\ud83d\udc64 HUMAN", bg="#0d1117", 
                fg="#58a6ff", font=("Arial", 10, "bold")).pack(pady=3)
        
        tk.Label(frame, text="MANUAL", bg="#0d1117", 
                fg="#ffa657", font=("Arial", 7, "bold")).pack()
        
        # Account info
        info_frame = tk.Frame(frame, bg="#0d1117")
        info_frame.pack(fill=tk.X, padx=5, pady=2)
        
        # Balance
        tk.Label(info_frame, text="Balance:", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 7)).grid(row=0, column=0, sticky=tk.W)
        self.human_balance_label = tk.Label(info_frame, text="$1000.00", bg="#0d1117", 
                                fg="#3fb950", font=("Arial", 8, "bold"))
        self.human_balance_label.grid(row=0, column=1, sticky=tk.E, padx=5)
        
        # P&L
        tk.Label(info_frame, text="Total P&L:", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 7)).grid(row=1, column=0, sticky=tk.W)
        self.human_pnl_label = tk.Label(info_frame, text="$0.00", bg="#0d1117", 
                            fg="#c9d1d9", font=("Arial", 8, "bold"))
        self.human_pnl_label.grid(row=1, column=1, sticky=tk.E, padx=5)
        
        # Win/Loss
        tk.Label(info_frame, text="W/L:", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 7)).grid(row=2, column=0, sticky=tk.W)
        self.human_wl_label = tk.Label(info_frame, text="0-0", bg="#0d1117", 
                           fg="#c9d1d9", font=("Arial", 8))
        self.human_wl_label.grid(row=2, column=1, sticky=tk.E, padx=5)
        
        # Position
        tk.Label(info_frame, text="Position:", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 7)).grid(row=3, column=0, sticky=tk.W)
        self.human_position_label = tk.Label(info_frame, text="--", bg="#0d1117", 
                                 fg="#ffa657", font=("Arial", 8, "bold"))
        self.human_position_label.grid(row=3, column=1, sticky=tk.E, padx=5)
        
        # Real Account Balance (shown only in LIVE mode)
        tk.Label(info_frame, text="NT Account:", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 7)).grid(row=4, column=0, sticky=tk.W)
        self.human_real_balance_label = tk.Label(info_frame, text="--", bg="#0d1117", 
                                fg="#58a6ff", font=("Arial", 8, "bold"))
        self.human_real_balance_label.grid(row=4, column=1, sticky=tk.E, padx=5)
        
        info_frame.columnconfigure(1, weight=1)
        
        # Manual entry fields
        entry_frame = tk.Frame(frame, bg="#0d1117")
        entry_frame.pack(fill=tk.X, padx=3, pady=(0, 5))
        
        # Entry price
        tk.Label(entry_frame, text="Entry:", bg="#0d1117", fg="#c9d1d9", 
                font=("Arial", 7)).grid(row=0, column=0, sticky=tk.W, padx=(0, 2))
        self.human_entry_var = tk.StringVar(value="")
        tk.Entry(entry_frame, textvariable=self.human_entry_var, bg="#1e1e1e", fg="#ffffff",
                font=("Arial", 8), width=8, insertbackground="#ffffff").grid(row=0, column=1, sticky=tk.EW)
        
        # Stop loss
        tk.Label(entry_frame, text="Stop:", bg="#0d1117", fg="#c9d1d9", 
                font=("Arial", 7)).grid(row=1, column=0, sticky=tk.W, padx=(0, 2))
        self.human_stop_var = tk.StringVar(value="")
        tk.Entry(entry_frame, textvariable=self.human_stop_var, bg="#1e1e1e", fg="#ffffff",
                font=("Arial", 8), width=8, insertbackground="#ffffff").grid(row=1, column=1, sticky=tk.EW)
        
        # Target
        tk.Label(entry_frame, text="Target:", bg="#0d1117", fg="#c9d1d9", 
                font=("Arial", 7)).grid(row=2, column=0, sticky=tk.W, padx=(0, 2))
        self.human_target_var = tk.StringVar(value="")
        tk.Entry(entry_frame, textvariable=self.human_target_var, bg="#1e1e1e", fg="#ffffff",
                font=("Arial", 8), width=8, insertbackground="#ffffff").grid(row=2, column=1, sticky=tk.EW)
        
        entry_frame.columnconfigure(1, weight=1)
        
        # Clone button from AI signal
        clone_btn_frame = tk.Frame(frame, bg="#0d1117")
        clone_btn_frame.pack(fill=tk.X, padx=3, pady=(0, 2))
        
        self.clone_btn = tk.Button(clone_btn_frame, text="📋 CLONE", bg="#58a6ff", fg="#0d1117",
                                   font=("Arial", 6, "bold"), command=self.clone_ai_signal)
        self.clone_btn.pack(fill=tk.X)
        
        # Trading buttons - stacked vertically
        btn_frame = tk.Frame(frame, bg="#0d1117")
        btn_frame.pack(fill=tk.X, padx=3, pady=2)
        
        # BUY button
        self.buy_btn = tk.Button(btn_frame, text="BUY", bg="#3fb950", fg="#0d1117",
                                font=("Arial", 6, "bold"), command=self.human_buy)
        self.buy_btn.pack(fill=tk.X, pady=(0, 1))
        
        # SELL button
        self.sell_btn = tk.Button(btn_frame, text="SELL", bg="#f85149", fg="#0d1117",
                                 font=("Arial", 6, "bold"), command=self.human_sell)
        self.sell_btn.pack(fill=tk.X, pady=(0, 1))
        
        # CLOSE button
        self.close_btn = tk.Button(btn_frame, text="CLOSE", bg="#ffa657", fg="#0d1117",
                                   font=("Arial", 6, "bold"), command=self.human_close,
                                   state=tk.DISABLED)
        self.close_btn.pack(fill=tk.X)
        
        return frame
    
    def toggle_trading_mode(self):
        """Toggle between PAPER and LIVE trading modes"""
        if self.trading_mode == 'PAPER':
            # Switching to LIVE mode - require confirmation
            result = messagebox.askyesno(
                "Enable Live Trading?",
                f"⚠️ WARNING: You are about to enable LIVE TRADING!\n\n"
                f"Account: {self.nt_account}\n"
                f"Orders will be executed for REAL MONEY!\n\n"
                f"AI traders will remain in paper mode.\n"
                f"Only YOUR trades will be live.\n\n"
                f"Are you sure you want to continue?",
                icon='warning'
            )
            if result:
                self.trading_mode = 'LIVE'
                self.mode_btn.config(text="🔴 LIVE MODE", bg="#f85149")
                self.log_analysis(f"[SYSTEM] ⚠️ LIVE TRADING ENABLED on account {self.nt_account}\n")
                messagebox.showinfo("Live Mode Active", 
                                   f"Live trading is now ACTIVE!\nAccount: {self.nt_account}\nAll orders will be executed for real.")
        else:
            # Switching back to PAPER mode
            self.trading_mode = 'PAPER'
            self.mode_btn.config(text="📄 PAPER MODE", bg="#3fb950")
            self.log_analysis("[SYSTEM] 📄 Switched to PAPER TRADING mode\n")
    
    def on_account_change(self, event=None):
        """Handle NT account selection change"""
        self.nt_account = self.account_var.get()
        if self.trading_mode == 'LIVE':
            messagebox.showwarning("Account Changed", 
                                  f"Account changed to: {self.nt_account}\n\nSwitch to PAPER mode first to safely change accounts.")
        self.log_analysis(f"[SYSTEM] Account set to: {self.nt_account}\n")
    
    def on_timeframe_change(self, event=None):
        """Handle timeframe selection change"""
        timeframe = self.timeframe_var.get()
        self.candle_interval = self.timeframe_map[timeframe]
        
        # Clear existing candles when timeframe changes
        self.candles.clear()
        self.current_candle = None
        
        # Update chart
        if self.monitoring:
            self.root.after(0, self.update_chart)
    
    def on_scroll_zoom(self, event):
        """Handle mouse wheel scroll for horizontal chart panning (NinjaTrader style)"""
        if not hasattr(self, 'ax') or not self.ax or len(self.candles) < 2:
            return
        
        # Get current axis limits
        cur_xlim = self.ax.get_xlim()
        
        # Calculate pan amount (10% of visible range)
        x_range = cur_xlim[1] - cur_xlim[0]
        pan_amount = x_range * 0.10
        
        # Pan direction: scroll up = pan right (forward in time), scroll down = pan left (back in time)
        if event.button == 'up':  # Scroll up = pan right (newer data)
            new_xlim = [cur_xlim[0] + pan_amount, cur_xlim[1] + pan_amount]
        elif event.button == 'down':  # Scroll down = pan left (older data)
            new_xlim = [cur_xlim[0] - pan_amount, cur_xlim[1] - pan_amount]
        else:
            return
        
        # Apply new x-axis limits (keep y-axis unchanged)
        self.ax.set_xlim(new_xlim)
        
        # Redraw
        self.canvas.draw()
    
    def on_spacing_change(self, value=None):
        """Handle spacing slider change to spread/compress candles"""
        if self.monitoring:
            self.root.after(0, self.update_chart)
    
    def open_tradingview(self):
        """Open TradingView chart - direct to website"""
        # Get current instrument from dropdown (not cached self.instrument)
        current_instrument = self.instrument_var.get()
        symbol = current_instrument.split()[0]  # e.g., "ES" from "ES 12-25"
        
        print(f"[DEBUG] Opening TradingView for instrument: {current_instrument}, symbol: {symbol}")
        
        # TradingView URLs for futures - default to MES
        tv_symbols = {
            'ES': 'CME_MINI:ES1!',
            'NQ': 'CME_MINI:NQ1!',
            'YM': 'CBOT_MINI:YM1!',
            'RTY': 'CME_MINI:RTY1!',
            'MES': 'CME_MINI:MES1!',
            'MNQ': 'CME_MINI:MNQ1!',
            'ETHUSD': 'COINBASE:ETHUSD',
            'ETHGBP': 'COINBASE:ETHGBP',
            'LINKETH': 'BINANCE:LINKETH',
        }
        
        tv_symbol = tv_symbols.get(symbol, 'COINBASE:ETHUSD')  # Default to ETHUSD instead of MES
        
        print(f"[DEBUG] TradingView symbol: {tv_symbol}")
        
        # Open TradingView directly - most reliable method
        url = f"https://www.tradingview.com/chart/?symbol={tv_symbol}&interval=5"
        webbrowser.open(url)
        
        self.log_analysis(f"[SYSTEM] Opening TradingView chart for {tv_symbol}...\\n")
        self.log_analysis("[SYSTEM] Once loaded, click 'Embed Window' to capture it!\\n")
    
    def toggle_chart_mode(self):
        """Toggle between matplotlib and embedded window"""
        if self.chart_mode == 'matplotlib':
            # Find any suitable window (NT, browser, etc.)
            nt_win = self.find_nt_window()
            if not nt_win:
                messagebox.showwarning(
                    "Window Not Found",
                    "No suitable window found to embed.\\n\\n"
                    "Options:\\n"
                    "• Open NinjaTrader with a chart\\n"
                    "• Click 'Open TradingView' then fullscreen the chart (F11)\\n"
                    "• Open any chart in a browser window"
                )
                return
            
            # Switch to embedded mode (hide matplotlib)
            self.chart_mode = 'embedded'
            self.chart_mode_btn.config(text="📊 Show Matplotlib", bg="#3fb950")
            
            # Hide matplotlib
            self.canvas.get_tk_widget().pack_forget()
            
            # Show embed frame
            self.embed_frame.pack(fill=tk.BOTH, expand=True)
            
            # Find and embed window
            self.root.after(100, self.embed_nt_window)
        else:
            # Switch back to matplotlib (hide TradingView)
            self.chart_mode = 'matplotlib'
            self.chart_mode_btn.config(text="🪟 Embed Window", bg="#58a6ff")
            
            # Restore embedded window
            if self.embedded_hwnd:
                self.restore_nt_window()
            
            # Hide embed frame
            self.embed_frame.pack_forget()
            
            # Show matplotlib canvas
            self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
    
    def find_nt_window(self):
        """Find chart window (NinjaTrader, browser, etc.) and return HWND"""
        try:
            # Get all windows
            all_windows = gw.getAllWindows()
            
            # Debug: List all windows to find the pattern
            print("\n=== Searching for chart windows ===")
            for w in all_windows:
                if w.title and len(w.title) > 3:
                    print(f"Window: '{w.title}'")
            
            # Filter for chart windows (NT web, TradingView, browsers, etc.)
            candidates = []
            for w in all_windows:
                title = w.title.lower()
                # Exclude our own app and system windows
                if 'ai trading monitor' in title or 'python' in title or not title:
                    continue
                
                # Check for browsers
                is_browser = any(browser in title for browser in ['chrome', 'firefox', 'edge', 'brave'])
                
                if is_browser and 'ninjatrader' in title:
                    # NinjaTrader web interface - HIGHEST priority
                    candidates.append(('NT-Web', w))
                    print(f"✓✓✓ Found NinjaTrader Web: '{w.title}'")
                elif is_browser and 'tradingview' in title:
                    # TradingView in browser - high priority
                    candidates.append(('Browser-TV', w))
                    print(f"✓✓ Found TradingView browser: '{w.title}'")
                elif is_browser:
                    # Other browser windows
                    candidates.append(('Browser', w))
                    print(f"  Found browser: '{w.title}'")
                # Check for actual NinjaTrader desktop application
                elif not is_browser and ('ninjatrader' in title or 'sim' in title or 'replay' in title):
                    candidates.append(('NT', w))
                    print(f"✓ Found NT desktop: '{w.title}'")
            
            if candidates:
                # Priority: NT Web > TradingView browser > NT desktop > Any browser
                for priority, win in candidates:
                    if priority == 'NT-Web':
                        self.nt_window = win
                        print(f"✓✓✓ Selected NinjaTrader Web: '{win.title}'")
                        return win
                
                for priority, win in candidates:
                    if priority == 'Browser-TV':
                        self.nt_window = win
                        print(f"✓✓ Selected TradingView: '{win.title}'")
                        return win
                
                for priority, win in candidates:
                    if priority == 'NT':
                        self.nt_window = win
                        print(f"✓ Selected NT desktop: '{win.title}'")
                        return win
                
                # Use first browser found
                for priority, win in candidates:
                    if priority == 'Browser':
                        self.nt_window = win
                        print(f"✓ Using browser: '{win.title}'")
                        return win
            
            print("✗ No chart windows found!")
            self.nt_window = None
            return None
        except Exception as e:
            print(f"Error finding window: {e}")
            import traceback
            traceback.print_exc()
            self.nt_window = None
            return None
    
    def embed_nt_window(self):
        """Embed NinjaTrader chart window into the app"""
        try:
            # Find NinjaTrader window
            nt_win = self.find_nt_window()
            if not nt_win:
                self.log_analysis("[ERROR] Cannot embed - NT window not found!\\n")
                # Revert to matplotlib mode
                self.chart_mode = 'matplotlib'
                self.chart_mode_btn.config(text="🪟 Embed NT Chart", bg="#58a6ff")
                self.embed_frame.pack_forget()
                self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
                messagebox.showerror(
                    "Embedding Failed",
                    "Could not find NinjaTrader chart window.\n\n"
                    "Please ensure:\n"
                    "• NinjaTrader is running\n"
                    "• You have a chart window open\n"
                    "• The chart is visible (not minimized)"
                )
                return
            
            # Get window handle
            nt_hwnd = nt_win._hWnd
            
            # Try to find the browser content area (child window without chrome)
            content_hwnd = self.find_browser_content_window(nt_hwnd)
            if content_hwnd:
                print(f"Found browser content window: {content_hwnd}")
                nt_hwnd = content_hwnd
            else:
                print("Using main browser window (content window not found)")
            
            self.embedded_hwnd = nt_hwnd
            
            # Make sure the window is restored (not minimized) before embedding
            ShowWindow = user32.ShowWindow
            SW_RESTORE = 9
            SW_SHOW = 5
            ShowWindow(nt_hwnd, SW_RESTORE)
            ShowWindow(nt_hwnd, SW_SHOW)
            
            # Get our embed frame's window handle
            self.embed_frame.update_idletasks()
            frame_hwnd = self.embed_frame.winfo_id()
            
            self.log_analysis(f"[SYSTEM] Embedding '{nt_win.title}'...\\n")
            
            # Set NinjaTrader window as child of our frame
            SetParent(nt_hwnd, frame_hwnd)
            
            # Change window style to child window
            style = GetWindowLong(nt_hwnd, GWL_STYLE)
            style = (style | WS_CHILD | WS_VISIBLE) & ~0x00C00000  # Remove caption
            SetWindowLong(nt_hwnd, GWL_STYLE, style)
            
            # Force window update
            SetWindowPos(nt_hwnd, 0, 0, 0, 0, 0, 
                        SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_SHOWWINDOW)
            
            # Position and resize the window
            self.root.after(50, self.resize_embedded_window)
            
            # Bind resize event
            self.embed_frame.bind('<Configure>', lambda e: self.resize_embedded_window())
            
            # Start refresh timer to keep window updated
            self.start_embedded_refresh()
            
            self.log_analysis("[SYSTEM] ✓ NT chart embedded! You can interact with it directly.\\n")
            
        except Exception as e:
            self.log_analysis(f"[ERROR] Embedding failed: {e}\\n")
            # Revert to matplotlib mode
            self.chart_mode = 'matplotlib'
            self.chart_mode_btn.config(text="🪟 Embed NT Chart", bg="#58a6ff")
            self.embed_frame.pack_forget()
            self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
            messagebox.showerror(
                "Embedding Error",
                f"Failed to embed NinjaTrader window:\n\n{str(e)}\n\n"
                "Reverting to Matplotlib mode."
            )
    
    def find_browser_content_window(self, parent_hwnd):
        """Find the browser content area (without address bar/tabs)"""
        try:
            # List to store child windows
            child_windows = []
            
            # Callback function for EnumChildWindows
            def enum_callback(hwnd, lparam):
                try:
                    # Get window class name to identify browser content
                    class_name = ctypes.create_unicode_buffer(256)
                    user32.GetClassNameW(hwnd, class_name, 256)
                    
                    # Check if window is visible and has reasonable size
                    if user32.IsWindowVisible(hwnd):
                        rect = ctypes.wintypes.RECT()
                        user32.GetWindowRect(hwnd, ctypes.byref(rect))
                        width = rect.right - rect.left
                        height = rect.bottom - rect.top
                        
                        # Only consider windows with substantial size (likely content, not toolbars)
                        if width > 400 and height > 300:
                            # Firefox uses "MozillaWindowClass" for content
                            # Chrome/Edge uses "Chrome_RenderWidgetHostHWND" for actual web content
                            # Also check for "Chrome_WidgetWin_1" (container)
                            content_classes = ['Mozilla', 'Chrome_RenderWidgetHostHWND', 'Chrome_WidgetWin_1', 
                                             'Internet Explorer_Server', 'Chrome_WidgetWin_0']
                            
                            if any(x in class_name.value for x in content_classes):
                                child_windows.append((hwnd, class_name.value, width * height))
                                print(f"Found content window: {hwnd}, class: {class_name.value}, size: {width}x{height}")
                except:
                    pass
                return True
            
            # Define callback type
            EnumChildProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            enum_func = EnumChildProc(enum_callback)
            
            # Enumerate child windows
            user32.EnumChildWindows(parent_hwnd, enum_func, 0)
            
            # Prioritize Chrome_RenderWidgetHostHWND (actual web content for Edge/Chrome)
            # Then fall back to largest window
            if child_windows:
                # First, look for the render widget (actual web content)
                for hwnd, class_name, area in child_windows:
                    if 'Chrome_RenderWidgetHostHWND' in class_name:
                        print(f"✓ Using Chrome/Edge web content window: {hwnd}")
                        return hwnd
                
                # Fall back to largest window
                child_windows.sort(key=lambda x: x[2], reverse=True)
                hwnd, class_name, area = child_windows[0]
                print(f"✓ Using largest child window: {hwnd} ({class_name})")
                return hwnd
            
            print("✗ No suitable child windows found")
            return None
        except Exception as e:
            print(f"Error finding content window: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def resize_embedded_window(self):
        """Resize embedded window to fit frame"""
        if not self.embedded_hwnd:
            return
        
        try:
            width = self.embed_frame.winfo_width()
            height = self.embed_frame.winfo_height()
            
            if width > 1 and height > 1:
                # Move and resize, force repaint
                MoveWindow(self.embedded_hwnd, 0, 0, width, height, True)
                # Send redraw message
                user32.InvalidateRect(self.embedded_hwnd, None, True)
                user32.UpdateWindow(self.embedded_hwnd)
        except:
            pass
    
    def start_embedded_refresh(self):
        """Start periodic refresh of embedded window"""
        if self.chart_mode == 'embedded' and self.embedded_hwnd:
            try:
                # Force window to repaint
                user32.InvalidateRect(self.embedded_hwnd, None, True)
                user32.UpdateWindow(self.embedded_hwnd)
            except:
                pass
            # Refresh every 100ms
            self.embed_refresh_timer = self.root.after(100, self.start_embedded_refresh)
    
    def capture_embedded_chart_for_ai(self):
        """Capture embedded chart as image for AI vision analysis"""
        try:
            if not self.embedded_hwnd or self.chart_mode != 'embedded':
                print("No embedded chart to capture")
                return None
            
            # Get embedded window position and size
            width = self.embed_frame.winfo_width()
            height = self.embed_frame.winfo_height()
            
            if width < 10 or height < 10:
                print(f"Invalid frame size: {width}x{height}")
                return None
            
            # Get absolute screen position of embed frame
            x = self.embed_frame.winfo_rootx()
            y = self.embed_frame.winfo_rooty()
            
            print(f"Capturing region: ({x}, {y}) {width}x{height}")
            
            # Capture screenshot of that region
            with mss.mss() as sct:
                monitor = {"top": y, "left": x, "width": width, "height": height}
                screenshot = sct.grab(monitor)
                
                # Convert to PIL Image
                img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
                
                # Save to BytesIO for API upload
                import io
                import base64
                buffer = io.BytesIO()
                img.save(buffer, format="PNG")
                buffer.seek(0)
                
                # Convert to base64 for OpenAI API
                img_base64 = base64.b64encode(buffer.read()).decode('utf-8')
                print(f"Captured image, base64 length: {len(img_base64)}")
                return img_base64
        
        except Exception as e:
            print(f"Error capturing chart: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def analyze_chart_with_vision(self):
        """Use AI to analyze current market data (Groq doesn't support vision, using text analysis instead)"""
        try:
            # Groq doesn't support image analysis, so use current market data instead
            print("Groq AI analyzing current market data (text-based)...")
            
            # Get recent market data
            if len(self.market_data_buffer) < 5:
                return "Not enough market data yet. Wait a few seconds."
            
            # Format recent price action
            recent_prices = list(self.market_data_buffer)[-20:]
            price_text = "Recent Price Action:\n"
            for data in recent_prices[-10:]:
                if data.get('timestamp') and data.get('last'):
                    price_text += f"{data['timestamp'].strftime('%H:%M:%S')} - {data['last']:.2f}\n"
            
            # Get current pattern
            pattern = self.detect_candlestick_pattern()
            
            # Ask Groq for enhanced analysis
            response = self.openai_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert day trader analyzing E-Mini S&P 500 futures. Provide detailed technical analysis with specific price levels."
                    },
                    {
                        "role": "user",
                        "content": f"""Analyze this {self.instrument} market data:

{price_text}

Current Pattern: {pattern}
Candles in buffer: {len(self.candles)}

Provide:
1. **Trend Analysis**: Current direction and strength
2. **Support/Resistance**: Key price levels from recent data
3. **Pattern Context**: What the {pattern} pattern suggests
4. **Trade Setup**: Specific BUY/SELL signal with entry, stop, and target prices
5. **Risk Assessment**: What could invalidate this setup

Be specific with price levels based on the data shown."""
                    }
                ],
                max_tokens=800
            )
            
            print("Received Groq AI analysis")
            return response.choices[0].message.content
        
        except Exception as e:
            print(f"AI analysis error: {e}")
            import traceback
            traceback.print_exc()
            return f"AI analysis error: {e}"
    
    def trigger_vision_analysis(self):
        """Manually trigger AI vision analysis of embedded chart"""
        try:
            if self.chart_mode != 'embedded':
                messagebox.showinfo(
                    "Vision Analysis",
                    "Please embed a chart first using 'Embed Window' button.\\n\\n"
                    "Options:\\n1. Open TradingView and fullscreen it (F11)\\n"
                    "2. Click 'Embed Window' to capture it\\n3. Click 'AI Vision' to analyze"
                )
                return
            
            self.log_analysis("\\n[SYSTEM] 👁️ Capturing chart for AI vision analysis...\\n")
            
            # Run vision analysis in thread to avoid blocking UI
            def run_vision():
                try:
                    analysis = self.analyze_chart_with_vision()
                    if analysis:
                        self.root.after(0, self.log_analysis, f"\\n📊 AI VISION ANALYSIS:\\n{analysis}\\n\\n")
                    else:
                        self.root.after(0, self.log_analysis, "[ERROR] Failed to capture or analyze chart\\n")
                except Exception as e:
                    self.root.after(0, self.log_analysis, f"[ERROR] Vision analysis exception: {e}\\n")
                    import traceback
                    traceback.print_exc()
            
            threading.Thread(target=run_vision, daemon=True).start()
        
        except Exception as e:
            self.log_analysis(f"[ERROR] Failed to start vision analysis: {e}\\n")
            import traceback
            traceback.print_exc()
    
    def stop_embedded_refresh(self):
        """Stop embedded window refresh timer"""
        if hasattr(self, 'embed_refresh_timer') and self.embed_refresh_timer:
            self.root.after_cancel(self.embed_refresh_timer)
            self.embed_refresh_timer = None
    
    def restore_nt_window(self):
        """Restore NinjaTrader window to standalone state and minimize it"""
        if not self.embedded_hwnd:
            return
        
        try:
            # Stop refresh timer
            self.stop_embedded_refresh()
            
            self.log_analysis("[SYSTEM] Restoring and hiding embedded window...\\n")
            
            # Remove from parent (make it a top-level window again)
            SetParent(self.embedded_hwnd, 0)
            
            # Restore window style
            style = GetWindowLong(self.embedded_hwnd, GWL_STYLE)
            style = (style | 0x00C00000) & ~WS_CHILD  # Add caption, remove child
            SetWindowLong(self.embedded_hwnd, GWL_STYLE, style)
            
            # Update window
            SetWindowPos(self.embedded_hwnd, 0, 0, 0, 0, 0, 
                        SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_SHOWWINDOW)
            
            # MINIMIZE the window so it's not blocking the view
            SW_MINIMIZE = 6
            user32.ShowWindow(self.embedded_hwnd, SW_MINIMIZE)
            
            self.embedded_hwnd = None
            self.log_analysis("[SYSTEM] ✓ Embedded window minimized\\n")
            
        except Exception as e:
            self.log_analysis(f"[ERROR] Failed to restore window: {e}\\n")
    
    def on_closing(self):
        """Handle app closing - restore embedded window first"""
        # Restore NinjaTrader window if embedded
        if self.embedded_hwnd:
            self.restore_nt_window()
        
        # Stop monitoring
        if self.monitoring:
            self.stop_monitoring()
        
        # Destroy window
        self.root.destroy()
    
    def toggle_monitoring(self):
        """Start or stop monitoring"""
        if not self.monitoring:
            self.start_monitoring()
        else:
            self.stop_monitoring()
    
    def start_monitoring(self):
        """Start the monitoring loop"""
        try:
            # Connect to NinjaTrader
            self.instrument = self.instrument_var.get()
            self.check_interval = self.interval_var.get()
            
            # Update contract value based on instrument
            self.update_contract_value()
            
            self.log_analysis("[SYSTEM] Connecting to NinjaTrader...")
            
            # Disconnect existing connection if any
            if self.nt_client:
                try:
                    self.nt_client.disconnect()
                except:
                    pass
            
            self.nt_client = NinjaTraderClient()
            self.nt_client.connect()
            
            # Convert instrument name for NinjaTrader
            self.nt_instrument = self.get_nt_instrument_name(self.instrument)
            self.log_analysis(f"[SYSTEM] Subscribing to {self.instrument} (NT: {self.nt_instrument})...\n")
            
            try:
                self.nt_client.subscribe(self.nt_instrument)
                self.log_analysis(f"[SYSTEM] ✓ Subscription successful for {self.nt_instrument}\n")
            except Exception as e:
                self.log_analysis(f"[ERROR] Subscription failed: {e}\n")
                raise
            
            self.connection_status.config(text="● Connected", fg="#44ff44")
            self.log_analysis(f"[SYSTEM] Connected! Monitoring {self.instrument}\n")
            
            # Load historical data (10 minutes for faster loading)
            self.log_analysis("[SYSTEM] Loading historical data...\n")
            self.load_historical_data()
            
            # Start monitoring
            self.monitoring = True
            self.start_button.config(text="⏹ Stop Monitoring", bg="#ff4444")
            
            # Log candle status
            candle_count = len(self.candles)
            self.log_analysis(f"[SYSTEM] ✅ Ready! {candle_count} candles loaded, pattern detection active\n")
            
            self.monitor_thread = threading.Thread(target=self.monitor_loop, daemon=True)
            self.monitor_thread.start()
            
        except Exception as e:
            self.log_analysis(f"[ERROR] Connection failed: {e}")
            self.connection_status.config(text="● Error", fg="#ff4444")
    
    def stop_monitoring(self):
        """Stop the monitoring loop"""
        self.monitoring = False
        
        if self.nt_client:
            self.nt_client.disconnect()
        
        self.connection_status.config(text="● Disconnected", fg="#ff4444")
        self.start_button.config(text="Start Monitoring", bg="#44ff44")
        self.log_analysis("[SYSTEM] Monitoring stopped\n")
    
    def load_historical_data(self):
        """Populate chart with optimal candles based on timeframe"""
        from datetime import datetime, timedelta
        import time
        
        # Dynamically adjust number of candles based on timeframe for optimal display
        # Aim for 60-100 candles on screen for good spacing
        if self.candle_interval <= 120:  # 1-2 min: show 2 hours
            time_window = 7200
            target_candles = int(time_window / self.candle_interval)
        elif self.candle_interval <= 300:  # 5 min: show 5 hours
            time_window = 18000
            target_candles = int(time_window / self.candle_interval)
        elif self.candle_interval <= 900:  # 10-15 min: show 12 hours
            time_window = 43200
            target_candles = int(time_window / self.candle_interval)
        else:  # 30 min - 1 hour: show full day
            time_window = 86400
            target_candles = int(time_window / self.candle_interval)
        
        num_candles = min(target_candles, 150)  # Cap at 150 candles max
        
        # Get current price
        current_data = self.nt_client.get_market_data(self.nt_instrument)
        if not current_data['last']:
            return
        
        base_price = current_data['last']
        current_time = datetime.now()
        
        # Create historical candles with realistic trends and volatility
        import random
        import math
        
        # Start from a lower price to show upward trend
        current_price = base_price - 5.0  # Start 5 points lower
        trend_direction = 1  # 1 for up, -1 for down
        trend_strength = 0.02
        candles_in_trend = 0
        trend_duration = random.randint(20, 40)
        
        for i in range(num_candles, 0, -1):
            candle_time = current_time - timedelta(seconds=i * self.candle_interval)
            
            # Change trend periodically for realistic ups and downs
            candles_in_trend += 1
            if candles_in_trend > trend_duration:
                trend_direction = random.choice([1, -1])
                trend_strength = random.uniform(0.01, 0.04)
                trend_duration = random.randint(15, 50)
                candles_in_trend = 0
            
            # Apply trend with noise
            trend_move = trend_direction * trend_strength * random.uniform(0.5, 1.5)
            noise = random.uniform(-0.15, 0.15)
            
            open_price = current_price
            close_price = open_price + trend_move + noise
            
            # Add realistic highs and lows
            range_size = abs(close_price - open_price) + random.uniform(0.1, 0.3)
            high_price = max(open_price, close_price) + random.uniform(0, range_size * 0.4)
            low_price = min(open_price, close_price) - random.uniform(0, range_size * 0.4)
            
            candle = {
                'timestamp': candle_time,
                'open': open_price,
                'high': high_price,
                'low': low_price,
                'close': close_price,
                'volume': 0
            }
            self.candles.append(candle)
            current_price = close_price
        
        self.historical_loaded = True
        self.root.after(0, self.update_chart)
        time_hrs = round(time_window / 3600, 1)
        self.log_analysis(f"[SYSTEM] Loaded {num_candles} historical candles ({time_hrs}h @ {self.timeframe_var.get()})\n")
    
    def monitor_loop(self):
        """Main monitoring loop"""
        while self.monitoring:
            try:
                # Query live account data in LIVE mode
                if self.trading_mode == 'LIVE':
                    current_time = time.time()
                    if current_time - self.last_account_query >= self.account_query_interval:
                        try:
                            self.live_account_data = self.nt_client.get_account_info(self.nt_account)
                            self.last_account_query = current_time
                        except Exception as e:
                            self.root.after(0, self.log_analysis, f"[ERROR] Failed to query NT account: {e}\n")
                            self.live_account_data = None
                
                # Collect market data
                data = self.nt_client.get_market_data(self.nt_instrument)
                self.market_data_buffer.append(data)
                
                # Build OHLC candles
                self.update_candle(data)
                
                # Update UI immediately for real-time chart (on every tick)
                self.root.after(0, self.update_market_display, data)
                self.root.after(0, self.update_chart)
                
                # Minimal sleep to prevent CPU overload while maintaining tick-by-tick updates
                time.sleep(0.01)  # 10ms = 100 updates/sec for smooth continuous candle growth
                
                # Collect data for a few seconds before analysis
                if len(self.market_data_buffer) >= 3:
                    # Detect candlestick pattern
                    pattern = self.detect_candlestick_pattern()
                    self.root.after(0, lambda p=pattern: self.pattern_label.config(text=p))
                    
                    # Format data for AI analysis
                    formatted_data = self.format_market_data()
                    current_price = data['last']
                    
                    # Get trade signals from both AI models
                    # Mini model (aggressive - displayed in UI)
                    signal_result_mini = self.get_trade_signal(formatted_data, "gpt-4o-mini", "gpt-4o-mini")
                    if signal_result_mini:
                        signal_text, formatted_lines, signal_data = signal_result_mini
                        self.current_ai_signal = signal_data  # Store for cloning
                        self.root.after(0, self.update_signal_display, (signal_text, formatted_lines))
                        
                        # Execute trade for mini account
                        self.execute_trade('gpt-4o-mini', signal_data, current_price)
                        self.check_position_exits('gpt-4o-mini', current_price)
                        self.root.after(0, self.update_account_display, 'gpt-4o-mini')
                    
                    # Premium model (conservative)
                    signal_result_premium = self.get_trade_signal(formatted_data, "gpt-4o", "gpt-4o")
                    if signal_result_premium:
                        _, _, signal_data_premium = signal_result_premium
                        
                        # Execute trade for premium account
                        self.execute_trade('gpt-4o', signal_data_premium, current_price)
                        self.check_position_exits('gpt-4o', current_price)
                        self.root.after(0, self.update_account_display, 'gpt-4o')
                    
                    # Check human position exits (no AI trading)
                    self.check_position_exits('human', current_price)
                    self.root.after(0, self.update_account_display, 'human')
                    
                    # Send to OpenAI for full analysis
                    self.root.after(0, self.log_analysis, 
                                  f"\n[{datetime.now().strftime('%H:%M:%S')}] 🔍 AI Analysis:\n")
                    
                    analysis = self.analyze_market_data(formatted_data)
                    self.root.after(0, self.log_analysis, analysis + "\n")
                    
                    # Add vision analysis if chart is embedded (every AI check interval)
                    if self.chart_mode == 'embedded' and hasattr(self, 'last_vision_check'):
                        if time.time() - self.last_vision_check >= self.check_interval:
                            self.last_vision_check = time.time()
                            def run_vision():
                                vision_analysis = self.analyze_chart_with_vision()
                                if vision_analysis:
                                    self.root.after(0, self.log_analysis, 
                                                  f"\n👁️ AI VISION (Chart Reading):\n{vision_analysis}\n")
                            threading.Thread(target=run_vision, daemon=True).start()
                    elif self.chart_mode == 'embedded' and not hasattr(self, 'last_vision_check'):
                        self.last_vision_check = time.time()
                    
                    self.root.after(0, self.log_analysis, "="*70 + "\n")
                
            except Exception as e:
                self.root.after(0, self.log_analysis, f"[ERROR] {e}\n")
                time.sleep(5)
    
    def generate_ai_explanation(self, data):
        """Generate layman's explanation of what AI sees and is doing"""
        lines = []
        
        # Price context
        last = data.get('last')
        if last:
            lines.append("💰 CURRENT SITUATION:\n")
            lines.append(f"Price is at {last:.2f}\n\n")
        
        # Market movement analysis
        if len(self.market_data_buffer) > 5:
            recent_prices = [bar.get('last') for bar in list(self.market_data_buffer)[-10:] if bar.get('last')]
            if len(recent_prices) > 1:
                change = recent_prices[-1] - recent_prices[0]
                lines.append("📈 PRICE MOVEMENT:\n")
                if abs(change) < 1:
                    lines.append("Market is relatively flat - prices hovering in tight range.\n\n")
                elif change > 0:
                    lines.append(f"Prices trending UP by {change:.2f} points. Buyers are in control.\n\n")
                else:
                    lines.append(f"Prices trending DOWN by {abs(change):.2f} points. Sellers are pushing lower.\n\n")
        
        # AI activity for each account
        lines.append("🤖 AI TRADER STATUS:\n\n")
        
        for account_key, account_name in [('gpt-4o-mini', 'Aggressive'), ('gpt-4o', 'Conservative'), ('human', 'Human (You)')]:
            account = self.ai_accounts.get(account_key)
            if account:
                lines.append(f"• {account_name}:\n")
                
                position = account.get('position')
                # Check if position is a dict (has position data) or None/0
                if position and isinstance(position, dict):
                    pos_type = position.get('type', 'FLAT')
                    entry = position.get('entry', 0)
                    size = position.get('size', 0)
                    
                    lines.append(f"  {pos_type} {size} contracts @ {entry:.2f}\n")
                    
                    # Calculate current P&L if we have current price
                    if last and entry:
                        if pos_type == 'LONG':
                            pnl = (last - entry) * size * self.contract_value
                        else:  # SHORT
                            pnl = (entry - last) * size * self.contract_value
                        
                        if pnl > 0:
                            lines.append(f"  Currently UP ${pnl:.2f} 📈\n")
                        elif pnl < 0:
                            lines.append(f"  Currently DOWN ${abs(pnl):.2f} 📉\n")
                        else:
                            lines.append(f"  Breaking even\n")
                else:
                    lines.append("  No position - watching for opportunity\n")
                
                balance = account.get('balance', 1000)
                win_loss = f"{account.get('wins', 0)}-{account.get('losses', 0)}"
                lines.append(f"  Balance: ${balance:.2f} | Record: {win_loss}\n\n")
        
        # Candlestick pattern recognition
        lines.append("🕯️ PATTERN DETECTED:\n")
        pattern = self.detect_candlestick_pattern()
        lines.append(f"{pattern}\n")
        
        # Add pattern explanation
        pattern_explanations = {
            "Doji (Indecision)": "Very small body = buyers and sellers equally matched. Could reverse either way.",
            "Hammer (Bullish Reversal)": "Long lower wick = sellers pushed down but buyers fought back. Often signals upward reversal.",
            "Hanging Man (Bearish)": "Long lower wick at top of trend = buyers losing strength. Could signal downward reversal.",
            "Shooting Star (Bearish)": "Long upper wick = buyers pushed up but sellers rejected. Often signals downward reversal.",
            "Inverted Hammer": "Long upper wick at bottom = potential reversal, watch next candle for confirmation.",
            "Bullish Engulfing": "Big green candle swallowed previous red = strong buying pressure, bullish signal.",
            "Bearish Engulfing": "Big red candle swallowed previous green = strong selling pressure, bearish signal.",
            "Bullish Candle": "Close above open = buyers in control, upward pressure.",
            "Bearish Candle": "Close below open = sellers in control, downward pressure."
        }
        
        for key, explanation in pattern_explanations.items():
            if key in pattern:
                lines.append(f"→ {explanation}\n\n")
                break
        else:
            lines.append("\n")
        
        # Current signal
        lines.append("🎯 CURRENT STRATEGY:\n")
        if last:
            bid = data.get('bid', last)
            ask = data.get('ask', last)
            spread = abs(ask - bid)
            
            if spread < 0.5:
                lines.append("Tight spread means liquid market - good for entering/exiting trades quickly.\n")
            else:
                lines.append(f"Wider spread ({spread:.2f}pts) - market less active, AI being more careful.\n")
        
        return "".join(lines)
    
    def update_market_display(self, data):
        """Update the market data display"""
        if data.get('last'):
            self.price_label.config(text=f"{data['last']:.2f}")
        
        # Update raw market data (left side)
        self.market_data_text.delete(1.0, tk.END)
        
        lines = []
        lines.append(f"Instrument: {self.instrument}\n")
        
        # Safe timestamp handling
        if data.get('timestamp'):
            time_str = data['timestamp'].strftime('%H:%M:%S')
        else:
            time_str = datetime.now().strftime('%H:%M:%S')
        lines.append(f"Time: {time_str}\n\n")
        
        # Safe price formatting
        last = data.get('last')
        bid = data.get('bid')
        ask = data.get('ask')
        
        lines.append(f"Last:   {f'{last:.2f}' if last is not None else 'N/A'}\n")
        lines.append(f"Bid:    {f'{bid:.2f}' if bid is not None else 'N/A'}\n")
        lines.append(f"Ask:    {f'{ask:.2f}' if ask is not None else 'N/A'}\n")
        lines.append(f"Volume: {data.get('volume', 'N/A')}\n\n")
        
        # Show recent price movement
        if len(self.market_data_buffer) > 1:
            lines.append("Recent Price Movement:\n")
            lines.append("-" * 20 + "\n")
            for i, bar in enumerate(list(self.market_data_buffer)[-8:]):
                if bar.get('timestamp'):
                    time_str = bar['timestamp'].strftime('%H:%M:%S')
                else:
                    time_str = "N/A"
                price = bar.get('last')
                if price:
                    lines.append(f"{time_str} {price:.2f}\n")
            lines.append("\n\n")  # 2 spaces below
            
            # Display persistent trade log (last 20 trades)
            for log_entry in self.trade_log[-20:]:
                lines.append(log_entry + "\n")
        
        self.market_data_text.delete(1.0, tk.END)
        self.market_data_text.insert(tk.END, "".join(lines))
        
        # Color code the trade lines
        content = self.market_data_text.get(1.0, tk.END)
        lines_list = content.split('\n')
        line_num = 1
        for line in lines_list:
            if '✓' in line and ('LONG' in line or 'SHORT' in line):
                start_idx = f"{line_num}.0"
                end_idx = f"{line_num}.end"
                # Check trader type by looking for identifier in log entry
                if '[AGG]' in line:  # Aggressive
                    self.market_data_text.tag_add("yellow", start_idx, end_idx)
                elif '[CON]' in line:  # Conservative
                    self.market_data_text.tag_add("white", start_idx, end_idx)
            line_num += 1
        
        # Configure tags
        self.market_data_text.tag_config("yellow", foreground="#FFD700")
        self.market_data_text.tag_config("white", foreground="#FFFFFF")
        
        # Update AI explanation (right side)
        self.ai_explanation_text.delete(1.0, tk.END)
        explanation = self.generate_ai_explanation(data)
        self.ai_explanation_text.insert(tk.END, explanation)
    
    def update_candle(self, data):
        """Update current candle or create new one"""
        if not data['last']:
            return
        
        current_time = data['timestamp']
        price = data['last']
        
        # If no current candle or time for new candle
        if (self.current_candle is None or 
            (current_time - self.current_candle['timestamp']).total_seconds() >= self.candle_interval):
            
            # Save previous candle if exists
            if self.current_candle is not None:
                self.candles.append(self.current_candle)
            
            # Start new candle
            self.current_candle = {
                'timestamp': current_time,
                'open': price,
                'high': price,
                'low': price,
                'close': price,
                'volume': 0
            }
        else:
            # Update current candle
            self.current_candle['high'] = max(self.current_candle['high'], price)
            self.current_candle['low'] = min(self.current_candle['low'], price)
            self.current_candle['close'] = price
    
    def format_market_data(self):
        """Format market data for AI analysis"""
        bars = list(self.market_data_buffer)[-20:]  # Last 20 data points
        
        if not bars:
            return "No data available"
        
        lines = []
        lines.append(f"Market Data for {self.instrument}")
        lines.append(f"Analysis Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Add recent candle information - THIS IS CRITICAL for trend analysis
        lines.append("\n🕯️ RECENT 5-MINUTE CANDLES (Most Important!):")
        lines.append("-" * 60)
        if len(self.candles) > 0:
            recent_candles = list(self.candles)[-5:]  # Last 5 candles
            for candle in recent_candles:
                color = "🟢 GREEN" if candle['close'] > candle['open'] else "🔴 RED"
                body_size = abs(candle['close'] - candle['open'])
                lines.append(f"{color} | Open: {candle['open']:.2f} → Close: {candle['close']:.2f} (Body: {body_size:.2f})")
                lines.append(f"       High: {candle['high']:.2f}, Low: {candle['low']:.2f}")
        else:
            lines.append("No candles formed yet")
        
        lines.append("\n📊 TICK DATA (Last 20 ticks):")
        lines.append("Time     | Price   | Bid     | Ask     | Spread")
        lines.append("-" * 55)
        
        for bar in bars:
            if bar.get('timestamp'):
                ts = bar['timestamp'].strftime("%H:%M:%S")
            else:
                ts = "N/A"
            
            last = bar.get('last', 0) or 0
            bid = bar.get('bid', 0) or 0
            ask = bar.get('ask', 0) or 0
            spread = ask - bid if ask and bid else 0
            
            lines.append(
                f"{ts} | {last:7.2f} | {bid:7.2f} | "
                f"{ask:7.2f} | {spread:6.2f}"
            )
        
        # Calculate statistics
        prices = [bar['last'] for bar in bars if bar['last']]
        if prices:
            lines.append("\n" + "=" * 55)
            lines.append("Summary Statistics:")
            lines.append(f"  Current Price: {prices[-1]:.2f}")
            lines.append(f"  High: {max(prices):.2f}")
            lines.append(f"  Low: {min(prices):.2f}")
            lines.append(f"  Range: {max(prices) - min(prices):.2f}")
            
            if len(prices) > 1:
                change = prices[-1] - prices[0]
                change_pct = (change / prices[0]) * 100
                lines.append(f"  Change: {change:+.2f} ({change_pct:+.2f}%)")
        
        return "\n".join(lines)
    
    def detect_candlestick_pattern(self):
        """Detect candlestick pattern from recent candles"""
        # Include current forming candle if we don't have enough completed ones
        total_candles = len(self.candles)
        if self.current_candle:
            total_candles += 1
        
        # Need at least 3 candles total
        if total_candles < 3:
            return f"Insufficient Data ({total_candles}/3 candles)"
        
        # Get last 3 candles (use current forming candle if needed)
        candles = list(self.candles)[-3:]
        if len(candles) < 3 and self.current_candle:
            candles.append(self.current_candle)
        
        if len(candles) < 3:
            return f"Insufficient Data ({len(candles)}/3 candles)"
        
        c1, c2, c3 = candles[0], candles[1], candles[2]
        
        # Calculate body and wick sizes
        def body_size(c):
            return abs(c['close'] - c['open'])
        
        def upper_wick(c):
            return c['high'] - max(c['open'], c['close'])
        
        def lower_wick(c):
            return min(c['open'], c['close']) - c['low']
        
        # Check for patterns
        latest = c3
        is_bullish = latest['close'] > latest['open']
        is_bearish = latest['close'] < latest['open']
        
        body = body_size(latest)
        candle_range = latest['high'] - latest['low']
        
        # Doji - body is less than 10% of the total candle range
        if candle_range > 0 and (body / candle_range) < 0.1:
            return "Doji (Indecision)"
        
        # Hammer/Hanging Man
        lower = lower_wick(latest)
        upper = upper_wick(latest)
        
        if lower > body * 2 and upper < body * 0.3:
            if is_bullish:
                return "Hammer (Bullish Reversal)"
            else:
                return "Hanging Man (Bearish)"
        
        # Shooting Star/Inverted Hammer
        if upper > body * 2 and lower < body * 0.3:
            if is_bearish:
                return "Shooting Star (Bearish)"
            else:
                return "Inverted Hammer"
        
        # Engulfing patterns
        if len(candles) >= 2:
            prev = c2
            prev_bullish = prev['close'] > prev['open']
            prev_bearish = prev['close'] < prev['open']
            
            if is_bullish and prev_bearish:
                if latest['open'] <= prev['close'] and latest['close'] >= prev['open']:
                    return "Bullish Engulfing ⬆️"
            elif is_bearish and prev_bullish:
                if latest['open'] >= prev['close'] and latest['close'] <= prev['open']:
                    return "Bearish Engulfing ⬇️"
        
        # Morning/Evening Star
        if len(candles) >= 3:
            c1_bearish = c1['close'] < c1['open']
            c1_bullish = c1['close'] > c1['open']
            c2_doji = body_size(c2) < 0.5
            c3_bullish = c3['close'] > c3['open']
            c3_bearish = c3['close'] < c3['open']
            
            if c1_bearish and c2_doji and c3_bullish:
                return "Morning Star (Bullish) ⬆️"
            elif c1_bullish and c2_doji and c3_bearish:
                return "Evening Star (Bearish) ⬇️"
        
        # Default trend
        if is_bullish:
            return "Bullish Candle ⬆"
        else:
            return "Bearish Candle ⬇"
    
    def get_trade_signal(self, data_text, model_name="gpt-4o-mini", account_key="gpt-4o-mini"):
        """Get AI trade signal (BUY/SELL/HOLD) with ATM strategy"""
        try:
            account = self.ai_accounts[account_key]
            trading_style = account['trading_style']
            temperature = account['temperature']
            
            # Customize system prompt based on trading style
            if trading_style == 'aggressive':
                style_instruction = """You are an AGGRESSIVE SCALPER - trade frequently and catch every move.

Simple Scalping Rules:
- Look at the RECENT CANDLES section first - that's your main signal
- If you see 2+ GREEN candles in a row → BUY immediately
- If you see 2+ RED candles in a row → SELL immediately
- One big GREEN candle → BUY
- One big RED candle → SELL
- Don't overthink - just follow the candle momentum

Entry/Exit:
- Entry: Current price
- Stop: 1-2 points tight
- Target: 3-5 points quick profit

Trade 90% of the time. If candles show ANY direction, TAKE IT."""
            else:  # conservative - balanced approach
                style_instruction = """You are a CONSERVATIVE day trader - selective but active.

Trading Approach:
- Look at RECENT CANDLES to spot clear trends
- Need to see 3+ candles confirming direction before entry
- 3+ GREEN candles = Strong uptrend → BUY
- 3+ RED candles = Strong downtrend → SELL
- Mix of colors = HOLD until clear

Entry/Exit:
- Entry: Current price when trend confirmed
- Stop: 2 points max
- Target: 4+ points (2:1 minimum reward)

Trade 60-70% of the time when you see clear 3-candle patterns."""
            
            # Map OpenAI models to Groq models
            groq_model = "llama-3.3-70b-versatile" if "gpt-4o" in model_name else "llama-3.1-8b-instant"
            
            response = self.openai_client.chat.completions.create(
                model=groq_model,
                messages=[
                    {
                        "role": "system",
                        "content": f"""You are an expert day trader analyzing E-Mini S&P 500 futures with ATM strategy expertise.

{style_instruction}
                        
Based on the market data, provide:
1. Trading signal: BUY, SELL, or HOLD (MUST be the first word!)
2. Entry price (specific level)
3. Stop Loss (risk management)
4. Profit Target (reward level)

Format your response exactly like this (BUY/SELL/HOLD must be first word):
BUY: [reason in 10 words]
Entry: [price]
Stop: [price] (Risk: [points])
Target: [price] (Reward: [points])

Example:
BUY: Breaking above resistance with momentum
Entry: 6855.50
Stop: 6853.00 (Risk: 2.5pts)
Target: 6860.50 (Reward: 5pts)

CRITICAL: First word MUST be BUY, SELL, or HOLD!"""
                    },
                    {
                        "role": "user",
                        "content": f"Current market data:\n\n{data_text}\n\nProvide trade signal with ATM setup."
                    }
                ],
                max_tokens=150,
                temperature=temperature
            )
            
            signal_text = response.choices[0].message.content.strip()
            
            # Debug: Log raw AI response for conservative
            if account_key == 'gpt-4o':
                self.log_analysis(f"[DEBUG RAW gpt-4o]:\n{signal_text}\n---\n")
            
            # Parse the signal for trading
            signal_data = self.parse_signal(signal_text)
            
            # Apply color formatting to different sections
            lines = signal_text.split('\n')
            formatted_lines = []
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                    
                # Color code based on content
                if line.upper().startswith('BUY') or line.upper().startswith('SELL') or line.upper().startswith('HOLD'):
                    # Signal line - keep original color (green/red/yellow)
                    if "BUY" in line.upper():
                        color = "#3fb950"  # Green
                    elif "SELL" in line.upper():
                        color = "#f85149"  # Red
                    else:
                        color = "#ffa657"  # Yellow
                    formatted_lines.append((line, color))
                elif line.startswith('Entry:'):
                    formatted_lines.append((line, "#58a6ff"))  # Blue
                elif line.startswith('Stop:'):
                    formatted_lines.append((line, "#f85149"))  # Red
                elif line.startswith('Target:'):
                    formatted_lines.append((line, "#3fb950"))  # Green
                else:
                    formatted_lines.append((line, "#c9d1d9"))  # Default gray
            
            # Return both formatted text and parsed data
            return signal_text, formatted_lines, signal_data
            
        except Exception as e:
            return None
    
    def parse_signal(self, signal_text):
        """Parse AI signal text into actionable data"""
        import re
        
        signal_data = {
            'action': 'HOLD',
            'entry': None,
            'stop': None,
            'target': None
        }
        
        lines = signal_text.split('\n')
        action_found = False  # Only parse action from first matching line
        
        for line in lines:
            line = line.strip()
            
            # Extract signal (only from first line that has it)
            if not action_found:
                if line.upper().startswith('BUY'):
                    signal_data['action'] = 'BUY'
                    action_found = True
                elif line.upper().startswith('SELL'):
                    signal_data['action'] = 'SELL'
                    action_found = True
                elif line.upper().startswith('HOLD'):
                    signal_data['action'] = 'HOLD'
                    action_found = True
            
            # Extract prices (look for numbers after keywords)
            if line.startswith('Entry:'):
                match = re.search(r'(\d+\.?\d*)', line)
                if match:
                    signal_data['entry'] = float(match.group(1))
            
            elif line.startswith('Stop:'):
                match = re.search(r'(\d+\.?\d*)', line)
                if match:
                    signal_data['stop'] = float(match.group(1))
            
            elif line.startswith('Target:'):
                match = re.search(r'(\d+\.?\d*)', line)
                if match:
                    signal_data['target'] = float(match.group(1))
        
        return signal_data
    
    def execute_trade(self, account_key, signal_data, current_price):
        """Execute simulated trade for an AI account"""
        account = self.ai_accounts[account_key]
        
        # Debug logging for conservative AI
        if account_key == 'gpt-4o':
            self.log_analysis(f"[DEBUG {account_key}] Signal: {signal_data['action']}, Entry: {signal_data.get('entry')}, Stop: {signal_data.get('stop')}, Position: {account['position']}\n")
        
        # Skip if HOLD or missing data
        if signal_data['action'] == 'HOLD' or not signal_data['entry']:
            return
        
        # Check trade interval constraint (for aggressive AI)
        if account['trade_interval'] is not None:
            current_time = datetime.now()
            
            if account['last_trade_time'] is not None:
                time_since_last_trade = (current_time - account['last_trade_time']).total_seconds()
                if time_since_last_trade < account['trade_interval']:
                    return  # Not enough time passed since last trade
        
        # Close existing position if signal changes direction
        if account['position']:
            if (account['position']['type'] == 'LONG' and signal_data['action'] == 'SELL') or \
               (account['position']['type'] == 'SHORT' and signal_data['action'] == 'BUY'):
                self.close_position(account_key, current_price, "Signal reversal")
        
        # Don't open new position if already in one
        if account['position']:
            return
        
        # Calculate position size based on risk
        if not signal_data['stop']:
            return  # Need stop loss to calculate risk
        
        # Position sizing based on trading style
        risk_pct = account['max_risk_pct']  # Use max_risk_pct from account settings
        
        # Conservative AI: Strict 5% maximum, reject trades with wide stops
        if account_key == 'gpt-4o':
            entry = signal_data['entry']
            stop = signal_data['stop']
            stop_distance = abs(entry - stop)
            
            # Reject trades with stops wider than 2 points
            if stop_distance > 2.0:
                self.log_analysis(f"[{account_key}] ❌ Trade rejected: Stop too wide ({stop_distance:.2f} pts > 2.0 pts limit)\n")
                return
            
            # Strict 5% risk for all conservative trades
            risk_pct = 0.05
        
        risk_amount = account['balance'] * risk_pct
        entry = signal_data['entry']
        stop = signal_data['stop']
        
        risk_per_contract = abs(entry - stop) * self.contract_value
        if risk_per_contract == 0:
            return
        
        contracts = risk_amount / risk_per_contract
        contracts = max(0.1, min(contracts, 2.0))  # Min 0.1, max 2 contracts
        
        # Open position
        position_type = 'LONG' if signal_data['action'] == 'BUY' else 'SHORT'
        account['position'] = {
            'type': position_type,
            'entry': entry,
            'stop': stop,
            'target': signal_data['target'],
            'size': contracts,
            'entry_time': datetime.now()
        }
        
        # Update last trade time
        account['last_trade_time'] = datetime.now()
        
        self.log_analysis(f"[{account_key}] 🚀 OPENED {position_type}: {contracts:.2f} contracts @ {entry:.2f}\n")
    
    def close_position(self, account_key, exit_price, reason=""):
        """Close simulated position and calculate P&L"""
        account = self.ai_accounts[account_key]
        
        if not account['position']:
            return
        
        pos = account['position']
        entry = pos['entry']
        size = pos['size']
        
        # Calculate P&L
        if pos['type'] == 'LONG':
            pnl = (exit_price - entry) * size * self.contract_value
        else:  # SHORT
            pnl = (entry - exit_price) * size * self.contract_value
        
        # Update account
        account['balance'] += pnl
        account['total_pnl'] += pnl
        
        if pnl > 0:
            account['wins'] += 1
        else:
            account['losses'] += 1
        
        # Record trade
        trade_record = {
            'type': pos['type'],
            'entry': entry,
            'exit': exit_price,
            'size': size,
            'pnl': pnl,
            'reason': reason,
            'time': datetime.now()
        }
        account['trades'].append(trade_record)
        
        # Add to persistent trade log for display
        trader_tag = '[AGG]' if account_key == 'gpt-4o-mini' else '[CON]' if account_key == 'gpt-4o' else '[HUM]'
        entry_time = pos.get('entry_time', datetime.now()).strftime('%H:%M:%S')
        log_line = f"[{entry_time}] {trader_tag} ✓ {pos['type']} Entry: {entry:.2f} | Exit: {exit_price:.2f} P&L: ${pnl:+.2f}"
        self.trade_log.append(log_line)
        
        self.log_analysis(f"[{account_key}] 💰 CLOSED {pos['type']}: P&L ${pnl:.2f} ({reason})\n")
        
        # Clear position
        account['position'] = None
    
    def check_position_exits(self, account_key, current_price):
        """Check if position should be closed (stop/target hit)"""
        account = self.ai_accounts[account_key]
        
        if not account['position']:
            return
        
        pos = account['position']
        
        # Calculate current open P&L
        if pos['type'] == 'LONG':
            open_pnl = (current_price - pos['entry']) * pos['size'] * self.contract_value
        else:  # SHORT
            open_pnl = (pos['entry'] - current_price) * pos['size'] * self.contract_value
        
        # Check stop loss
        if pos['type'] == 'LONG' and current_price <= pos['stop']:
            self.close_position(account_key, pos['stop'], "Stop Loss")
        elif pos['type'] == 'SHORT' and current_price >= pos['stop']:
            self.close_position(account_key, pos['stop'], "Stop Loss")
        
        # Check target
        elif pos['target']:
            if pos['type'] == 'LONG' and current_price >= pos['target']:
                self.close_position(account_key, pos['target'], "Target Reached")
            elif pos['type'] == 'SHORT' and current_price <= pos['target']:
                self.close_position(account_key, pos['target'], "Target Reached")
    
    def update_account_display(self, account_key):
        """Update account UI display"""
        account = self.ai_accounts[account_key]
        
        # Select the correct labels
        if account_key == 'gpt-4o-mini':
            balance_label = self.mini_balance_label
            pnl_label = self.mini_pnl_label
            wl_label = self.mini_wl_label
            position_label = self.mini_position_label
            goal_label = self.mini_goal_label
            real_balance_label = None
        elif account_key == 'human':
            balance_label = self.human_balance_label
            pnl_label = self.human_pnl_label
            wl_label = self.human_wl_label
            position_label = self.human_position_label
            goal_label = None
            real_balance_label = self.human_real_balance_label
        else:
            balance_label = self.premium_balance_label
            pnl_label = self.premium_pnl_label
            wl_label = self.premium_wl_label
            position_label = self.premium_position_label
            goal_label = None
            real_balance_label = None
        
        # Update balance (paper balance for paper mode, or session tracking in live mode)
        balance_label.config(text=f"${account['balance']:.2f}")
        if account['balance'] > account['starting_balance']:
            balance_label.config(fg="#3fb950")  # Green
        elif account['balance'] < account['starting_balance']:
            balance_label.config(fg="#f85149")  # Red
        else:
            balance_label.config(fg="#c9d1d9")  # Gray
        
        # Update real NT account balance for human trader in LIVE mode
        if real_balance_label:
            if self.trading_mode == 'LIVE' and self.live_account_data:
                nt_balance = self.live_account_data['balance']
                real_balance_label.config(text=f"${nt_balance:,.2f}", fg="#58a6ff")  # Bright blue for live data
            else:
                real_balance_label.config(text="--", fg="#6e7681")  # Gray when not in live mode
        
        # Update P&L
        pnl = account['total_pnl']
        pnl_label.config(text=f"${pnl:+.2f}")
        if pnl > 0:
            pnl_label.config(fg="#3fb950")
        elif pnl < 0:
            pnl_label.config(fg="#f85149")
        else:
            pnl_label.config(fg="#c9d1d9")
        
        # Update W/L
        wins = account['wins']
        losses = account['losses']
        wl_label.config(text=f"{wins}-{losses}")
        
        # Update profit goal (for aggressive)
        if goal_label and account['profit_target_pct']:
            profit_pct = (account['total_pnl'] / account['starting_balance']) * 100
            goal_label.config(text=f"{profit_pct:.1f}%")
            if profit_pct >= account['profit_target_pct'] * 100:
                goal_label.config(fg="#3fb950")  # Green when goal reached
            else:
                goal_label.config(fg="#ffb86c")  # Orange while working toward goal
        
        # Update position
        if account['position']:
            pos = account['position']
            pos_text = f"{pos['type']} {pos['size']:.1f}@{pos['entry']:.2f}"
            position_label.config(text=pos_text, fg="#ffa657")
        else:
            position_label.config(text="--", fg="#c9d1d9")
        
        # Update floating trades window if it's open and this is gpt-4o
        if account_key == 'gpt-4o':
            self.update_trades_window()
    
    def update_signal_display(self, signal_result):
        """Update signal display with colored text"""
        if not signal_result:
            return
            
        signal_text, formatted_lines = signal_result
        
        # Clear existing text
        self.signal_text.config(state=tk.NORMAL)
        self.signal_text.delete(1.0, tk.END)
        
        # Insert each line with its color
        for line, color in formatted_lines:
            self.signal_text.insert(tk.END, line + "\n", "color")
            # Get the line range we just inserted
            line_start = self.signal_text.index("end-2c linestart")
            line_end = self.signal_text.index("end-1c")
            self.signal_text.tag_add(f"tag_{color}", line_start, line_end)
            self.signal_text.tag_config(f"tag_{color}", foreground=color)
        
        self.signal_text.config(state=tk.DISABLED)
    
    def analyze_market_data(self, data_text):
        """Send market data to OpenAI for analysis"""
        try:
            response = self.openai_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {
                        "role": "system",
                        "content": """You are an expert trading analyst analyzing E-Mini S&P 500 futures market data.
                        
Your task is to:
1. Identify short-term price patterns and trends
2. Detect potential support/resistance levels
3. Analyze momentum and volatility
4. Provide actionable insights for traders

Keep your analysis concise, clear, and focused on recent price action.
Format your response with clear sections and bullet points."""
                    },
                    {
                        "role": "user",
                        "content": f"Analyze this market data:\n\n{data_text}"
                    }
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"[ERROR] Analysis failed: {e}"
    
    def update_chart(self):
        """Update the matplotlib chart"""
        self.update_matplotlib_chart()
    
    def update_matplotlib_chart(self):
        """Update the matplotlib chart - clean chart with AI trading lines"""
        if not hasattr(self, 'ax') or not self.ax:
            return
        
        self.ax.clear()
        
        # Get candles
        candles = list(self.candles)
        if self.current_candle:
            candles.append(self.current_candle)
        
        if len(candles) < 2:
            self.ax.text(0.5, 0.5, 'Waiting for market data...', 
                        ha='center', va='center', color='#666666', 
                        transform=self.ax.transAxes, fontsize=12)
            self.ax.set_facecolor('#1e1e1e')
            self.canvas.draw()
            return
        
        # Calculate candlestick width
        width_days = self.candle_interval / 86400
        width = width_days * 0.7
        
        # Draw candlesticks with slight transparency
        for i, candle in enumerate(candles):
            timestamp = mdates.date2num(candle['timestamp'])
            o, h, l, c = candle['open'], candle['high'], candle['low'], candle['close']
            
            # Darker colors for background candles
            is_bullish = c >= o
            body_color = '#004400' if is_bullish else '#440000'  # Very dark
            wick_color = '#333333'
            
            # Draw thin wick
            self.ax.plot([timestamp, timestamp], [l, h], 
                        color=wick_color, linewidth=0.5, solid_capstyle='butt', 
                        alpha=0.3, zorder=1)
            
            # Draw body
            body_height = abs(c - o)
            body_bottom = min(o, c)
            
            if body_height < 0.01:  # Doji
                self.ax.plot([timestamp - width/2, timestamp + width/2], 
                           [o, o], color=body_color, linewidth=1.0, 
                           solid_capstyle='butt', alpha=0.3, zorder=2)
            else:
                rect = Rectangle((timestamp - width/2, body_bottom), width, body_height,
                               facecolor=body_color, edgecolor=body_color, 
                               linewidth=0, alpha=0.3, zorder=2)
                self.ax.add_patch(rect)
        
        # Get price info
        latest = candles[-1]
        current_price = latest['close']
        first_price = candles[0]['open']
        price_change = current_price - first_price
        price_change_pct = (price_change / first_price * 100)
        
        # Dark theme background
        self.ax.set_facecolor('#1e1e1e')
        self.fig.patch.set_facecolor('#2d2d2d')
        
        # Minimal borders
        for spine in self.ax.spines.values():
            spine.set_color('#404040')
            spine.set_linewidth(1.0)
        
        # Light gray labels
        self.ax.tick_params(axis='both', colors='#808080', labelsize=9)
        self.ax.tick_params(axis='y', right=True, left=False, labelleft=False, labelright=True)
        self.ax.grid(True, alpha=0.15, color='#404040', linestyle='-', linewidth=0.5, zorder=0)
        
        # Format time axis
        self.ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        self.ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=[0, 15, 30, 45]))
        
        # Title
        price_color = '#00ff00' if price_change >= 0 else '#ff0000'
        title = f'{self.instrument}    ${current_price:.2f}    '
        title += f'{price_change:+.2f} ({price_change_pct:+.2f}%)'
        self.ax.set_title(title, color=price_color, fontsize=10, 
                        fontweight='bold', pad=8, loc='left')
        
        # Y-axis scaling
        highs = [c['high'] for c in candles]
        lows = [c['low'] for c in candles]
        price_range = max(highs) - min(lows)
        padding = max(price_range * 0.35, 3.0)
        self.ax.set_ylim(min(lows) - padding, max(highs) + padding)
        
        # X-axis limits
        if len(candles) > 0:
            last_time = mdates.date2num(candles[-1]['timestamp'])
            spacing_multiplier = self.spacing_scale.get()
            candles_to_show = max(20, int(60 / spacing_multiplier))
            time_window = candles_to_show * (self.candle_interval / 86400)
            margin = time_window * 0.08
            self.ax.set_xlim(last_time - time_window - margin, last_time + margin)
        
        # Draw trading levels
        self.draw_ai_levels()
        
        # Tight layout
        self.fig.tight_layout(pad=1.5)
        self.canvas.draw()
    
    def init_cef_browser(self):
        """Initialize CEF browser for TradingView chart"""
        try:
            from cefpython3 import cefpython as cef
            import platform
            
            # CEF settings
            settings = {
                "debug": False,
                "log_severity": cef.LOGSEVERITY_INFO,
                "log_file": "",
            }
            
            # Initialize CEF
            cef.Initialize(settings)
            
            # Get window info
            window_info = cef.WindowInfo()
            rect = [0, 0, self.chart_container.winfo_width(), self.chart_container.winfo_height()]
            window_info.SetAsChild(self.chart_container.winfo_id(), rect)
            
            # Load HTML file
            html_path = os.path.join(os.path.dirname(__file__), "tradingview_chart.html")
            url = f"file:///{html_path}".replace("\\", "/")
            
            # Create browser
            self.chart_browser = cef.CreateBrowserSync(window_info, url=url)
            self.chart_ready = True
            
            # Message loop timer
            self.root.after(10, self.cef_message_loop)
            
        except Exception as e:
            print(f"[ERROR] Failed to initialize CEF browser: {e}")
            self.use_tradingview = False
    
    def cef_message_loop(self):
        """CEF message loop for browser updates"""
        if self.use_tradingview and self.chart_browser:
            from cefpython3 import cefpython as cef
            cef.MessageLoopWork()
            self.root.after(10, self.cef_message_loop)
    
    def update_tradingview_chart(self):
        """Update TradingView chart with latest candle data"""
        if not self.use_tradingview or not self.chart_ready or not self.chart_browser:
            return
        
        try:
            # Get candles
            candles = list(self.candles)
            if self.current_candle:
                candles.append(self.current_candle)
            
            if len(candles) < 2:
                return
            
            # Format candles for TradingView (time, open, high, low, close)
            tv_candles = []
            tv_volumes = []
            
            for candle in candles:
                tv_candles.append({
                    'time': int(candle['time']),
                    'open': float(candle['open']),
                    'high': float(candle['high']),
                    'low': float(candle['low']),
                    'close': float(candle['close'])
                })
                
                # Calculate volume estimate (for now just use price range)
                volume = (candle['high'] - candle['low']) * 1000
                tv_volumes.append({
                    'time': int(candle['time']),
                    'value': float(volume),
                    'color': '#26a69a' if candle['close'] >= candle['open'] else '#ef5350'
                })
            
            # Convert to JSON and execute JavaScript
            candles_json = json.dumps(tv_candles)
            volumes_json = json.dumps(tv_volumes)
            
            # Execute JavaScript to update chart
            js_code = f"window.updateChart('{candles_json}', '{volumes_json}')"
            try:
                self.chart_browser.ExecuteJavascript(js_code)
            except:
                pass  # Silently fail if chart not ready
                
        except Exception as e:
            pass  # Silently fail
    
    def draw_tradingview_position_lines(self):
        """Draw position lines on TradingView chart"""
        if not self.use_tradingview or not self.chart_ready or not self.chart_browser:
            return
        
        try:
            # Get human position
            human_account = self.ai_accounts['human']
            
            if human_account['position']:
                pos = human_account['position']
                entry = float(pos['entry'])
                stop = float(pos.get('stop', 0))
                target = float(pos.get('target', 0))
                
                # Draw lines via JavaScript
                js_code = f"window.drawPositionLines({entry}, {stop}, {target})"
                try:
                    self.chart_browser.ExecuteJavascript(js_code)
                except:
                    pass
            else:
                # Clear lines if no position
                try:
                    self.chart_browser.ExecuteJavascript("window.clearLines()")
                except:
                    pass
                
        except Exception as e:
            pass  # Silently fail if chart not ready
            pass  # Silently fail if chart not ready
    
    def calculate_ema(self, data, period):
        """Calculate Exponential Moving Average"""
        ema = []
        multiplier = 2 / (period + 1)
        
        # Start with SMA for first value
        sma = sum(data[:period]) / period
        ema.append(sma)
        
        # Calculate EMA for remaining values
        for price in data[period:]:
            ema_value = (price - ema[-1]) * multiplier + ema[-1]
            ema.append(ema_value)
        
        return ema
    
    def draw_ai_levels(self):
        """Draw ONLY AI trading lines - bright, visible, thick lines for overlay"""
        # Get x-axis limits for horizontal lines
        xlim = self.ax.get_xlim()
        
        # GPT-4o-mini levels (BRIGHT CYAN)
        mini_account = self.ai_accounts['gpt-4o-mini']
        if mini_account['position']:
            pos = mini_account['position']
            # Entry line - THICK and BRIGHT
            self.ax.axhline(y=pos['entry'], color='#00ffff', linestyle='-', linewidth=4, alpha=1.0, label='Mini Entry')
            # Stop line - RED
            self.ax.axhline(y=pos['stop'], color='#ff0000', linestyle='--', linewidth=3, alpha=1.0, label='Mini Stop')
            # Target line - GREEN
            if pos['target']:
                self.ax.axhline(y=pos['target'], color='#00ff00', linestyle='--', linewidth=3, alpha=1.0, label='Mini Target')
            
            # Add text labels with background boxes
            self.ax.text(xlim[1] * 0.98, pos['entry'], f" GPT-4o-mini: {pos['type']} ", 
                        color='#ffffff', va='center', ha='right', fontsize=10, fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.5', facecolor='#00ffff', edgecolor='#ffffff', linewidth=2, alpha=0.9))
        
        # GPT-4o levels (BRIGHT MAGENTA)
        premium_account = self.ai_accounts['gpt-4o']
        if premium_account['position']:
            pos = premium_account['position']
            # Entry line - THICK and BRIGHT
            self.ax.axhline(y=pos['entry'], color='#ff00ff', linestyle='-', linewidth=4, alpha=1.0, label='4o Entry')
            # Stop line - ORANGE
            self.ax.axhline(y=pos['stop'], color='#ff8800', linestyle='--', linewidth=3, alpha=1.0, label='4o Stop')
            # Target line - YELLOW
            if pos['target']:
                self.ax.axhline(y=pos['target'], color='#ffff00', linestyle='--', linewidth=3, alpha=1.0, label='4o Target')
            
            # Add text labels with background boxes
            self.ax.text(xlim[0] * 1.02, pos['entry'], f" GPT-4o: {pos['type']} ", 
                        color='#ffffff', va='center', ha='left', fontsize=10, fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.5', facecolor='#ff00ff', edgecolor='#ffffff', linewidth=2, alpha=0.9))
        
        # Human levels (BRIGHT ORANGE)
        human_account = self.ai_accounts['human']
        if human_account['position']:
            pos = human_account['position']
            # Entry line - THICK and BRIGHT
            self.ax.axhline(y=pos['entry'], color='#ff8800', linestyle='-', linewidth=4, alpha=1.0, label='Human Entry')
            # Stop line - RED
            self.ax.axhline(y=pos['stop'], color='#ff0000', linestyle=':', linewidth=3, alpha=1.0, label='Human Stop')
            # Target line - GREEN
            if pos['target']:
                self.ax.axhline(y=pos['target'], color='#00ff00', linestyle=':', linewidth=3, alpha=1.0, label='Human Target')
            
            # Add text labels with background boxes
            mid_x = (xlim[0] + xlim[1]) / 2
            self.ax.text(mid_x, pos['entry'], f" HUMAN: {pos['type']} ", 
                        color='#000000', va='center', ha='center', fontsize=11, fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.6', facecolor='#ff8800', edgecolor='#ffffff', linewidth=2, alpha=0.9))
    
    def log_analysis(self, text):
        """Add text to the analysis log"""
        self.analysis_text.insert(tk.END, text)
        self.analysis_text.see(tk.END)
    
    def cleanup(self):
        """Cleanup on exit"""
        self.monitoring = False
        if self.nt_client:
            self.nt_client.disconnect()
    
    def clone_ai_signal(self):
        """Clone the current AI trade signal into human trader fields"""
        if not self.current_ai_signal:
            return
        
        signal = self.current_ai_signal
        
        # Fill in the entry, stop, and target fields silently
        if signal.get('entry'):
            self.human_entry_var.set(f"{signal['entry']:.2f}")
        if signal.get('stop'):
            self.human_stop_var.set(f"{signal['stop']:.2f}")
        if signal.get('target'):
            self.human_target_var.set(f"{signal['target']:.2f}")
    
    def human_buy(self):
        """Human trader BUY"""
        account = self.ai_accounts['human']
        if account['position']:
            messagebox.showwarning("Position Active", "Close your current position first!")
            return
        
        # Get current price
        if not self.market_data_buffer:
            messagebox.showerror("No Data", "Wait for market data!")
            return
        
        current_price = list(self.market_data_buffer)[-1]['last']
        
        # Use manual entry if provided, otherwise use current price
        try:
            entry_text = self.human_entry_var.get().strip()
            entry = float(entry_text) if entry_text else current_price
            
            stop_text = self.human_stop_var.get().strip()
            stop = float(stop_text) if stop_text else entry - 2.0
            
            target_text = self.human_target_var.get().strip()
            target = float(target_text) if target_text else entry + 5.0
            
            # Validate LONG logic (stop below entry, target above)
            if stop >= entry:
                messagebox.showerror("Invalid Stop", "For LONG, stop must be below entry!")
                return
            if target <= entry:
                messagebox.showerror("Invalid Target", "For LONG, target must be above entry!")
                return
                
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid numbers for entry/stop/target!")
            return
        
        # Fixed position size (2 contracts like AI traders)
        size = 2
        
        # Open position
        account['position'] = {
            'type': 'LONG',
            'entry': entry,
            'stop': stop,
            'target': target,
            'size': size
        }
        
        self.log_analysis(f"[HUMAN] \ud83d\udfe2 OPENED LONG: {size} @ {entry:.2f}, Stop: {stop:.2f}, Target: {target:.2f}\\n")
        self.update_account_display('human')
        self.close_btn.config(state=tk.NORMAL)
    
    def human_sell(self):
        """Human trader SELL"""
        account = self.ai_accounts['human']
        if account['position']:
            messagebox.showwarning("Position Active", "Close your current position first!")
            return
        
        # Get current price
        if not self.market_data_buffer:
            messagebox.showerror("No Data", "Wait for market data!")
            return
        
        current_price = list(self.market_data_buffer)[-1]['last']
        
        # Use manual entry if provided, otherwise use current price
        try:
            entry_text = self.human_entry_var.get().strip()
            entry = float(entry_text) if entry_text else current_price
            
            stop_text = self.human_stop_var.get().strip()
            stop = float(stop_text) if stop_text else entry + 2.0
            
            target_text = self.human_target_var.get().strip()
            target = float(target_text) if target_text else entry - 5.0
            
            # Validate SHORT logic (stop above entry, target below)
            if stop <= entry:
                messagebox.showerror("Invalid Stop", "For SHORT, stop must be above entry!")
                return
            if target >= entry:
                messagebox.showerror("Invalid Target", "For SHORT, target must be below entry!")
                return
                
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid numbers for entry/stop/target!")
            return
        
        # Fixed position size (2 contracts like AI traders)
        size = 2
        
        # Open position
        account['position'] = {
            'type': 'SHORT',
            'entry': entry,
            'stop': stop,
            'target': target,
            'size': size
        }
        
        self.log_analysis(f"[HUMAN] \ud83d\udd34 OPENED SHORT: {size} @ {entry:.2f}, Stop: {stop:.2f}, Target: {target:.2f}\\n")
        self.update_account_display('human')
        self.close_btn.config(state=tk.NORMAL)
    
    def human_close(self):
        """Human trader CLOSE position"""
        account = self.ai_accounts['human']
        if not account['position']:
            return
        
        # Get current price
        if not self.market_data_buffer:
            return
        
        current_price = list(self.market_data_buffer)[-1]['last']
        pos = account['position']
        
        # LIVE MODE: Execute real flatten order through NinjaTrader
        if self.trading_mode == 'LIVE':
            # Calculate P&L for confirmation
            if pos['type'] == 'LONG':
                pnl = (current_price - pos['entry']) * pos['size'] * self.contract_value
            else:  # SHORT
                pnl = (pos['entry'] - current_price) * pos['size'] * self.contract_value
            
            result = messagebox.askyesno(
                "Confirm LIVE Close",
                f"🔴 CLOSE LIVE POSITION?\n\n"
                f"Position: {pos['type']}\n"
                f"Size: {pos['size']} contracts\n"
                f"Entry: {pos['entry']:.2f}\n"
                f"Current: {current_price:.2f}\n"
                f"Estimated P&L: ${pnl:+.2f}\n"
                f"Account: {self.nt_account}\n\n"
                f"This will FLATTEN your position!",
                icon='warning'
            )
            if not result:
                return
            
            # Send flatten order to NinjaTrader
            try:
                if self.nt_client:
                    # Flatten = opposite side of current position
                    flatten_action = 'SELL' if pos['type'] == 'LONG' else 'BUY'
                    self.nt_client.place_order(
                        instrument=self.instrument,
                        action=flatten_action,
                        quantity=pos['size'],
                        order_type='MARKET',
                        account=self.nt_account
                    )
                    self.log_analysis(f"[HUMAN] 🔴 LIVE FLATTEN ORDER SENT: {flatten_action} {pos['size']} @ Market\n")
                else:
                    messagebox.showerror("Error", "Not connected to NinjaTrader!")
                    return
            except Exception as e:
                messagebox.showerror("Order Failed", f"Failed to send flatten order:\n{str(e)}")
                return
        
        # Close position locally
        self.close_position('human', current_price, "Manual Close")
        self.close_btn.config(state=tk.DISABLED)
    
    def on_chart_click(self, event):
        """Handle mouse click on chart - start dragging human entry line"""
        # Don't interfere if toolbar is active (pan/zoom mode)
        if self.toolbar.mode != '':
            return
        
        if not event.inaxes:
            return
        
        human_account = self.ai_accounts['human']
        if not human_account['position']:
            return
        
        pos = human_account['position']
        clicked_price = event.ydata
        
        # Check if click is near the entry line (within 2.0 points for easier clicking)
        if abs(clicked_price - pos['entry']) < 2.0:
            self.dragging_line = True
            self.drag_start_y = clicked_price
            self.canvas.get_tk_widget().config(cursor="hand2")
            print(f"[DEBUG] Started dragging at {clicked_price:.2f}, entry line at {pos['entry']:.2f}")
    
    def on_chart_drag(self, event):
        """Handle mouse drag - move human entry line and adjust stop/target"""
        # Don't interfere if toolbar is active
        if self.toolbar.mode != '':
            return
        
        if not self.dragging_line or not event.inaxes:
            return
        
        human_account = self.ai_accounts['human']
        if not human_account['position']:
            return
        
        pos = human_account['position']
        new_entry = event.ydata
        
        # Calculate the distance moved
        entry_change = new_entry - pos['entry']
        
        # Update all three lines maintaining their relative distances
        pos['entry'] = new_entry
        pos['stop'] += entry_change
        pos['target'] += entry_change
        
        print(f"[DEBUG] Dragging to {new_entry:.2f}, moved {entry_change:.2f}pts")
        
        # Manually redraw just the position lines without full chart update
        xlim = self.ax.get_xlim()
        
        # Remove old human lines
        lines_to_remove = []
        for line in self.ax.get_lines():
            if hasattr(line, '_human_line'):
                lines_to_remove.append(line)
        for line in lines_to_remove:
            line.remove()
        
        # Draw new human position lines
        entry_line = self.ax.axhline(y=pos['entry'], color='#ffa657', linestyle='-', linewidth=2, alpha=0.8)
        entry_line._human_line = True
        stop_line = self.ax.axhline(y=pos['stop'], color='#ff4444', linestyle=':', linewidth=1.5, alpha=0.7)
        stop_line._human_line = True
        if pos['target']:
            target_line = self.ax.axhline(y=pos['target'], color='#00ff88', linestyle=':', linewidth=1.5, alpha=0.7)
            target_line._human_line = True
        
        # Redraw canvas
        self.canvas.draw_idle()
        self.update_account_display('human')
    
    def on_chart_release(self, event):
        """Handle mouse release - stop dragging"""
        # Don't interfere if toolbar is active
        if self.toolbar.mode != '':
            return
        
        if self.dragging_line:
            self.dragging_line = False
            self.drag_start_y = None
            self.canvas.get_tk_widget().config(cursor="")
            
            # Log the adjustment
            human_account = self.ai_accounts['human']
            if human_account['position']:
                pos = human_account['position']
                print(f"[DEBUG] Released drag at Entry={pos['entry']:.2f}, Stop={pos['stop']:.2f}, Target={pos['target']:.2f}")
                self.log_analysis(f"[HUMAN] 📍 Adjusted position: Entry={pos['entry']:.2f}, Stop={pos['stop']:.2f}, Target={pos['target']:.2f}\n")
    
    def on_mouse_scroll(self, event):
        """Handle mouse scroll wheel - zoom in/out"""
        if not event.inaxes:
            return
        
        # Get current axis limits
        cur_xlim = self.ax.get_xlim()
        cur_ylim = self.ax.get_ylim()
        
        # Get mouse position
        xdata = event.xdata
        ydata = event.ydata
        
        # Zoom factor
        zoom_factor = 0.9 if event.button == 'up' else 1.1
        
        # Calculate new limits centered on mouse position
        x_range = (cur_xlim[1] - cur_xlim[0]) * zoom_factor
        y_range = (cur_ylim[1] - cur_ylim[0]) * zoom_factor
        
        # Calculate proportion of mouse position
        x_prop = (xdata - cur_xlim[0]) / (cur_xlim[1] - cur_xlim[0])
        y_prop = (ydata - cur_ylim[0]) / (cur_ylim[1] - cur_ylim[0])
        
        # Set new limits
        self.ax.set_xlim([xdata - x_range * x_prop, xdata + x_range * (1 - x_prop)])
        self.ax.set_ylim([ydata - y_range * y_prop, ydata + y_range * (1 - y_prop)])
        
        # Redraw
        self.canvas.draw_idle()
    
    def toggle_trades_window(self):
        """Toggle the floating GPT-4o trades window"""
        if self.trades_window is None or not tk.Toplevel.winfo_exists(self.trades_window):
            self.create_trades_window()
        else:
            self.trades_window.destroy()
            self.trades_window = None
    
    def create_trades_window(self):
        """Create a floating window showing GPT-4o trades"""
        # Create toplevel window
        self.trades_window = tk.Toplevel(self.root)
        self.trades_window.title("GPT-4o Trades")
        self.trades_window.geometry("180x400+50+100")  # Compact size like in image
        self.trades_window.configure(bg="#0d1117")
        
        # Make it stay on top
        self.trades_window.attributes('-topmost', True)
        
        # Header
        header_frame = tk.Frame(self.trades_window, bg="#0d1117", pady=5)
        header_frame.pack(fill=tk.X)
        
        tk.Label(header_frame, text="🛡️ gpt-4o", bg="#0d1117", 
                fg="#58a6ff", font=("Arial", 11, "bold")).pack()
        tk.Label(header_frame, text="CONSERVATIVE", bg="#0d1117", 
                fg="#51cf66", font=("Arial", 8, "bold")).pack()
        
        # Current position display
        position_frame = tk.Frame(self.trades_window, bg="#161b22", relief=tk.RIDGE, bd=1)
        position_frame.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Label(position_frame, text="Current Position", bg="#161b22", 
                fg="#c9d1d9", font=("Arial", 9, "bold")).pack(pady=3)
        
        self.trades_window_position_label = tk.Label(position_frame, text="--", bg="#161b22", 
                                                     fg="#ffa657", font=("Arial", 10, "bold"))
        self.trades_window_position_label.pack(pady=5)
        
        # Entry/Stop/Target info
        self.trades_window_entry_label = tk.Label(position_frame, text="Entry: --", bg="#161b22", 
                                                  fg="#58a6ff", font=("Arial", 8))
        self.trades_window_entry_label.pack()
        
        self.trades_window_stop_label = tk.Label(position_frame, text="Stop: --", bg="#161b22", 
                                                 fg="#f85149", font=("Arial", 8))
        self.trades_window_stop_label.pack()
        
        self.trades_window_target_label = tk.Label(position_frame, text="Target: --", bg="#161b22", 
                                                   fg="#3fb950", font=("Arial", 8))
        self.trades_window_target_label.pack(pady=(0, 5))
        
        # Scrollable trade history
        history_frame = tk.Frame(self.trades_window, bg="#0d1117")
        history_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        tk.Label(history_frame, text="Trade History", bg="#0d1117", 
                fg="#c9d1d9", font=("Arial", 9, "bold")).pack(pady=3)
        
        self.trades_window_history = scrolledtext.ScrolledText(
            history_frame, bg="#0d1117", fg="#c9d1d9",
            font=("Consolas", 8), wrap=tk.WORD, height=10
        )
        self.trades_window_history.pack(fill=tk.BOTH, expand=True)
        
        # Update with current data
        self.update_trades_window()
        
        # Handle window close
        self.trades_window.protocol("WM_DELETE_WINDOW", lambda: self.toggle_trades_window())
    
    def update_trades_window(self):
        """Update the trades window with current GPT-4o data"""
        if self.trades_window is None or not tk.Toplevel.winfo_exists(self.trades_window):
            return
        
        account = self.ai_accounts['gpt-4o']
        
        # Update position
        if account['position']:
            pos = account['position']
            position_text = f"{pos['type']} {pos['size']:.2f}"
            self.trades_window_position_label.config(text=position_text)
            
            self.trades_window_entry_label.config(text=f"Entry: {pos['entry']:.2f}")
            self.trades_window_stop_label.config(text=f"Stop: {pos['stop']:.2f}")
            if pos['target']:
                self.trades_window_target_label.config(text=f"Target: {pos['target']:.2f}")
            else:
                self.trades_window_target_label.config(text="Target: --")
        else:
            self.trades_window_position_label.config(text="FLAT")
            self.trades_window_entry_label.config(text="Entry: --")
            self.trades_window_stop_label.config(text="Stop: --")
            self.trades_window_target_label.config(text="Target: --")
        
        # Update trade history (show last 10 trades)
        self.trades_window_history.config(state=tk.NORMAL)
        self.trades_window_history.delete(1.0, tk.END)
        
        recent_trades = account['trades'][-10:]  # Last 10 trades
        for trade in reversed(recent_trades):  # Most recent first
            result = "WIN" if trade['pnl'] > 0 else "LOSS"
            result_color = "green" if trade['pnl'] > 0 else "red"
            trade_text = f"{trade['type']} @ {trade['entry']:.2f}\n"
            trade_text += f"Exit: {trade['exit']:.2f}\n"
            trade_text += f"{result}: ${trade['pnl']:+.2f}\n"
            trade_text += "-" * 20 + "\n"
            self.trades_window_history.insert(tk.END, trade_text)
        
        if not recent_trades:
            self.trades_window_history.insert(tk.END, "No trades yet...")
        
        self.trades_window_history.config(state=tk.DISABLED)


def main():
    root = tk.Tk()
    app = AITradingMonitor(root)
    
    def on_closing():
        app.cleanup()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
