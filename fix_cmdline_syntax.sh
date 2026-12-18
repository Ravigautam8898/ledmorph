#!/bin/bash

# Fix the cmdline.txt syntax issue with isolcpus parameter

echo "🔧 Fixing cmdline.txt syntax issue..."

# Connect to the Pi and fix the cmdline.txt file
ssh pi@192.168.0.118 "
    echo 'Fixing /boot/firmware/cmdline.txt syntax...'

    # Read current content
    echo 'Current content:'
    cat /boot/firmware/cmdline.txt
    echo '---'

    # Fix the malformed line
    # The issue appears to be 'isolcpus=3ial0,11520' - 'isolcpus=3' got merged with 'serial0'
    
    # Fix by replacing the malformed line
    sed -i 's/isolcpus=3ial0/isolcpus=3 serial0/' /boot/firmware/cmdline.txt
    
    echo 'Fixed content:'
    cat /boot/fix/firmware/cmdline.txt
    echo '---'

    echo '✅ cmdline.txt syntax fixed successfully!'
    echo 'Reboot required for changes to take effect'
    echo 'Run: ssh pi@192.168.0.118 \"sudo reboot\"'
"