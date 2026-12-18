#!/bin/bash

# Direct cmdline.txt fix - manual approach

echo "🔧 Direct cmdline.txt syntax fix"
echo "=================================="
echo ""

# Check if we're on the Pi
if [ "$(uname -m)" != "armv7l" ] && [ "$(uname -m)" != "aarch64" ]; then
    echo "❌ This script should be run on the Raspberry Pi itself"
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
sudo cp "$CMDLINE_PATH" "$CMDLINE_PATH.backup.directfix"
echo "✅ Backup created: $CMDLINE_PATH.backup.directfix"
echo ""

# Method 1: Use a more specific pattern
echo "🔧 Attempting fix with more specific pattern..."
sudo sed -i 's/isolcpus=3ial0/isolcpus=3 serial0/' "$CMDLINE_PATH"

# Check if it worked
if grep -q 'isolcpus=3 serial0' "$CMDLINE_PATH"; then
    echo "✅ Fix successful with sed!"
else
    echo "❌ sed method failed, trying manual edit..."
    
    # Method 2: Manual edit using echo
    echo "📝 Creating fixed content manually..."
    
    # Read current content and fix it
    CURRENT_CONTENT=$(cat "$CMDLINE_PATH")
    FIXED_CONTENT=$(echo "$CURRENT_CONTENT" | sed 's/isolcpus=3ial0/isolcpus=3 serial0/')
    
    echo "Before: $CURRENT_CONTENT"
    echo "After:  $FIXED_CONTENT"
    echo ""
    
    # Write the fixed content
    echo "$FIXED_CONTENT" | sudo tee "$CMDLINE_PATH" > /dev/null
    echo "✅ Manual fix applied!"
fi

echo ""
echo "📝 Final content:"
cat "$CMDLINE_PATH"
echo ""

# Final verification
echo "=== Final Verification ==="
if grep -q 'isolcpus=3 serial0' "$CMDLINE_PATH"; then
    echo "✅ SUCCESS: isolcpus=3 serial0 found!"
    echo ""
    echo "⚠️  IMPORTANT: Reboot required for changes to take effect"
    echo "Run: sudo reboot"
    echo ""
    echo "After reboot, verify with:"
    echo "cat /boot/firmware/cmdline.txt | grep isolcpus"
else
    echo "❌ Fix still failed. Let's try a different approach..."
    echo ""
    echo "Manual intervention required:"
    echo "1. Run: sudo nano /boot/firmware/cmdline.txt"
    echo "2. Find: isolcpus=3ial0"
    echo "3. Change to: isolcpus=3 serial0"
    echo "4. Save and exit (Ctrl+X, Y, Enter)"
    echo "5. Run: sudo reboot"
fi