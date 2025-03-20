import sqlite3
import pandas as pd
from datetime import datetime

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('inventory.db', check_same_thread=False)
        self.create_tables()

    def create_tables(self):
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS inventory (
                item_number TEXT PRIMARY KEY,
                description TEXT,
                quantity INTEGER DEFAULT 0,
                unit TEXT,
                regular_price REAL,
                net_price REAL,
                net_amount REAL,
                label_price REAL,
                msrp REAL,
                upc TEXT,
                ean TEXT,
                dealer_bar_code TEXT,
                last_updated TIMESTAMP
            )
        ''')

        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS counting (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_number TEXT,
                quantity INTEGER,
                count_date TIMESTAMP,
                FOREIGN KEY (item_number) REFERENCES inventory (item_number)
            )
        ''')
        
        self.conn.commit()

    def import_csv(self, csv_data):
        df = pd.read_csv(csv_data)
        df['last_updated'] = datetime.now()
        
        df.to_sql('inventory', self.conn, if_exists='replace', index=False)
        return len(df)

    def get_inventory(self, search_term=None):
        query = "SELECT * FROM inventory"
        if search_term:
            query += f" WHERE item_number LIKE '%{search_term}%' OR description LIKE '%{search_term}%' OR upc LIKE '%{search_term}%'"
        
        return pd.read_sql_query(query, self.conn)

    def update_quantity(self, item_number, quantity):
        self.conn.execute('''
            UPDATE inventory 
            SET quantity = ?, last_updated = ?
            WHERE item_number = ?
        ''', (quantity, datetime.now(), item_number))
        
        self.conn.execute('''
            INSERT INTO counting (item_number, quantity, count_date)
            VALUES (?, ?, ?)
        ''', (item_number, quantity, datetime.now()))
        
        self.conn.commit()

    def get_item_by_barcode(self, barcode):
        query = "SELECT * FROM inventory WHERE upc = ? OR ean = ? OR dealer_bar_code = ?"
        return pd.read_sql_query(query, self.conn, params=(barcode, barcode, barcode))

    def get_inventory_value(self):
        return pd.read_sql_query('''
            SELECT 
                SUM(quantity * net_price) as total_value,
                SUM(quantity * (regular_price - net_price)) as potential_profit
            FROM inventory
        ''', self.conn)

    def get_counting_history(self):
        return pd.read_sql_query('''
            SELECT c.*, i.description 
            FROM counting c
            JOIN inventory i ON c.item_number = i.item_number
            ORDER BY count_date DESC
        ''', self.conn)
