#!/bin/bash
# Get the app's directory
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$APP_DIR"

# Start the servers
npm run dev &
PID=$!

# Wait for server to be ready (check up to 30 seconds)
echo "Starting servers..."
for i in {1..30}; do
    if curl -s http://localhost:5002 > /dev/null 2>&1; then
        echo "Server is ready!"
        break
    fi
    echo "Waiting for server... ($i/30)"
    sleep 1
done

# Open browser
open http://localhost:5002

# When the terminal closes, kill the servers
trap "kill $PID 2>/dev/null" EXIT

# Keep the app running
wait $PID
