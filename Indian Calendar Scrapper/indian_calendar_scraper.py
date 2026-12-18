#!/usr/bin/env python3
"""
Indian Calendar Scraper for DrikPanchang.com

This script scrapes Indian calendar data from https://www.drikpanchang.com/calendars/indian/indiancalendar.html
and extracts event names with their corresponding dates.

Usage:
    python indian_calendar_scraper.py [year] [output_file]
    
    year: Optional year to scrape (default: current year)
    output_file: Optional output CSV file name (default: indian_calendar_events.csv)
"""

import requests
from bs4 import BeautifulSoup
import csv
import argparse
import re
from datetime import datetime
import sys


def get_calendar_url(year=None):
    """Generate the URL for the calendar page."""
    base_url = "https://www.drikpanchang.com/calendars/indian/indiancalendar.html"
    if year:
        return f"{base_url}?year={year}"
    return base_url


def parse_date_from_string(date_string):
    """
    Parse date from string like "January 1, 2026, Thursday"
    Returns date in DD-MM-YYYY format
    """
    # Remove day name (e.g., "Thursday") from the string
    date_part = re.sub(r',\s*[A-Za-z]+$', '', date_string)
    
    try:
        # Parse the date string
        date_obj = datetime.strptime(date_part.strip(), "%B %d, %Y")
        return date_obj.strftime("%d-%m-%Y")
    except ValueError as e:
        print(f"Error parsing date: {date_string} - {e}")
        return None


def scrape_calendar_data(year=None):
    """
    Scrape calendar data from DrikPanchang website.
    
    Args:
        year (int): Year to scrape data for (optional)
    
    Returns:
        list: List of dictionaries with 'date' and 'event_name' keys
    """
    url = get_calendar_url(year)
    print(f"Scraping calendar data from: {url}")
    
    try:
        # Set a user agent to avoid being blocked
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=(5, 20))
        response.raise_for_status()  # Raise an exception for bad status codes
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find all event elements
        # Based on the HTML structure provided, events are in <a> tags with class "dpEvent"
        event_elements = soup.find_all('a', class_='dpEvent')
        
        events = []
        
        for event in event_elements:
            try:
                # Extract event name from the div with class containing "dpEventName"
                event_name_div = event.find('div', class_=lambda x: x and 'dpEventName' in x)
                if event_name_div:
                    event_name = event_name_div.get_text(strip=True)
                else:
                    continue  # Skip if no event name found
                
                # Extract date from the div with class "dpEventGregDate"
                date_div = event.find('div', class_='dpEventGregDate')
                if date_div:
                    date_text = date_div.get_text(strip=True)
                    formatted_date = parse_date_from_string(date_text)
                    
                    if formatted_date:
                        events.append({
                            'date': formatted_date,
                            'event_name': event_name
                        })
                else:
                    print(f"Warning: No date found for event: {event_name}")
                    
            except Exception as e:
                print(f"Error processing event: {e}")
                continue
        
        print(f"Successfully scraped {len(events)} events")
        return events
        
    except requests.RequestException as e:
        print(f"Error fetching data from {url}: {e}")
        return []
    except Exception as e:
        print(f"Error parsing HTML: {e}")
        return []


def save_to_csv(events, filename):
    """Save events to a CSV file."""
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['date', 'event_name']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for event in events:
                writer.writerow(event)
        
        print(f"Data saved to {filename}")
        
    except Exception as e:
        print(f"Error saving to CSV: {e}")


def main():
    """Main function to handle command line arguments and run the scraper."""
    parser = argparse.ArgumentParser(description='Scrape Indian calendar events from DrikPanchang.com')
    parser.add_argument('year', nargs='?', type=int, help='Year to scrape (optional, defaults to current year)')
    parser.add_argument('output', nargs='?', default='indian_calendar_events.csv', help='Output CSV file name (optional)')
    
    args = parser.parse_args()
    
    # If no year provided, use current year
    year = args.year
    if not year:
        year = datetime.now().year
        print(f"No year specified, using current year: {year}")
    
    # Scrape the data
    events = scrape_calendar_data(year)
    
    if not events:
        print("No events found or error occurred during scraping.")
        sys.exit(1)
    
    # Save to CSV
    output_file = args.output
    save_to_csv(events, output_file)
    
    print(f"\nScraping completed successfully!")
    print(f"Found {len(events)} events for year {year}")
    print(f"Data saved to: {output_file}")


if __name__ == "__main__":
    main()