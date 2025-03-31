from database import Database
from inventory_manager import InventoryManager
import pandas as pd

def test_counting_functionality():
    db = Database()
    inventory_manager = InventoryManager(db)
    
    try:
        # 1. First, let's look up an item by its barcode (UPC)
        test_barcode = "47853643138"  # This is from the first item in your CSV
        item = inventory_manager.lookup_barcode(test_barcode)
        
        if not item.empty:
            print(f"Found item by barcode: {item['description'].iloc[0]}")
            
            # 2. Add to counting table
            item_number = item['item_number'].iloc[0]
            new_quantity = 10  # Setting a test quantity
            inventory_manager.add_to_counting(item_number, new_quantity)
            print(f"Added item {item_number} to counting table with quantity {new_quantity}")
            
            # 3. Get counting items that are not finalized
            counting_items = inventory_manager.get_counting_not_finalized()
            print(f"\nItems in counting table (not finalized): {len(counting_items)}")
            if not counting_items.empty:
                print(counting_items[['item_number', 'description', 'quantity', 'current_quantity']])
            
            # 4. Merge counting to inventory
            updated_count = inventory_manager.merge_counting_to_inventory()
            print(f"\nMerged {updated_count} items from counting to inventory")
            
            # 5. Verify the update
            updated_item = inventory_manager.search_inventory(item_number)
            if not updated_item.empty:
                print(f"Item {item_number} now has quantity: {updated_item['quantity'].iloc[0]}")
        else:
            print(f"No item found with barcode {test_barcode}")
            
            # Let's try with a different approach - search for an item by item number
            # Let's get the first item from the database
            inventory = inventory_manager.search_inventory()
            if not inventory.empty:
                item_number = inventory['item_number'].iloc[0]
                print(f"\nTrying with item number: {item_number}")
                
                # Add to counting
                new_quantity = 15
                inventory_manager.add_to_counting(item_number, new_quantity)
                print(f"Added item {item_number} to counting table with quantity {new_quantity}")
                
                # Merge counting to inventory
                updated_count = inventory_manager.merge_counting_to_inventory()
                print(f"Merged {updated_count} items from counting to inventory")
                
                # Verify the update
                updated_item = inventory_manager.search_inventory(item_number)
                print(f"Item {item_number} now has quantity: {updated_item['quantity'].iloc[0]}")
    
    except Exception as e:
        print(f"Error during testing: {str(e)}")

if __name__ == "__main__":
    test_counting_functionality()