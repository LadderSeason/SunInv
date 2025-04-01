import streamlit as st
import pandas as pd
from database import Database
from inventory_manager import InventoryManager
from reports import ReportGenerator
import io
import os
import time
from datetime import datetime

# Initialize session state variables for real-time search
if 'last_search_time' not in st.session_state:
    st.session_state.last_search_time = time.time()
    
if 'last_search_query' not in st.session_state:
    st.session_state.last_search_query = ""
    
if 'debounce_time' not in st.session_state:
    st.session_state.debounce_time = 0.3  # 300ms debounce

# Function for "search as you type" behavior
def search_as_you_type(search_term, key_prefix="default"):
    """
    Helper function to implement "search as you type" behavior in Streamlit.
    Returns True if search should be performed, False otherwise.
    """
    # Initialize session state for this specific search input if not exists
    if f"{key_prefix}_prev_search" not in st.session_state:
        st.session_state[f"{key_prefix}_prev_search"] = ""
    
    # Always search on first load
    if st.session_state[f"{key_prefix}_prev_search"] == "" and search_term != "":
        st.session_state[f"{key_prefix}_prev_search"] = search_term
        return True
        
    # If search term changed, do a real-time search
    if st.session_state[f"{key_prefix}_prev_search"] != search_term:
        # Update previous search term
        st.session_state[f"{key_prefix}_prev_search"] = search_term
        
        # Get current time
        current_time = time.time()
        
        # If it's been more than debounce_time since last search, perform search
        if current_time - st.session_state.last_search_time > st.session_state.debounce_time:
            st.session_state.last_search_time = current_time
            st.session_state.last_search_query = search_term
            return True
            
    # Don't perform search if the conditions above weren't met
    return False

# Initialize database and managers
db = Database()
inventory_manager = InventoryManager(db)
report_generator = ReportGenerator(inventory_manager)

st.set_page_config(page_title="Inventory Management System", layout="wide")

# Sidebar navigation
page = st.sidebar.selectbox(
    "Navigate", 
    ["Inventory", "Counting", "Reports", "Export Data"]
)

if page == "Inventory":
    st.title("Inventory Management")
    
    tab1, tab2 = st.tabs(["View/Search Inventory", "Add/Import Inventory"])
    
    with tab1:
        # Search and Display with real-time search-as-you-type
        col1, col2 = st.columns([3, 1])
        with col1:
            st.write("### Search Inventory")
            search_term = st.text_input("Search by item #, description, barcode, or EAN",
                                      placeholder="Start typing to search...",
                                      key="inventory_search",
                                      on_change=lambda: st.rerun())
            
            # Search as you type implementation - will automatically rerun on keypress
            perform_search = search_as_you_type(search_term, key_prefix="inventory")
            
            if search_term:
                st.write(f"Searching for: '{search_term}'")
                
                # Force rerun on each keypress until full search is performed
                if not perform_search and time.time() - st.session_state.last_search_time < 2.0:
                    st.rerun()
        
        with col2:
            if st.button("Export Inventory to CSV"):
                export_result = inventory_manager.export_inventory_csv()
                st.success(f"Exported {export_result['row_count']} items to CSV")
                
                # Provide download button
                st.download_button(
                    label="Download CSV file",
                    data=open(export_result['file_path'], 'rb').read(),
                    file_name=export_result['file_path'],
                    mime='text/csv'
                )
        
        # Use the universal search that searches across all fields
        inventory_data = inventory_manager.search_inventory_universal(search_term)
        
        # Show result count
        if search_term:
            if not inventory_data.empty:
                st.write(f"Found {len(inventory_data)} items matching your search")
            else:
                st.warning("No items found matching your search term")
        
        st.dataframe(
            inventory_data,
            column_config={
                "item_number": "Item Number",
                "description": "Description",
                "quantity": "Quantity",
                "unit": "Unit",
                "regular_price": st.column_config.NumberColumn("Regular Price", format="$%.2f"),
                "net_price": st.column_config.NumberColumn("Net Price", format="$%.2f"),
                "net_amount": st.column_config.NumberColumn("Net Amount", format="$%.2f"),
                "label_price": st.column_config.NumberColumn("Label Price", format="$%.2f"),
                "msrp": st.column_config.NumberColumn("MSRP", format="$%.2f"),
                "upc": "UPC",
                "ean": "EAN",
                "dealer_bar_code": "Dealer Bar Code",
                "last_updated": "Last Updated"
            },
            hide_index=True,
            use_container_width=True
        )
        
        # Quick quantity update section
        st.subheader("Quick Quantity Update")
        
        # Initialize variables
        item_data = pd.DataFrame()
        barcode_item = pd.DataFrame()
        current_qty = 0
        new_qty = 0
        item_to_update = ""
        
        # Create a layout with 3 columns (simplified)
        col1, col2, col3 = st.columns([2, 1, 1])
        
        # First column: Combined search field that works with both barcode and item number
        with col1:
            search_input = st.text_input("Scan barcode or enter item #/description", 
                                       key="quick_update_search", 
                                       placeholder="Scan barcode or start typing to search...",
                                       on_change=lambda: st.rerun())
            
            # Search as you type implementation - will automatically rerun on keypress
            perform_search = search_as_you_type(search_input, key_prefix="quick_update")
            
            # Force rerun on each keypress until full search is performed
            if search_input and not perform_search and time.time() - st.session_state.last_search_time < 2.0:
                st.rerun()
        
        # Process the search input - this will handle any type of input (barcode, item #, description)
        search_results = None
        if search_input:
            # First try barcode lookup (exact match)
            barcode_result = inventory_manager.lookup_barcode(search_input)
            
            if not barcode_result.empty:
                # If barcode found, use that result
                search_results = barcode_result
                st.success(f"Barcode matched: {search_results['description'].iloc[0]}")
            else:
                # Otherwise, try universal search
                search_results = inventory_manager.search_inventory_universal(search_input)
                
                if not search_results.empty:
                    if len(search_results) == 1:
                        # Single result found
                        st.success(f"Item found: {search_results['description'].iloc[0]}")
                    else:
                        # Multiple results - show a compact selector
                        st.write(f"Found {len(search_results)} matching items:")
                        selected_item = st.selectbox(
                            "Select item:",
                            search_results['item_number'].tolist(),
                            format_func=lambda x: f"{x} - {search_results[search_results['item_number'] == x]['description'].iloc[0][:40]}...",
                            key="quick_update_select"
                        )
                        search_results = search_results[search_results['item_number'] == selected_item]
                        st.success(f"Selected: {search_results['description'].iloc[0]}")
        
        # If we have valid search results, display the quantity update UI
        if search_results is not None and not search_results.empty:
            item_to_update = search_results['item_number'].iloc[0]
            item_data = search_results
            current_qty = int(item_data['quantity'].iloc[0]) if not pd.isna(item_data['quantity'].iloc[0]) else 0
            
            # Display item details
            details_col1, details_col2 = st.columns(2)
            with details_col1:
                st.write(f"**Item #:** {item_data['item_number'].iloc[0]}")
                st.write(f"**Current Qty:** {current_qty} {item_data['unit'].iloc[0]}")
            
            with details_col2:
                if not pd.isna(item_data['ean'].iloc[0]) and item_data['ean'].iloc[0]:
                    st.write(f"**EAN:** {item_data['ean'].iloc[0]}")
                if not pd.isna(item_data['upc'].iloc[0]) and item_data['upc'].iloc[0]:
                    st.write(f"**UPC:** {item_data['upc'].iloc[0]}")
            
            # Quantity input and update button
            update_col1, update_col2 = st.columns([1, 2])
            with update_col1:
                new_qty = st.number_input("New Quantity", min_value=0, 
                                        value=current_qty, 
                                        key="quick_new_quantity")
            
            with update_col2:
                update_button = st.button("Update Quantity", key="quick_update_btn")
                if update_button:
                    try:
                        inventory_manager.update_item_quantity(item_to_update, new_qty)
                        st.success(f"Added {item_to_update} to counting table with quantity {new_qty}")
                        st.info("Go to the Counting page to review and finalize this change")
                    except Exception as e:
                        st.error(f"Error updating quantity: {str(e)}")
        
        elif search_input:  # Only show if search was attempted
            st.warning("No matching items found. Try a different search term.")
    
    with tab2:
        import_option = st.radio("Choose import method:", ["CSV File Upload", "Direct Data Paste"])
        
        if import_option == "CSV File Upload":
            uploaded_file = st.file_uploader("Import Inventory CSV", type=['csv'])
            if uploaded_file is not None:
                try:
                    count = inventory_manager.process_csv_import(uploaded_file)
                    st.success(f"Successfully imported {count} items")
                except Exception as e:
                    st.error(f"Error importing CSV: {str(e)}")
        else:
            st.write("Paste your inventory data below (CSV format with headers):")
            pasted_data = st.text_area("", height=300, 
                placeholder="Item Number,Description,Qty,U/M,Regular Price,NetPrice,NetAmount,LabelPrice,MSRP,UPC,EAN,Dealer Bar Code\n11133-08-20,\"Kenda, Kwest K193, Tire, 20''x1.50, Wire, Clincher, 60TPI, Black\",,Each,19.49,19.49,19.49,,33.99,47853643138,,")
            
            if st.button("Import Pasted Data"):
                if pasted_data:
                    try:
                        # Convert pasted data to StringIO to simulate a file
                        pasted_file = io.StringIO(pasted_data)
                        count = inventory_manager.process_csv_import(pasted_file)
                        st.success(f"Successfully imported {count} items")
                    except Exception as e:
                        st.error(f"Error importing data: {str(e)}")
                else:
                    st.warning("Please paste data before importing")

elif page == "Counting":
    st.title("Inventory Counting")
    
    tab1, tab2 = st.tabs(["Scan & Count", "Review & Finalize"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            # Universal search across all fields - real-time search as you type
            st.write("### Search Items")
            search_term = st.text_input("Search by item #, description, barcode, or EAN", 
                                       placeholder="Start typing to search...",
                                       key="universal_search",
                                       on_change=lambda: st.rerun())
            
            # Search as you type implementation - will automatically rerun on keypress
            perform_search = search_as_you_type(search_term, key_prefix="counting")
            
            # Force rerun on each keypress until full search is performed
            if search_term and not perform_search and time.time() - st.session_state.last_search_time < 2.0:
                st.rerun()
                
            # Always display search results container, it will be empty if no search term
            search_container = st.container()
            
            # Load items - empty search returns all items
            search_results = inventory_manager.search_inventory_universal(search_term)
            
            with search_container:
                if search_term:  # Only show "searching for" message if there's a search term
                    st.write(f"Searching for: '{search_term}'")
                
                if not search_results.empty:
                    if len(search_results) == 1:
                        # If only one result, show it directly
                        item = search_results
                        st.success(f"Item found: {item['description'].iloc[0]}")
                        
                        # Display item details in a formatted box
                        details_col1, details_col2 = st.columns(2)
                        with details_col1:
                            st.write(f"**Item #:** {item['item_number'].iloc[0]}")
                            st.write(f"**Current Quantity:** {item['quantity'].iloc[0]}")
                            st.write(f"**Unit:** {item['unit'].iloc[0]}")
                        with details_col2:
                            if not pd.isna(item['ean'].iloc[0]) and item['ean'].iloc[0]:
                                st.write(f"**EAN:** {item['ean'].iloc[0]}")
                            if not pd.isna(item['upc'].iloc[0]) and item['upc'].iloc[0]:
                                st.write(f"**UPC:** {item['upc'].iloc[0]}")
                        
                        st.write("---")
                        new_quantity = st.number_input("Enter new quantity", min_value=0, 
                                            value=int(item['quantity'].iloc[0]) if not pd.isna(item['quantity'].iloc[0]) else 0,
                                            key="single_item_qty")
                        if st.button("Add to Counting Table", key="add_single_item"):
                            try:
                                inventory_manager.add_to_counting(item['item_number'].iloc[0], new_quantity)
                                st.success("Item added to counting table")
                            except Exception as e:
                                st.error(str(e))
                    else:
                        # If multiple results, let user select one
                        st.write(f"Found {len(search_results)} matching items:")
                        
                        # Create a compact display of search results with alternating row colors
                        selection_df = search_results[['item_number', 'description', 'quantity', 'unit']]
                        st.dataframe(selection_df, 
                                     hide_index=True, 
                                     use_container_width=True,
                                     column_config={
                                         "item_number": "Item Number",
                                         "description": "Description",
                                         "quantity": "Current Qty",
                                         "unit": "Unit"
                                     })
                        
                        # Let user select an item number from the results
                        selected_item = st.selectbox("Select an item:", 
                                                    search_results['item_number'].tolist(),
                                                    format_func=lambda x: f"{x} - {search_results[search_results['item_number'] == x]['description'].iloc[0][:40]}...",
                                                    key="multi_item_select")
                        
                        if selected_item:
                            # Get the full item details
                            item = search_results[search_results['item_number'] == selected_item]
                            
                            st.write("---")
                            st.write(f"**Selected:** {item['description'].iloc[0]}")
                            st.write(f"**Current Quantity:** {item['quantity'].iloc[0]}")
                            st.write(f"**Unit:** {item['unit'].iloc[0]}")
                            
                            new_quantity = st.number_input("Enter new quantity", min_value=0, 
                                                value=int(item['quantity'].iloc[0]) if not pd.isna(item['quantity'].iloc[0]) else 0,
                                                key="multi_item_qty")
                            if st.button("Add to Counting Table", key="add_multi_item"):
                                try:
                                    inventory_manager.add_to_counting(selected_item, new_quantity)
                                    st.success("Item added to counting table")
                                except Exception as e:
                                    st.error(str(e))
                elif search_term:  # Only show error if search term was entered
                    st.warning("No items found matching your search term")

        with col2:
            st.subheader("Recent Counts (Not Yet Finalized)")
            counting_data = inventory_manager.get_counting_not_finalized()
            st.dataframe(
                counting_data,
                column_config={
                    "count_date": "Count Date",
                    "item_number": "Item Number",
                    "description": "Description",
                    "quantity": "New Quantity",
                    "current_quantity": "Current Inventory Qty"
                },
                hide_index=True,
                use_container_width=True
            )
    
    with tab2:
        st.subheader("Finalize Inventory Counting")
        
        counting_data = inventory_manager.get_counting_not_finalized()
        if not counting_data.empty:
            st.write(f"You have {len(counting_data)} items ready to be merged into the main inventory.")
            st.dataframe(
                counting_data,
                column_config={
                    "count_date": "Count Date",
                    "item_number": "Item Number",
                    "description": "Description",
                    "quantity": "New Quantity",
                    "current_quantity": "Current Inventory Qty"
                },
                hide_index=True,
                use_container_width=True
            )
            
            if st.button("Merge Counts into Inventory"):
                try:
                    updated_count = inventory_manager.merge_counting_to_inventory()
                    st.success(f"Successfully updated {updated_count} items in inventory")
                except Exception as e:
                    st.error(f"Error merging data: {str(e)}")
        else:
            st.info("No items in the counting table. Use the 'Scan & Count' tab to add items.")

elif page == "Reports":
    st.title("Financial Reports")
    
    report_type = st.selectbox(
        "Select Report Type",
        ["GST Report", "Income Tax Report", "Inventory Summary", "Current Year Items", "Year-over-Year Comparison"]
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
        
    elif report_type == "Current Year Items":
        current_year = datetime.now().year
        st.subheader(f"Items Added in {current_year}")
        
        current_year_items = report_generator.get_current_year_items()
        year_comparison = report_generator.get_year_comparison()
        
        # Year-over-year comparison section
        st.subheader("Year-over-Year Comparison")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                label=f"Total Items ({year_comparison['current_year']} vs {year_comparison['previous_year']})",
                value=f"{int(year_comparison['current_year_items'])}",
                delta=f"{int(year_comparison['items_change_pct'])}%" if year_comparison['previous_year_items'] > 0 else None,
                delta_color="normal"
            )
        
        with col2:
            st.metric(
                label=f"Total Cost ({year_comparison['current_year']} vs {year_comparison['previous_year']})",
                value=f"${year_comparison['current_year_cost']:,.2f}",
                delta=f"{year_comparison['cost_change_pct']:,.1f}%" if year_comparison['previous_year_cost'] > 0 else None,
                delta_color="normal"
            )
            
            st.text(f"Previous Year: ${year_comparison['previous_year_cost']:,.2f}")
        
        with col3:
            st.metric(
                label=f"Total Retail Value ({year_comparison['current_year']} vs {year_comparison['previous_year']})",
                value=f"${year_comparison['current_year_retail']:,.2f}",
                delta=f"{year_comparison['retail_change_pct']:,.1f}%" if year_comparison['previous_year_retail'] > 0 else None,
                delta_color="normal"
            )
            
            st.text(f"Previous Year: ${year_comparison['previous_year_retail']:,.2f}")
        
        # Current year summary
        st.subheader(f"Items Added in {current_year} - Summary")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Items", current_year_items['total_items'])
        
        with col2:
            st.metric("Total Cost", f"${current_year_items['total_cost']:,.2f}")
        
        with col3:
            st.metric("Total Retail Value", f"${current_year_items['total_retail_value']:,.2f}")
        
        # Detailed table
        st.subheader("Detailed List")
        st.dataframe(
            current_year_items['items'],
            column_config={
                "item_number": "Item Number",
                "description": "Description",
                "quantity": "Quantity",
                "net_price": st.column_config.NumberColumn("Cost Price", format="$%.2f"),
                "regular_price": st.column_config.NumberColumn("Retail Price", format="$%.2f"),
                "total_cost": st.column_config.NumberColumn("Total Cost", format="$%.2f"),
                "total_retail": st.column_config.NumberColumn("Total Retail", format="$%.2f"),
                "add_date": "Date Added"
            },
            hide_index=True,
            use_container_width=True
        )
        
    elif report_type == "Year-over-Year Comparison":
        st.subheader("Year-over-Year Inventory Comparison")
        
        # Get year comparison data
        year_comparison = report_generator.get_year_comparison()
        
        # Display the comparison data
        st.write(f"### Comparing {year_comparison['current_year']} with {year_comparison['previous_year']}")
        
        # Create columns for current and previous year comparison
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader(f"{year_comparison['current_year']} (Current Year)")
            st.metric("Total Items", f"{int(year_comparison['current_year_items'])}")
            st.metric("Total Cost", f"${year_comparison['current_year_cost']:,.2f}")
            st.metric("Total Retail Value", f"${year_comparison['current_year_retail']:,.2f}")
        
        with col2:
            st.subheader(f"{year_comparison['previous_year']} (Previous Year)")
            st.metric("Total Items", f"{int(year_comparison['previous_year_items'])}")
            st.metric("Total Cost", f"${year_comparison['previous_year_cost']:,.2f}")
            st.metric("Total Retail Value", f"${year_comparison['previous_year_retail']:,.2f}")
        
        # Add percentage change metrics
        st.subheader("Percentage Changes")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            change_color = "normal"
            if year_comparison['items_change_pct'] < 0:
                change_color = "inverse"
            elif year_comparison['items_change_pct'] > 0:
                change_color = "normal"
                
            st.metric(
                label="Items Count Change",
                value=f"{int(abs(year_comparison['current_year_items'] - year_comparison['previous_year_items']))}",
                delta=f"{year_comparison['items_change_pct']:,.1f}%" if year_comparison['previous_year_items'] > 0 else "N/A",
                delta_color=change_color
            )
        
        with col2:
            change_color = "normal"
            if year_comparison['cost_change_pct'] < 0:
                change_color = "inverse"
            elif year_comparison['cost_change_pct'] > 0:
                change_color = "normal"
                
            st.metric(
                label="Cost Change",
                value=f"${abs(year_comparison['current_year_cost'] - year_comparison['previous_year_cost']):,.2f}",
                delta=f"{year_comparison['cost_change_pct']:,.1f}%" if year_comparison['previous_year_cost'] > 0 else "N/A",
                delta_color=change_color
            )
        
        with col3:
            change_color = "normal"
            if year_comparison['retail_change_pct'] < 0:
                change_color = "inverse"
            elif year_comparison['retail_change_pct'] > 0:
                change_color = "normal"
                
            st.metric(
                label="Retail Value Change",
                value=f"${abs(year_comparison['current_year_retail'] - year_comparison['previous_year_retail']):,.2f}",
                delta=f"{year_comparison['retail_change_pct']:,.1f}%" if year_comparison['previous_year_retail'] > 0 else "N/A",
                delta_color=change_color
            )
        
        # Add explanatory text for tax reporting
        st.info("""
        This report is designed to assist with Canadian income tax reporting by comparing inventory values
        between the current and previous tax year. Use these figures to help calculate the value of inventory
        for reporting purposes on your T2125 form or corporate tax returns.
        """)
        
    else:  # Inventory Summary
        inventory_report = inventory_manager.generate_inventory_report()
        st.subheader("Inventory Summary")
        st.metric("Total Items", inventory_report['total_items'])
        st.metric("Total Value", f"${inventory_report['total_value']:,.2f}")
        st.metric("Potential Profit", f"${inventory_report['potential_profit']:,.2f}")
        st.text(f"Last updated: {inventory_report['last_updated']}")
    
else:  # Export Data page
    st.title("Export Data")
    
    st.subheader("Export Inventory with Custom Filters")
    
    # Create date picker and filter options
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("Date Range Filters")
        start_date = st.date_input("Start Date (Optional)", value=None)
        end_date = st.date_input("End Date (Optional)", value=None)
        
    with col2:
        st.write("Filter Settings")
        filter_field = st.radio("Filter By", ["Date Added", "Last Updated"], 
                              format_func=lambda x: "Date Added" if x == "add_date" else "Last Updated",
                              index=0)
        
        # Map the selection to the database field name
        filter_field_db = "add_date" if filter_field == "Date Added" else "last_updated"
    
    # Convert date objects to strings (if they're not None)
    start_date_str = start_date.strftime('%Y-%m-%d') if start_date else None
    end_date_str = end_date.strftime('%Y-%m-%d') if end_date else None
    
    # Display a preview of what will be exported
    preview_btn = st.button("Preview Data")
    
    if preview_btn:
        export_result = inventory_manager.export_inventory_csv(
            file_path="inventory_export.csv",
            start_date=start_date_str,
            end_date=end_date_str,
            filter_field=filter_field_db
        )
        
        # Show filter description and count
        st.info(f"{export_result['row_count']} items will be exported {export_result['filter_description']}")
        
        # Preview the data
        if export_result['row_count'] > 0:
            # Show a preview of the data (first 10 rows)
            st.subheader("Data Preview (First 10 rows)")
            st.dataframe(
                export_result['data'].head(10),
                column_config={
                    "item_number": "Item Number",
                    "description": "Description",
                    "quantity": "Quantity",
                    "unit": "Unit",
                    "regular_price": st.column_config.NumberColumn("Regular Price", format="$%.2f"),
                    "net_price": st.column_config.NumberColumn("Net Price", format="$%.2f")
                },
                hide_index=True,
                use_container_width=True
            )
    
    # Add export button
    export_btn = st.button("Export to CSV")
    
    if export_btn:
        # Generate a dynamic file name based on the date filters
        file_name = "inventory_export"
        if start_date and end_date:
            file_name += f"_{start_date.strftime('%Y%m%d')}_to_{end_date.strftime('%Y%m%d')}"
        elif start_date:
            file_name += f"_from_{start_date.strftime('%Y%m%d')}"
        elif end_date:
            file_name += f"_until_{end_date.strftime('%Y%m%d')}"
        file_name += ".csv"
        
        # Export the data
        export_result = inventory_manager.export_inventory_csv(
            file_path=file_name,
            start_date=start_date_str,
            end_date=end_date_str,
            filter_field=filter_field_db
        )
        
        # Show success message
        st.success(f"Successfully exported {export_result['row_count']} items to CSV {export_result['filter_description']}")
        
        # Provide download button
        st.download_button(
            label="Download CSV file",
            data=open(export_result['file_path'], 'rb').read(),
            file_name=export_result['file_path'],
            mime='text/csv'
        )
        
    # Add helpful instructions
    with st.expander("Export Instructions"):
        st.markdown("""
        ### How to Use the Export Feature:
        
        1. **Select Date Range**: Choose optional start and/or end dates to filter inventory items.
        2. **Choose Filter Field**: Select whether to filter by the date items were added or when they were last updated.
        3. **Preview Data**: Click the Preview button to see the first 10 rows of your export.
        4. **Export to CSV**: Click the Export button to generate the CSV file for download.
        
        **Notes**:
        - Leaving both dates empty will export the entire inventory.
        - The exported file will automatically include the date range in its name for easy reference.
        - The export includes all inventory data fields: item number, description, quantity, prices, barcodes, etc.
        """)
        
    # Add export history section
    st.subheader("Previous Exports")
    
    # Get a list of CSV files in the current directory
    import glob
    csv_files = glob.glob("inventory_export*.csv")
    
    if csv_files:
        # Sort by modification time (newest first)
        csv_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        
        # Create a dataframe to display the export history
        import os
        export_history = []
        
        for file in csv_files[:10]:  # Show the 10 most recent exports
            export_history.append({
                "Filename": file,
                "Date": datetime.fromtimestamp(os.path.getmtime(file)).strftime('%Y-%m-%d %H:%M:%S'),
                "Size": f"{os.path.getsize(file) / 1024:.1f} KB"
            })
        
        # Display as a table
        st.dataframe(
            pd.DataFrame(export_history),
            column_config={
                "Filename": "File Name",
                "Date": "Export Date",
                "Size": "File Size"
            },
            hide_index=True,
            use_container_width=True
        )
        
        # Add a file selector for downloading previous exports
        selected_file = st.selectbox("Select a file to download:", csv_files)
        if selected_file:
            st.download_button(
                label="Download Selected File",
                data=open(selected_file, 'rb').read(),
                file_name=selected_file,
                mime='text/csv'
            )
    else:
        st.info("No previous exports found.")
