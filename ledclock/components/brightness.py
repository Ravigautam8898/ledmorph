"""Display brightness management."""

import logging
from ..features.sensors import BH1750Sensor
from ..features.notifications.types import NotificationType


class BrightnessManager:
    """Manages automatic and manual display brightness."""

    def __init__(self, matrix, settings, notification_manager):
        self.matrix = matrix
        self.settings = settings
        self.notification_manager = notification_manager
        self.bh1750_sensor = BH1750Sensor(use_dummy=False)
        self._brightness_transitioning = False
        self._previous_manual_brightness = self.settings.brightness
        # Sleep mode brightness transition state
        self._sleep_target = None  # Target brightness during sleep transition
        self._sleep_restore_brightness = None  # Normal brightness to restore to
        self._sleep_transition_active = False

    def set_sleep_mode(self, active, sleep_brightness, transition_speed):
        """Begin a smooth brightness transition for sleep mode.

        Called every frame from the main loop. Sets the target brightness
        toward which _update_sleep_transition steps each frame.
        """
        if active:
            # Check if we need to start a new transition into sleep mode
            if not self._sleep_transition_active:
                # Store the current brightness so we can restore it later
                self._sleep_restore_brightness = self.matrix.brightness
                self._sleep_target = sleep_brightness
                self._sleep_transition_active = True
                logging.debug(f"Sleep transition START: {self._sleep_restore_brightness}% → {sleep_brightness}%")
            elif self._sleep_target != sleep_brightness:
                self._sleep_target = sleep_brightness
        else:
            # Check if we need to restore from sleep
            if self._sleep_transition_active:
                restore_to = self._sleep_restore_brightness or self.settings.brightness
                self._sleep_target = restore_to
                self._sleep_restore_brightness = None
                logging.debug(f"Sleep transition RESTORE: → {restore_to}%")
            self._sleep_transition_active = False

    def _update_sleep_transition(self, transition_speed):
        """Advance the sleep brightness transition by one step.

        Returns True while the transition is still in progress.
        """
        if self._sleep_target is None:
            return False

        current = self.matrix.brightness
        target = self._sleep_target
        diff = target - current

        if abs(diff) <= transition_speed:
            self.matrix.brightness = target
            # Only clear the target when exiting sleep (restoring to normal),
            # not when entering sleep. Keeping the target set while sleep is
            # active prevents normal brightness logic from overriding the dim level.
            if not self._sleep_transition_active:
                self._sleep_target = None
                self._sleep_restore_brightness = None
            return False
        else:
            step = transition_speed if diff > 0 else -transition_speed
            new_brightness = current + step
            # Ensure we don't overshoot
            if (step > 0 and new_brightness > target) or (step < 0 and new_brightness < target):
                new_brightness = target
            self.matrix.brightness = new_brightness
            return True

    def update(self, transition_speed=None):
        """Auto-adjust brightness if enabled.

        Args:
            transition_speed: Optional override for sleep mode transition speed.
                             If None, uses self.settings.sleep_mode_transition_speed.
        """
        # If a sleep mode transition is in progress, handle it and skip normal logic
        if self._sleep_target is not None:
            speed = transition_speed or getattr(self.settings, 'sleep_mode_transition_speed', 3)
            self._update_sleep_transition(speed)
            return

        if self.settings.auto_brightness:
            # Get auto-brightness value (1-100 scale)
            auto_brightness = self.bh1750_sensor.get_auto_brightness(
                min_brightness=self.settings.auto_brightness_min,
                max_brightness=self.settings.auto_brightness_max,
                comfort_gain=getattr(self.settings, "auto_brightness_comfort_gain", 1.0),
                lux_sensitivity=getattr(self.settings, "auto_brightness_lux_sensitivity", 0.03),
                min_lux_step=getattr(self.settings, "auto_brightness_min_lux_step", 1.0),
                brightness_sensitivity=getattr(self.settings, "auto_brightness_brightness_sensitivity", 1.0),
            )
            target_brightness = max(
                self.settings.auto_brightness_min,
                min(self.settings.auto_brightness_max, auto_brightness)
            )
            
            # Get current brightness first
            current_brightness = self.matrix.brightness
            
            # Only log when brightness actually changes
            if current_brightness != target_brightness:
                logging.debug(f"BrightnessManager: auto_brightness={auto_brightness}, target_brightness={target_brightness}, current_matrix_brightness={self.matrix.brightness}")
            
            # Update settings.brightness to match auto-brightness
            # This makes manual brightness match auto-brightness when you switch
            self.settings.brightness = target_brightness
            if current_brightness != target_brightness:
                diff = target_brightness - current_brightness
                
                # Use larger steps for faster, smoother transitions (reduces flickering)
                # Step size: 5 for large changes, 2 for small changes
                if abs(diff) > 10:
                    step = 5 if diff > 0 else -5
                elif abs(diff) > 3:
                    step = 2 if diff > 0 else -2
                else:
                    step = 1 if diff > 0 else -1

                if abs(diff) > abs(step):
                    new_brightness = current_brightness + step
                    # Ensure we don't overshoot
                    if (step > 0 and new_brightness > target_brightness) or (step < 0 and new_brightness < target_brightness):
                        new_brightness = target_brightness
                    self.matrix.brightness = new_brightness

                    if not self._brightness_transitioning:
                        if not self.notification_manager.is_auto_brightness_suppressed():
                            light_level = self.bh1750_sensor.get_light_level()
                            message = self.notification_manager.get_brightness_change_message(
                                current_brightness,
                                target_brightness,
                                light_level,
                                is_auto=True
                            )
                            self.notification_manager.queue_notification(
                                message,
                                NotificationType.BRIGHTNESS,
                                duration=3.0,
                                priority=9  # Low priority - won't interrupt important messages
                            )
                        self._brightness_transitioning = True
                        self.notification_manager.clear_persistent_status()
                else:
                    self.matrix.brightness = target_brightness
                    self._brightness_transitioning = False
                    if not self.notification_manager.is_notification_active():
                        self.notification_manager.clear_persistent_status()
            else:
                self._brightness_transitioning = False
                if not self.notification_manager.is_notification_active():
                    self.notification_manager.clear_persistent_status()
        else:
            self.matrix.brightness = self.settings.brightness
            self.notification_manager.clear_persistent_status()

        if not self.settings.auto_brightness and self._previous_manual_brightness != self.settings.brightness:
            message = self.notification_manager.get_brightness_change_message(
                self._previous_manual_brightness,
                self.settings.brightness,
                0,
                is_auto=False
            )
            self.notification_manager.show_notification(message, NotificationType.BRIGHTNESS, duration=3.0)
            self._previous_manual_brightness = self.settings.brightness
