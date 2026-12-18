"""DHT22 Temperature and Humidity Sensor Module - Alternative Implementation."""

import logging
import time
from typing import Optional, Tuple

try:
    import Adafruit_DHT
    DHT_AVAILABLE = True
except ImportError:
    DHT_AVAILABLE = False
    logging.warning("DHT22 library not available. Install with: pip3 install Adafruit_DHT")


class DHT22Sensor:
    """
    DHT22 Temperature and Humidity Sensor Reader.
    
    Uses Adafruit_DHT library which is more reliable than adafruit-circuitpython-dht
    for Raspberry Pi. Handles reading with error handling and caching.
    Falls back to dummy values if sensor is not available.
    """
    
    # Sensor configuration
    GPIO_PIN = 6  # GPIO 6 (Pin 31)
    READ_INTERVAL = 30.0  # Read every 30 seconds (DHT22 limitation)
    MAX_RETRIES = 3  # Number of retries on read failure
    
    def __init__(self, use_dummy: bool = False):
        """
        Initialize DHT22 sensor.
        
        Args:
            use_dummy: If True, use dummy values instead of real sensor
        """
        self.use_dummy = use_dummy or not DHT_AVAILABLE
        self.sensor_type = Adafruit_DHT.DHT22 if DHT_AVAILABLE else None
        self.last_read_time = 0
        self.cached_temperature = 25.0  # Default/fallback temperature
        self.cached_humidity = 50.0  # Default/fallback humidity
        
        if not self.use_dummy:
            logging.info(f"DHT22 sensor initialized on GPIO {self.GPIO_PIN} using Adafruit_DHT library")
        else:
            logging.warning("DHT22 sensor in dummy mode")
    
    def read_sensor(self) -> Tuple[Optional[float], Optional[float]]:
        """
        Read temperature and humidity from DHT22 sensor.
        
        Returns:
            Tuple of (temperature_celsius, humidity_percent)
            Returns (None, None) on read failure
        """
        if self.use_dummy or not DHT_AVAILABLE:
            return None, None
        
        try:
            # Use read_retry which automatically retries on failure
            humidity, temperature = Adafruit_DHT.read_retry(
                self.sensor_type,
                self.GPIO_PIN,
                retries=self.MAX_RETRIES,
                delay_seconds=2
            )
            
            # Validate readings
            if temperature is not None and humidity is not None:
                # DHT22 range: -40 to 80°C, 0 to 100% humidity
                if -40 <= temperature <= 80 and 0 <= humidity <= 100:
                    return temperature, humidity
                else:
                    logging.warning(f"DHT22 reading out of range: {temperature}°C, {humidity}%")
            else:
                logging.warning("DHT22 returned None values")
                
        except Exception as e:
            logging.error(f"Error reading DHT22: {e}")
        
        return None, None
    
    def get_temperature_humidity(self) -> Tuple[float, float]:
        """
        Get current temperature and humidity.
        
        Uses cached values if read too recently (respects READ_INTERVAL).
        Falls back to cached values on read failure.
        
        Returns:
            Tuple of (temperature_celsius, humidity_percent)
        """
        current_time = time.time()
        
        # Check if we should read from sensor
        if current_time - self.last_read_time >= self.READ_INTERVAL:
            if not self.use_dummy:
                temperature, humidity = self.read_sensor()
                
                if temperature is not None and humidity is not None:
                    # Update cache with new readings
                    self.cached_temperature = temperature
                    self.cached_humidity = humidity
                    self.last_read_time = current_time
                    logging.info(f"DHT22 reading: {temperature:.1f}°C, {humidity:.1f}%")
                else:
                    logging.warning("Using cached values due to read failure")
            else:
                # Update timestamp even for dummy mode
                self.last_read_time = current_time
        
        return self.cached_temperature, self.cached_humidity
    
    def set_dummy_values(self, temperature: float, humidity: float):
        """
        Set dummy values (for testing or when sensor not available).
        
        Args:
            temperature: Temperature in Celsius
            humidity: Humidity percentage (0-100)
        """
        self.cached_temperature = temperature
        self.cached_humidity = humidity
        logging.debug(f"Dummy values set: {temperature}°C, {humidity}%")
    
    def cleanup(self):
        """Clean up sensor resources."""
        # Adafruit_DHT doesn't require explicit cleanup
        logging.info("DHT22 sensor cleanup complete")
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()
