"""DS3231 RTC (Real-Time Clock) sensor for LED Clock.

Provides accurate timekeeping when WiFi/internet is unavailable.
Automatically syncs with system time when internet is available.
"""

import logging
import time
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class DS3231RTC:
    """DS3231 Real-Time Clock sensor interface."""
    
    def __init__(self, use_dummy: bool = False):
        """Initialize DS3231 RTC sensor.
        
        Args:
            use_dummy: If True, use dummy mode (no actual hardware)
        """
        self.use_dummy = use_dummy
        self.i2c_address = 0x68  # DS3231 I2C address
        self.bus = None
        self._last_sync_time = 0
        self._sync_interval = 3600  # Sync every hour when internet available
        
        if not use_dummy:
            try:
                import smbus2
                self.bus = smbus2.SMBus(1)  # I2C bus 1
                
                # Test if RTC is accessible
                self._read_register(0x00)
                logger.info("[RTC] DS3231 RTC initialized successfully at address 0x68")
                
            except ImportError:
                logger.warning("[RTC] smbus2 not installed, using dummy mode")
                self.use_dummy = True
            except Exception as e:
                logger.error(f"[RTC] Failed to initialize DS3231: {e}")
                self.use_dummy = True
        else:
            logger.info("[RTC] Using dummy RTC mode")
    
    def _bcd_to_decimal(self, bcd: int) -> int:
        """Convert BCD (Binary Coded Decimal) to decimal."""
        return ((bcd >> 4) * 10) + (bcd & 0x0F)
    
    def _decimal_to_bcd(self, decimal: int) -> int:
        """Convert decimal to BCD (Binary Coded Decimal)."""
        return ((decimal // 10) << 4) | (decimal % 10)
    
    def _read_register(self, register: int) -> int:
        """Read a single byte from RTC register."""
        if self.use_dummy:
            return 0
        return self.bus.read_byte_data(self.i2c_address, register)
    
    def _write_register(self, register: int, value: int) -> None:
        """Write a single byte to RTC register."""
        if not self.use_dummy:
            self.bus.write_byte_data(self.i2c_address, register, value)
    
    def read_time(self) -> Optional[datetime]:
        """Read current time from RTC.
        
        Returns:
            datetime object with RTC time, or None if failed
        """
        if self.use_dummy:
            return datetime.now()
        
        try:
            # Read time registers (0x00-0x06)
            seconds = self._bcd_to_decimal(self._read_register(0x00) & 0x7F)
            minutes = self._bcd_to_decimal(self._read_register(0x01) & 0x7F)
            hours = self._bcd_to_decimal(self._read_register(0x02) & 0x3F)
            day = self._bcd_to_decimal(self._read_register(0x04) & 0x3F)
            month = self._bcd_to_decimal(self._read_register(0x05) & 0x1F)
            year = self._bcd_to_decimal(self._read_register(0x06)) + 2000
            
            rtc_time = datetime(year, month, day, hours, minutes, seconds)
            logger.debug(f"[RTC] Read time: {rtc_time}")
            return rtc_time
            
        except Exception as e:
            logger.error(f"[RTC] Error reading time: {e}")
            return None
    
    def write_time(self, dt: datetime) -> bool:
        """Write time to RTC.
        
        Args:
            dt: datetime object to write to RTC
            
        Returns:
            True if successful, False otherwise
        """
        if self.use_dummy:
            logger.debug(f"[RTC] Dummy mode: would write time {dt}")
            return True
        
        try:
            # Write time registers (0x00-0x06)
            self._write_register(0x00, self._decimal_to_bcd(dt.second))
            self._write_register(0x01, self._decimal_to_bcd(dt.minute))
            self._write_register(0x02, self._decimal_to_bcd(dt.hour))
            self._write_register(0x03, self._decimal_to_bcd(dt.weekday() + 1))
            self._write_register(0x04, self._decimal_to_bcd(dt.day))
            self._write_register(0x05, self._decimal_to_bcd(dt.month))
            self._write_register(0x06, self._decimal_to_bcd(dt.year - 2000))
            
            logger.info(f"[RTC] Time written to RTC: {dt}")
            self._last_sync_time = time.time()
            return True
            
        except Exception as e:
            logger.error(f"[RTC] Error writing time: {e}")
            return False
    
    def sync_from_system(self) -> bool:
        """Sync RTC time from system time.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            system_time = datetime.now()
            success = self.write_time(system_time)
            
            if success:
                logger.info(f"[RTC] Synced from system time: {system_time}")
            
            return success
            
        except Exception as e:
            logger.error(f"[RTC] Error syncing from system: {e}")
            return False
    
    def sync_to_system(self) -> bool:
        """Sync system time from RTC.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            rtc_time = self.read_time()
            
            if rtc_time is None:
                return False
            
            # Set system time (requires root)
            import subprocess
            import os
            
            time_str = rtc_time.strftime("%Y-%m-%d %H:%M:%S")
            
            # Use full path to date command and sudo if not root
            if os.geteuid() == 0:
                # Running as root, no sudo needed
                cmd = ['/usr/bin/date', '-s', time_str]
            else:
                # Not root, use sudo
                cmd = ['/usr/bin/sudo', '/usr/bin/date', '-s', time_str]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=5
            )
            
            if result.returncode == 0:
                logger.info(f"[RTC] Synced system time from RTC: {rtc_time}")
                return True
            else:
                logger.error(f"[RTC] Failed to set system time: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"[RTC] Error syncing to system: {e}")
            return False
    
    def get_temperature(self) -> Optional[float]:
        """Read temperature from DS3231 internal sensor.
        
        Returns:
            Temperature in Celsius, or None if failed
        """
        if self.use_dummy:
            return 25.0
        
        try:
            # Read temperature registers (0x11-0x12)
            msb = self._read_register(0x11)
            lsb = self._read_register(0x12)
            
            # Temperature is 10-bit: MSB + 2 bits from LSB
            temp = msb + ((lsb >> 6) * 0.25)
            
            # Handle negative temperatures
            if msb & 0x80:
                temp = temp - 256
            
            logger.debug(f"[RTC] Temperature: {temp}°C")
            return temp
            
        except Exception as e:
            logger.error(f"[RTC] Error reading temperature: {e}")
            return None
    
    def should_sync(self) -> bool:
        """Check if it's time to sync RTC with system time.
        
        Returns:
            True if sync is needed, False otherwise
        """
        return (time.time() - self._last_sync_time) >= self._sync_interval
    
    def get_time_difference(self) -> Optional[float]:
        """Get time difference between RTC and system time.
        
        Returns:
            Difference in seconds (positive if RTC is ahead), or None if failed
        """
        try:
            rtc_time = self.read_time()
            if rtc_time is None:
                return None
            
            system_time = datetime.now()
            diff = (rtc_time - system_time).total_seconds()
            
            logger.debug(f"[RTC] Time difference: {diff:.2f}s (RTC - System)")
            return diff
            
        except Exception as e:
            logger.error(f"[RTC] Error calculating time difference: {e}")
            return None
    
    def is_available(self) -> bool:
        """Check if RTC is available and working.
        
        Returns:
            True if RTC is accessible, False otherwise
        """
        if self.use_dummy:
            return False
        
        try:
            self._read_register(0x00)
            return True
        except Exception:
            return False
