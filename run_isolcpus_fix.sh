#!/bin/bash

# Quick fix for the SSH command typo
# Use this script to run the isolcpus setup correctly

echo "🔧 Running isolcpus setup with correct IP address"
echo "Fixing the typo: 192.160.0.118 → 192.168.0.118"

# Copy script to Pi
echo "📁 Copying script to Raspberry Pi..."
scp add_isolcpus_to_cmdline.sh pi@192.168.0.118:/tmp/

# Run the script
echo "🚀 Running isolcpus setup script..."
ssh pi@192.168.0.118 "/tmp/add_isolcpus_to_cmdline.sh"

echo "✅ Done! Remember to reboot your Pi for changes to take effect."
echo "Run: ssh pi@192.168.0.118 'sudo reboot'"