# Indian Calendar Scraper

A Python script to scrape Indian calendar data from [DrikPanchang.com](https://www.drikpanchang.com/calendars/indian/indiancalendar.html) and save it to a CSV file.

## Features

- Scrapes Indian festival and holiday data from DrikPanchang website
- Extracts event names and dates in DD-MM-YYYY format
- Supports scraping data for any year (current year by default)
- Exports data to CSV format
- Handles network timeouts and invalid dates safely
- Command-line interface with optional parameters

## Requirements

- Python 3.6 or higher
- Required Python packages:
  - requests
  - beautifulsoup4

Note: The scraper uses Python's built-in `html.parser`, so `lxml` is not needed.

## Installation

1. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Basic Usage (Current Year)
```bash
python indian_calendar_scraper.py
```

### Specify Year
```bash
python indian_calendar_scraper.py 2025
```

### Specify Output File
```bash
python indian_calendar_scraper.py 2026 my_calendar.csv
```

### Full Command with Year and Output File
```bash
python indian_calendar_scraper.py 2027 custom_output.csv
```

## Command Line Arguments

- `year` (optional): The year to scrape data for. If not provided, uses the current year.
- `output` (optional): The output CSV file name. Defaults to `indian_calendar_events.csv`.

## Output Format

The script generates a CSV file with the following format:

```csv
date,event_name
01-01-2026,English New Year
02-01-2026,Hazarat Ali's Birthday
09-01-2026,Vivekananda Jayanti *Samvat
...
```

## Example Output

```csv
date,event_name
01-01-2026,English New Year
02-01-2026,Hazarat Ali's Birthday
09-01-2026,Vivekananda Jayanti *Samvat
14-01-2026,Makar Sankranti
14-01-2026,Maatu Pongal
15-01-2026,Kanuma Pongal
16-01-2026,Kaatthi Pongal
17-01-2026,Thai Poosam
29-01-2026,Guru Gobind Singh Jayanti
```

## How It Works

1. The script fetches the calendar page from DrikPanchang.com
2. Parses the HTML to find event elements with class `dpEvent`
3. Extracts the event name from elements with class containing `dpEventName`
4. Extracts the date from elements with class `dpEventGregDate`
5. Converts the date to DD-MM-YYYY format
6. Saves all events to a CSV file

## Notes

- The script uses a user agent to avoid being blocked by the website
- Error handling is included for network issues and parsing errors
- The script can handle different years by modifying the URL parameter
- Events are scraped from the main calendar page which contains all festivals and holidays

## Troubleshooting

If you encounter issues:

1. **Network errors**: Check your internet connection
2. **Parsing errors**: The website structure may have changed - the script may need updates
3. **Missing dependencies**: Run `pip install -r requirements.txt` to install required packages

## Legal Notice

This script is for educational and personal use only. Please respect the website's terms of service and robots.txt file. Use this script responsibly and consider the website's bandwidth when making multiple requests.