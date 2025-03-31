import sqlite3

def add_finalized_column():
    conn = sqlite3.connect('inventory.db')
    cursor = conn.cursor()
    
    # Check if the column already exists
    result = cursor.execute("PRAGMA table_info(counting)")
    columns = [info[1] for info in result.fetchall()]
    
    if 'finalized' not in columns:
        print("Adding 'finalized' column to counting table...")
        cursor.execute("ALTER TABLE counting ADD COLUMN finalized INTEGER DEFAULT 0")
        conn.commit()
        print("Column added successfully!")
    else:
        print("Column 'finalized' already exists, no action needed.")
    
    # Verify the schema
    print("\nCurrent counting table schema:")
    result = cursor.execute("PRAGMA table_info(counting)")
    for column in result.fetchall():
        print(column)
    
    conn.close()

if __name__ == "__main__":
    add_finalized_column()