import streamlit as st
import pandas as pd
from database import Database
from inventory_manager import InventoryManager
from reports import ReportGenerator
import io

# Initialize database and managers
db = Database()
inventory_manager = InventoryManager(db)
report_generator = ReportGenerator(inventory_manager)

st.set_page_config(page_title="Inventory Management System", layout="wide")

# Sidebar navigation
page = st.sidebar.selectbox(
    "Navigate", 
    ["Inventory", "Counting", "Reports"]
)

if page == "Inventory":
    st.title("Inventory Management")
    
    # CSV Import
    uploaded_file = st.file_uploader("Import Inventory CSV", type=['csv'])
    if uploaded_file is not None:
        try:
            count = inventory_manager.process_csv_import(uploaded_file)
            st.success(f"Successfully imported {count} items")
        except Exception as e:
            st.error(f"Error importing CSV: {str(e)}")

    # Search and Display
    search_term = st.text_input("Search inventory (Item #, Description, or Barcode)")
    inventory_data = inventory_manager.search_inventory(search_term)
    
    st.dataframe(
        inventory_data,
        column_config={
            "item_number": "Item Number",
            "description": "Description",
            "quantity": "Quantity",
            "regular_price": st.column_config.NumberColumn("Regular Price", format="$%.2f"),
            "net_price": st.column_config.NumberColumn("Net Price", format="$%.2f"),
            "last_updated": "Last Updated"
        },
        hide_index=True
    )

elif page == "Counting":
    st.title("Inventory Counting")
    
    col1, col2 = st.columns(2)
    
    with col1:
        barcode = st.text_input("Scan or enter barcode")
        if barcode:
            item = inventory_manager.lookup_barcode(barcode)
            if not item.empty:
                st.write("Item found:", item['description'].iloc[0])
                quantity = st.number_input("Enter quantity", min_value=0)
                if st.button("Update Quantity"):
                    try:
                        inventory_manager.update_item_quantity(item['item_number'].iloc[0], quantity)
                        st.success("Quantity updated successfully")
                    except Exception as e:
                        st.error(str(e))
            else:
                st.error("Item not found")

    with col2:
        st.subheader("Recent Counts")
        counting_history = inventory_manager.get_counting_history()
        st.dataframe(
            counting_history,
            column_config={
                "count_date": "Count Date",
                "item_number": "Item Number",
                "description": "Description",
                "quantity": "Quantity"
            },
            hide_index=True
        )

else:  # Reports page
    st.title("Financial Reports")
    
    report_type = st.selectbox(
        "Select Report Type",
        ["GST Report", "Income Tax Report", "Inventory Summary"]
    )
    
    if report_type == "GST Report":
        gst_report = report_generator.generate_gst_report()
        st.subheader("GST Report")
        st.metric("Total Inventory Value", f"${gst_report['total_inventory_value']:,.2f}")
        st.metric("Total Retail Value", f"${gst_report['total_retail_value']:,.2f}")
        st.metric("Total Items", gst_report['total_items'])
        st.text(f"Report generated on: {gst_report['report_date']}")
        
    elif report_type == "Income Tax Report":
        tax_report = report_generator.generate_income_tax_report()
        st.subheader("Income Tax Report")
        st.metric("Inventory Cost", f"${tax_report['inventory_cost']:,.2f}")
        st.metric("Potential Revenue", f"${tax_report['potential_revenue']:,.2f}")
        st.metric("Potential Profit", f"${tax_report['potential_profit']:,.2f}")
        st.text(f"Report generated on: {tax_report['report_date']}")
        
    else:
        inventory_report = inventory_manager.generate_inventory_report()
        st.subheader("Inventory Summary")
        st.metric("Total Items", inventory_report['total_items'])
        st.metric("Total Value", f"${inventory_report['total_value']:,.2f}")
        st.metric("Potential Profit", f"${inventory_report['potential_profit']:,.2f}")
        st.text(f"Last updated: {inventory_report['last_updated']}")
