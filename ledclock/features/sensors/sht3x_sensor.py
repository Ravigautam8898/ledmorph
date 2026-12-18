"""SHT3X Temperature and Humidity Sensor Module.

SHT3X (SHT30/SHT31/SHT35) is an I2C temperature and humidity sensor.
Used to measure indoor temperature and humidity conditions.

Typical I2C address: 0x44 (default) or 0x45 (alternate)
Connection: SDA (GPIO 2), SCL (GPIO 3)

Installation:
  pip3 install adafruit-circuitpython-sht31d
"""

import logging
import time
from typing import Optional, Tuple

try:
    import board
    import adafruit_sht31d
    SHT3X_AVAILABLE = True
except ImportError:
    SHT3X_AVAILABLE = False
    logging.error("SHT3X library not available. Install with: pip3 install adafruit-circuitpython-sht31d")


class SHT3XSensor:
    """
    SHT3X Temperature and Humidity Sensor Reader.
    
    Handles reading temperature and humidity from the SHT3X sensor
    with automatic error handling and caching.
    """
    
    # Sensor configuration
    I2C_ADDRESS = 0x44  # Default I2C address (can be 0x45 with ADDR pin high)
    READ_INTERVAL = 5.0  # Read every 5 seconds
    
    def __init__(self, use_dummy: bool = False, i2c_address: int = 0x44):
        """Initialize SHT3X sensor.
        
        Args:
            use_dummy: If True, use dummy values instead of real sensor
            i2c_address: I2C address (0x44 or 0x45)
        """
        self.use_dummy = use_dummy
        self.i2c_address = i2c_address
        self.sensor = None
        self.last_read_time = 0
        
        # Cached values (default to comfortable indoor conditions)
        self.cached_temperature = 22.0  # 22°C (room temperature)
        self.cached_humidity = 50.0     # 50% RH (comfortable humidity)
        
        self.error_message: Optional[str] = None
        self._last_logged_error: Optional[str] = None

        # Cooldown after a read failure so we don't hammer the sensor
        # with repeated attempts (which can make transient I2C issues worse).
        self._failure_cooldown_until: float = 0.0
        
        if self.use_dummy:
            logging.warning("SHT3XSensor running in dummy mode by request.")
            return
        
        if not SHT3X_AVAILABLE:
            self.error_message = (
                "SHT3X library not available. Install with: pip3 install adafruit-circuitpython-sht31d"
            )
            logging.error(self.error_message)
            return
        
        try:
            # Initialize SHT3X sensor
            i2c = board.I2C()
            self.sensor = adafruit_sht31d.SHT31D(i2c, address=i2c_address)
            logging.info(f"SHT3X sensor initialized at address 0x{i2c_address:02X}")
        except Exception as e:
            self.error_message = f"Failed to initialize SHT3X sensor: {e}"
            logging.error(self.error_message)
            self.sensor = None
    
    def read_sensor(self) -> Optional[Tuple[float, float]]:
        """Read temperature and humidity from SHT3X sensor.

        Retries up to 3 times for transient I2C glitches (e.g. from
        RGB-matrix DMA timing interference).

        Returns:
            Tuple of (temperature_celsius, humidity_percent), or None on failure
        """
        if self.use_dummy:
            return None

        if self.sensor is None:
            return None

        max_retries = 3
        last_exception = None

        for attempt in range(max_retries):
            try:
                # Read temperature and humidity
                temperature = self.sensor.temperature
                humidity = self.sensor.relative_humidity

                # Validate readings
                # SHT3X range: -40°C to +125°C, 0% to 100% RH
                if temperature is not None and -40 <= temperature <= 125:
                    if humidity is not None and 0 <= humidity <= 100:
                        # Clear previous error state on successful read
                        self.error_message = None
                        self._last_logged_error = None
                        return (temperature, humidity)

                # Out-of-range — not a transient I2C issue; report immediately
                msg = f"SHT3X reading out of range: {temperature}°C, {humidity}%"
                if msg != self._last_logged_error:
                    logging.warning(msg)
                    self._last_logged_error = msg
                self.error_message = msg
                return None

            except Exception as e:
                last_exception = e
                if attempt < max_retries - 1:
                    time.sleep(0.02)  # 20 ms — enough for DMA to release I2C
                    continue

        # All retries exhausted — log the error once
        msg = f"Error reading SHT3X sensor: {last_exception}"
        if msg != self._last_logged_error:
            logging.error(msg)
            self._last_logged_error = msg
        self.error_message = msg
        return None
    
    def get_temperature_humidity(self) -> Tuple[float, float]:
        """Get current temperature and humidity.
        
        Uses cached values if read too recently (respects READ_INTERVAL).
        Falls back to cached values on read failure.
        
        Returns:
            Tuple of (temperature_celsius, humidity_percent)
        """
        current_time = time.time()
        
        # Check if we should read from sensor
        if current_time - self.last_read_time >= self.READ_INTERVAL:
            # Enforce a 30-second cooldown after a failure so we don't
            # hammer the sensor with repeated attempts while it is
            # locked up (which makes the lockup last longer).
            if current_time < self._failure_cooldown_until:
                return (self.cached_temperature, self.cached_humidity)

            if not self.use_dummy:
                reading = self.read_sensor()

                if reading is not None:
                    temperature, humidity = reading
                    # Update cache with new readings
                    self.cached_temperature = temperature
                    self.cached_humidity = humidity
                    self.last_read_time = current_time
                    self._failure_cooldown_until = 0.0
                    logging.debug(f"SHT3X: {temperature:.1f}°C, {humidity:.1f}%")
                else:
                    logging.warning("Using cached SHT3X values due to read failure")
                    # Cooldown: don't probe again for 30 seconds
                    self._failure_cooldown_until = current_time + 30.0
                    self.last_read_time = current_time
            else:
                # Update timestamp even for dummy mode
                self.last_read_time = current_time
        
        return (self.cached_temperature, self.cached_humidity)
    
    def get_temperature(self) -> float:
        """Get current temperature in Celsius.
        
        Returns:
            Temperature in Celsius
        """
        temp, _ = self.get_temperature_humidity()
        return temp
    
    def get_humidity(self) -> float:
        """Get current relative humidity.
        
        Returns:
            Relative humidity percentage (0-100)
        """
        _, humidity = self.get_temperature_humidity()
        return humidity
    
    def set_dummy_values(self, temperature: float, humidity: float):
        """Set dummy temperature and humidity values (for testing).
        
        Args:
            temperature: Temperature in Celsius
            humidity: Relative humidity percentage (0-100)
        """
        self.cached_temperature = temperature
        self.cached_humidity = humidity
    
    def enable_heater(self, enable: bool = True):
        """Enable or disable the built-in heater.
        
        The heater can be used to drive off condensation on the sensor.
        
        Args:
            enable: True to enable heater, False to disable
        """
        if self.sensor is None:
            logging.warning("Cannot control heater: sensor not initialized")
            return
        
        try:
            self.sensor.heater = enable
            status = "enabled" if enable else "disabled"
            logging.info(f"SHT3X heater {status}")
        except Exception as e:
            logging.error(f"Error controlling SHT3X heater: {e}")
    
    def reset(self):
        """Perform a soft reset of the sensor."""
        if self.sensor is None:
            logging.warning("Cannot reset: sensor not initialized")
            return
        
        try:
            # Clean up old sensor before re-initializing
            self.cleanup()
            i2c = board.I2C()
            self.sensor = adafruit_sht31d.SHT31D(i2c, address=self.i2c_address)
            logging.info("SHT3X sensor reset successful")
        except Exception as e:
            logging.error(f"Error resetting SHT3X sensor: {e}")
    
    def cleanup(self):
        """Clean up sensor resources."""
        if self.sensor is not None:
            try:
                # Disable heater if it was enabled
                self.sensor.heater = False
            except Exception as e:
                logging.error(f"Error cleaning up SHT3X sensor: {e}")
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("SHT3X Sensor Test")
    print("=" * 50)
    
    # Create sensor instance (dummy mode for testing)
    sensor = SHT3XSensor(use_dummy=True)
    
    # Test with dummy values
    test_conditions = [
        (18.0, 40.0, "Cool and dry"),
        (22.0, 50.0, "Comfortable"),
        (26.0, 70.0, "Warm and humid"),
        (30.0, 80.0, "Hot and humid"),
    ]
    
    print("\nTesting different conditions:")
    for temp, humidity, description in test_conditions:
        sensor.set_dummy_values(temp, humidity)
        t, h = sensor.get_temperature_humidity()
        print(f"{description:20s}: {t:.1f}°C, {h:.1f}% RH")
    
    print("\nSHT3X sensor test complete!")
