"""Passive buzzer control module for LED clock beep notifications."""

import logging
import time
import threading

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False
    logging.warning("RPi.GPIO not available - buzzer will run in dummy mode")


class Buzzer:
    """Control a passive buzzer connected to a GPIO pin using PWM.
    
    Provides distinct beep patterns for hour, minute, and second notifications.
    Uses hardware PWM for accurate frequency control.
    """
    
    # Debug flag - set to False to disable buzzer debug logs
    DEBUG = False
    
    # Beep patterns: (frequency_hz, duration_seconds)
    HOUR_BEEP = (2500, 0.25)    # High-pitched, longer beep
    MINUTE_BEEP = (1200, 0.12)  # Medium-pitched, medium beep
    SECOND_BEEP = (600, 0.06)  # Low-pitched, short beep
    
    def __init__(self, pin: int = 16, use_dummy: bool = False):
        """Initialize the buzzer on the specified GPIO pin.
        
        Args:
            pin: GPIO pin number (BCM mode) - default is GPIO 16
            use_dummy: If True, run in dummy mode without actual GPIO
        """
        self.pin = pin
        self.pwm = None
        self.is_dummy = use_dummy or not GPIO_AVAILABLE
        self._lock = threading.Lock()
        
        if self.DEBUG:
            logging.info(f"[BUZZER] Initializing buzzer on GPIO {pin}, dummy={use_dummy}, GPIO_AVAILABLE={GPIO_AVAILABLE}")
        
        if self.is_dummy:
            logging.info(f"[BUZZER] Initialized in DUMMY mode (GPIO {pin})")
            return
        
        try:
            # Set up GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.pin, GPIO.OUT)
            
            # Initialize PWM with a default frequency (will be changed per beep)
            self.pwm = GPIO.PWM(self.pin, 1000)
            
            logging.info(f"[BUZZER] Successfully initialized on GPIO {pin} with PWM")
            if self.DEBUG:
                logging.debug(f"[BUZZER] PWM object created: {self.pwm}")
        except Exception as e:
            logging.error(f"[BUZZER] Failed to initialize on GPIO {pin}: {e}")
            self.is_dummy = True
    
    def beep(self, frequency: int, duration: float) -> None:
        """Play a beep with specified frequency and duration.
        
        Args:
            frequency: Frequency in Hz (e.g., 1000 for 1kHz)
            duration: Duration in seconds (e.g., 0.1 for 100ms)
        """
        if self.DEBUG:
            logging.debug(f"[BUZZER] beep() called: freq={frequency}Hz, duration={duration}s, is_dummy={self.is_dummy}")
        
        if self.is_dummy:
            if self.DEBUG:
                logging.debug(f"[BUZZER] DUMMY beep: {frequency}Hz for {duration}s")
            return
        
        with self._lock:
            try:
                if self.pwm:
                    if self.DEBUG:
                        logging.debug(f"[BUZZER] Starting PWM: freq={frequency}Hz, duty=50%")
                    self.pwm.ChangeFrequency(frequency)
                    self.pwm.start(50)  # 50% duty cycle for clear tone
                    time.sleep(duration)
                    self.pwm.stop()
                    if self.DEBUG:
                        logging.debug("[BUZZER] Beep completed")
                else:
                    logging.error("[BUZZER] PWM object is None, cannot beep")
            except Exception as e:
                logging.error(f"[BUZZER] Error playing beep: {e}", exc_info=True)
    
    def play_hour_beep(self) -> None:
        """Play the hourly beep pattern (high-pitched, longer)."""
        freq, duration = self.HOUR_BEEP
        if self.DEBUG:
            logging.debug(f"[BUZZER] play_hour_beep() called: {freq}Hz, {duration}s")
        self.beep(freq, duration)
    
    def play_minute_beep(self) -> None:
        """Play the minute beep pattern (medium-pitched, medium)."""
        freq, duration = self.MINUTE_BEEP
        if self.DEBUG:
            logging.debug(f"[BUZZER] play_minute_beep() called: {freq}Hz, {duration}s")
        self.beep(freq, duration)
    
    def play_second_beep(self) -> None:
        """Play the second beep pattern (low-pitched, short)."""
        freq, duration = self.SECOND_BEEP
        if self.DEBUG:
            logging.debug(f"[BUZZER] play_second_beep() called: {freq}Hz, {duration}s")
        self.beep(freq, duration)
    
    def play_startup_sound(self) -> None:
        """Play a pleasant startup melody."""
        if self.DEBUG:
            logging.info("[BUZZER] Playing startup sound...")
        
        # Play a rising melody: C-E-G-C (do-mi-sol-do)
        notes = [
            (523, 0.15),   # C5
            (659, 0.15),   # E5
            (784, 0.15),   # G5
            (1047, 0.25),  # C6 (higher octave, longer)
        ]
        
        for freq, duration in notes:
            self.beep(freq, duration)
            time.sleep(0.05)  # Small gap between notes
        
        if self.DEBUG:
            logging.info("[BUZZER] Startup sound complete")
    
    def play_wifi_connected_sound(self) -> None:
        """Play a pleasant sound when WiFi connects (ascending tone)."""
        if self.DEBUG:
            logging.info("[BUZZER] Playing WiFi connected sound...")
        
        # Play ascending notes to indicate successful connection
        notes = [
            (800, 0.1),    # E5
            (1000, 0.1),   # B5
            (1200, 0.15),  # D6 (higher, longer for success)
        ]
        
        for freq, duration in notes:
            self.beep(freq, duration)
            time.sleep(0.03)  # Small gap between notes
        
        if self.DEBUG:
            logging.info("[BUZZER] WiFi connected sound complete")
    
    def play_wifi_disconnected_sound(self) -> None:
        """Play a descending sound when WiFi disconnects (descending tone)."""
        if self.DEBUG:
            logging.info("[BUZZER] Playing WiFi disconnected sound...")
        
        # Play descending notes to indicate disconnection
        notes = [
            (1200, 0.1),   # D6
            (1000, 0.1),   # B5
            (700, 0.15),   # Lower tone (longer for emphasis)
        ]
        
        for freq, duration in notes:
            self.beep(freq, duration)
            time.sleep(0.03)  # Small gap between notes
        
        if self.DEBUG:
            logging.info("[BUZZER] WiFi disconnected sound complete")
    
    def test_beeps(self) -> None:
        """Play all three beep patterns in sequence for testing."""
        logging.info("[BUZZER] Testing buzzer - playing all beep patterns...")
        self.play_second_beep()
        time.sleep(0.5)
        self.play_minute_beep()
        time.sleep(0.5)
        self.play_hour_beep()
        logging.info("[BUZZER] Buzzer test complete")
    
    def cleanup(self) -> None:
        """Clean up GPIO resources."""
        if self.is_dummy:
            if self.DEBUG:
                logging.debug("[BUZZER] Cleanup called (dummy mode, nothing to do)")
            return
        
        try:
            if self.pwm:
                self.pwm.stop()
            GPIO.cleanup(self.pin)
            logging.info(f"[BUZZER] GPIO {self.pin} cleaned up")
        except Exception as e:
            logging.error(f"[BUZZER] Error cleaning up: {e}")
