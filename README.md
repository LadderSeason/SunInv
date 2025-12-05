# Inventory Management System - Node.js Version

This is a converted version of your Python/Streamlit inventory app, now built with Node.js, React, and SQLite.

## ✨ Features

- **Inventory Management**: View, search, filter inventory with barcode support
- **Counting System**: Scan items, add counts, review and finalize inventory changes
- **Reports**: View inventory statistics, low stock alerts, value calculations
- **Categories**: Organize items into categories
- **CSV Import**: Bulk import inventory from CSV files
- **Lot Tracking**: Track purchase batches with different pricing

## 🚀 Quick Start

### Prerequisites

- Node.js 18 or higher (you already have this installed!)
- That's it!

### Installation

```bash
# Navigate to the project folder
cd /path/to/inventory-nodejs

# Install dependencies
npm install

# Initialize the database
npm run db:push

# Start the development server
npm run dev
```

The app will be available at **http://localhost:5000**

## 📁 Project Structure

```
inventory-nodejs/
├── client/              # React frontend
│   ├── src/
│   │   ├── pages/      # Main pages (inventory, counting, reports, categories)
│   │   ├── components/ # UI components
│   │   └── lib/        # Utilities
│   └── index.html
├── server/              # Express backend
│   ├── index.ts        # Server entry point
│   ├── routes.ts       # API endpoints
│   ├── storage.ts      # Database operations
│   └── db.ts           # Database connection
├── shared/              # Shared types and schema
│   └── schema.ts       # Drizzle ORM schema
└── inventory.db         # SQLite database (created automatically)
```

## 🔧 Available Scripts

- `npm run dev` - Start development server (backend + frontend)
- `npm run build` - Build for production
- `npm start` - Start production server
- `npm run db:push` - Push database schema changes

## 📊 Using the App

### Inventory Page
- **View/Search Tab**: 
  - Search by item number, description, or barcode
  - Filter by stock status (all, in stock, out of stock, low stock)
  - Export results to CSV
  - Quick quantity update via barcode scan
- **Import Tab**:
  - Upload CSV files with inventory data
  - Supports standard column names (Item Number, Description, Qty, etc.)

### Counting Page
- **Scan & Count Tab**:
  - Search for items
  - Add count entries (doesn't immediately update inventory)
- **Review & Finalize Tab**:
  - Review all pending counts
  - See differences between current and new quantities
  - Finalize all counts at once or delete individual entries
  - Finalizing updates the actual inventory

### Reports Page
- View total items, inventory value, low stock alerts
- See detailed list of low stock items

### Categories Page
- Create categories to organize inventory
- Delete categories
- (Item assignment feature can be added)

## 🔄 CSV Import Format

Your CSV should have these columns (case-insensitive):

```
Item Number,Description,Qty,U/M,Regular Price,NetPrice,NetAmount,LabelPrice,MSRP,UPC,EAN,Dealer Bar Code
11133-08-20,"Kenda Tire",5,Each,19.49,19.49,19.49,22.99,33.99,47853643138,,
```

## 🆚 Differences from Python Version

### Same Features:
✅ All core functionality preserved
✅ Search, filter, import, export
✅ Counting system
✅ Barcode scanning
✅ Reports and categories

### Improvements:
- Modern React UI with Tailwind CSS
- RESTful API architecture
- Better separation of concerns
- Ready for mobile integration
- Can add Firebase later for cloud sync
- Uses SQLite (simpler than PostgreSQL for local use)

### Simplified:
- Removed some advanced Python-specific features
- Streamlined UI (easier to extend)
- Focus on core workflows

## 🔮 Next Steps

### Add Phone Access (Future):
1. Set up Firebase (when you're ready)
2. Deploy backend to a server or use Firebase Functions
3. Build a React Native mobile app or Progressive Web App

### Integration with Notebook Translator:
- Export sales data from notebook translator
- Import into this system to adjust inventory
- Compare notebook data vs actual inventory

## 🐛 Troubleshooting

**Database error:**
- Run `npm run db:push` to create/update tables

**Port 5000 already in use:**
- Change PORT in server/index.ts or stop other apps using port 5000

**Import fails:**
- Check CSV format matches expected columns
- Ensure file is valid UTF-8 CSV

## 💾 Database Location

Your database file is `inventory.db` in the project root. To back up your data, just copy this file!

## 🎯 Migration from Python App

If you want to import your existing Python SQLite data:

1. Your Python database is at: `/Users/sunflowerbicyclerepair/Desktop/Sint/Sint/inventory.db`
2. You can copy it to this project folder (backup the new one first!)
3. Or export from Python as CSV and import here

The schemas are similar enough that data should transfer with minimal issues.

---

**Questions?** Just ask! This is a complete working replacement for your Python app, ready to build on top of.
