import sqlite3
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_name="tradesim.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        """Initialize the database schema."""
        # 1. Users Table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password TEXT,
                balance REAL
            )
        """)
        # 2. Portfolio Table (Current Holdings)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS portfolio (
                username TEXT,
                symbol TEXT,
                quantity INTEGER,
                avg_price REAL,
                PRIMARY KEY (username, symbol)
            )
        """)
        # 3. Transactions Table (History Log)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                symbol TEXT,
                type TEXT,
                quantity INTEGER,
                price REAL,
                timestamp TEXT
            )
        """)
        self.conn.commit()

    # --- User Management ---
    def create_user(self, username, password):
        try:
            # Giving a default 10 Lakh starting balance
            self.cursor.execute("INSERT INTO users VALUES (?, ?, ?)", (username, password, 1000000.0))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False # User already exists

    def verify_user(self, username, password):
        self.cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        return self.cursor.fetchone()

    def get_balance(self, username):
        self.cursor.execute("SELECT balance FROM users WHERE username=?", (username,))
        res = self.cursor.fetchone()
        return res[0] if res else 0.0

    def update_balance(self, username, amount):
        # Amount can be negative (deduction) or positive (addition)
        current = self.get_balance(username)
        new_bal = current + amount
        self.cursor.execute("UPDATE users SET balance=? WHERE username=?", (new_bal, username))
        self.conn.commit()

    # --- Portfolio Management ---
    def get_portfolio(self, username):
        self.cursor.execute("SELECT symbol, quantity, avg_price FROM portfolio WHERE username=?", (username,))
        return self.cursor.fetchall()

    def get_specific_holding(self, username, symbol):
        self.cursor.execute("SELECT quantity, avg_price FROM portfolio WHERE username=? AND symbol=?", (username, symbol))
        return self.cursor.fetchone()

    def update_portfolio(self, username, symbol, quantity, avg_price):
        # Check if exists
        if self.get_specific_holding(username, symbol):
            self.cursor.execute("UPDATE portfolio SET quantity=?, avg_price=? WHERE username=? AND symbol=?", 
                                (quantity, avg_price, username, symbol))
        else:
            self.cursor.execute("INSERT INTO portfolio VALUES (?, ?, ?, ?)", (username, symbol, quantity, avg_price))
        self.conn.commit()

    def delete_holding(self, username, symbol):
        self.cursor.execute("DELETE FROM portfolio WHERE username=? AND symbol=?", (username, symbol))
        self.conn.commit()

    # --- Transaction Logging ---
    def log_transaction(self, username, symbol, trans_type, quantity, price):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute("INSERT INTO transactions (username, symbol, type, quantity, price, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
                            (username, symbol, trans_type, quantity, price, timestamp))
        self.conn.commit()

    def get_history(self, username):
        self.cursor.execute("SELECT symbol, type, quantity, price, timestamp FROM transactions WHERE username=? ORDER BY id DESC", (username,))
        return self.cursor.fetchall()