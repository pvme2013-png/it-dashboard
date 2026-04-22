#!/bin/bash
# Rebuild the IT dashboard from the latest CSVs in Documents/IT Access Data
# Usage: ~/IT-Dashboard/update.sh

set -e
cd "$(dirname "$0")"

python3 build.py

echo ""
echo "✅ Dashboard updated. Opening..."
open index.html
