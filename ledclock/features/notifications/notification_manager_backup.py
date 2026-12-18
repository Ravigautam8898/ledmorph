"""Notification Manager for LED Matrix Status Messages.

Handles displaying temporary notifications and persistent status information
at the bottom of the LED matrix display.
"""

import time
import logging
from datetime import datetime
from enum import Enum
from typing import Optional, Tuple
from collections import deque
from rgbmatrix import graphics
from ...core.layout import NOTIF_AREA, clear_rect


class NotificationType(Enum):
    """Types of notifications with associated colors."""
    INFO = (100, 200, 255)      # Cyan - General information
    SUCCESS = (0, 255, 100)      # Green - Success messages
    WARNING = (255, 200, 0)      # Yellow - Warnings
    ERROR = (255, 50, 50)        # Red - Errors
    BRIGHTNESS = (255, 180, 0)   # Orange - Brightness changes
    SETTING = (150, 150, 255)    # Light blue - Setting changes


class NotificationManager:
    """
    Manages notifications and status messages on the LED matrix.
    
    Features:
    - Temporary notifications that auto-dismiss
    - Notification queue for sequential display
    - Persistent status information
    - Proper clearing to prevent ghost pixels
    - Color-coded message types
    - Smart scrolling for long text
    """
    
    def __init__(self, matrix, text_renderer, status_font, status_font_metrics):
        """
        Initialize the notification manager.
        
        Args:
            matrix: RGB matrix instance
            text_renderer: TextRenderer instance
            status_font: Font for status messages
            status_font_metrics: Font metrics for status font
        """
        self.matrix = matrix
        self.text_renderer = text_renderer
        self.status_font = status_font
        self.status_font_metrics = status_font_metrics
        
        # Notification queue system with priority
        self.notification_queue = deque()  # Queue of (message, type, duration, priority) tuples
        self.notification_message = ""
        self.notification_type = NotificationType.INFO
        self.notification_start_time = 0
        self.notification_duration = 3.0  # Default 3 seconds
        
        # Interrupted notification tracking
        self.interrupted_notification = None  # Stores (message, type, remaining_duration, elapsed_time)
        
        # Persistent status
        self.persistent_status = ""
        self.persistent_status_color = (100, 100, 100)  # Dim gray

        # Rotating status
        self.rotating_messages = []
        self.rotating_durations = []
        self.current_rotating_index = 0
        self.rotating_start_time = 0
        
        # Network status tracking
        self._network_status = None  # Will be set by NetworkManager
        self._base_rotating_messages = []  # Original messages without network status
        self._base_rotating_durations = []

        # Display tracking
        self._previous_display_text = ""
        self._previous_scroll_offset = 0
        self._previous_brightness = -1  # Initialize with an invalid value

        # Scrolling for long text
        # scroll_offset is the current pixel offset from the initial position.
        # We do NOT wrap this with modulo for notifications because we want
        # a single, deterministic pass where we know exactly when the last
        # pixel has left the screen. Duration is then computed from the
        # known distance and speed.
        self.scroll_offset = 0
        self.scroll_start_time = 0
        # Scroll speed will be calculated from global_scroll_speed setting
        # Default base speed is 30 pixels per second
        self.base_scroll_speed = 30  # pixels per second
        
        # Suppression for auto brightness notifications
        self._suppress_auto_brightness_until = 0
        
        # Welcome message flag
        self._welcome_shown = False
        
        # Delay system for rotating messages
        self._rotating_delay_until = 0  # Timestamp when rotating messages can resume
        self._last_rotating_message_time = 0  # Last time a rotating message was shown
        
        # Settings reference (will be set by main.py)
        self.settings = None
    
    @property
    def scroll_speed(self):
        """Calculate scroll speed from global_scroll_speed setting.
        
        Returns pixels per second based on global_scroll_speed (0-5 range).
        Maps global_scroll_speed to notification scroll speed:
        - 0.0 = 0 pixels/sec (no scroll)
        - 0.5 = 15 pixels/sec (slow)
        - 1.0 = 30 pixels/sec (normal)
        - 2.0 = 60 pixels/sec (fast)
        - 5.0 = 150 pixels/sec (very fast)
        """
        if self.settings and hasattr(self.settings, 'global_scroll_speed'):
            # Convert global_scroll_speed (0-5) to pixels per second
            # Formula: base_speed * global_scroll_speed
            return self.base_scroll_speed * self.settings.global_scroll_speed
        return self.base_scroll_speed  # Default fallback
    
    def show_notification(self, message: str, notification_type: NotificationType = NotificationType.INFO, 
                         duration: float = 3.0, queue: bool = False):
        """
        Show a temporary notification message.
        
        Args:
            message: The message to display
            notification_type: Type of notification (affects color)
            duration: How long to show the message (seconds)
            queue: If True, add to queue instead of showing immediately
        """
        if queue:
            # Add to queue for sequential display
            self.notification_queue.append((message, notification_type, duration))
            logging.debug(f"Queued notification: {message} (queue size: {len(self.notification_queue)})")
        else:
            # Show immediately (replaces current notification)
            self.notification_message = message
            self.notification_type = notification_type
            self.notification_start_time = time.time()
            self.notification_duration = duration
            
            # Log the notification
            log_level = logging.INFO
            if notification_type == NotificationType.ERROR:
                log_level = logging.ERROR
            elif notification_type == NotificationType.WARNING:
                log_level = logging.WARNING
            
            logging.log(log_level, f"Notification: {message}")
    
    def queue_notification(self, message: str, notification_type: NotificationType = NotificationType.INFO, 
                          duration: float = 3.0, priority: int = 5):
        """
        Add a notification to the queue for sequential display with priority.
        
        Args:
            message: The message to display
            notification_type: Type of notification (affects color)
            duration: How long to show the message (seconds)
            priority: Priority level (1=highest, 10=lowest)
                     1-2: Critical (errors, warnings, network status, welcome)
                     3-4: Important (settings updates, events, birthdays)
                     5-6: Normal (general info)
                     7-10: Low priority (auto-brightness changes)
        """
        # Determine if this should interrupt current notification
        should_interrupt = self._should_interrupt(priority)
        
        if should_interrupt and self.notification_message:
            # Save current notification to resume later
            current_time = time.time()
            elapsed = current_time - self.notification_start_time
            remaining = self.notification_duration - elapsed
            
            if remaining > 0:
                # Store interrupted notification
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
            area_width = NOTIF_AREA.width
            
            if text_width > area_width and self.scroll_speed > 0:
                total_distance = text_width + area_width
                scroll_cycle_time = total_distance / self.scroll_speed
                self.notification_duration = scroll_cycle_time + 2.0  # Shorter pause for interrupting messages
            else:
                self.notification_duration = duration
            
            # Reset scroll
            self.scroll_start_time = 0
            self.scroll_offset = 0
            
            logging.info(f"High-priority notification (priority={priority}): {message}")
        else:
            # Add to queue with priority
            self.notification_queue.append((message, notification_type, duration, priority))
            logging.debug(f"Queued notification (priority={priority}): {message} (queue size: {len(self.notification_queue)})")
    
    def _should_interrupt(self, new_priority: int) -> bool:
        """
        Determine if a new notification should interrupt the current one.
        
        Args:
            new_priority: Priority of the new notification (1=highest, 10=lowest)
            
        Returns:
            True if should interrupt, False otherwise
        """
        # No active notification, no need to interrupt
        if not self.notification_message:
            return False
        
        # Determine current notification priority based on type and content
        current_priority = self._get_current_notification_priority()
        
        # Interrupt if new priority is significantly higher (lower number = higher priority)
        # Only interrupt if new priority is at least 3 levels higher
        return new_priority < current_priority - 2
    
    def _get_current_notification_priority(self) -> int:
        """Get the priority of the currently displaying notification."""
        if not self.notification_message:
            return 10  # Lowest priority if nothing showing
        
        msg_lower = self.notification_message.lower()
        
        # Critical priority (1-2)
        if self.notification_type == NotificationType.ERROR:
            return 1
        if self.notification_type == NotificationType.WARNING:
            return 2
        if "welcome" in msg_lower or "wifi:" in msg_lower or "http://" in msg_lower:
            return 2
        if "no wifi" in msg_lower or "no internet" in msg_lower or "connected" in msg_lower:
            return 2
        
        # Important priority (3-4)
        if self.notification_type == NotificationType.SUCCESS:
            return 3
        if "birthday" in msg_lower or "anniversary" in msg_lower:
            return 3
        if self.notification_type == NotificationType.SETTING:
            return 4
        
        # Low priority (7-10)
        if self.notification_type == NotificationType.BRIGHTNESS:
            return 8
        if "auto bri" in msg_lower:
            return 9
        
        # Normal priority (5-6)
        return 5
    
    def suppress_auto_brightness_notifications(self, duration: float = 5.0):
        """
        Temporarily suppress auto brightness change notifications.
        Used when settings are being changed to avoid conflicts.
        
        Args:
            duration: How long to suppress notifications (seconds)
        """
        self._suppress_auto_brightness_until = time.time() + duration
        logging.debug(f"Suppressing auto brightness notifications for {duration}s")
    
    def is_auto_brightness_suppressed(self) -> bool:
        """Check if auto brightness notifications are currently suppressed."""
        return time.time() < self._suppress_auto_brightness_until
    
    def show_welcome_message(self):
        """Show welcome message on first startup.

        The welcome message is queued only once per process lifetime. Long
        welcome text will use scroll-based duration so it always completes
        a full pass before the next message.
        """
        if self._welcome_shown:
            return

        now = datetime.now()
        hour = now.hour

        # Get time-based greeting
        if 6 <= hour < 12:
            greeting = "Good Morning!"
        elif 12 <= hour < 17:
            greeting = "Good Afternoon!"
        elif 17 <= hour < 21:
            greeting = "Good Evening!"
        else:
            greeting = "Good Night!"

        # Queue welcome messages with high priority. Duration here is a minimum; the queue
        # processor will extend it automatically if scrolling is needed.
        self.queue_notification("Welcome to MORPH PIXEL CLOCK", NotificationType.SUCCESS, duration=3.0, priority=2)
        self.queue_notification(greeting, NotificationType.INFO, duration=2.5, priority=2)

        self._welcome_shown = True
        logging.info("Welcome message queued")
    
    def _process_queue(self):
        """Process the notification queue and show the next notification if ready."""
        current_time = time.time()
        
        # If no active notification, check for interrupted notification first, then queue
        if not self.notification_message:
            # Check if we have an interrupted notification to resume
            if self.interrupted_notification:
                message, notif_type, remaining_duration, elapsed_time = self.interrupted_notification
                self.notification_message = message
                self.notification_type = notif_type
                self.notification_start_time = current_time
                self.notification_duration = remaining_duration
                
                # Reset scroll for resumed message
                self.scroll_start_time = 0
                self.scroll_offset = 0
                
                # Clear interrupted notification
                self.interrupted_notification = None
                
                logging.info(f"Resumed interrupted notification: {message} ({remaining_duration:.1f}s remaining)")
            
            # Otherwise check queue
            elif self.notification_queue:
                # Extract with priority support (backward compatible)
                queue_item = self.notification_queue.popleft()
                if len(queue_item) == 4:
                    message, notif_type, duration, priority = queue_item
                else:
                    message, notif_type, duration = queue_item
                    priority = 5  # Default priority
                
                self.notification_message = message
                self.notification_type = notif_type
                self.notification_start_time = current_time
                
                # Calculate actual duration needed for scrolling long messages.
                text_width = self.text_renderer.measure_text_width(message, self.status_font)
                area_width = NOTIF_AREA.width

                if text_width > area_width and self.scroll_speed > 0:
                    total_distance = text_width + area_width
                    scroll_cycle_time = total_distance / self.scroll_speed
                    # Add 5 seconds pause after scroll completes
                    self.notification_duration = scroll_cycle_time + 5.0
                else:
                    # Message fits or scroll is disabled - use specified duration
                    self.notification_duration = duration

                # Reset scroll for new message
                self.scroll_start_time = 0
                self.scroll_offset = 0
                
                # Log the notification
                log_level = logging.INFO
                if notif_type == NotificationType.ERROR:
                    log_level = logging.ERROR
                elif notif_type == NotificationType.WARNING:
                    log_level = logging.WARNING
                
                logging.log(log_level, f"Notification (from queue, priority={priority}): {message}")
        
        # Check if current notification has expired
        elif self.notification_message and (current_time - self.notification_start_time) >= self.notification_duration:
            # Current notification expired, check for interrupted notification first, then queue
            if self.interrupted_notification:
                message, notif_type, remaining_duration, elapsed_time = self.interrupted_notification
                self.notification_message = message
                self.notification_type = notif_type
                self.notification_start_time = current_time
                self.notification_duration = remaining_duration
                
                # Reset scroll for resumed message
                self.scroll_start_time = 0
                self.scroll_offset = 0
                
                # Clear interrupted notification
                self.interrupted_notification = None
                
                logging.info(f"Resumed interrupted notification: {message} ({remaining_duration:.1f}s remaining)")
            
            elif self.notification_queue:
                # Extract with priority support (backward compatible)
                queue_item = self.notification_queue.popleft()
                if len(queue_item) == 4:
                    message, notif_type, duration, priority = queue_item
                else:
                    message, notif_type, duration = queue_item
                    priority = 5  # Default priority
                
                self.notification_message = message
                self.notification_type = notif_type
                self.notification_start_time = current_time
                
                # Calculate actual duration needed for scrolling long messages.
                text_width = self.text_renderer.measure_text_width(message, self.status_font)
                area_width = NOTIF_AREA.width

                if text_width > area_width and self.scroll_speed > 0:
                    total_distance = text_width + area_width
                    scroll_cycle_time = total_distance / self.scroll_speed
                    # Add 5 seconds pause after scroll completes
                    self.notification_duration = scroll_cycle_time + 5.0
                else:
                    # Message fits or scroll is disabled - use specified duration
                    self.notification_duration = duration

                # Reset scroll for new message
                self.scroll_start_time = 0
                self.scroll_offset = 0
                
                # Log the notification
                log_level = logging.INFO
                if notif_type == NotificationType.ERROR:
                    log_level = logging.ERROR
                elif notif_type == NotificationType.WARNING:
                    log_level = logging.WARNING
                
                logging.log(log_level, f"Notification (from queue, priority={priority}): {message}")
            else:
                # No more notifications in queue, clear current
                self.notification_message = ""
    
    def set_persistent_status(self, status: str, color: Optional[Tuple[int, int, int]] = None):
        """
        Set persistent status information (shown when no notification is active).
        
        Args:
            status: Status text to display
            color: RGB color tuple (optional, defaults to dim gray)
        """
        self.persistent_status = status
        if color:
            self.persistent_status_color = color
    
    def clear_persistent_status(self):
        """Clear the persistent status."""
        self.persistent_status = ""

    def set_rotating_messages(self, messages, durations, initial_delay: float = 0):
        """
        Set rotating messages with their display durations.

        Args:
            messages: List of messages to rotate through
            durations: List of durations for each message (seconds)
            initial_delay: Delay before showing first rotating message (seconds)
        """
        self.rotating_messages = messages
        self.rotating_durations = durations
        self.current_rotating_index = 0
        self.rotating_start_time = time.time()
        
        # Set initial delay if specified
        if initial_delay > 0:
            self._rotating_delay_until = time.time() + initial_delay
            logging.debug(f"Rotating messages delayed for {initial_delay}s")
    
    def pause_rotating_messages(self, delay: float):
        """
        Pause rotating messages for a specified duration.
        
        Args:
            delay: How long to pause rotating messages (seconds)
        """
        self._rotating_delay_until = time.time() + delay
        logging.debug(f"Rotating messages paused for {delay}s")
    
    def set_network_status(self, network_status):
        """
        Update network status and rebuild rotating messages to include status when disconnected.
        
        Args:
            network_status: NetworkStatus enum value
        """
        
        self._network_status = network_status
        
        # If we have base rotating messages, rebuild them with network status
        if self._base_rotating_messages:
            self._rebuild_rotating_messages_with_network_status()
    
    def _rebuild_rotating_messages_with_network_status(self):
        """Rebuild rotating messages to include network status when disconnected."""
        from ...core.network import NetworkStatus
        
        if not self._base_rotating_messages:
            return
        
        # Start with base messages
        messages = list(self._base_rotating_messages)
        durations = list(self._base_rotating_durations)
        
        # If network is not connected, inject network status messages into rotation
        if self._network_status in (NetworkStatus.NO_WIFI, NetworkStatus.WIFI_NO_INTERNET):
            # Find positions to insert network status (after greetings, before pauses)
            insert_positions = []
            for i, msg in enumerate(messages):
                # Insert after non-empty messages (greetings)
                if msg and i < len(messages) - 1:
                    insert_positions.append(i + 1)
            
            # Insert network status message at strategic positions
            if insert_positions:
                # Insert at the middle position
                insert_pos = insert_positions[len(insert_positions) // 2]
                
                if self._network_status == NetworkStatus.NO_WIFI:
                    messages.insert(insert_pos, "No WiFi")
                    durations.insert(insert_pos, 4.0)
                elif self._network_status == NetworkStatus.WIFI_NO_INTERNET:
                    messages.insert(insert_pos, "No Internet")
                    durations.insert(insert_pos, 4.0)
        
        # Update rotating messages
        self.rotating_messages = messages
        self.rotating_durations = durations
        
        # Reset rotation to start from beginning
        self.current_rotating_index = 0
        self.rotating_start_time = time.time()
        
        logging.debug(f"Rebuilt rotating messages with network status: {self._network_status}")
    
    def draw(self, settings_updated_at: float = 0.0):
        """Draw the current notification or status at the bottom of the display.

        Args:
            settings_updated_at: Global settings update timestamp; if this
            changes, we force a redraw to reflect new configuration (fonts,
            colors, layout, etc.).
        """
        # Process notification queue
        self._process_queue()
        
        current_time = time.time()
        display_text = ""
        color_tuple = (100, 100, 100)

        # Determine what to display - PRIORITY ORDER:
        # 1. Active notification (highest priority)
        # 2. Queued notifications (handled by _process_queue)
        # 3. Rotating messages (greetings, festivals)
        # 4. Persistent status (lowest priority)
        
        if self.notification_message and (current_time - self.notification_start_time) < self.notification_duration:
            # Active notification is showing
            display_text = self.notification_message
            color_tuple = self.notification_type.value
        elif self.rotating_messages and not self.notification_queue:
            # Check if rotating messages are delayed
            if current_time < self._rotating_delay_until:
                # Still in delay period, don't show rotating messages
                display_text = ""
            else:
                # No active notification and no queue - show rotating messages
                elapsed = current_time - self.rotating_start_time

                # Advance by at most one rotating message per draw() call.
                # This prevents multi-step skips if elapsed is large and
                # guarantees each message (announcement, greeting, pauses)
                # gets a visible turn.
                if elapsed >= self.rotating_durations[self.current_rotating_index]:
                    self.current_rotating_index = (self.current_rotating_index + 1) % len(self.rotating_messages)
                    self.rotating_start_time = current_time
                    elapsed = 0.0

                display_text = self.rotating_messages[self.current_rotating_index]
                
                # Track when we last showed a rotating message
                self._last_rotating_message_time = current_time

                # Color-code messages based on content
                if isinstance(display_text, str):
                    display_lower = display_text.lower()
                    
                    # Network status messages
                    if "no wifi" in display_lower or "no internet" in display_lower:
                        color_tuple = NotificationType.WARNING.value  # Yellow
                    elif "connected" in display_lower and "wifi" not in display_lower:
                        color_tuple = NotificationType.SUCCESS.value  # Green
                    elif display_text.startswith("WiFi:"):
                        color_tuple = NotificationType.SUCCESS.value  # Green for SSID
                    elif display_text.startswith("http://"):
                        color_tuple = NotificationType.INFO.value  # Cyan for IP
                    
                    # Time-based greeting colors with hourly gradient
                    elif any(greeting in display_lower for greeting in ["good morning", "good afternoon", "good evening", "good night"]):
                        color_tuple = self._get_time_based_greeting_color()
                    
                    # Error messages
                    elif "error" in display_lower or "err" in display_lower:
                        color_tuple = NotificationType.ERROR.value  # Red
                    
                    # Default color for other messages
                    else:
                        color_tuple = self.persistent_status_color
                else:
                    color_tuple = self.persistent_status_color
        elif self.persistent_status:
            display_text = self.persistent_status
            color_tuple = self.persistent_status_color

        # Clear and draw only if the display text, scroll position, or
        # global settings update flag has changed (for long messages we
        # still need per-frame updates as they scroll).
        if display_text:
            # Peek at what the scroll offset would be so we can decide whether to redraw
            text_width = self.text_renderer.measure_text_width(display_text, self.status_font)
            area_width = NOTIF_AREA.width

            # Compute current scroll offset without drawing. For notifications
            # we use a single non-wrapping pass: offset grows linearly with
            # time until the message has fully left the screen. Duration is
            # already computed from the same distance and speed, so by the
            # time the notification expires, the last pixel has passed.
            if text_width > area_width and self.scroll_speed > 0:
                current_time = time.time()
                if self.scroll_start_time == 0:
                    self.scroll_start_time = current_time
                elapsed = current_time - self.scroll_start_time
                scroll_offset = int(elapsed * self.scroll_speed)
            else:
                scroll_offset = 0
                self.scroll_start_time = 0
                self.scroll_offset = 0

            # Initialize settings tracking attribute lazily
            if not hasattr(self, "_last_settings_updated_at"):
                self._last_settings_updated_at = 0.0

            current_brightness = getattr(self.matrix, "brightness", -1)

            if (display_text != self._previous_display_text or
                    scroll_offset != self._previous_scroll_offset or
                    settings_updated_at != self._last_settings_updated_at or
                    current_brightness != self._previous_brightness):
                # Clear exactly the notification band area
                clear_rect(self.matrix, NOTIF_AREA)
                self._previous_display_text = display_text
                self._previous_scroll_offset = scroll_offset
                self._last_settings_updated_at = settings_updated_at
                self._previous_brightness = current_brightness
                # Use the computed scroll_offset when drawing
                self._draw_text(display_text, color_tuple, override_scroll_offset=scroll_offset)
        elif self._previous_display_text:
            # Ensure settings tracking exists
            if not hasattr(self, "_last_settings_updated_at"):
                self._last_settings_updated_at = 0.0
            # Text was cleared since last frame - clear band once
            clear_rect(self.matrix, NOTIF_AREA)
            self._previous_display_text = ""
            self._previous_scroll_offset = 0
            self.scroll_start_time = 0
    
    def _draw_text(self, text: str, color_tuple: Tuple[int, int, int], override_scroll_offset: Optional[int] = None):
        """Draw text at the bottom center of the display, with scrolling for long text.

        Args:
            text: Text to display
            color_tuple: RGB color tuple
            override_scroll_offset: Optional precomputed scroll offset to use
        """
        # Create color object
        color = graphics.Color(*color_tuple)

        # Calculate width
        text_width = self.text_renderer.measure_text_width(text, self.status_font)

        # Baseline: center text vertically inside NOTIF_AREA using the font height,
        # but never let the baseline go below NOTIF_AREA.y1 so we don't touch row 62.
        # We nudge the baseline up by 2px so the text sits slightly higher.
        centered_baseline = NOTIF_AREA.y0 + (NOTIF_AREA.height + self.status_font_metrics.char_height) // 2
        baseline = min(centered_baseline, NOTIF_AREA.y1) - 2
        text_y = baseline

        area_width = NOTIF_AREA.width

        if text_width > area_width:
            # Text is too long, scroll it within NOTIF_AREA width.
            # We use a non-wrapping scroll so the text moves from just
            # off-screen on the right to completely off-screen on the left.
            if override_scroll_offset is not None:
                self.scroll_offset = override_scroll_offset
            else:
                current_time = time.time()
                if self.scroll_start_time == 0:
                    self.scroll_start_time = current_time
                elapsed = current_time - self.scroll_start_time
                # Scroll from right to left across text_width + area_width pixels
                self.scroll_offset = int(elapsed * self.scroll_speed)

            text_x = NOTIF_AREA.x0 + area_width - self.scroll_offset
        else:
            # Text fits, center it within NOTIF_AREA
            text_x = NOTIF_AREA.x0 + (area_width - text_width) // 2
            self.scroll_start_time = 0  # Reset scroll

        # Draw the text
        graphics.DrawText(self.matrix, self.status_font, text_x, text_y, color, text)

    def _get_time_based_greeting_color(self) -> Tuple[int, int, int]:
        """
        Get greeting color based on current hour with smooth gradient transitions.
        
        Color transitions throughout the day:
        - 6-11 AM: Morning (sunrise orange to bright yellow)
        - 12-16 PM: Afternoon (bright yellow to warm yellow)
        - 17-20 PM: Evening (warm yellow to purple/lavender)
        - 21-5 AM: Night (purple to deep blue to dark blue)
        
        Returns:
            RGB color tuple for the current hour
        """
        now = datetime.now()
        hour = now.hour
        
        # Morning: 6 AM - 11 AM (6 hours)
        # Gradient from sunrise orange to bright yellow
        if 6 <= hour < 12:
            # 6 AM: Deep orange (200, 100, 50)
            # 7 AM: Orange-yellow (220, 130, 60)
            # 8 AM: Warm orange (240, 160, 70)
            # 9 AM: Golden yellow (255, 190, 80)
            # 10 AM: Bright yellow (255, 210, 100)
            # 11 AM: Sunny yellow (255, 220, 120)
            progress = (hour - 6) / 6.0  # 0.0 to 1.0
            r = int(200 + (55 * progress))
            g = int(100 + (120 * progress))
            b = int(50 + (70 * progress))
            return (r, g, b)
        
        # Afternoon: 12 PM - 4 PM (5 hours)
        # Gradient from bright yellow to warm afternoon yellow
        elif 12 <= hour < 17:
            # 12 PM: Bright yellow (255, 230, 130)
            # 1 PM: Warm yellow (255, 225, 140)
            # 2 PM: Golden afternoon (255, 220, 150)
            # 3 PM: Soft yellow (250, 215, 155)
            # 4 PM: Warm gold (245, 210, 160)
            progress = (hour - 12) / 5.0  # 0.0 to 1.0
            r = int(255 - (10 * progress))
            g = int(230 - (20 * progress))
            b = int(130 + (30 * progress))
            return (r, g, b)
        
        # Evening: 5 PM - 8 PM (4 hours)
        # Gradient from warm gold to purple/lavender (sunset)
        elif 17 <= hour < 21:
            # 5 PM: Warm gold (240, 200, 160)
            # 6 PM: Peachy orange (230, 180, 170)
            # 7 PM: Pink-purple (220, 160, 200)
            # 8 PM: Lavender (200, 150, 255)
            progress = (hour - 17) / 4.0  # 0.0 to 1.0
            r = int(240 - (40 * progress))
            g = int(200 - (50 * progress))
            b = int(160 + (95 * progress))
            return (r, g, b)
        
        # Night: 9 PM - 5 AM (9 hours)
        # Gradient from purple to deep blue to dark blue
        else:
            # 9 PM: Purple (180, 140, 255)
            # 10 PM: Deep purple (160, 120, 240)
            # 11 PM: Purple-blue (140, 110, 220)
            # 12 AM: Blue-purple (120, 100, 200)
            # 1 AM: Deep blue (100, 100, 180)
            # 2 AM: Dark blue (90, 90, 160)
            # 3 AM: Darker blue (80, 85, 140)
            # 4 AM: Night blue (80, 90, 130)
            # 5 AM: Pre-dawn blue (90, 95, 120)
            
            # Normalize hour to 0-8 range for night period
            if hour >= 21:
                night_hour = hour - 21  # 21-23 becomes 0-2
            else:
                night_hour = hour + 3  # 0-5 becomes 3-8
            
            progress = night_hour / 9.0  # 0.0 to 1.0
            
            # Start from purple, transition through blues
            r = int(180 - (90 * progress))
            g = int(140 - (45 * progress))
            b = int(255 - (135 * progress))
            
            return (r, g, b)
    
    def is_notification_active(self) -> bool:
        """Check if a notification is currently being displayed."""
        if not self.notification_message:
            return False

        current_time = time.time()
        return (current_time - self.notification_start_time) < self.notification_duration

    def get_brightness_change_message(self, old_brightness: int, new_brightness: int,
                                     light_level: float, is_auto: bool = False) -> str:
        """
        Generate a professional brightness change notification message.

        Args:
            old_brightness: Previous brightness percentage
            new_brightness: New brightness percentage
            light_level: Current light level in lux
            is_auto: Whether this is an auto-brightness adjustment

        Returns:
            Formatted notification message
        """
        arrow = "▲" if new_brightness > old_brightness else "▼"
        if is_auto:
            return f"Auto Bri {arrow} {new_brightness}%"
        else:
            return f"Bri {arrow} {new_brightness}%"
    
    def get_setting_notification(self, setting_name: str, old_value, new_value) -> Optional[str]:
        """
        Generate a notification message for a setting change.
        
        Args:
            setting_name: Name of the setting that changed
            old_value: Previous value
            new_value: New value
            
        Returns:
            Formatted notification message or None if no notification needed
        """
        # Auto brightness toggle
        if setting_name == "auto_brightness":
            return "Auto Brightness ON" if new_value else "Auto Brightness OFF"
        
        # Auto brightness range
        if setting_name == "auto_brightness_min":
            return f"Auto Bri Min: {new_value}%"
        if setting_name == "auto_brightness_max":
            return f"Auto Bri Max: {new_value}%"
        
        # Manual brightness (handled separately in main.py)
        # if setting_name == "brightness":
        #     return f"Brightness: {new_value}%"
        
        # Time format
        if setting_name == "use_24h":
            return "24-Hour Format" if new_value else "12-Hour Format"
        
        # Show seconds
        if setting_name == "show_seconds":
            return "Seconds ON" if new_value else "Seconds OFF"
        
        # Temperature display
        if setting_name == "show_temperature":
            return "Temperature ON" if new_value else "Temperature OFF"
        
        # Temperature unit
        if setting_name == "temperature_unit":
            return f"Temp Unit: °{new_value}"
        
        # Humidity display
        if setting_name == "show_humidity":
            return "Humidity ON" if new_value else "Humidity OFF"
        
        # Rotation
        if setting_name == "temp_humidity_rotation":
            return "Rotation ON" if new_value else "Rotation OFF"
        
        # Weather
        if setting_name == "weather_enabled":
            return "Weather ON" if new_value else "Weather OFF"
        
        # Date scroll direction
        if setting_name == "date_scroll_direction":
            return f"Scroll: {new_value.title()}"
        
        # Global scroll speed
        if setting_name == "global_scroll_speed":
            if new_value == 0:
                return "Scroll: OFF"
            else:
                return f"Scroll Speed: {new_value:.1f}"
        
        # Font changes
        if setting_name == "time_font":
            return f"Time Font: {new_value.title()}"
        if setting_name == "date_font":
            return f"Date Font: {new_value}"
        if setting_name == "temp_humidity_font":
            return f"Header Font: {new_value}"
        
        # Morph stroke width
        if setting_name == "morph_stroke_width":
            return f"Stroke Width: {new_value}"
        
        # Animation type
        if setting_name == "temp_humidity_animation":
            return f"Animation: {new_value.title()}"
        
        # Duration
        if setting_name == "temp_humidity_duration":
            return f"Display Time: {new_value:.1f}s"
        
        # Icons
        if setting_name == "show_temp_icon":
            return "Temp Icon ON" if new_value else "Temp Icon OFF"
        if setting_name == "show_humidity_icon":
            return "Humidity Icon ON" if new_value else "Humidity Icon OFF"
        
        # Date display toggle
        if setting_name == "show_date":
            return "Date Display ON" if new_value else "Date Display OFF"
        
        # Date format
        if setting_name == "date_format":
            return "Date Format Updated"
        
        # Ambient mode
        if setting_name == "time_ambient_mode":
            return "Ambient Mode ON" if new_value else "Ambient Mode OFF"
        
        # Color changes (simplified)
        if setting_name in ["time_color_r", "time_color_g", "time_color_b"]:
            return "Time Color Updated"
        if setting_name in ["date_color_r", "date_color_g", "date_color_b"]:
            return "Date Color Updated"
        if setting_name in ["weather_color_r", "weather_color_g", "weather_color_b"]:
            return "Weather Color Updated"
        
        # Comfort gain
        if setting_name == "auto_brightness_comfort_gain":
            return f"Comfort Gain: {new_value:.2f}"
        
        # Notification dimming
        if setting_name == "notif_dim_percent":
            return f"Notif Dim: {new_value}%"
        
        # Space width adjust
        if setting_name == "space_width_adjust":
            return f"Space Width: {new_value:+d}"
        
        # Sleep Mode settings
        if setting_name == "sleep_mode_enabled":
            return "Sleep Mode ON" if new_value else "Sleep Mode OFF"
        if setting_name == "sleep_mode_auto_lux":
            return "Auto Sleep ON" if new_value else "Auto Sleep OFF"
        if setting_name == "sleep_mode_lux_threshold":
            return f"Sleep Lux: {new_value:.1f}"
        
        # Beep settings
        if setting_name == "beep_enabled":
            return "Beeps ON" if new_value else "Beeps OFF"
        if setting_name == "beep_hourly":
            return "Hourly Beep ON" if new_value else "Hourly Beep OFF"
        if setting_name == "beep_minute":
            return "Minute Beep ON" if new_value else "Minute Beep OFF"
        if setting_name == "beep_second":
            return "Second Beep ON" if new_value else "Second Beep OFF"
        
        # Event display toggles
        if setting_name == "show_regular_events":
            return "Regular Events ON" if new_value else "Regular Events OFF"
        if setting_name == "show_special_events":
            return "Special Events ON" if new_value else "Special Events OFF"
        
        # Weather service settings
        if setting_name == "weather_service":
            if new_value == "openweathermap":
                return "Weather: OpenWeatherMap"
            elif new_value == "local_sensor":
                return "Weather: Local Sensor"
            else:
                return "Weather: Manual"
        
        if setting_name == "weather_api_key":
            return "API Key Updated"
        
        if setting_name == "weather_latitude":
            return f"Latitude: {new_value:.4f}"
        
        if setting_name == "weather_longitude":
            return f"Longitude: {new_value:.4f}"
        
        if setting_name == "weather_units":
            return "Units: Metric" if new_value == "metric" else "Units: Imperial"
        
        if setting_name == "weather_update_interval":
            return f"Update: {new_value}min"
        
        if setting_name == "smart_weather_duration":
            return f"Weather Time: {new_value:.0f}s"
        
        # Auto brightness sensitivity settings
        if setting_name == "auto_brightness_lux_sensitivity":
            return f"Lux Sens: {new_value:.3f}"
        
        if setting_name == "auto_brightness_min_lux_step":
            return f"Min Lux Step: {new_value:.1f}"
        
        # Notification font
        if setting_name == "notification_font":
            return f"Notif Font: {new_value}"
        
        # Weather font
        if setting_name == "weather_font":
            return f"Weather Font: {new_value}"
        
        # Temperature/Humidity colors
        if setting_name in ["temperature_color_r", "temperature_color_g", "temperature_color_b"]:
            return "Temp Color Updated"
        
        # CSV/Festivals update (handled separately, usually bulk)
        if setting_name == "festivals_csv":
            return "Events Updated"
        
        # No notification for this setting
        return None
