import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from database import Database
from inventory_manager import InventoryManager
from reports import ReportGenerator
import io
import os
from datetime import datetime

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
        # Search and Display
        col1, col2 = st.columns([3, 1])
        with col1:
            search_term = st.text_input("Search inventory (Item #, Description, or Barcode)")
        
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
        
        inventory_data = inventory_manager.search_inventory(search_term)
        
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
        
        # Create a layout with 4 columns
        col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
        
        # First column: Barcode/UPC field with focus
        with col1:
            barcode = st.text_input("Barcode/UPC", key="update_barcode", 
                                  placeholder="Scan or enter barcode")
        
        # If barcode is entered, try to find the item
        if barcode:
            barcode_item = inventory_manager.lookup_barcode(barcode)
            if not barcode_item.empty:
                item_to_update = barcode_item['item_number'].iloc[0]
                item_data = barcode_item
                current_qty = int(item_data['quantity'].iloc[0]) if not pd.isna(item_data['quantity'].iloc[0]) else 0
                with col3:
                    st.text(f"Item: {item_data['item_number'].iloc[0]}")
                    st.text(f"Current: {current_qty}")
            else:
                with col3:
                    st.error("Item not found")
                item_to_update = ""
        else:
            # If no barcode, allow manual item entry
            with col2:
                item_to_update = st.text_input("Item Number", key="update_item_number")
            
            if item_to_update:
                item_data = inventory_manager.search_inventory(item_to_update)
                if not item_data.empty:
                    current_qty = int(item_data['quantity'].iloc[0]) if not pd.isna(item_data['quantity'].iloc[0]) else 0
                    with col3:
                        st.text(f"Current: {current_qty}")
        
        # Quantity field always shown in the third column
        with col3:
            new_qty = st.number_input("New Quantity", min_value=0, 
                                    value=current_qty, 
                                    key="new_quantity")
        
        # Update button in the fourth column
        with col4:
            update_button = st.button("Update Quantity")
            if update_button and item_to_update and not item_data.empty:
                try:
                    inventory_manager.update_item_quantity(item_to_update, new_qty)
                    st.success(f"Added {item_to_update} to counting table with quantity {new_qty}")
                    st.info("Go to the Counting page to review and finalize this change")
                except Exception as e:
                    st.error(f"Error updating quantity: {str(e)}")
            elif update_button:
                st.error("Item not found")
    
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
    
    tab1, tab2, tab3 = st.tabs(["Scan & Count", "Auto Count", "Review & Finalize"])
    
    with tab1:
        # Top section with search, count entry, and submit button all in one row
        search_col, count_col, button_col = st.columns([5, 2, 2])
        
        with search_col:
            # Universal search across all fields
            search_term = st.text_input("Search by item #, description, barcode, or EAN", 
                                      placeholder="Enter any part of item #, description, barcode or EAN...")
        
        # Initialize quantity value for the number input
        new_quantity_value = 0
        selected_item_number = None
        
        # Container for item details
        item_details_container = st.container()
        
        if search_term:
            # Search across all fields simultaneously
            search_results = inventory_manager.search_inventory_universal(search_term)
            
            if not search_results.empty:
                if len(search_results) == 1:
                    # If only one result, show it directly
                    item = search_results
                    selected_item_number = item['item_number'].iloc[0]
                    
                    # Get current quantity for the number input
                    current_qty = int(item['quantity'].iloc[0]) if not pd.isna(item['quantity'].iloc[0]) else 0
                    new_quantity_value = current_qty
                    
                    # Display item details
                    with item_details_container:
                        st.write("Item found:", item['description'].iloc[0])
                        
                        # Create two columns for information display
                        info_col1, info_col2 = st.columns(2)
                        with info_col1:
                            st.write(f"Item #: {item['item_number'].iloc[0]}")
                            st.write(f"Current Quantity: {item['quantity'].iloc[0]}")
                        
                        with info_col2:
                            st.write(f"Unit: {item['unit'].iloc[0]}")
                            if not pd.isna(item['ean'].iloc[0]) and item['ean'].iloc[0]:
                                st.write(f"EAN: {item['ean'].iloc[0]}")
                            if not pd.isna(item['upc'].iloc[0]) and item['upc'].iloc[0]:
                                st.write(f"UPC: {item['upc'].iloc[0]}")
                
                else:
                    # If multiple results, let user select one
                    with item_details_container:
                        st.write(f"Found {len(search_results)} matching items:")
                        
                        # Create a compact display of search results
                        selection_df = search_results[['item_number', 'description', 'quantity']]
                        st.dataframe(selection_df, hide_index=True, use_container_width=True)
                        
                        # Let user select an item number from the results
                        selected_item = st.selectbox("Select an item:", search_results['item_number'].tolist())
                        
                        if selected_item:
                            # Get the full item details
                            item = search_results[search_results['item_number'] == selected_item]
                            selected_item_number = selected_item
                            
                            # Display selected item details
                            st.write("Selected item:", item['description'].iloc[0])
                            
                            # Create two columns for information display
                            info_col1, info_col2 = st.columns(2)
                            with info_col1:
                                st.write(f"Current Quantity: {item['quantity'].iloc[0]}")
                            
                            with info_col2:
                                st.write(f"Unit: {item['unit'].iloc[0]}")
                            
                            # Set quantity value for the number input
                            current_qty = int(item['quantity'].iloc[0]) if not pd.isna(item['quantity'].iloc[0]) else 0
                            new_quantity_value = current_qty
            else:
                with item_details_container:
                    st.error("No items found matching your search term")
        
        # Quantity input field next to search
        with count_col:
            new_quantity = st.number_input("New count", min_value=0, value=new_quantity_value, 
                                         key="count_field", help="Enter the new count for this item")
        
        # Button next to quantity field in the same row
        with button_col:
            # Add vertical space to align with the other fields
            st.write("")  # This creates a bit of space at the top
            add_button = st.button("Add to Count", use_container_width=True)
            
        # Process the counting action
        if add_button and selected_item_number:
            try:
                inventory_manager.add_to_counting(selected_item_number, new_quantity)
                st.success(f"Item {selected_item_number} added to counting table with quantity {new_quantity}")
            except Exception as e:
                st.error(str(e))
        elif add_button and not selected_item_number:
            st.warning("Please search and select an item first")

        # Display recent counts below the search and input area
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
        st.subheader("Auto Count (Scan = Count 1)")
        
        # Initialize session state for auto counting
        if 'scan_success' not in st.session_state:
            st.session_state.scan_success = False
            st.session_state.last_scanned_item = None
            st.session_state.last_scanned_description = None
        
        # Information message about Auto Count
        st.info("In this mode, items are automatically counted as quantity 1 when scanned. Each scan adds 1 to the counting table.")
        
        # Show success message if we just processed a scan
        if st.session_state.scan_success:
            st.success(f"Added: {st.session_state.last_scanned_item} - {st.session_state.last_scanned_description} with quantity 1")
            # Reset the success flag for next scan
            st.session_state.scan_success = False
        
        # Add JavaScript to auto-focus the input field
        autofocus_js = """
        <script>
        // Auto-focus function that targets the auto_scan_input text field
        function autofocusInput() {
            // Wait a moment for the DOM to be ready
            setTimeout(function() {
                // Target the input field by its data-testid attribute
                const inputElement = document.querySelector('input[aria-label="Scan barcode or enter search term"]');
                if (inputElement) {
                    inputElement.focus();
                    console.log("Auto-focused input field");
                } else {
                    console.log("Input field not found");
                }
            }, 500);
        }
        
        // Run the auto-focus function when page loads
        autofocusInput();
        </script>
        """
        components.html(autofocus_js, height=0)
        
        # Create a form for the barcode/search input
        with st.form(key="auto_count_form", clear_on_submit=True):
            auto_scan_input = st.text_input(
                "Scan barcode or enter search term", 
                key="auto_scan_input",
                placeholder="Scan barcode or type search term and press Enter...",
                help="Items will be automatically counted as 1 when a barcode is scanned or search term is entered"
            )
            
            # Hidden submit button that will be triggered by Enter key
            submitted = st.form_submit_button("Submit", type="primary", use_container_width=True)
        
        # Process the auto counting when form is submitted
        if submitted and auto_scan_input:
            # Search for the item
            search_results = inventory_manager.search_inventory_universal(auto_scan_input)
            
            if not search_results.empty:
                if len(search_results) == 1:
                    # If only one result, automatically count it as 1
                    item = search_results
                    item_number = item['item_number'].iloc[0]
                    description = item['description'].iloc[0]
                    
                    try:
                        # Add the item to counting with quantity 1, accumulating with existing counts
                        inventory_manager.add_to_counting(item_number, 1, accumulate=True)
                        
                        # Store success information in session state
                        st.session_state.scan_success = True
                        st.session_state.last_scanned_item = item_number
                        st.session_state.last_scanned_description = description
                        
                        # Rerun to clear input and show success message
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))
                else:
                    # If multiple items found, let user select one
                    st.write(f"Found {len(search_results)} matching items. Please select one:")
                    
                    # Create a compact display of search results
                    selection_df = search_results[['item_number', 'description', 'quantity']]
                    st.dataframe(selection_df, hide_index=True, use_container_width=True)
                    
                    # Let user select an item number from the results
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        selected_item = st.selectbox("Select an item:", search_results['item_number'].tolist(), key="auto_count_select")
                    
                    with col2:
                        st.write("")  # Space for alignment
                        st.write("")  # Space for alignment
                        if st.button("Count as 1", key="auto_count_button"):
                            if selected_item:
                                # Get the item details
                                item = search_results[search_results['item_number'] == selected_item]
                                description = item['description'].iloc[0]
                                
                                try:
                                    # Add to counting with quantity 1, accumulating with existing counts
                                    inventory_manager.add_to_counting(selected_item, 1, accumulate=True)
                                    
                                    # Store success information in session state
                                    st.session_state.scan_success = True
                                    st.session_state.last_scanned_item = selected_item
                                    st.session_state.last_scanned_description = description
                                    
                                    # Rerun to show success message
                                    st.rerun()
                                except Exception as e:
                                    st.error(str(e))
            else:
                st.error("No items found matching your search term or barcode")
        
        # Display recent counts below the search area
        st.subheader("Recent Auto Counts (Not Yet Finalized)")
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
    
    with tab3:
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
