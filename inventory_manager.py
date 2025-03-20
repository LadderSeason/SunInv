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

    def lookup_barcode(self, barcode):
        return self.db.get_item_by_barcode(barcode)

    def generate_inventory_report(self):
        inventory = self.db.get_inventory()
        value_data = self.db.get_inventory_value()
        
        report = {
            'total_items': len(inventory),
            'total_value': value_data['total_value'].iloc[0],
            'potential_profit': value_data['potential_profit'].iloc[0],
            'last_updated': inventory['last_updated'].max()
        }
        
        return report

    def get_counting_history(self):
        return self.db.get_counting_history()
