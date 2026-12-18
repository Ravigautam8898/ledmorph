#!/usr/bin/env python3
"""
Example usage of the Indian Calendar Scraper

This script demonstrates different ways to use the scraper programmatically.
"""

import sys
import os

# Add the current directory to Python path to import our scraper
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from indian_calendar_scraper import scrape_calendar_data, save_to_csv


def example_basic_usage():
    """Example of basic usage - scrape current year."""
    print("Example 1: Basic Usage (Current Year)")
    print("-" * 40)
    
    events = scrape_calendar_data()
    print(f"Scraped {len(events)} events for current year")
    
    if events:
        print("First 5 events:")
        for i, event in enumerate(events[:5]):
            print(f"  {event['date']}: {event['event_name']}")
    
    print()


def example_specific_year():
    """Example of scraping a specific year."""
    print("Example 2: Specific Year (2025)")
    print("-" * 40)
    
    year = 2025
    events = scrape_calendar_data(year)
    print(f"Scraped {len(events)} events for {year}")
    
    if events:
        print("First 5 events:")
        for i, event in enumerate(events[:5]):
            print(f"  {event['date']}: {event['event_name']}")
    
    print()


def example_multiple_years():
    """Example of scraping multiple years."""
    print("Example 3: Multiple Years")
    print("-" * 40)
    
    years = [2024, 2025, 2026, 2027]
    
    for year in years:
        events = scrape_calendar_data(year)
        print(f"Year {year}: {len(events)} events")
        
        # Save each year to a separate file
        filename = f"indian_calendar_{year}.csv"
        save_to_csv(events, filename)
        print(f"  Saved to {filename}")
    
    print()


def example_filter_events():
    """Example of filtering events by type."""
    print("Example 4: Filter Events by Type")
    print("-" * 40)
    
    year = 2026
    events = scrape_calendar_data(year)
    
    # Filter events by keywords
    religious_events = [e for e in events if any(keyword in e['event_name'].lower() 
                                               for keyword in ['jayanti', 'puja', 'utsav', 'festival'])]
    
    islamic_events = [e for e in events if any(keyword in e['event_name'].lower() 
                                             for keyword in ['eid', 'ramadan', 'hazarat', 'muharram'])]
    
    christian_events = [e for e in events if any(keyword in e['event_name'].lower() 
                                               for keyword in ['christian', 'new year', 'good friday'])]
    
    print(f"Total events for {year}: {len(events)}")
    print(f"Religious events: {len(religious_events)}")
    print(f"Islamic events: {len(islamic_events)}")
    print(f"Christian events: {len(christian_events)}")
    
    print("\nFirst 3 religious events:")
    for event in religious_events[:3]:
        print(f"  {event['date']}: {event['event_name']}")
    
    print()


def example_save_filtered():
    """Example of saving filtered events to different files."""
    print("Example 5: Save Filtered Events")
    print("-" * 40)
    
    year = 2026
    events = scrape_calendar_data(year)
    
    # Create filtered datasets
    all_events = events
    religious_events = [e for e in events if any(keyword in e['event_name'].lower() 
                                               for keyword in ['jayanti', 'puja', 'utsav', 'festival', 'diwali', 'holi'])]
    
    # Save to different files
    save_to_csv(all_events, f"all_events_{year}.csv")
    save_to_csv(religious_events, f"religious_events_{year}.csv")
    
    print(f"Saved {len(all_events)} total events to all_events_{year}.csv")
    print(f"Saved {len(religious_events)} religious events to religious_events_{year}.csv")
    
    print()


def main():
    """Run all examples."""
    print("Indian Calendar Scraper - Examples")
    print("=" * 50)
    print()
    
    try:
        example_basic_usage()
        example_specific_year()
        example_multiple_years()
        example_filter_events()
        example_save_filtered()
        
        print("=" * 50)
        print("All examples completed successfully!")
        
    except Exception as e:
        print(f"Error running examples: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()