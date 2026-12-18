#!/usr/bin/env python3
"""
Test script for the Indian Calendar Scraper

This script demonstrates how to use the scraper and shows sample output.
"""

import sys
import os

# Add the current directory to Python path to import our scraper
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from indian_calendar_scraper import scrape_calendar_data, save_to_csv


def test_scraper():
    """Test the scraper with a sample year."""
    print("Testing Indian Calendar Scraper...")
    print("=" * 50)
    
    # Test with a specific year (you can change this to any year)
    test_year = 2026
    
    print(f"Scraping calendar data for year: {test_year}")
    
    # Scrape the data
    events = scrape_calendar_data(test_year)
    
    if events:
        print(f"\nSuccessfully scraped {len(events)} events!")
        print("\nFirst 10 events:")
        print("-" * 30)
        
        for i, event in enumerate(events[:10]):
            print(f"{i+1:2d}. {event['date']} - {event['event_name']}")
        
        # Save to a test file
        test_filename = f"test_calendar_{test_year}.csv"
        save_to_csv(events, test_filename)
        
        print(f"\nFull data saved to: {test_filename}")
        
        # Show some statistics
        print(f"\nStatistics for {test_year}:")
        print(f"- Total events: {len(events)}")
        print(f"- First event: {events[0]['date']} - {events[0]['event_name']}")
        print(f"- Last event: {events[-1]['date']} - {events[-1]['event_name']}")
        
        # Count events by month
        months = {}
        for event in events:
            month = event['date'][3:5]  # Extract MM from DD-MM-YYYY
            months[month] = months.get(month, 0) + 1
        
        print(f"\nEvents by month:")
        for month, count in sorted(months.items()):
            month_name = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                         'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][int(month)-1]
            print(f"  {month_name}: {count} events")
            
    else:
        print("No events found or error occurred during scraping.")
        return False
    
    return True


if __name__ == "__main__":
    success = test_scraper()
    if success:
        print("\n" + "=" * 50)
        print("Test completed successfully!")
    else:
        print("\n" + "=" * 50)
        print("Test failed!")
        sys.exit(1)