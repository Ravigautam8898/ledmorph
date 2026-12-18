#!/bin/bash

# Manual cmdline.txt fix - run this directly on your Raspberry Pi

echo "🔧 Manual cmdline.txt syntax fix"
echo "=================================="
echo ""

# Check if we're on the Pi
if [ "$(uname -m)" != "armv7l" ] && [ "$(uname -m)" != "aarch64" ]; then
    echo "❌ This script should be run on the Raspberry Pi itself"
    echo "Connect to your Pi first: ssh pi@192.168.0.118"
    exit 1
fi

echo "✅ Running on Raspberry Pi"
echo ""

# Check if cmdline.txt exists
if [ -f "/boot/firmware/cmdline.txt" ]; then
    CMDLINE_PATH="/boot/firmware/cmdline.txt"
    echo "📁 Found cmdline.txt at: $CMDLINE_PATH"
elif [ -f "/boot/cmdline.txt" ]; then
    CMDLINE_PATH="/boot/cmdline.txt"
    echo "📁 Found cmdline.txt at: $CMDLINE_PATH"
else
    echo "❌ cmdline.txt not found!"
    exit 1
fi

echo ""
echo "📖 Current content:"
cat "$CMDLINE_PATH"
echo ""

# Create backup
echo "💾 Creating backup..."
sudo cp "$CMDLINE_PATH" "$CMDLINE_PATH.backup.manualfix"
echo "✅ Backup created: $CMDLINE_PATH.backup.manualfix"
echo ""

# Fix the syntax issue
echo "🔧 Fixing syntax issue..."
echo "Before: isolcpus=3ial0"
echo "After:  isolcpus=3 serial0"
echo ""

# Apply the fix
sudo sed -i 's/isolcpus=3ial0/isolcpus=3 serial0/' "$CMDLINE_PATH"

echo "📝 Fixed content:"
cat "$CMDLINE_PATH"
echo ""

# Verify the fix
if grep -q 'isolcpus=3 serial0' "$CMDLINE_PATH"; then
    echo "✅ Fix successful! isolcpus=3 serial0 found"
else
    echo "❌ Fix failed, trying alternative method..."
    
    # Alternative fix
    echo "Trying alternative fix..."
    sudo sed -i 's/isolcpus=3ial0/isolcpus=3 serial0/' "$CMDLINE_PATH"
    
    echo "Content after alternative fix:"
    cat "$CMDLINE_PATH"
    echo ""
fi

echo "=== Verification ==="
echo "Checking for isolcpus parameter:"
grep 'isolcpus' "$CMDLINE_PATH"
echo ""

echo "✅ cmdline.txt syntax fix completed!"
echo ""
echo "⚠️  IMPORTANT: Reboot required for changes to take effect"
echo "Run: sudo reboot"
echo ""
echo "After reboot, verify with:"
echo "cat /boot/firmware/cmdline.txt | grep isolcpus"