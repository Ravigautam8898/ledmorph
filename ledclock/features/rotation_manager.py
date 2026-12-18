"""Rotation manager for temperature and humidity display with smooth transitions."""

import time


class TempHumidityRotationManager:
    """
    Manages rotation between temperature and humidity displays with smooth slide animations.
    
    Handles timing, state tracking, transition animations, and determines which display
    should be shown at any given time.
    """
    
    # Animation constants
    TRANSITION_DURATION = 0.6  # Seconds for animation (0.6s = slower, smoother fade)
    TRANSITION_STEPS = 20  # Number of animation frames (more frames = smoother)
    
    def __init__(self):
        """Initialize the rotation manager."""
        self._show_temperature_now = True  # Start with temperature
        self._last_rotation_time = time.time()
        self._is_transitioning = False
        self._transition_start_time = 0
        self._transition_from_temp = True  # True = temp->humidity, False = humidity->temp
    
    def update(self, settings) -> tuple[bool, bool, float]:
        """
        Update rotation state and return what should be displayed with animation progress.
        
        Args:
            settings: ClockSettings instance with rotation configuration
            
        Returns:
            Tuple of (show_temperature, show_humidity, transition_progress)
            transition_progress: 0.0 to 1.0 (0=start, 1=end), -1=no transition
        """
        # If rotation is disabled, always show temperature
        if not settings.temp_humidity_rotation:
            return (settings.show_temperature, False, -1.0)
        
        # If only one is enabled, show that one
        if settings.show_temperature and not settings.show_humidity:
            return (True, False, -1.0)
        
        if settings.show_humidity and not settings.show_temperature:
            return (False, True, -1.0)
        
        # If both are disabled, show nothing
        if not settings.show_temperature and not settings.show_humidity:
            return (False, False, -1.0)
        
        current_time = time.time()
        
        # Handle ongoing transition
        if self._is_transitioning:
            elapsed_transition = current_time - self._transition_start_time
            progress = min(1.0, elapsed_transition / self.TRANSITION_DURATION)
            
            if progress >= 1.0:
                # Transition complete
                self._is_transitioning = False
                self._last_rotation_time = current_time
                
                if self._show_temperature_now:
                    return (True, False, -1.0)
                else:
                    return (False, True, -1.0)
            else:
                # Mid-transition - show both with animation
                if self._transition_from_temp:
                    # Transitioning from temperature to humidity
                    return (True, True, progress)
                else:
                    # Transitioning from humidity to temperature
                    return (True, True, progress)
        
        # Check if it's time to start a transition
        elapsed = current_time - self._last_rotation_time
        
        if self._show_temperature_now:
            # Currently showing temperature
            if elapsed >= settings.temp_humidity_duration:
                # Start transition to humidity
                self._show_temperature_now = False
                self._is_transitioning = True
                self._transition_start_time = current_time
                self._transition_from_temp = True
                return (True, True, 0.0)
        else:
            # Currently showing humidity
            if elapsed >= settings.temp_humidity_duration:
                # Start transition to temperature
                self._show_temperature_now = True
                self._is_transitioning = True
                self._transition_start_time = current_time
                self._transition_from_temp = False
                return (True, True, 0.0)
        
        # No transition, show current display
        if self._show_temperature_now:
            return (True, False, -1.0)
        else:
            return (False, True, -1.0)
    
    def reset(self):
        """Reset rotation to initial state (showing temperature)."""
        self._show_temperature_now = True
        self._last_rotation_time = time.time()
        self._is_transitioning = False
