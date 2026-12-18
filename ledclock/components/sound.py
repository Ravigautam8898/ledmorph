"""Buzzer and sound management."""

import logging
from ..features.buzzer import Buzzer

DEBUG_MAIN = False
DEBUG_BUZZER = False

class SoundManager:
    """Manages the buzzer for time beeps."""

    def __init__(self, settings):
        self.settings = settings
        self.buzzer = None
        self._previous_second = -1
        self._previous_minute = -1
        self._previous_beep_hour = -1

        if settings.beep_enabled:
            self.initialize_buzzer()

    def initialize_buzzer(self):
        """Initialize the buzzer."""
        try:
            if DEBUG_MAIN:
                logging.info("[MAIN] Attempting to initialize buzzer on GPIO 16...")
            self.buzzer = Buzzer(pin=16, use_dummy=False)
            if hasattr(self.buzzer, 'DEBUG'):
                self.buzzer.DEBUG = DEBUG_BUZZER
            if DEBUG_MAIN:
                logging.info(f"[MAIN] Buzzer initialized successfully: {self.buzzer}")
        except Exception as e:
            logging.error(f"[MAIN] Failed to initialize buzzer: {e}", exc_info=True)
            self.buzzer = None

    def update(self, now):
        """Handle buzzer beeps based on time changes."""
        if self.buzzer and self.settings.beep_enabled:
            if self.settings.beep_second and now.second != self._previous_second:
                if DEBUG_MAIN:
                    logging.debug(f"[MAIN] Second changed: {self._previous_second} -> {now.second}, triggering second beep")
                self.buzzer.play_second_beep()

            if self.settings.beep_minute and now.minute != self._previous_minute:
                if DEBUG_MAIN:
                    logging.debug(f"[MAIN] Minute changed: {self._previous_minute} -> {now.minute}, triggering minute beep")
                self.buzzer.play_minute_beep()

            if self.settings.beep_hourly and now.hour != self._previous_beep_hour:
                if DEBUG_MAIN:
                    logging.debug(f"[MAIN] Hour changed: {self._previous_beep_hour} -> {now.hour}, triggering hour beep")
                self.buzzer.play_hour_beep()

            self._previous_second = now.second
            self._previous_minute = now.minute
            self._previous_beep_hour = now.hour
        elif self.settings.beep_enabled and not self.buzzer:
            if now.second == 0 and now.second != self._previous_second:
                if DEBUG_MAIN:
                    logging.warning("[MAIN] Beep enabled but buzzer object is None - initialization may have failed")
                self._previous_second = now.second

    def update_buzzer_state(self):
        """Update buzzer state based on current settings."""
        if self.settings.beep_enabled and not self.buzzer:
            self.initialize_buzzer()
        elif not self.settings.beep_enabled and self.buzzer:
            if DEBUG_MAIN:
                logging.info("[MAIN] Beep disabled in settings, cleaning up buzzer...")
            try:
                self.buzzer.cleanup()
            except Exception as e:
                logging.error(f"[MAIN] Error cleaning up buzzer: {e}")
            self.buzzer = None
            if DEBUG_MAIN:
                logging.info("[MAIN] Buzzer cleaned up and disabled")

    def cleanup(self):
        """Cleanup the buzzer."""
        if self.buzzer:
            self.buzzer.cleanup()
