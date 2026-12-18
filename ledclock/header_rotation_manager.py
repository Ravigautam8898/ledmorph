"""Intelligent header rotation manager for weather, temperature, and humidity."""

import time
import logging
from typing import Tuple


class HeaderRotationManager:
    """
    Manages intelligent rotation between weather, temperature, and humidity displays.
    
    Similar to notification manager, this provides smart scheduling and transitions
    for the header area (top 13 pixels).
    
    Supports smart weather display mode with multiple metrics per cycle.
    """
    
    def __init__(self):
        """Initialize the header rotation manager."""
        self.logger = logging.getLogger(__name__)
        
        # Rotation state — only 'smart_weather' is currently in use
        self._current_display = None
        self._display_start_time = 0
        
        # Fallback duration for each smart weather item; actual value can be
        # overridden by settings.smart_weather_duration
        self._smart_weather_duration = 5.0
        
        # Display order
        self._display_order = []  # Currently always ['smart_weather'] or empty
        
        # Smart weather display reference (set by main.py)
        self.smart_weather_display = None
    
    def update(self, settings) -> Tuple[str, float]:
        """
        Update rotation state and return what to display.
        
        Args:
            settings: ClockSettings instance
            
        Returns:
            Tuple of (display_type, transition_progress)
            - display_type: 'smart_weather' or None
            - transition_progress: always -1.0 (no cross-fade; smart weather has internal rotation)
        """
        current_time = time.time()
        
        # Build display order based on enabled displays
        self._update_display_order(settings)
        
        # If nothing is enabled, return None
        if not self._display_order:
            self._current_display = None
            return None, -1.0
        
        # Smart weather has internal rotation — advance on timer
        if self._current_display is None:
            self._current_display = self._display_order[0]
            self._display_start_time = current_time
        
        elapsed = current_time - self._display_start_time
        current_duration = getattr(settings, 'smart_weather_duration', self._smart_weather_duration)
        
        if elapsed >= current_duration:
            self._display_start_time = current_time
            if self.smart_weather_display:
                self.smart_weather_display.advance_cycle()
            self.logger.debug("Advanced smart weather cycle")
        
        return self._display_order[0], -1.0
    
    def _update_display_order(self, settings):
        """Build display order based on enabled displays."""
        order = []
        
        # If weather is enabled, always use the smart_weather display.
        # The SmartWeatherDisplay class itself will handle showing the correct
        # status message if the API is not configured.
        if settings.weather_enabled:
            order.append('smart_weather')
        
        # Only update if order changed
        if order != self._display_order:
            self._display_order = order
            self._current_display = None  # Reset to reinitialize
            # Reset smart weather cycle when order changes
            if self.smart_weather_display:
                self.smart_weather_display.reset_cycle()
            self.logger.info(f"Header display order updated: {order}")
    
    def reset(self):
        """Reset rotation state."""
        self._current_display = None
        self._display_start_time = 0
        if self.smart_weather_display:
            self.smart_weather_display.reset_cycle()
        self.logger.debug("Header rotation reset")
