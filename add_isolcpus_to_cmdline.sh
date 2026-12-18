#!/bin/bash

# Script to add isolcpus=3 to /boot/cmdline.txt for Raspberry Pi
# This isolates CPU core 3 for better display performance

echo "🔧 Adding isolcpus=3 to /boot/cmdline.txt"
echo "This will isolate CPU core 3 for improved display performance"

# Check if running as root
if [[ $EUID -eq 0 ]]; then
    echo "⚠️  Warning: Running as root. This script should be run as a regular user."
    echo "The script will use sudo when needed."
fi

# Get current working directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Determine the correct cmdline.txt location
if [ -f "/boot/firmware/cmdline.txt" ]; then
    CMDLINE_PATH="/boot/firmware/cmdline.txt"
    echo "📁 Found cmdline.txt at: /boot/firmware/cmdline.txt"
elif [ -f "/boot/cmdline.txt" ]; then
    CMDLINE_PATH="/boot/cmdline.txt"
    echo "📁 Found cmdline.txt at: /boot/cmdline.txt"
else
    echo "❌ cmdline.txt not found in either location!"
    echo "This script should be run on a Raspberry Pi with the LED Clock system"
    exit 1
fi

# Backup current cmdline.txt
echo "💾 Creating backup of current $CMDLINE_PATH"
sudo cp "$CMDLINE_PATH" "$CMDLINE_PATH.backup.$(date +%Y%m%d_%H%M%S)"
echo "✅ Backup created: $CMDLINE_PATH.backup.$(date +%Y%m%d_%H%M%S)"

# Read current cmdline.txt
CURRENT_CMDLINE=$(sudo cat "$CMDLINE_PATH")

echo "📖 Current cmdline.txt content:"
echo "$CURRENT_CMDLINE"
echo ""

# Check if isolcpus is already present
if echo "$CURRENT_CMDLINE" | grep -q "isolcpus="; then
    echo "⚠️  isolcpus parameter already found in cmdline.txt"
    echo "Current line: $(echo "$CURRENT_CMDLINE" | grep "isolcpus=")"
    echo ""
    read -p "Do you want to update it to isolcpus=3? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "❌ Operation cancelled"
        exit 0
    fi
    
    # Update existing isolcpus parameter
    UPDATED_CMDLINE=$(echo "$CURRENT_CMDLINE" | sed 's/isolcpus=[0-9]*/isolcpus=3/')
else
    # Add isolcpus=3 parameter
    # Insert before quiet parameter if it exists, otherwise at the end
    if echo "$CURRENT_CMDLINE" | grep -q "quiet"; then
        UPDATED_CMDLINE=$(echo "$CURRENT_CMDLINE" | sed 's/quiet/isolcpus=3 quiet/')
    else
        UPDATED_CMDLINE="$CURRENT_CMDLINE isolcpus=3"
    fi
fi

echo "📝 New cmdline.txt content:"
echo "$UPDATED_CMDLINE"
echo ""

# Confirm changes
echo "🔍 Summary of changes:"
echo "• CPU core 3 will be isolated for dedicated use"
echo "• This can improve display performance by reducing CPU contention"
echo "• The isolated core won't be used by the kernel scheduler"

read -p "Do you want to apply these changes? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "💾 Writing changes to $CMDLINE_PATH"
    echo "$UPDATED_CMDLINE" | sudo tee "$CMDLINE_PATH" > /dev/null
    echo "✅ Changes applied successfully!"
    echo ""
    echo "🔄 System will need to be rebooted for changes to take effect"
    echo ""
    echo "📊 Expected benefits:"
    echo "• More consistent display frame rates"
    echo "• Reduced CPU interrupt latency for display updates"
    echo "• Better performance for LED matrix operations"
    echo ""
    echo "⚠️  Notes:"
    echo "• CPU core 3 will be unavailable for general system tasks"
    echo "• This only affects performance for CPU-intensive tasks"
    echo "• Display performance should improve noticeably"
else
    echo "❌ Operation cancelled"
    exit 0
fi

echo ""
echo "✅ Script completed!"
echo "Run 'sudo reboot' to apply the changes"