#!/bin/bash

# Indian Calendar Scraper - Shell Script
# =====================================

echo "Indian Calendar Scraper"
echo "======================="
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is not installed or not in PATH."
    echo "Please install Python 3.6 or higher from https://www.python.org/downloads/"
    exit 1
fi

# Check if required packages are installed
python3 -c "import requests, bs4" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing required packages..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "Failed to install required packages."
        echo "Please install them manually: pip3 install requests beautifulsoup4 lxml"
        exit 1
    fi
fi

echo "Available options:"
echo "1. Scrape current year (default)"
echo "2. Scrape specific year"
echo "3. Custom output file"
echo

read -p "Enter your choice (1-3) or press Enter for default: " choice

case $choice in
    1)
        echo "Scraping current year..."
        python3 indian_calendar_scraper.py
        ;;
    2)
        read -p "Enter year to scrape: " year
        python3 indian_calendar_scraper.py "$year"
        ;;
    3)
        read -p "Enter year to scrape (optional, press Enter for current year): " year
        read -p "Enter output filename: " output
        
        if [ -z "$year" ]; then
            python3 indian_calendar_scraper.py "$output"
        else
            python3 indian_calendar_scraper.py "$year" "$output"
        fi
        ;;
    *)
        echo "Scraping current year (default)..."
        python3 indian_calendar_scraper.py
        ;;
esac

echo
echo "Scraping completed!"
echo

# Make the script executable
chmod +x "$0" 2>/dev/null