"""Sensor modules for environmental sensing.

DHT22 sensor has been removed due to compatibility issues with Pi 2W and RGB matrix.
BH1750 light sensor for automatic brightness adjustment.
DS3231 RTC for accurate timekeeping when offline.
"""

# DHT22 sensor was removed (all backup copies also deleted in March 2025 cleanup)
# from .dht22_sensor import DHT22Sensor

# BH1750 light sensor
from .bh1750_sensor import BH1750Sensor

# DS3231 RTC sensor
from .ds3231_rtc import DS3231RTC

__all__ = ['BH1750Sensor', 'DS3231RTC']
