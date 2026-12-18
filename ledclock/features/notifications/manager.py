"""Main Notification Manager class."""

import threading
import time
import logging
from datetime import datetime
from typing import Optional, Tuple
from collections import deque

from .types import NotificationType
from .priority import should_interrupt, get_notification_priority
from .messages import get_brightness_change_message, get_setting_notification
from .display import NotificationDisplay


class NotificationManager:
    """
    Manages notifications and status messages on the LED matrix.
    
    Features:
    - Temporary notifications that auto-dismiss
    - Notification queue for sequential display with priority
    - Persistent status information
    - Proper clearing to prevent ghost pixels
    - Color-coded message types
    - Smart scrolling for long text
    - Priority-based interruption and resumption
    """
    
    def __init__(self, matrix, text_renderer, status_font, status_font_metrics):
        """Initialize the notification manager."""
        self.matrix = matrix
        self.text_renderer = text_renderer
        self.status_font = status_font
        self.status_font_metrics = status_font_metrics
        
        # Initialize display handler
        self.display = NotificationDisplay(matrix, text_renderer, status_font, status_font_metrics)
        
        # Notification queue system with priority (thread-safe via _queue_lock)
        self.notification_queue = deque()
        self._queue_lock = threading.Lock()
        self.notification_message = ""
        self.notification_type = NotificationType.INFO
        self.notification_start_time = 0
        self.notification_duration = 3.0
        
        # Interrupted notification tracking
        self.interrupted_notification = None
        
        # Persistent status
        self.persistent_status = ""
        self.persistent_status_color = (100, 100, 100)
        
        # Rotating status
        self.rotating_messages = []
        self.rotating_durations = []
        self.current_rotating_index = 0
        self.rotating_start_time = 0
        
        # Network status tracking
        self._network_status = None
        self._base_rotating_messages = []
        self._base_rotating_durations = []
        
        # Suppression for auto brightness notifications
        self._suppress_auto_brightness_until = 0
        
        # Welcome message flag
        self._welcome_shown = False
        
        # Delay system for rotating messages
        self._rotating_delay_until = 0
        self._last_rotating_message_time = 0
        
        # Settings reference
        self.settings = None
    
    @property
    def scroll_speed(self):
        """Get scroll speed from display handler."""
        return self.display.get_scroll_speed(self.settings)
    
    def show_notification(self, message: str, notification_type: NotificationType = NotificationType.INFO,
                         duration: float = 3.0, queue: bool = False):
        """Show a temporary notification message."""
        if queue:
            with self._queue_lock:
                self.notification_queue.append((message, notification_type, duration))
                queue_size = len(self.notification_queue)
            logging.debug(f"Queued notification: {message} (queue size: {queue_size})")
        else:
            self.notification_message = message
            self.notification_type = notification_type
            self.notification_start_time = time.time()
            self.notification_duration = duration
            
            log_level = logging.INFO
            if notification_type == NotificationType.ERROR:
                log_level = logging.ERROR
            elif notification_type == NotificationType.WARNING:
                log_level = logging.WARNING
            
            logging.log(log_level, f"Notification: {message}")
    
    def queue_notification(self, message: str, notification_type: NotificationType = NotificationType.INFO,
                          duration: float = 3.0, priority: int = 5):
        """Add a notification to the queue with priority."""
        current_priority = get_notification_priority(self.notification_message, self.notification_type)
        
        if should_interrupt(priority, current_priority) and self.notification_message:
            # Save current notification to resume later
            current_time = time.time()
            elapsed = current_time - self.notification_start_time
            remaining = self.notification_duration - elapsed
            
            if remaining > 0:
                self.interrupted_notification = (
                    self.notification_message,
                    self.notification_type,
                    remaining,
                    elapsed
                )
                logging.debug(f"Interrupted notification: '{self.notification_message}' with {remaining:.1f}s remaining")
            
            # Show new high-priority notification immediately
            self.notification_message = message
            self.notification_type = notification_type
            self.notification_start_time = current_time
            
            # Calculate duration for scrolling
            text_width = self.text_renderer.measure_text_width(message, self.status_font)
            from ...core.layout import NOTIF_AREA
            area_width = NOTIF_AREA.width
            
            if text_width > area_width and self.scroll_speed > 0:
                total_distance = text_width + area_width
                scroll_cycle_time = total_distance / self.scroll_speed
                self.notification_duration = scroll_cycle_time + 2.0
            else:
                self.notification_duration = duration
            
            self.display.reset_scroll()
            logging.info(f"High-priority notification (priority={priority}): {message}")
        else:
            with self._queue_lock:
                self.notification_queue.append((message, notification_type, duration, priority))
                queue_size = len(self.notification_queue)
            logging.debug(f"Queued notification (priority={priority}): {message} (queue size: {queue_size})")
    
    def suppress_auto_brightness_notifications(self, duration: float = 5.0):
        """Temporarily suppress auto brightness change notifications."""
        self._suppress_auto_brightness_until = time.time() + duration
        logging.debug(f"Suppressing auto brightness notifications for {duration}s")
    
    def is_auto_brightness_suppressed(self) -> bool:
        """Check if auto brightness notifications are currently suppressed."""
        return time.time() < self._suppress_auto_brightness_until
    
    def show_welcome_message(self):
        """Show welcome message on first startup."""
        if self._welcome_shown:
            return
        
        now = datetime.now()
        hour = now.hour
        
        if 6 <= hour < 12:
            greeting = "Good Morning!"
        elif 12 <= hour < 17:
            greeting = "Good Afternoon!"
        elif 17 <= hour < 21:
            greeting = "Good Evening!"
        else:
            greeting = "Good Night!"
        
        self.queue_notification("Welcome to MORPH PIXEL CLOCK", NotificationType.SUCCESS, duration=3.0, priority=2)
        self.queue_notification(greeting, NotificationType.INFO, duration=2.5, priority=2)
        
        self._welcome_shown = True
        logging.info("Welcome message queued")
    
    def _process_queue(self):
        """Process the notification queue and show the next notification if ready."""
        current_time = time.time()
        
        if not self.notification_message:
            # Check for interrupted notification first
            if self.interrupted_notification:
                message, notif_type, remaining_duration, elapsed_time = self.interrupted_notification
                self.notification_message = message
                self.notification_type = notif_type
                self.notification_start_time = current_time
                self.notification_duration = remaining_duration
                self.display.reset_scroll()
                self.interrupted_notification = None
                logging.info(f"Resumed interrupted notification: {message} ({remaining_duration:.1f}s remaining)")
            
            elif self._has_queued_items():
                self._show_next_from_queue(current_time)
        
        elif self.notification_message and (current_time - self.notification_start_time) >= self.notification_duration:
            # Current notification expired
            if self.interrupted_notification:
                message, notif_type, remaining_duration, elapsed_time = self.interrupted_notification
                self.notification_message = message
                self.notification_type = notif_type
                self.notification_start_time = current_time
                self.notification_duration = remaining_duration
                self.display.reset_scroll()
                self.interrupted_notification = None
                logging.info(f"Resumed interrupted notification: {message} ({remaining_duration:.1f}s remaining)")
            
            elif self._has_queued_items():
                self._show_next_from_queue(current_time)
            else:
                self.notification_message = ""
    
    def _has_queued_items(self) -> bool:
        """Thread-safe check if any items are in the queue."""
        with self._queue_lock:
            return len(self.notification_queue) > 0
    
    def _show_next_from_queue(self, current_time: float):
        """Show the next notification from the queue."""
        queue_item = None
        with self._queue_lock:
            if self.notification_queue:
                queue_item = self.notification_queue.popleft()
        
        if queue_item is None:
            return
        
        if len(queue_item) == 4:
            message, notif_type, duration, priority = queue_item
        else:
            message, notif_type, duration = queue_item
            priority = 5
        
        self.notification_message = message
        self.notification_type = notif_type
        self.notification_start_time = current_time
        
        # Calculate duration for scrolling
        text_width = self.text_renderer.measure_text_width(message, self.status_font)
        from ...core.layout import NOTIF_AREA
        area_width = NOTIF_AREA.width
        
        if text_width > area_width and self.scroll_speed > 0:
            total_distance = text_width + area_width
            scroll_cycle_time = total_distance / self.scroll_speed
            self.notification_duration = scroll_cycle_time + 5.0
        else:
            self.notification_duration = duration
        
        self.display.reset_scroll()
        
        log_level = logging.INFO
        if notif_type == NotificationType.ERROR:
            log_level = logging.ERROR
        elif notif_type == NotificationType.WARNING:
            log_level = logging.WARNING
        
        logging.log(log_level, f"Notification (from queue, priority={priority}): {message}")
    
    def set_persistent_status(self, status: str, color: Optional[Tuple[int, int, int]] = None):
        """Set persistent status information."""
        self.persistent_status = status
        if color:
            self.persistent_status_color = color
    
    def clear_persistent_status(self):
        """Clear the persistent status."""
        self.persistent_status = ""
    
    def set_rotating_messages(self, messages, durations, initial_delay: float = 0):
        """Set rotating messages with their display durations."""
        self.rotating_messages = messages
        self.rotating_durations = durations
        self.current_rotating_index = 0
        self.rotating_start_time = time.time()
        
        if initial_delay > 0:
            self._rotating_delay_until = time.time() + initial_delay
            logging.debug(f"Rotating messages delayed for {initial_delay}s")
    
    def pause_rotating_messages(self, delay: float):
        """Pause rotating messages for a specified duration."""
        self._rotating_delay_until = time.time() + delay
        logging.debug(f"Rotating messages paused for {delay}s")
    
    def set_network_status(self, network_status):
        """Update network status and rebuild rotating messages."""
        
        self._network_status = network_status
        
        if self._base_rotating_messages:
            self._rebuild_rotating_messages_with_network_status()
    
    def _rebuild_rotating_messages_with_network_status(self):
        """Rebuild rotating messages to include network status when disconnected."""
        from ...core.network import NetworkStatus
        
        if not self._base_rotating_messages:
            return
        
        messages = list(self._base_rotating_messages)
        durations = list(self._base_rotating_durations)
        
        if self._network_status in (NetworkStatus.NO_WIFI, NetworkStatus.WIFI_NO_INTERNET):
            insert_positions = []
            for i, msg in enumerate(messages):
                if msg and i < len(messages) - 1:
                    insert_positions.append(i + 1)
            
            if insert_positions:
                insert_pos = insert_positions[len(insert_positions) // 2]
                
                if self._network_status == NetworkStatus.NO_WIFI:
                    messages.insert(insert_pos, "No WiFi")
                    durations.insert(insert_pos, 4.0)
                elif self._network_status == NetworkStatus.WIFI_NO_INTERNET:
                    messages.insert(insert_pos, "No Internet")
                    durations.insert(insert_pos, 4.0)
        
        self.rotating_messages = messages
        self.rotating_durations = durations
        self.current_rotating_index = 0
        self.rotating_start_time = time.time()
        
        logging.debug(f"Rebuilt rotating messages with network status: {self._network_status}")
    
    def draw(self, settings_updated_at: float = 0.0):
        """Draw the current notification or status at the bottom of the display."""
        self._process_queue()
        
        current_time = time.time()
        display_text = ""
        color_tuple = (100, 100, 100)
        
        # Determine what to display
        if self.notification_message and (current_time - self.notification_start_time) < self.notification_duration:
            display_text = self.notification_message
            color_tuple = self.notification_type.value
        elif self.rotating_messages and not self._has_queued_items():
            if current_time < self._rotating_delay_until:
                display_text = ""
            else:
                elapsed = current_time - self.rotating_start_time
                
                if elapsed >= self.rotating_durations[self.current_rotating_index]:
                    self.current_rotating_index = (self.current_rotating_index + 1) % len(self.rotating_messages)
                    self.rotating_start_time = current_time
                    elapsed = 0.0
                
                display_text = self.rotating_messages[self.current_rotating_index]
                self._last_rotating_message_time = current_time
                
                color_tuple = self.display.get_color_for_message(
                    display_text, self.notification_type, self.persistent_status_color
                )
        elif self.persistent_status:
            display_text = self.persistent_status
            color_tuple = self.persistent_status_color
        
        self.display.draw(display_text, color_tuple, settings_updated_at, self.settings)
    
    def is_notification_active(self) -> bool:
        """Check if a notification is currently being displayed."""
        if not self.notification_message:
            return False
        
        current_time = time.time()
        return (current_time - self.notification_start_time) < self.notification_duration
    
    # Re-export message generators for backward compatibility
    def get_brightness_change_message(self, old_brightness: int, new_brightness: int,
                                     light_level: float, is_auto: bool = False) -> str:
        """Generate brightness change notification message."""
        return get_brightness_change_message(old_brightness, new_brightness, light_level, is_auto)
    
    def get_setting_notification(self, setting_name: str, old_value, new_value) -> Optional[str]:
        """Generate notification message for a setting change."""
        return get_setting_notification(setting_name, old_value, new_value)
