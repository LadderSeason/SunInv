import pandas as pd
from datetime import datetime

class ReportGenerator:
    def __init__(self, inventory_manager):
        self.inventory_manager = inventory_manager

    def generate_gst_report(self):
        inventory = self.inventory_manager.search_inventory()
        
        if inventory.empty:
            gst_report = {
                'total_inventory_value': 0.0,
                'total_retail_value': 0.0,
                'total_items': 0,
                'report_date': datetime.now().strftime('%Y-%m-%d'),
            }
        else:
            # Handle NaN values
            inventory['quantity'] = inventory['quantity'].fillna(0)
            inventory['net_price'] = inventory['net_price'].fillna(0)
            inventory['regular_price'] = inventory['regular_price'].fillna(0)
            
            gst_report = {
                'total_inventory_value': (inventory['quantity'] * inventory['net_price']).sum(),
                'total_retail_value': (inventory['quantity'] * inventory['regular_price']).sum(),
                'total_items': len(inventory),
                'report_date': datetime.now().strftime('%Y-%m-%d'),
            }
        
        return gst_report

    def generate_income_tax_report(self):
        inventory = self.inventory_manager.search_inventory()
        
        if inventory.empty:
            tax_report = {
                'inventory_cost': 0.0,
                'potential_revenue': 0.0,
                'potential_profit': 0.0,
                'report_date': datetime.now().strftime('%Y-%m-%d'),
            }
        else:
            # Handle NaN values
            inventory['quantity'] = inventory['quantity'].fillna(0)
            inventory['net_price'] = inventory['net_price'].fillna(0)
            inventory['regular_price'] = inventory['regular_price'].fillna(0)
            
            tax_report = {
                'inventory_cost': (inventory['quantity'] * inventory['net_price']).sum(),
                'potential_revenue': (inventory['quantity'] * inventory['regular_price']).sum(),
                'potential_profit': (inventory['quantity'] * 
                                   (inventory['regular_price'] - inventory['net_price'])).sum(),
                'report_date': datetime.now().strftime('%Y-%m-%d'),
            }
        
        return tax_report
        
    def get_current_year_items(self):
        """Get items added in the current year with their cost and retail value."""
        # This uses the database method directly since it requires specific SQL queries
        return self.inventory_manager.get_current_year_items()
        
    def get_year_comparison(self):
        """Get inventory value comparison between current year and previous year."""
        return self.inventory_manager.get_year_over_year_comparison()
