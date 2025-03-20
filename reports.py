import pandas as pd
from datetime import datetime

class ReportGenerator:
    def __init__(self, inventory_manager):
        self.inventory_manager = inventory_manager

    def generate_gst_report(self):
        inventory = self.inventory_manager.search_inventory()
        
        gst_report = {
            'total_inventory_value': (inventory['quantity'] * inventory['net_price']).sum(),
            'total_retail_value': (inventory['quantity'] * inventory['regular_price']).sum(),
            'total_items': len(inventory),
            'report_date': datetime.now().strftime('%Y-%m-%d'),
        }
        
        return gst_report

    def generate_income_tax_report(self):
        inventory = self.inventory_manager.search_inventory()
        
        tax_report = {
            'inventory_cost': (inventory['quantity'] * inventory['net_price']).sum(),
            'potential_revenue': (inventory['quantity'] * inventory['regular_price']).sum(),
            'potential_profit': (inventory['quantity'] * 
                               (inventory['regular_price'] - inventory['net_price'])).sum(),
            'report_date': datetime.now().strftime('%Y-%m-%d'),
        }
        
        return tax_report
