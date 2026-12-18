'''BH1750 Light Sensor Module.

BH1750 is an I2C light sensor that measures ambient light intensity.
Used to automatically adjust display brightness based on ambient light.

Typical I2C address: 0x23 or 0x5C
Connection: SDA (GPIO 2), SCL (GPIO 3)

Installation:
  pip3 install adafruit-circuitpython-bh1750
'''

import logging
import time
from typing import Optional

try:
    import board
    import adafruit_bh1750
    BH1750_AVAILABLE = True
except ImportError:
    BH1750_AVAILABLE = False
    logging.error("BH1750 library not available. Install with: pip3 install adafruit-circuitpython-bh1750")


class BH1750Sensor:
    '''
    BH1750 Light Sensor Reader.
    
    Handles reading ambient light levels from the BH1750 sensor
    and automatically calculates appropriate display brightness.
    '''
    
    # Sensor configuration
    I2C_ADDRESS = 0x23  # Default I2C address (can be 0x5C with ADDR pin high)
    READ_INTERVAL = 5.0  # Read every 5 seconds

    # Points for the comfort-based brightness curve.
    # This maps lux values to a normalized comfort value (0-1).
    _LUX_POINTS = [0, 3, 60, 95, 130, 200, 400]
    _NC_POINTS = [0.0, 0.21, 0.44, 0.54, 0.84, 0.95, 1.0]

    def _interpolate(self, x: float, x_points: list[float], y_points: list[float]) -> float:
        """Perform linear interpolation for a given set of points."""
        if x <= x_points[0]:
            return y_points[0]
        if x >= x_points[-1]:
            return y_points[-1]

        for i in range(len(x_points) - 1):
            if x_points[i] <= x < x_points[i+1]:
                x0, y0 = x_points[i], y_points[i]
                x1, y1 = x_points[i+1], y_points[i+1]
                if (x1 - x0) == 0:
                    return y0
                return y0 + (x - x0) * (y1 - y0) / (x1 - x0)

        return y_points[-1]  # Fallback
    
    def __init__(self, use_dummy: bool = False):
        '''Initialize BH1750 sensor.

        Args:
            use_dummy: If True, force dummy values instead of real sensor
                        (primarily for tests). In normal operation this
                        should be False so real hardware errors are visible.
        '''
        self.use_dummy = use_dummy
        self.sensor = None
        self._i2c = None
        self.last_read_time = 0
        self.cached_light_level = 200.0  # Default light level in lux (normal indoor lighting)
        self.last_logged_brightness = None  # Track last logged brightness to avoid spam
        self.error_message: Optional[str] = None
        self._last_logged_error: Optional[str] = None  # Debounce repeated error logs
        self._last_lux_for_brightness: Optional[float] = None
        self._failure_cooldown_until: float = 0.0  # Don't retry before this time

        if self.use_dummy:
            logging.warning("BH1750Sensor running in dummy mode by request.")
            return

        if not BH1750_AVAILABLE:
            # Library missing: record error and leave sensor as None
            self.error_message = (
                "BH1750 library not available. Install with: pip3 install adafruit-circuitpython-bh1750"
            )
            logging.error(self.error_message)
            return

        try:
            # Initialize BH1750 sensor
            self._i2c = board.I2C()
            self.sensor = adafruit_bh1750.BH1750(self._i2c)
        except Exception as e:
            self.error_message = f"Failed to initialize BH1750 sensor: {e}"
            logging.error(self.error_message)
            self.sensor = None
            if self._i2c is not None:
                try:
                    self._i2c.deinit()
                except Exception:
                    pass
                self._i2c = None
    
    def read_sensor(self) -> Optional[float]:
        '''
        Read light level from BH1750 sensor.

        The RGB matrix DMA timing can cause transient I2C failures.
        Retries up to 3 times with a short delay to recover.

        Returns:
            Light level in lux, or None on read failure
        '''
        if self.use_dummy:
            return None

        if self.sensor is None:
            # Initialization failed earlier; keep using cached value
            return None

        max_retries = 3
        last_exception = None

        for attempt in range(max_retries):
            try:
                # Read light level from sensor
                light_level = self.sensor.lux

                # Validate reading (BH1750 range: 1-65535 lux)
                if light_level is not None and 0 <= light_level <= 65535:
                    # Clear previous error state on successful read
                    self.error_message = None
                    self._last_logged_error = None
                    return light_level
                else:
                    msg = f"BH1750 reading out of range: {light_level}"
                    # Log only when message changes to avoid flooding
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
        msg = f"Error reading BH1750 sensor: {last_exception}"
        if msg != self._last_logged_error:
            logging.error(msg)
            self._last_logged_error = msg
        self.error_message = msg
        return None
    
    def get_light_level(self) -> float:
        '''
        Get current light level in lux.
        
        Uses cached value if read too recently (respects READ_INTERVAL).
        Falls back to cached value on read failure.
        
        Returns:
            Light level in lux
        '''
        current_time = time.time()
        
        # Check if we should read from sensor
        if current_time - self.last_read_time >= self.READ_INTERVAL:
            # Cooldown after a failure: don't hammer the sensor while it
            # may be locked up, which makes lockups last longer.
            if current_time < self._failure_cooldown_until:
                return self.cached_light_level

            if not self.use_dummy:
                light_level = self.read_sensor()

                if light_level is not None:
                    # Update cache with new reading
                    self.cached_light_level = light_level
                    self.last_read_time = current_time
                    self._failure_cooldown_until = 0.0
                else:
                    logging.warning("Using cached light level due to read failure")
                    # Cooldown: don't probe again for 30 seconds
                    self._failure_cooldown_until = current_time + 30.0
                    self.last_read_time = current_time
            else:
                # Update timestamp even for dummy mode
                self.last_read_time = current_time
        
        return self.cached_light_level
    
    def calculate_brightness(
        self,
        light_level: float,
        min_brightness: int = 1,
        max_brightness: int = 100,
        comfort_gain: float = 1.0,
        brightness_sensitivity: float = 1.0,
    ) -> int:
        """Calculate brightness using linear interpolation over a comfort curve."""
        # 1. Interpolate to get a base normalized comfort value (0-1)
        base_nc = self._interpolate(light_level, self._LUX_POINTS, self._NC_POINTS)
        # 2. Apply comfort gain to adjust curve sensitivity.
        #    A gain > 1.0 makes it brighter faster (pushes curve up).
        #    A gain < 1.0 makes it dimmer (pushes curve down).
        if comfort_gain <= 0:
            comfort_gain = 1.0
        # Applying gain as a power function keeps the result in the 0-1 range
        # and provides a nice intuitive feel.
        scaled_nc = base_nc ** (1.0 / comfort_gain)

        # 3. Apply brightness sensitivity (curve steepness)
        #    A sensitivity > 1.0 makes it respond more strongly to light changes
        #    A sensitivity < 1.0 makes it respond more weakly
        if brightness_sensitivity <= 0:
            brightness_sensitivity = 1.0
        final_nc = scaled_nc ** brightness_sensitivity

        # 4. Map the final normalized comfort to the user's brightness range.
        brightness_range = max_brightness - min_brightness
        calculated_brightness = min_brightness + final_nc * brightness_range

        return int(round(calculated_brightness))

    def get_auto_brightness(
        self,
        min_brightness: int = 1,
        max_brightness: int = 100,
        comfort_gain: float = 1.0,
        lux_sensitivity: float = 0.03,
        min_lux_step: float = 1.0,
        brightness_sensitivity: float = 1.0,
    ) -> int:
        """Get auto brightness using interpolation and adaptive hysteresis."""
        light_level = self.get_light_level()

        # Adaptive hysteresis: only update when lux changes enough.
        if self._last_lux_for_brightness is None:
            self._last_lux_for_brightness = light_level
        else:
            lux_diff = abs(light_level - self._last_lux_for_brightness)

            # Required step grows with lux, but never below min_lux_step.
            effective_step = max(min_lux_step, abs(self._last_lux_for_brightness) * max(0.0, lux_sensitivity))

            if lux_diff < effective_step:
                # Ignore tiny change; stick to previous lux used for brightness
                light_level = self._last_lux_for_brightness
            else:
                # Accept new lux as basis for brightness
                self._last_lux_for_brightness = light_level

        brightness = self.calculate_brightness(
            light_level,
            min_brightness=min_brightness,
            max_brightness=max_brightness,
            comfort_gain=comfort_gain,
            brightness_sensitivity=brightness_sensitivity,
        )
        
        # Only log brightness changes, not every frame
        if self.last_logged_brightness != brightness:
            logging.debug(f"BH1750: lux={light_level:.1f}, brightness={brightness}")
            self.last_logged_brightness = brightness

        return brightness
    
    def set_dummy_light_level(self, light_level: float):
        '''
        Set dummy light level (for testing or when sensor not available).

        Args:
            light_level: Light level in lux
        '''
        self.cached_light_level = light_level
    
    def cleanup(self):
        """Clean up sensor resources and release the I2C bus."""
        if self.sensor is not None:
            try:
                # Adafruit BH1750 doesn't expose an explicit close method,
                # so detach it and release the I2C bus below.
                self.sensor = None
            except Exception as e:
                logging.error(f"Error cleaning up BH1750 sensor: {e}")
        if self._i2c is not None:
            try:
                self._i2c.deinit()
            except Exception as e:
                logging.error(f"Error releasing BH1750 I2C bus: {e}")
            self._i2c = None
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Create sensor instance (dummy mode)
    sensor = BH1750Sensor(use_dummy=True)
    
    # Test different light levels
    test_levels = [0, 0.5, 1, 3, 10, 20, 60, 95, 130, 200, 400, 1000]
    
    print("\nBH1750 Brightness Calculation Test:")
    print("=" * 50)
    for lux in test_levels:
        sensor.set_dummy_light_level(lux)
        brightness = sensor.get_auto_brightness()
        print(f"Light: {lux:6.1f} lux -> Brightness: {brightness:3d}%")
    
    print("\nBH1750 sensor test complete!")
