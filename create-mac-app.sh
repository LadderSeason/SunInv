#!/bin/bash

echo "🚀 Creating Inventory System Mac App..."

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Create the app structure
mkdir -p "$SCRIPT_DIR/InventoryApp.app/Contents/MacOS"
mkdir -p "$SCRIPT_DIR/InventoryApp.app/Contents/Resources"

# Create the executable script
cat > "$SCRIPT_DIR/InventoryApp.app/Contents/MacOS/inventory" << 'EOF'
#!/bin/bash
# Get the app's directory
APP_DIR="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$APP_DIR"

# Start the servers
npm run dev &
PID=$!

# Wait a bit for servers to start
sleep 4

# Open browser
open http://localhost:5002

# When the terminal closes, kill the servers
trap "kill $PID 2>/dev/null" EXIT

# Keep the app running
wait $PID
EOF

# Make it executable
chmod +x "$SCRIPT_DIR/InventoryApp.app/Contents/MacOS/inventory"

# Create Info.plist
cat > "$SCRIPT_DIR/InventoryApp.app/Contents/Info.plist" << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>inventory</string>
    <key>CFBundleName</key>
    <string>Inventory System</string>
    <key>CFBundleIdentifier</key>
    <string>com.sunflower.inventory</string>
    <key>CFBundleVersion</key>
    <string>1.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>LSUIElement</key>
    <false/>
</dict>
</plist>
EOF

echo ""
echo "✅ SUCCESS! InventoryApp.app has been created!"
echo ""
echo "📍 Location: $SCRIPT_DIR/InventoryApp.app"
echo ""
echo "🎯 Next steps:"
echo "   1. Double-click InventoryApp.app to launch"
echo "   2. Or drag it to your Applications folder"
echo "   3. Or add it to your Dock"
echo ""
echo "💡 The app will:"
echo "   - Start the inventory system"
echo "   - Open your browser automatically"
echo "   - Run at http://localhost:5002"
echo ""
