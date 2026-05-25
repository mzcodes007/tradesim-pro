import yfinance as yf
from database_manager import DatabaseManager

class MarketEngine:
    def __init__(self):
        self.db = DatabaseManager()

    def get_live_price(self, symbol):
        """Fetches real-time price from Yahoo Finance."""
        try:
            ticker_symbol = f"{symbol}.NS" 
            stock = yf.Ticker(ticker_symbol)
            data = stock.history(period="1d")
            if data.empty:
                return None
            return round(data['Close'].iloc[-1], 2)
        except Exception as e:
            print(f"API Error: {e}")
            return None

    def get_stock_history(self, symbol, period="1d", interval="1m"):
        """Fetches historical data. Default is Intraday (1 Minute)."""
        try:
            ticker_symbol = f"{symbol}.NS"
            stock = yf.Ticker(ticker_symbol)
            # Fetch data with specific interval (e.g., 1m, 5m, 1h)
            hist = stock.history(period=period, interval=interval)
            return hist['Close'] 
        except:
            return None

    def execute_buy(self, username, symbol, quantity):
        price = self.get_live_price(symbol)
        if not price:
            return "Error: Could not fetch price. Check Internet or Symbol."

        total_cost = price * quantity
        balance = self.db.get_balance(username)

        if balance < total_cost:
            return "Insufficient Funds!"

        self.db.update_balance(username, -total_cost)

        holding = self.db.get_specific_holding(username, symbol)
        if holding:
            old_qty, old_avg = holding
            new_qty = old_qty + quantity
            new_avg = ((old_qty * old_avg) + (quantity * price)) / new_qty
            self.db.update_portfolio(username, symbol, new_qty, new_avg)
        else:
            self.db.update_portfolio(username, symbol, quantity, price)

        self.db.log_transaction(username, symbol, "BUY", quantity, price)
        
        return f"SUCCESS: Bought {quantity} {symbol} at ₹{price}"

    def execute_sell(self, username, symbol, quantity):
        price = self.get_live_price(symbol)
        if not price:
            return "Error: Price fetch failed."

        holding = self.db.get_specific_holding(username, symbol)
        if not holding:
            return "Error: You do not own this stock."

        current_qty, avg_price = holding
        if current_qty < quantity:
            return "Error: Not enough shares to sell."

        total_value = price * quantity

        self.db.update_balance(username, total_value)

        new_qty = current_qty - quantity
        if new_qty == 0:
            self.db.delete_holding(username, symbol)
        else:
            self.db.update_portfolio(username, symbol, new_qty, avg_price)

        self.db.log_transaction(username, symbol, "SELL", quantity, price)
        return f"SUCCESS: Sold {quantity} {symbol} at ₹{price}"