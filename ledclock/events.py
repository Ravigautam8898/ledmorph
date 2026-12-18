"""Event handling for the LED clock."""

import random
import logging
from datetime import datetime

from .greetings import get_greeting, parse_event as parse_event_value

# Import parse_event from greetings.py which handles the actual event value
# format ("BIRTHDAY:Rahul", "ANNIVERSARY:Ravi and Jyoti", "Christmas") and
# returns a proper 3-tuple (announcement, greeting_msg, is_special).
# This file no longer defines its own parse_event.


class Events:
    """Manages calendar events and greetings."""

    def __init__(self, settings, notification_manager, text_renderer, notification_font):
        self.settings = settings
        self.notification_manager = notification_manager
        self.text_renderer = text_renderer
        self.notification_font = notification_font
        self._previous_date = ""
        self._previous_hour = -1
        self._previous_greeting = ""
        self._previous_events_hash = 0
        self._last_update_time = 0.0
        self._update_throttle = 1.0  # Maximum update frequency (seconds)

    def update(self):
        # Throttle: only check at most once per second to avoid unnecessary CPU
        now_dt = datetime.now()
        current_timestamp = now_dt.timestamp()
        if current_timestamp - self._last_update_time < self._update_throttle:
            return
        self._last_update_time = current_timestamp
        now = now_dt
        """Update rotating messages for calendar/greetings and errors."""
        now = datetime.now()
        current_date = now.strftime("%m-%d")
        full_date = now.strftime("%Y-%m-%d")
        current_hour = now.hour
        events_hash = hash(tuple(sorted(self.settings.festivals.items())))
        
        # Get current greeting based on time
        current_greeting = get_greeting(current_hour)

        # Update only when greeting actually changes, date changes, or events change
        # Greeting boundaries: 5am (Morning), 12pm (Afternoon), 5pm (Evening), 8pm (Night), 11pm (Night), 12am (Night)
        if (current_date != self._previous_date or
            current_greeting != self._previous_greeting or
                events_hash != self._previous_events_hash):
            greeting = current_greeting
            event_messages = []

            show_regular = getattr(self.settings, 'show_regular_events', True)
            show_special = getattr(self.settings, 'show_special_events', True)

            # Check month-day events (special events like birthdays)
            if current_date in self.settings.festivals:
                events_str = self.settings.festivals[current_date]
                for event_value in events_str.split(';'):
                    event_value = event_value.strip()
                    if event_value:
                        announcement, greeting_msg, is_special = parse_event_value(event_value)
                        if (is_special and show_special) or (not is_special and show_regular):
                            event_messages.append((announcement, greeting_msg, is_special))

            # Check full date events (regular events with year)
            if full_date in self.settings.festivals:
                events_str = self.settings.festivals[full_date]
                for event_value in events_str.split(';'):
                    event_value = event_value.strip()
                    if event_value:
                        announcement, greeting_msg, is_special = parse_event_value(event_value)
                        if (is_special and show_special) or (not is_special and show_regular):
                            event_messages.append((announcement, greeting_msg, is_special))

            messages = []
            durations = []

            initial_delay = random.uniform(5.0, 10.0)
            messages.append(greeting)
            durations.append(3.0)

            try:
                logging.debug("Event messages for %s: %s", current_date, event_messages)
            except Exception:
                pass

            if event_messages:
                messages.append("")
                durations.append(random.uniform(5.0, 10.0))

                for idx, (announcement, event_greeting, is_special) in enumerate(event_messages):
                    base_speed = getattr(self.notification_manager, "scroll_speed", 30.0)
                    area_width = self.notification_manager.matrix.width

                    def _scroll_duration(text: str, min_duration: float = 5.0,
                                         base_speed=base_speed, area_width=area_width) -> float:
                        try:
                            text_width = self.text_renderer.measure_text_width(text, self.notification_font)
                        except Exception:
                            return min_duration

                        if base_speed <= 0 or text_width <= area_width:
                            return min_duration

                        total_distance = text_width + area_width
                        scroll_time = total_distance / base_speed
                        return max(min_duration, scroll_time)

                    messages.append(announcement)
                    durations.append(_scroll_duration(announcement, min_duration=5.0))

                    if is_special and event_greeting:
                        messages.append(event_greeting)
                        durations.append(_scroll_duration(event_greeting, min_duration=5.0))

                    if len(event_messages) > 1 and idx < len(event_messages) - 1:
                        messages.append("")
                        durations.append(random.uniform(3.0, 5.0))

            messages.append("")
            durations.append(random.uniform(5.0, 10.0))
            messages.append(greeting)
            durations.append(3.0)

            # Store base messages and set rotating messages
            self.notification_manager._base_rotating_messages = list(messages)
            self.notification_manager._base_rotating_durations = list(durations)
            self.notification_manager.set_rotating_messages(messages, durations, initial_delay=initial_delay)
            
            # Rebuild with network status if available
            if self.notification_manager._network_status:
                self.notification_manager._rebuild_rotating_messages_with_network_status()
            
            self._previous_date = current_date
            self._previous_hour = current_hour
            self._previous_greeting = current_greeting
            self._previous_events_hash = events_hash
