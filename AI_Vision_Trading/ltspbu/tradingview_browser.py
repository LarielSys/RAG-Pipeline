"""
Simple TradingView Browser - Clean chart display
"""
import tkinter as tk
from tkinter import Frame
import webview
import threading


class TradingViewBrowser:
    def __init__(self, symbol="CME_MINI:ES1!", width=800, height=600):
        self.symbol = symbol
        self.width = width
        self.height = height
        self.window = None
        
    def get_chart_url(self):
        """Generate TradingView widget URL with minimal UI"""
        # TradingView widget URL - clean chart only
        base_url = "https://www.tradingview.com/widgetembed/"
        params = f"?frameElementId=tradingview_chart&symbol={self.symbol}"
        params += "&interval=1"  # 1 minute
        params += "&hidesidetoolbar=1"
        params += "&hidetoptoolbar=0"
        params += "&symboledit=1"
        params += "&saveimage=0"
        params += "&toolbarbg=f1f3f6"
        params += "&studies=[]"
        params += "&theme=dark"
        params += "&style=1"
        params += "&timezone=America/New_York"
        params += "&studies_overrides={}"
        params += "&overrides={}"
        params += "&enabled_features=[]"
        params += "&disabled_features=[]"
        params += "&locale=en"
        params += "&utm_source=localhost"
        params += "&utm_medium=widget_new"
        params += "&utm_campaign=chart"
        
        return base_url + params
    
    def open(self, title="TradingView Chart"):
        """Open browser window with TradingView chart"""
        url = self.get_chart_url()
        
        def start_webview():
            self.window = webview.create_window(
                title=title,
                url=url,
                width=self.width,
                height=self.height,
                resizable=True,
                frameless=False,
                easy_drag=False
            )
            webview.start(debug=False)
        
        # Run in thread to not block
        thread = threading.Thread(target=start_webview, daemon=True)
        thread.start()
        
        return thread
    
    def close(self):
        """Close the browser window"""
        if self.window:
            try:
                self.window.destroy()
            except:
                pass


class TradingViewBrowserTk:
    """Tkinter-based simple browser using HTML"""
    def __init__(self, parent_frame, symbol="CME_MINI:ES1!"):
        self.parent = parent_frame
        self.symbol = symbol
        self.frame = None
        
    def create_html_content(self):
        """Create HTML with TradingView widget"""
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{
            margin: 0;
            padding: 0;
            overflow: hidden;
            background: #131722;
        }}
        #tradingview_chart {{
            width: 100%;
            height: 100vh;
        }}
    </style>
</head>
<body>
    <div id="tradingview_chart"></div>
    <script type="text/javascript" src="https://s3.tradingview.com/tv.js"></script>
    <script type="text/javascript">
        new TradingView.widget({{
            "autosize": true,
            "symbol": "{self.symbol}",
            "interval": "1",
            "timezone": "America/New_York",
            "theme": "dark",
            "style": "1",
            "locale": "en",
            "toolbar_bg": "#131722",
            "enable_publishing": false,
            "hide_side_toolbar": false,
            "allow_symbol_change": true,
            "save_image": false,
            "container_id": "tradingview_chart",
            "studies": [
                "MASimple@tv-basicstudies"
            ],
            "hide_top_toolbar": false,
            "hide_legend": false,
            "hide_volume": false
        }});
    </script>
</body>
</html>
"""
    
    def open_in_frame(self):
        """Open TradingView chart in the parent frame"""
        try:
            import tempfile
            import webbrowser
            
            # Create temp HTML file
            html_content = self.create_html_content()
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False) as f:
                f.write(html_content)
                html_file = f.name
            
            # Open in default browser (will be used for embedding)
            webbrowser.open('file://' + html_file)
            
            return html_file
            
        except Exception as e:
            print(f"Error opening TradingView: {e}")
            return None


if __name__ == "__main__":
    # Test standalone browser
    print("Opening TradingView browser...")
    browser = TradingViewBrowser(symbol="CME_MINI:ES1!", width=1200, height=800)
    browser.open("ES Futures - TradingView")
    
    print("Browser window opened. Close it to exit.")
