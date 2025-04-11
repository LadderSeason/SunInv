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
                last_updated TIMESTAMP,
                add_date TIMESTAMP
            )
        ''')

        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS counting (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_number TEXT,
                quantity INTEGER,
                count_date TIMESTAMP,
                finalized INTEGER DEFAULT 0,
                FOREIGN KEY (item_number) REFERENCES inventory (item_number)
            )
        ''')
        
        self.conn.commit()

    def import_csv(self, csv_data):
        df = pd.read_csv(csv_data)
        
        # Map CSV column names to database column names
        column_mapping = {
            'Item Number': 'item_number',
            'Description': 'description',
            'Qty': 'quantity',
            'U/M': 'unit',
            'Regular Price': 'regular_price',
            'NetPrice': 'net_price',
            'NetAmount': 'net_amount',
            'LabelPrice': 'label_price',
            'MSRP': 'msrp',
            'UPC': 'upc',
            'EAN': 'ean',
            'Dealer Bar Code': 'dealer_bar_code'
        }
        
        # Rename columns based on mapping
        df_columns = df.columns.tolist()
        for original, new in column_mapping.items():
            if original in df_columns:
                df.rename(columns={original: new}, inplace=True)
        
        # Add timestamps for tracking
        current_time = datetime.now()
        df['last_updated'] = current_time
        
        # For new entries, add add_date
        existing_items = self.get_inventory()
        existing_item_numbers = existing_items['item_number'].tolist() if not existing_items.empty else []
        
        def assign_add_date(row):
            if row['item_number'] in existing_item_numbers:
                # Get existing add_date if available
                existing_row = existing_items[existing_items['item_number'] == row['item_number']]
                if not existing_row.empty and 'add_date' in existing_row.columns and pd.notna(existing_row['add_date'].iloc[0]):
                    return existing_row['add_date'].iloc[0]
                else:
                    return current_time
            else:
                return current_time
        
        df['add_date'] = df.apply(assign_add_date, axis=1)
        
        # Convert empty strings to None for numeric fields
        numeric_cols = ['quantity', 'regular_price', 'net_price', 'net_amount', 'label_price', 'msrp']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Save to database, preserving existing add_date values for existing items
        if not existing_items.empty:
            # Create temporary table with new data
            df.to_sql('temp_inventory', self.conn, if_exists='replace', index=False)
            
            # Use SQL to merge data, preserving add_date for existing items
            self.conn.execute('''
                INSERT OR REPLACE INTO inventory 
                    (item_number, description, quantity, unit, regular_price, 
                     net_price, net_amount, label_price, msrp, upc, ean, 
                     dealer_bar_code, last_updated, add_date)
                SELECT 
                    t.item_number, t.description, t.quantity, t.unit, t.regular_price, 
                    t.net_price, t.net_amount, t.label_price, t.msrp, t.upc, t.ean, 
                    t.dealer_bar_code, t.last_updated, t.add_date
                FROM temp_inventory t
            ''')
            
            # Drop temporary table
            self.conn.execute('DROP TABLE temp_inventory')
            self.conn.commit()
        else:
            # If no existing data, directly write to inventory table
            df.to_sql('inventory', self.conn, if_exists='replace', index=False)
            
        return len(df)

    def get_inventory(self, search_term=None):
        query = "SELECT * FROM inventory"
        if search_term:
            query += f" WHERE item_number LIKE '%{search_term}%' OR description LIKE '%{search_term}%' OR upc LIKE '%{search_term}%' OR ean LIKE '%{search_term}%' OR dealer_bar_code LIKE '%{search_term}%'"
        
        return pd.read_sql_query(query, self.conn)

    def update_quantity(self, item_number, quantity):
        # Instead of updating inventory directly, just add to counting table with finalized=0
        # so it can be reviewed and merged later
        self.conn.execute('''
            INSERT INTO counting (item_number, quantity, count_date, finalized)
            VALUES (?, ?, ?, 0)
        ''', (item_number, quantity, datetime.now()))
        
        self.conn.commit()

    def add_to_counting(self, item_number, quantity, accumulate=False):
        # Check if item already exists in counting table and not finalized
        existing = self.conn.execute('''
            SELECT id, quantity FROM counting 
            WHERE item_number = ? AND finalized = 0
        ''', (item_number,)).fetchone()
        
        if existing:
            if accumulate:
                # Add to the existing quantity instead of replacing it
                new_quantity = existing[1] + quantity
                self.conn.execute('''
                    UPDATE counting 
                    SET quantity = ?, count_date = ?
                    WHERE item_number = ? AND finalized = 0
                ''', (new_quantity, datetime.now(), item_number))
            else:
                # Update existing record (replace quantity)
                self.conn.execute('''
                    UPDATE counting 
                    SET quantity = ?, count_date = ?
                    WHERE item_number = ? AND finalized = 0
                ''', (quantity, datetime.now(), item_number))
        else:
            # Insert new record
            self.conn.execute('''
                INSERT INTO counting (item_number, quantity, count_date, finalized)
                VALUES (?, ?, ?, 0)
            ''', (item_number, quantity, datetime.now()))
        
        self.conn.commit()

    def get_counting_not_finalized(self):
        return pd.read_sql_query('''
            SELECT c.*, i.description, i.quantity as current_quantity 
            FROM counting c
            JOIN inventory i ON c.item_number = i.item_number
            WHERE c.finalized = 0
            ORDER BY c.count_date DESC
        ''', self.conn)

    def merge_counting_to_inventory(self):
        # Get all unfinalized counting records
        counting_records = self.conn.execute('''
            SELECT item_number, quantity FROM counting WHERE finalized = 0
        ''').fetchall()
        
        count = 0
        for item_number, quantity in counting_records:
            # Update inventory
            self.conn.execute('''
                UPDATE inventory 
                SET quantity = ?, last_updated = ?
                WHERE item_number = ?
            ''', (quantity, datetime.now(), item_number))
            
            # Mark as finalized
            self.conn.execute('''
                UPDATE counting 
                SET finalized = 1
                WHERE item_number = ? AND finalized = 0
            ''', (item_number,))
            
            count += 1
        
        self.conn.commit()
        return count

    def get_item_by_barcode(self, barcode):
        query = "SELECT * FROM inventory WHERE upc = ? OR ean = ? OR dealer_bar_code = ?"
        return pd.read_sql_query(query, self.conn, params=(barcode, barcode, barcode))
        
    def search_inventory_universal(self, search_term):
        """
        Search inventory across all key fields simultaneously (item_number, description, EAN, UPC, barcode)
        """
        if not search_term:
            # Return all inventory if no search term
            return pd.read_sql_query("SELECT * FROM inventory", self.conn)
            
        # Search across multiple fields
        query = """
            SELECT * FROM inventory 
            WHERE item_number LIKE ? 
               OR description LIKE ? 
               OR upc LIKE ? 
               OR ean LIKE ? 
               OR dealer_bar_code LIKE ?
        """
        search_pattern = f"%{search_term}%"
        params = (search_pattern, search_pattern, search_pattern, search_pattern, search_pattern)
        
        return pd.read_sql_query(query, self.conn, params=params)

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
            WHERE c.finalized = 1
            ORDER BY count_date DESC
        ''', self.conn)
        
    def get_current_year_items(self):
        current_year = datetime.now().year
        start_date = f"{current_year}-01-01 00:00:00"
        end_date = f"{current_year}-12-31 23:59:59"
        
        query = f"""
            SELECT 
                item_number, 
                description, 
                quantity, 
                unit,
                regular_price, 
                net_price,
                quantity * net_price as total_cost,
                quantity * regular_price as total_retail,
                add_date
            FROM inventory 
            WHERE add_date BETWEEN '{start_date}' AND '{end_date}'
        """
        
        items = pd.read_sql_query(query, self.conn)
        
        if items.empty:
            total_cost = 0
            total_retail = 0
            total_items = 0
        else:
            total_cost = items['total_cost'].sum()
            total_retail = items['total_retail'].sum()
            total_items = len(items)
        
        return {
            'items': items,
            'total_cost': total_cost,
            'total_retail_value': total_retail,
            'total_items': total_items
        }
        
    def get_year_comparison(self):
        """
        Get inventory value comparison between current year and previous year.
        Returns totals for both years and the percentage change.
        """
        current_year = datetime.now().year
        previous_year = current_year - 1
        
        # Query for current year's inventory value (items added this year)
        current_year_start = f"{current_year}-01-01 00:00:00"
        current_year_end = f"{current_year}-12-31 23:59:59"
        
        current_year_query = f"""
            SELECT 
                SUM(quantity * net_price) as total_cost,
                SUM(quantity * regular_price) as total_retail,
                COUNT(*) as total_items
            FROM inventory 
            WHERE add_date BETWEEN '{current_year_start}' AND '{current_year_end}'
        """
        
        # Query for previous year's inventory value (items added last year)
        previous_year_start = f"{previous_year}-01-01 00:00:00"
        previous_year_end = f"{previous_year}-12-31 23:59:59"
        
        previous_year_query = f"""
            SELECT 
                SUM(quantity * net_price) as total_cost,
                SUM(quantity * regular_price) as total_retail,
                COUNT(*) as total_items
            FROM inventory 
            WHERE add_date BETWEEN '{previous_year_start}' AND '{previous_year_end}'
        """
        
        # Get current year data
        current_year_data = pd.read_sql_query(current_year_query, self.conn).iloc[0]
        current_year_cost = current_year_data['total_cost'] if not pd.isna(current_year_data['total_cost']) else 0
        current_year_retail = current_year_data['total_retail'] if not pd.isna(current_year_data['total_retail']) else 0
        current_year_items = current_year_data['total_items'] if not pd.isna(current_year_data['total_items']) else 0
        
        # Get previous year data
        previous_year_data = pd.read_sql_query(previous_year_query, self.conn).iloc[0]
        previous_year_cost = previous_year_data['total_cost'] if not pd.isna(previous_year_data['total_cost']) else 0
        previous_year_retail = previous_year_data['total_retail'] if not pd.isna(previous_year_data['total_retail']) else 0
        previous_year_items = previous_year_data['total_items'] if not pd.isna(previous_year_data['total_items']) else 0
        
        # Calculate percentage changes
        cost_change_pct = ((current_year_cost - previous_year_cost) / previous_year_cost * 100) if previous_year_cost > 0 else 0
        retail_change_pct = ((current_year_retail - previous_year_retail) / previous_year_retail * 100) if previous_year_retail > 0 else 0
        items_change_pct = ((current_year_items - previous_year_items) / previous_year_items * 100) if previous_year_items > 0 else 0
        
        return {
            'current_year': current_year,
            'previous_year': previous_year,
            'current_year_cost': current_year_cost,
            'previous_year_cost': previous_year_cost,
            'current_year_retail': current_year_retail,
            'previous_year_retail': previous_year_retail,
            'current_year_items': current_year_items,
            'previous_year_items': previous_year_items,
            'cost_change_pct': cost_change_pct,
            'retail_change_pct': retail_change_pct,
            'items_change_pct': items_change_pct
        }
        
    def export_inventory_to_csv(self, file_path="inventory_export.csv", start_date=None, end_date=None, filter_field="add_date"):
        """
        Export the inventory table to a CSV file, with optional date range filters.
        
        Parameters:
        - file_path: Path where the CSV will be saved
        - start_date: Optional start date for filtering (format: YYYY-MM-DD)
        - end_date: Optional end date for filtering (format: YYYY-MM-DD)
        - filter_field: Field to apply date filtering on ('add_date' or 'last_updated')
        
        Returns a dictionary with the file path, data, row count, and export date.
        """
        # Build the query
        query = """
            SELECT 
                item_number, 
                description, 
                quantity, 
                unit,
                net_price, 
                regular_price,
                net_amount,
                label_price,
                msrp,
                upc,
                ean,
                dealer_bar_code,
                strftime('%Y-%m-%d', add_date) as add_date,
                strftime('%Y-%m-%d', last_updated) as last_updated
            FROM inventory
        """
        
        params = []
        # Add date filtering if specified
        if start_date or end_date:
            query += " WHERE "
            
            if start_date:
                query += f"{filter_field} >= ?"
                params.append(start_date)
                
            if start_date and end_date:
                query += " AND "
                
            if end_date:
                query += f"{filter_field} <= ?"
                params.append(end_date)
        
        # Add ordering
        query += " ORDER BY item_number"
        
        # Load into dataframe
        df = pd.read_sql_query(query, self.conn, params=params)
        
        # Save to CSV
        df.to_csv(file_path, index=False)
        
        # Generate descriptive file name if date filters are applied
        file_description = ""
        if start_date and end_date:
            file_description = f" ({start_date} to {end_date})"
        elif start_date:
            file_description = f" (from {start_date})"
        elif end_date:
            file_description = f" (until {end_date})"
            
        # If using custom file path, keep it as is
        if file_path == "inventory_export.csv" and file_description:
            file_name_parts = file_path.split('.')
            base_name = '.'.join(file_name_parts[:-1]) 
            extension = file_name_parts[-1]
            new_file_path = f"{base_name}{file_description}.{extension}"
            df.to_csv(new_file_path, index=False)
            file_path = new_file_path
        else:
            df.to_csv(file_path, index=False)
        
        # Return information about the export
        filter_description = ""
        if start_date or end_date:
            filter_description = f"Filtered by {filter_field}: "
            if start_date:
                filter_description += f"From {start_date}"
            if start_date and end_date:
                filter_description += f" to {end_date}"
            elif end_date:
                filter_description += f"Until {end_date}"
        
        return {
            'file_path': file_path,
            'data': df,
            'row_count': len(df),
            'export_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'filter_description': filter_description
        }
