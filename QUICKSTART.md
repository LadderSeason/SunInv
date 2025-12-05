# 🚀 Quick Setup Guide

## Step 1: Extract and Navigate

```bash
# Extract the zip file
# Navigate to the folder
cd inventory-nodejs
```

## Step 2: Install Everything

```bash
npm install
```

## Step 3: Add UI Components

Since this uses shadcn/ui components, you need to initialize them:

```bash
# Initialize shadcn/ui
npx shadcn@latest init

# When prompted:
# - TypeScript? Yes
# - Style? New York
# - Base color? Slate
# - CSS variables? Yes
# - Use React Server Components? No
# - Write config? Yes
# - Tailwind config location? Leave default
# - Path aliases? @/* (default)

# Add the required components
npx shadcn@latest add button input label select tabs toast
```

## Step 4: Initialize Database

```bash
npm run db:push
```

## Step 5: Run the App!

```bash
npm run dev
```

Open http://localhost:5000 in your browser!

---

## Alternative: Quick Install Script

I've included a comprehensive UI components file. After `npm install`, you can also:

1. Copy the pre-built components (I'll provide these)
2. Skip the shadcn setup
3. Just run `npm run db:push` and `npm run dev`

---

## Importing Your Existing Data

If you want to bring over data from your Python app:

**Option 1: CSV Export/Import**
1. In your Python app, export inventory to CSV
2. In the new app, go to Inventory → Import tab
3. Upload the CSV

**Option 2: Copy Database** (advanced)
1. Stop the new app
2. Copy your Python `inventory.db` to this folder
3. Run `npm run db:push` to add any missing tables
4. Restart the app

---

Need help? Just ask!
