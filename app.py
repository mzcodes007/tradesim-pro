import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import pandas as pd
from database_manager import DatabaseManager
from market_engine import MarketEngine
import threading
import time

# --- CONFIGURATION ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

STOCK_LIST = [
    "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK", "HINDUNILVR", "SBIN", "BHARTIARTL", "ITC", "KOTAKBANK",
    "LTIM", "AXISBANK", "LT", "BAJFINANCE", "MARUTI", "ULTRACEMCO", "ASIANPAINT", "HCLTECH", "TITAN", "WIPRO",
    "SUNPHARMA", "NESTLEIND", "JSWSTEEL", "NTPC", "POWERGRID", "M&M", "TATASTEEL", "ADANIENT", "ADANIPORTS",
    "GRASIM", "ONGC", "HDFCLIFE", "BAJAJFINSV", "COALINDIA", "TATAMOTORS", "INDUSINDBANK", "BPCL", "HEROMOTOCO",
    "EICHERMOT", "DIVISLAB", "DRREDDY", "CIPLA", "SBILIFE", "UPL", "BRITANNIA", "APOLLOHOSP", "TATACONSUM",
    "TECHM", "HINDALCO", "WIPRO"
]

class TradeSimApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("TradeSim Pro - Semester Project")
        self.geometry("1100x700")
        
        self.db = DatabaseManager()
        self.market = MarketEngine()
        self.current_user = None
        
        self.running = True 
        self.is_fetching = False # Lock to prevent thread overlap
        
        self.show_login_screen()

    def show_login_screen(self):
        self.clear_window()
        self.login_frame = ctk.CTkFrame(self, width=400, height=450)
        self.login_frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(self.login_frame, text="TradeSim Login", font=("Arial", 24, "bold")).pack(pady=30)

        self.user_entry = ctk.CTkEntry(self.login_frame, placeholder_text="Username", width=250)
        self.user_entry.pack(pady=10)
        self.pass_entry = ctk.CTkEntry(self.login_frame, placeholder_text="Password", show="*", width=250)
        self.pass_entry.pack(pady=10)

        ctk.CTkButton(self.login_frame, text="Login", width=250, command=self.login_action).pack(pady=10)
        ctk.CTkButton(self.login_frame, text="Create Account", width=250, fg_color="transparent", border_width=1, command=self.signup_action).pack(pady=5)
        self.login_status = ctk.CTkLabel(self.login_frame, text="", text_color="red")
        self.login_status.pack(pady=10)

    def login_action(self):
        u = self.user_entry.get()
        p = self.pass_entry.get()
        if self.db.verify_user(u, p):
            self.current_user = u
            self.show_dashboard()
        else:
            self.login_status.configure(text="Invalid Credentials")

    def signup_action(self):
        u = self.user_entry.get()
        p = self.pass_entry.get()
        if u and p:
            if self.db.create_user(u, p):
                self.login_status.configure(text="Account Created!", text_color="green")
            else:
                self.login_status.configure(text="Username Taken", text_color="red")

    def clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def show_dashboard(self):
        self.clear_window()
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        ctk.CTkLabel(self.sidebar, text=f"User: {self.current_user}", font=("Arial", 16, "bold")).pack(pady=20)
        ctk.CTkButton(self.sidebar, text="Portfolio", command=lambda: self.show_view("portfolio")).pack(pady=10, padx=20)
        ctk.CTkButton(self.sidebar, text="Market & Trade", command=lambda: self.show_view("market")).pack(pady=10, padx=20)
        ctk.CTkButton(self.sidebar, text="Transaction History", command=lambda: self.show_view("history")).pack(pady=10, padx=20)
        ctk.CTkButton(self.sidebar, text="Logout", fg_color="red", command=self.logout).pack(pady=50, padx=20)

        # Main Area
        self.main_area = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        
        self.balance_label = ctk.CTkLabel(self.main_area, text="Loading...", font=("Arial", 20))
        self.balance_label.pack(anchor="ne")
        self.update_balance_label()

        self.show_view("portfolio")

    def logout(self):
        self.running = False
        self.show_login_screen()

    def update_balance_label(self):
        bal = self.db.get_balance(self.current_user)
        self.balance_label.configure(text=f"Balance: ₹{bal:,.2f}")

    def show_view(self, view_name):
        self.stop_refresh = True 
        
        for widget in self.main_area.winfo_children():
            if widget != self.balance_label:
                widget.destroy()

        if view_name == "portfolio":
            self.render_portfolio()
        elif view_name == "market":
            self.stop_refresh = False 
            self.render_market()
        elif view_name == "history":
            self.render_history()

    # --- PORTFOLIO ---
    def render_portfolio(self):
        ctk.CTkLabel(self.main_area, text="Your Holdings", font=("Arial", 24, "bold")).pack(anchor="w", pady=10)
        frame = ctk.CTkScrollableFrame(self.main_area, width=600, height=400)
        frame.pack(fill="both", expand=True)

        header = ctk.CTkLabel(frame, text=f"{'SYMBOL':<10} {'QTY':<10} {'AVG PRICE':<15} {'CURRENT':<15} {'P/L':<10}", font=("Consolas", 14, "bold"))
        header.pack(anchor="w", padx=10)

        holdings = self.db.get_portfolio(self.current_user)
        if not holdings:
            ctk.CTkLabel(frame, text="No stocks held.", text_color="gray").pack(pady=20)

        for symbol, qty, avg in holdings:
            live = self.market.get_live_price(symbol)
            live_str = f"₹{live}" if live else "Loading..."
            pl_str = "--"
            color = "white"
            if live:
                pl = (live - avg) * qty
                color = "#00ff00" if pl >= 0 else "#ff4444"
                pl_str = f"{pl:+.2f}"

            row_text = f"{symbol:<10} {qty:<10} ₹{avg:<15.2f} {live_str:<15} {pl_str:<10}"
            ctk.CTkLabel(frame, text=row_text, text_color=color, font=("Consolas", 14)).pack(anchor="w", padx=10, pady=2)

    # --- MARKET & TRADING (LIVE) ---
    def render_market(self):
        ctk.CTkLabel(self.main_area, text="Live Market Analysis", font=("Arial", 24, "bold")).pack(anchor="w", pady=10)

        controls = ctk.CTkFrame(self.main_area)
        controls.pack(fill="x", pady=10)
        
        self.symbol_combo = ctk.CTkComboBox(controls, values=STOCK_LIST, width=150, command=self.on_stock_select)
        self.symbol_combo.set("RELIANCE") 
        self.symbol_combo.pack(side="left", padx=5)
        
        self.qty_input = ctk.CTkEntry(controls, placeholder_text="1", width=60)
        self.qty_input.pack(side="left", padx=5)

        ctk.CTkButton(controls, text="BUY", fg_color="green", width=80, command=self.buy_trigger).pack(side="left", padx=5)
        ctk.CTkButton(controls, text="SELL", fg_color="red", width=80, command=self.sell_trigger).pack(side="left", padx=5)
        
        self.live_price_label = ctk.CTkLabel(controls, text="Fetching...", font=("Arial", 18, "bold"), text_color="#00ff00")
        self.live_price_label.pack(side="right", padx=20)

        self.trade_status = ctk.CTkLabel(self.main_area, text="")
        self.trade_status.pack(pady=5)

        self.graph_frame = ctk.CTkFrame(self.main_area)
        self.graph_frame.pack(fill="both", expand=True)
        
        self.fetch_data_loop()

    def on_stock_select(self, choice):
        self.trade_status.configure(text="") 
        self.fetch_data_loop() 

    def fetch_data_loop(self):
        if self.stop_refresh or not self.running: return
        
        # Prevent starting new thread if old one is still running
        if self.is_fetching: 
            # Try again in 500ms
            self.after(500, self.fetch_data_loop)
            return

        symbol = self.symbol_combo.get().upper()
        self.is_fetching = True
        
        def _bg_task():
            try:
                price = self.market.get_live_price(symbol)
                # Fetch history only if price fetch worked
                history = self.market.get_stock_history(symbol, period="1d", interval="1m")
                user_history = self.db.get_history(self.current_user)
                self.after(0, lambda: self._update_market_ui(symbol, price, history, user_history))
            except:
                pass
            finally:
                self.is_fetching = False # Release lock

        threading.Thread(target=_bg_task).start()
        
        # Refresh every 2000ms (2 Seconds) - Safe Balance
        self.after(2000, self.fetch_data_loop)

    def _update_market_ui(self, symbol, price, history, user_history):
        if self.stop_refresh: return
        
        if price:
            self.live_price_label.configure(text=f"₹{price}")
        
        buy_points = []
        if user_history:
            for sym, type_, qty, p, t in user_history:
                if sym == symbol and type_ == "BUY":
                    buy_points.append(p)

        self.plot_chart(symbol, history, buy_points)

    def plot_chart(self, symbol, data, buy_levels):
        for widget in self.graph_frame.winfo_children():
            widget.destroy()

        if data is None or data.empty: 
            ctk.CTkLabel(self.graph_frame, text="Market Closed or No Data Available", font=("Arial", 16)).pack(pady=50)
            return

        fig, ax = plt.subplots(figsize=(5, 4), dpi=100)
        fig.patch.set_facecolor('#2b2b2b')
        ax.set_facecolor('#2b2b2b')
        
        ax.plot(data.index, data.values, color='#00ff00', linewidth=1.5, label='Price')
        
        unique_buys = list(set(buy_levels))
        for level in unique_buys:
            ax.axhline(y=level, color='white', linestyle='--', alpha=0.5, linewidth=1)
            ax.text(data.index[0], level, f' Buy @ {level}', color='white', fontsize=8, verticalalignment='bottom')

        ax.set_title(f"{symbol} - Live Intraday (1 Min)", color='white')
        ax.tick_params(axis='x', colors='white', labelrotation=45)
        ax.tick_params(axis='y', colors='white')
        ax.grid(True, color='#444444', linestyle='--', alpha=0.3)
        
        canvas = FigureCanvasTkAgg(fig, master=self.graph_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # --- TRADING LOGIC ---
    def buy_trigger(self):
        s = self.symbol_combo.get().upper()
        try:
            q_val = self.qty_input.get()
            q = int(q_val) if q_val else 1
            msg = self.market.execute_buy(self.current_user, s, q)
            self.trade_status.configure(text=msg, text_color="white")
            self.update_balance_label()
        except:
            self.trade_status.configure(text="Invalid Qty", text_color="red")

    def sell_trigger(self):
        s = self.symbol_combo.get().upper()
        try:
            q_val = self.qty_input.get()
            q = int(q_val) if q_val else 1
            msg = self.market.execute_sell(self.current_user, s, q)
            self.trade_status.configure(text=msg, text_color="white")
            self.update_balance_label()
        except:
            self.trade_status.configure(text="Invalid Qty", text_color="red")

    # --- HISTORY ---
    def render_history(self):
        ctk.CTkLabel(self.main_area, text="Transaction History", font=("Arial", 24, "bold")).pack(anchor="w", pady=10)
        frame = ctk.CTkScrollableFrame(self.main_area)
        frame.pack(fill="both", expand=True)
        
        history = self.db.get_history(self.current_user)
        if not history:
            ctk.CTkLabel(frame, text="No transactions yet.", text_color="gray").pack(pady=20)

        for sym, type_, qty, price, time in history:
            color = "#00ff00" if type_ == "BUY" else "#ff4444"
            txt = f"[{time}] {type_} {qty} {sym} @ ₹{price}"
            ctk.CTkLabel(frame, text=txt, text_color=color, font=("Consolas", 14)).pack(anchor="w", padx=10)

    def on_closing(self):
        self.running = False
        self.destroy()

if __name__ == "__main__":
    app = TradeSimApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()