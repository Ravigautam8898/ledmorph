"""
Indian Calendar Smart Fetch Manager

Fetches Indian calendar events from DrikPanchang on startup (if missing)
and on December 31st (for the next year). No periodic polling.

Key Features:
- Startup Check: Fetches current year events if none exist
- December 31st: Fetches next year calendar on Dec 31 (if clock is running)
- Network Safety Net: Retries failed startup fetch when WiFi connects
- Smart Detection: Only fetches when events are actually needed
- Retry Mechanism: Automatic retries with exponential backoff
- Notification System: Success/failure notifications in panel loop
"""

import logging
import threading
import time
from datetime import datetime
from typing import Dict, Optional, Tuple

import requests

from ..features.notifications import NotificationType
from ..features.notifications import NotificationManager


class IndianCalendarManager:
    """Manages smart automatic fetching of Indian calendar events."""
    
    def __init__(self, settings_store, notification_manager: NotificationManager):
        self.settings_store = settings_store
        self.notification_manager = notification_manager
        self.is_running = False
        self._dec_31_timer = None
        
        # Tracks attempted fetches per day to avoid retries within the same day
        self.last_fetch_attempt = {}
        
        logging.info("Indian Calendar Manager initialized")
    
    def start(self):
        """Start the smart fetching manager."""
        if self.is_running:
            return

        self.is_running = True

        # Schedule a one-shot timer for midnight on Dec 31 (if applicable)
        self._schedule_midnight_dec_31_check()

        # Run the startup check in a background thread so the clock isn't blocked
        startup_thread = threading.Thread(target=self._check_and_fetch_on_startup, daemon=True)
        startup_thread.start()

        logging.info("Indian Calendar Manager started")

    def stop(self):
        """Stop the smart fetching manager."""
        self.is_running = False
        if self._dec_31_timer:
            self._dec_31_timer.cancel()
            self._dec_31_timer = None
        logging.info("Indian Calendar Manager stopped")
    
    def _check_and_fetch_on_startup(self):
        """Check and fetch on application startup only."""
        try:
            current_date = datetime.now()
            current_year = current_date.year
            
            # Check if current year has events
            if not self._year_has_events(current_year):
                logging.info(f"Startup check: Fetching calendar for {current_year}")
                success, new_events_count, total_events_count = self._fetch_calendar_for_year(current_year)
                
                if success:
                    logging.info(f"Startup check: Successfully fetched calendar for {current_year} ({new_events_count} new events)")
                else:
                    self.notification_manager.queue_notification(
                        f"❌ Calendar Update Failed for {current_year}",
                        NotificationType.WARNING,
                        duration=5.0,
                        priority=3
                    )
                    logging.warning(f"Startup check: Failed to fetch calendar for {current_year}")
            else:
                logging.info(f"Startup check: {current_year} already has events")
            
            # Check if December 31st is today for next year fetch
            if current_date.month == 12 and current_date.day == 31:
                self._handle_december_31_fetch(current_date)
                
        except Exception as e:
            logging.error(f"Error in startup check: {e}")
    
    def _schedule_midnight_dec_31_check(self):
        """Schedule a one-shot check for midnight on Dec 31.

        If the clock runs continuously through Dec 31 without restarting,
        this ensures next year's events are fetched at midnight.
        """
        now = datetime.now()
        # Only schedule if we're in December and it's not yet Dec 31
        if now.month == 12 and now.day < 31:
            target = datetime(now.year, 12, 31, 23, 59, 0)
            delay = (target - now).total_seconds()
            if delay > 0:
                self._dec_31_timer = threading.Timer(
                    delay, self._handle_dec_31_midnight
                )
                self._dec_31_timer.daemon = True
                self._dec_31_timer.start()
                logging.info(f"Scheduled Dec 31 midnight check in {delay / 3600:.1f} hours")

    def _handle_dec_31_midnight(self):
        """Called by the timer at midnight on Dec 31."""
        if self.is_running:
            self._handle_december_31_fetch(datetime.now())

    def _handle_december_31_fetch(self, current_date: datetime):
        """Handle automatic fetch on December 31st for next year."""
        next_year = current_date.year + 1

        # Check if we already attempted fetch today
        today_key = f"{current_date.year}-12-31"
        if self.last_fetch_attempt.get(today_key) == current_date.date():
            return

        # Check if next year already has events
        if self._year_has_events(next_year):
            logging.info(f"December 31st: {next_year} already has events, skipping fetch")
            self.last_fetch_attempt[today_key] = current_date.date()
            return

        # Perform fetch for next year
        logging.info(f"December 31st: Fetching calendar for {next_year}")
        success, new_events_count, total_events_count = self._fetch_calendar_for_year(next_year)

        if success:
            logging.info(f"December 31st: Successfully fetched calendar for {next_year} ({new_events_count} new events)")
        else:
            self.notification_manager.queue_notification(
                f"❌ Calendar Update Failed for {next_year}",
                NotificationType.WARNING,
                duration=5.0,
                priority=3
            )
            logging.warning(f"December 31st: Failed to fetch calendar for {next_year}")

        self.last_fetch_attempt[today_key] = current_date.date()

    def _year_has_events(self, year: int) -> bool:
        """Check if a specific year already has events in the calendar."""
        try:
            festivals = self.settings_store.settings.festivals
            if not festivals:
                return False
            
            # Check if any events exist for this year
            for date_key in festivals.keys():
                # Parse date to extract year
                parts = date_key.split('-')
                if len(parts) == 3:
                    # YYYY-MM-DD or DD-MM-YYYY format
                    if parts[0].isdigit() and len(parts[0]) == 4:
                        # YYYY-MM-DD format
                        event_year = int(parts[0])
                    elif parts[2].isdigit() and len(parts[2]) == 4:
                        # DD-MM-YYYY format
                        event_year = int(parts[2])
                    else:
                        continue
                    
                    if event_year == year:
                        return True
            
            return False
        except Exception as e:
            logging.error(f"Error checking events for year {year}: {e}")
            return False
    
    def _fetch_calendar_for_year(self, year: int) -> Tuple[bool, int, int]:
        """Fetch calendar for a specific year with retry mechanism.
        
        Returns:
            Tuple of (success: bool, new_events_count: int, total_events_count: int)
        """
        max_retries = 3
        retry_delay = 60  # 1 minute
        
        for attempt in range(max_retries):
            try:
                # Add retry count to avoid infinite loops
                if attempt > 0:
                    logging.info(f"Retry attempt {attempt + 1} for year {year}")
                    time.sleep(retry_delay * attempt)
                
                # Make API request to fetch calendar
                response = requests.post(
                    'http://localhost:5000/api/events/fetch-indian-calendar',
                    json={'year': year},
                    timeout=30
                )
                
                if response.ok:
                    data = response.json()
                    new_events_count = data.get('new_events_count', data.get('events_count', 0))
                    total_events_count = data.get('total_events_count', new_events_count)
                    duplicates_skipped = data.get('duplicates_skipped', 0)
                    
                    logging.info(f"Successfully fetched calendar for {year}: {total_events_count} events ({new_events_count} new, {duplicates_skipped} duplicates)")
                    return True, new_events_count, total_events_count
                    
                else:
                    error_msg = response.json().get('error', 'Unknown error')
                    logging.warning(f"Failed to fetch calendar for {year}: {error_msg}")
                    
                    # Don't retry on certain errors
                    if 'not available' in error_msg.lower() or 'importerror' in error_msg.lower():
                        return False, 0, 0
                    
            except requests.exceptions.Timeout:
                logging.warning(f"Timeout fetching calendar for {year}, attempt {attempt + 1}")
            except requests.exceptions.ConnectionError:
                logging.warning(f"Connection error fetching calendar for {year}, attempt {attempt + 1}")
            except Exception as e:
                logging.error(f"Unexpected error fetching calendar for {year}: {e}")
        
        # All retries failed
        logging.error(f"All {max_retries} attempts failed for year {year}")
        return False, 0, 0
    
    def manual_fetch(self, year: Optional[int] = None) -> bool:
        """Manual fetch for a specific year or current year."""
        if year is None:
            year = datetime.now().year
        
        logging.info(f"Manual fetch requested for year {year}")
        
        # Check if year already has events
        if self._year_has_events(year):
            self.notification_manager.queue_notification(
                f"ℹ️ Calendar Already Exists for {year}",
                NotificationType.INFO,
                duration=4.0,
                priority=4
            )
            return False
        
        # Perform fetch
        success, new_events_count, total_events_count = self._fetch_calendar_for_year(year)
        
        if not success:
            self.notification_manager.queue_notification(
                f"❌ Calendar Update Failed for {year}",
                NotificationType.WARNING,
                duration=5.0,
                priority=3
            )
        
        return success
    
    def force_fetch(self, year: Optional[int] = None) -> bool:
        """Force fetch even if events already exist for the year."""
        if year is None:
            year = datetime.now().year
        
        logging.info(f"Force fetch requested for year {year}")
        
        # Perform fetch regardless of existing events
        success, new_events_count, total_events_count = self._fetch_calendar_for_year(year)
        
        if not success:
            self.notification_manager.queue_notification(
                f"❌ Calendar Update Failed for {year}",
                NotificationType.WARNING,
                duration=5.0,
                priority=3
            )
        
        return success
    
    def get_status(self) -> Dict:
        """Get current status of the calendar manager."""
        current_year = datetime.now().year
        next_year = current_year + 1
        
        return {
            'is_running': self.is_running,
            'current_year_has_events': self._year_has_events(current_year),
            'next_year_has_events': self._year_has_events(next_year),
        }
    
    def check_and_fetch_when_connected(self):
        """Check and fetch calendar when internet is available."""
        try:
            current_date = datetime.now()
            current_year = current_date.year
            
            # Check if current year has events
            if not self._year_has_events(current_year):
                logging.info(f"Internet check: Fetching calendar for {current_year}")
                success, new_events_count, total_events_count = self._fetch_calendar_for_year(current_year)
                
                if success:
                    logging.info(f"Internet check: Successfully fetched calendar for {current_year} ({new_events_count} new events)")
                else:
                    self.notification_manager.queue_notification(
                        f"❌ Calendar Update Failed for {current_year}",
                        NotificationType.WARNING,
                        duration=5.0,
                        priority=3
                    )
                    logging.warning(f"Internet check: Failed to fetch calendar for {current_year}")
            else:
                logging.info(f"Internet check: {current_year} already has events")
                
        except Exception as e:
            logging.error(f"Error in internet check: {e}")