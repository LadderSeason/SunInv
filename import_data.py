from database import Database
import pandas as pd
from datetime import datetime

def import_inventory_csv():
    db = Database()
    
    try:
        # Import directly from the CSV file
        with open('inventory.csv', 'r') as csv_file:
            count = db.import_csv(csv_file)
        print(f"Successfully imported {count} items into the database")
        
        # Verify import
        inventory = pd.read_sql_query("SELECT * FROM inventory", db.conn)
        print(f"Total items in database: {len(inventory)}")
        
    except Exception as e:
        print(f"Error importing data: {str(e)}")

if __name__ == "__main__":
    import_inventory_csv()