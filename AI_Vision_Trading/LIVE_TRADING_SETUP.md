# Live Trading Mode - Setup Instructions

## ✅ COMPLETED:
1. **Added order placement methods to `ninjatrader_client.py`**:
   - `place_order()` - Sends market/limit orders
   - `flatten_position()` - Closes all positions
   
2. **Updated state variables** (line ~48 in ai_trading_monitor_api.py):
   - `self.trading_mode = 'PAPER'`
   - `self.nt_account = 'Sim101'`

3. **Updated `human_close()` method** - Already has live trading support with confirmations

## 🔧 MANUAL STEPS NEEDED:

### Step 1: Add Mode Toggle UI (Around line 286 in ai_trading_monitor_api.py)

**Find this section:**
```python
tk.Label(tools_panel, text="📊 Trading Tools", bg="#1e1e1e", 
        fg="#ffffff", font=("Arial", 11, "bold")).pack(pady=5)

# Split tools panel into two columns
tools_container = tk.Frame(tools_panel, bg="#1e1e1e")
```

**Replace with:**
```python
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
```

### Step 2: Add Mode Toggle Methods (Around line 540, after `create_human_account_panel`)

**Add these methods:**
```python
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
```

### Step 3: Update `human_buy()` Method (Around line 1622)

**Find the `human_buy()` method and ADD this code AFTER calculating size, BEFORE opening position:**

```python
        # LIVE MODE: Execute real order through NinjaTrader
        if self.trading_mode == 'LIVE':
            result = messagebox.askyesno(
                "Confirm LIVE Order",
                f"🔴 EXECUTE LIVE ORDER?\n\n"
                f"Action: BUY (LONG)\n"
                f"Size: {size} contracts\n"
                f"Entry: {entry:.2f}\n"
                f"Stop: {stop:.2f}\n"
                f"Target: {target:.2f}\n"
                f"Account: {self.nt_account}\n\n"
                f"This will place a REAL order!",
                icon='warning'
            )
            if not result:
                return
            
            # Send market order to NinjaTrader
            try:
                if self.nt_client:
                    self.nt_client.place_order(
                        instrument=self.instrument,
                        action='BUY',
                        quantity=size,
                        order_type='MARKET',
                        account=self.nt_account
                    )
                    self.log_analysis(f"[HUMAN] 🔴 LIVE ORDER SENT: BUY {size} @ Market\n")
                else:
                    messagebox.showerror("Error", "Not connected to NinjaTrader!")
                    return
            except Exception as e:
                messagebox.showerror("Order Failed", f"Failed to send order:\n{str(e)}")
                return
```

**Also UPDATE the log message at the end of `human_buy()` to show mode:**
```python
        mode_label = "🔴 LIVE" if self.trading_mode == 'LIVE' else "📄 PAPER"
        self.log_analysis(f"[HUMAN] {mode_label} 🟢 OPENED LONG: {size} @ {entry:.2f}, Stop: {stop:.2f}, Target: {target:.2f}\n")
```

### Step 4: Update `human_sell()` Method (Around line 1658)

**Same changes as human_buy(), but with SELL:**

```python
        # LIVE MODE: Execute real order through NinjaTrader
        if self.trading_mode == 'LIVE':
            result = messagebox.askyesno(
                "Confirm LIVE Order",
                f"🔴 EXECUTE LIVE ORDER?\n\n"
                f"Action: SELL (SHORT)\n"
                f"Size: {size} contracts\n"
                f"Entry: {entry:.2f}\n"
                f"Stop: {stop:.2f}\n"
                f"Target: {target:.2f}\n"
                f"Account: {self.nt_account}\n\n"
                f"This will place a REAL order!",
                icon='warning'
            )
            if not result:
                return
            
            # Send market order to NinjaTrader
            try:
                if self.nt_client:
                    self.nt_client.place_order(
                        instrument=self.instrument,
                        action='SELL',
                        quantity=size,
                        order_type='MARKET',
                        account=self.nt_account
                    )
                    self.log_analysis(f"[HUMAN] 🔴 LIVE ORDER SENT: SELL {size} @ Market\n")
                else:
                    messagebox.showerror("Error", "Not connected to NinjaTrader!")
                    return
            except Exception as e:
                messagebox.showerror("Order Failed", f"Failed to send order:\n{str(e)}")
                return
```

**UPDATE log message:**
```python
        mode_label = "🔴 LIVE" if self.trading_mode == 'LIVE' else "📄 PAPER"
        self.log_analysis(f"[HUMAN] {mode_label} 🔴 OPENED SHORT: {size} @ {entry:.2f}, Stop: {stop:.2f}, Target: {target:.2f}\n")
```

## HOW IT WORKS:

1. **Default Mode**: PAPER (green button)
2. **Click button**: Prompts with scary warning ⚠️
3. **Confirm**: Button turns red 🔴, mode = LIVE
4. **Execute BUY/SELL**: Shows confirmation with order details
5. **Confirm order**: Sends REAL order to NinjaTrader
6. **Human position tracked locally + real order executing**
7. **AI traders stay PAPER** - just tracking what they *would* do

## SAFETY FEATURES:
- ✅ Double confirmation (mode toggle + order execution)
- ✅ Clear warnings about real money
- ✅ Shows account name prominently
- ✅ Paper mode is default
- ✅ Easy to switch back to paper
- ✅ AIs never trade live

## WHAT YOU'LL SEE:

**Paper Mode:**
```
[📄 PAPER MODE] [Account: Sim101]
[HUMAN] 📄 PAPER 🟢 OPENED LONG: 2 @ 6876.50
```

**Live Mode:**
```
[🔴 LIVE MODE] [Account: Sim101]
[SYSTEM] ⚠️ LIVE TRADING ENABLED on account Sim101
[HUMAN] 🔴 LIVE ORDER SENT: BUY 2 @ Market
[HUMAN] 🔴 LIVE 🟢 OPENED LONG: 2 @ 6876.50
```

Ready to test after you make these changes!
