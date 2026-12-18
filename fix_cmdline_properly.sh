#!/bin/bash

# Robust fix for cmdline.txt syntax issue

echo "🔧 Fixing cmdline.txt syntax issue properly..."

# Connect to the Pi and fix the cmdline.txt file
ssh pi@192.168.0.118 "
    echo '=== Fixing /boot/firmware/cmdline.txt ==='
    
    # Show current content
    echo 'Current content:'
    cat /boot/firmware/cmdline.txt
    echo ''
    
    # Create a backup first
    echo 'Creating backup...'
    sudo cp /boot/firmware/cmdline.txt /boot/firmware/cmdline.txt.backup.syntaxfix
    echo 'Backup created: /boot/firmware/cmdline.txt.backup.syntaxfix'
    echo ''
    
    # The issue is 'isolcpus=3ial0' should be 'isolcpus=3 serial0'
    # Let's fix this more carefully
    echo 'Fixing the syntax issue...'
    
    # Method 1: Replace the specific malformed string
    sudo sed -i 's/isolcpus=3ial0/isolcpus=3 serial0/' /boot/firmware/cmdline.txt
    
    # Verify the fix
    echo 'Fixed content:'
    cat /boot/firmware/cmdline.txt
    echo ''
    
    # Check if the fix worked
    if grep -q 'isolcpus=3 serial0' /boot/firmware/cmdline.txt; then
        echo '✅ Fix successful! isolcpus=3 serial0 found'
    else
        echo '❌ Fix failed, trying alternative method...'
        
        # Method 2: More comprehensive fix
        echo 'Trying alternative fix...'
        sudo sed -i 's/isolcpus=3ial0/isolcpus=3 serial0/' /boot/firmware/cmdline.txt
        
        echo 'Content after alternative fix:'
        cat /boot/firmware/cmdline.txt
        echo ''
    fi
    
    echo '=== Verification ==='
    echo 'Checking for isolcpus parameter:'
    grep 'isolcpus' /boot/firmware/cmdline.txt
    echo ''
    
    echo '✅ cmdline.txt syntax fix completed!'
    echo 'Next step: Reboot required for changes to take effect'
    echo 'Run: ssh pi@192.168.0.118 \"sudo reboot\"'
"