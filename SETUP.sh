#!/bin/bash

echo "Setting up Inventory Management System..."

# Install dependencies
echo "Installing dependencies..."
npm install

# Copy shadcn/ui components (these will be added via npx if needed)
echo "To add shadcn/ui components, run:"
echo "npx shadcn@latest init"
echo "Then add components:"
echo "npx shadcn@latest add button input label select tabs toast"

# Initialize database
echo "Initializing database..."
npm run db:push

echo ""
echo "Setup complete! Run 'npm run dev' to start the app."
