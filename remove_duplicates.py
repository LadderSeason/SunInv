#!/usr/bin/env python3

import pandas as pd
import os

def remove_duplicates_from_csv(file_path):
    """
    Remove duplicate entries from a CSV file based on the first column value.
    
    Args:
        file_path (str): Path to the CSV file to process
    
    Returns:
        int: Number of duplicate rows removed
    """
    print(f"Processing {file_path}...")
    
    # Read the CSV file
    df = pd.read_csv(file_path)
    
    # Count rows before removing duplicates
    rows_before = len(df)
    print(f"Original file contains {rows_before} rows.")
    
    # Create a backup of the original file
    backup_path = file_path + '.backup'
    if not os.path.exists(backup_path):
        df.to_csv(backup_path, index=False)
        print(f"Backup created at {backup_path}")
    
    # Identify duplicate rows (based on Item Number which is the first column)
    item_number_col = df.columns[0]
    duplicates = df[df.duplicated(subset=[item_number_col], keep='first')]
    
    # Print information about duplicates
    if not duplicates.empty:
        print(f"Found {len(duplicates)} duplicate entries:")
        for idx, row in duplicates.iterrows():
            print(f"  - {row[item_number_col]}: {row[df.columns[1]]}")
    
    # Remove duplicates, keeping the first occurrence
    df_deduped = df.drop_duplicates(subset=[item_number_col], keep='first')
    
    # Count rows after removing duplicates
    rows_after = len(df_deduped)
    rows_removed = rows_before - rows_after
    
    # Save the deduplicated data back to the file
    df_deduped.to_csv(file_path, index=False)
    
    print(f"Removed {rows_removed} duplicate rows.")
    print(f"Deduplicated file saved to {file_path}")
    
    return rows_removed

if __name__ == "__main__":
    # Process the inventory.csv file
    remove_duplicates_from_csv('inventory.csv')
    
    # You can add more files here if needed
    # remove_duplicates_from_csv('another_file.csv')