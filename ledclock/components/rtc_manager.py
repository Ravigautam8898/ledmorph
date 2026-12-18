"""RTC Manager for LED Clock.

Manages automatic time synchronization between system time, internet time, and RTC.
- When internet available: System time → RTC (hourly sync)
- When internet unavailable: RTC → System time (on startup/reconnect)
"""

import logging
import time
from datetime import datetime
from typing import Optional

from ..features.sensors.ds3231_rtc import DS3231RTC

logger = logging.getLogger(__name__)


class RTCManager:
    """Manages RTC synchronization with system time."""
    
    def __init__(self, use_dummy: bool = False):
        """Initialize RTC manager.
        
        Args:
            use_dummy: If True, use dummy RTC mode
        """
        self.rtc = DS3231RTC(use_dummy=use_dummy)
        self._last_sync_check = 0
        self._sync_check_interval = 60  # Check every minute
        self._has_synced_from_rtc = False
        self._internet_was_available = False
        
        logger.info("[RTC_MGR] RTC Manager initialized")
    
    def update(self, has_internet: bool) -> None:
        """Update RTC synchronization based on internet status.
        
        Args:
            has_internet: True if internet is available
        """
        current_time = time.time()
        
        # Only check periodically
        if (current_time - self._last_sync_check) < self._sync_check_interval:
            return
        
        self._last_sync_check = current_time
        
        # Check if RTC is available
        if not self.rtc.is_available():
            return
        
        # Scenario 1: Internet just became available
        if has_internet and not self._internet_was_available:
            logger.info("[RTC_MGR] Internet connected, syncing RTC from system time")
            self._sync_rtc_from_system()
            self._internet_was_available = True
        
        # Scenario 2: Internet available, periodic sync
        elif has_internet and self.rtc.should_sync():
            logger.info("[RTC_MGR] Periodic sync: RTC from system time")
            self._sync_rtc_from_system()
        
        # Scenario 3: No internet, sync system from RTC (once)
        elif not has_internet and not self._has_synced_from_rtc:
            logger.info("[RTC_MGR] No internet, syncing system time from RTC")
            if self._sync_system_from_rtc():
                self._has_synced_from_rtc = True
        
        # Scenario 4: Internet lost
        elif not has_internet and self._internet_was_available:
            logger.info("[RTC_MGR] Internet lost, will use RTC time")
            self._internet_was_available = False
            self._has_synced_from_rtc = False
    
    def _sync_rtc_from_system(self) -> bool:
        """Sync RTC time from system time (when internet available).
        
        Returns:
            True if successful
        """
        try:
            # Get time difference before sync
            diff = self.rtc.get_time_difference()
            
            # Sync RTC from system
            success = self.rtc.sync_from_system()
            
            if success and diff is not None:
                logger.info(f"[RTC_MGR] RTC synced from system (drift was {diff:.2f}s)")
            
            return success
            
        except Exception as e:
            logger.error(f"[RTC_MGR] Error syncing RTC from system: {e}")
            return False
    
    def _sync_system_from_rtc(self) -> bool:
        """Sync system time from RTC (when no internet).
        
        Returns:
            True if successful
        """
        try:
            # Check if RTC time is reasonable (not year 2000)
            rtc_time = self.rtc.read_time()
            
            if rtc_time is None:
                logger.error("[RTC_MGR] Failed to read RTC time")
                return False
            
            # Sanity check: RTC year should be >= 2024
            if rtc_time.year < 2024:
                logger.warning(f"[RTC_MGR] RTC time seems invalid: {rtc_time}")
                return False
            
            # Sync system from RTC
            success = self.rtc.sync_to_system()
            
            if success:
                logger.info(f"[RTC_MGR] System time synced from RTC: {rtc_time}")
            
            return success
            
        except Exception as e:
            logger.error(f"[RTC_MGR] Error syncing system from RTC: {e}")
            return False
    
    def get_rtc_time(self) -> Optional[datetime]:
        """Get current time from RTC.
        
        Returns:
            datetime object or None if failed
        """
        return self.rtc.read_time()
    
    def get_rtc_temperature(self) -> Optional[float]:
        """Get temperature from RTC sensor.
        
        Returns:
            Temperature in Celsius or None if failed
        """
        return self.rtc.get_temperature()
    
    def get_status(self) -> dict:
        """Get RTC status information.
        
        Returns:
            Dictionary with RTC status
        """
        rtc_time = self.rtc.read_time()
        system_time = datetime.now()
        diff = self.rtc.get_time_difference()
        temp = self.rtc.get_temperature()
        
        return {
            'available': self.rtc.is_available(),
            'rtc_time': rtc_time.isoformat() if rtc_time else None,
            'system_time': system_time.isoformat(),
            'time_difference': diff,
            'temperature': temp,
            'last_sync': self._last_sync_check
        }
    
    def force_sync_from_system(self) -> bool:
        """Force immediate sync of RTC from system time.
        
        Returns:
            True if successful
        """
        logger.info("[RTC_MGR] Force syncing RTC from system time")
        return self._sync_rtc_from_system()
    
    def force_sync_to_system(self) -> bool:
        """Force immediate sync of system time from RTC.
        
        Returns:
            True if successful
        """
        logger.info("[RTC_MGR] Force syncing system time from RTC")
        return self._sync_system_from_rtc()
