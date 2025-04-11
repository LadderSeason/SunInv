import pandas as pd
from datetime import datetime

class InventoryManager:
    def __init__(self, database):
        self.db = database

    def process_csv_import(self, csv_data):
        try:
            return self.db.import_csv(csv_data)
        except Exception as e:
            raise Exception(f"Error importing CSV: {str(e)}")

    def search_inventory(self, search_term=None):
        return self.db.get_inventory(search_term)

    def update_item_quantity(self, item_number, quantity):
        try:
            quantity = int(quantity)
            self.db.update_quantity(item_number, quantity)
            return True
        except ValueError:
            raise Exception("Quantity must be a valid number")
        except Exception as e:
            raise Exception(f"Error updating quantity: {str(e)}")
            
    def add_to_counting(self, item_number, quantity, accumulate=False):
        try:
            quantity = int(quantity)
            self.db.add_to_counting(item_number, quantity, accumulate)
            return True
        except ValueError:
            raise Exception("Quantity must be a valid number")
        except Exception as e:
            raise Exception(f"Error adding to counting: {str(e)}")

    def lookup_barcode(self, barcode):
        return self.db.get_item_by_barcode(barcode)
        
    def search_inventory_universal(self, search_term):
        """Search inventory across all key fields simultaneously (item_number, description, EAN, UPC, barcode)."""
        return self.db.search_inventory_universal(search_term)

    def generate_inventory_report(self):
        inventory = self.db.get_inventory()
        value_data = self.db.get_inventory_value()
        
        # Handle case where inventory is empty
        if inventory.empty or value_data['total_value'].iloc[0] is None:
            report = {
                'total_items': 0,
                'total_value': 0.0,
                'potential_profit': 0.0,
                'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        else:
            report = {
                'total_items': len(inventory),
                'total_value': value_data['total_value'].iloc[0],
                'potential_profit': value_data['potential_profit'].iloc[0],
                'last_updated': inventory['last_updated'].max()
            }
        
        return report

    def get_counting_history(self):
        return self.db.get_counting_history()
        
    def get_counting_not_finalized(self):
        return self.db.get_counting_not_finalized()
        
    def merge_counting_to_inventory(self):
        try:
            count = self.db.merge_counting_to_inventory()
            return count
        except Exception as e:
            raise Exception(f"Error merging counting to inventory: {str(e)}")
            
    def get_current_year_items(self):
        """Get items added in the current year."""
        return self.db.get_current_year_items()
        
    def get_year_over_year_comparison(self):
        """Get inventory value comparison between current year and previous year."""
        return self.db.get_year_comparison()
        
    def export_inventory_csv(self, file_path="inventory_export.csv", start_date=None, end_date=None, filter_field="add_date"):
        """
        Export inventory to a CSV file with optional date range filtering.
        
        Parameters:
        - file_path: Path where the CSV will be saved
        - start_date: Optional start date for filtering (format: YYYY-MM-DD)
        - end_date: Optional end date for filtering (format: YYYY-MM-DD)
        - filter_field: Field to apply date filtering on ('add_date' or 'last_updated')
        """
        return self.db.export_inventory_to_csv(file_path, start_date, end_date, filter_field)
