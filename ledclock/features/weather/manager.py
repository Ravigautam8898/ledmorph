"""Weather manager to coordinate weather data fetching."""

import asyncio
import logging
import time
import threading
from typing import Optional
from .base import WeatherData, WeatherService
from .openweathermap import OpenWeatherMapService


class WeatherManager:
    """Manages weather data fetching and caching."""
    
    def __init__(self, settings, notification_manager=None):
        """Initialize weather manager.
        
        Args:
            settings: ClockSettings instance
            notification_manager: Optional notification manager for status updates
        """
        self.settings = settings
        self.notification_manager = notification_manager
        self.logger = logging.getLogger(__name__)
        self.current_data: Optional[WeatherData] = None
        self.service: Optional[WeatherService] = None
        self._update_thread = None
        self._running = False
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._update_lock = threading.Lock()
    
    def start(self):
        """Start the weather update loop."""
        if self._running:
            self.logger.warning("Weather manager already running")
            return
        
        self._running = True
        self._update_service()
        
        # Start background update thread
        self._update_thread = threading.Thread(target=self._update_loop, daemon=True)
        self._update_thread.start()
        self.logger.info("Weather manager started")
    
    def stop(self):
        """Stop the weather update loop."""
        self._running = False
        if self._update_thread:
            self._update_thread.join(timeout=2.0)
        self.logger.info("Weather manager stopped")
    
    def _update_service(self):
        """Update the weather service based on settings."""
        service_type = self.settings.weather_service
        
        # Check if no service is selected
        if not service_type or service_type == "":
            self.logger.info("No weather service selected")
            self.service = None
            return
        
        if service_type == "openweathermap":
            api_key = self.settings.weather_api_key
            if not api_key or len(api_key) == 0:
                self.logger.warning("OpenWeatherMap selected but no API key configured")
                self.service = None
                return
            
            self.service = OpenWeatherMapService(
                api_key=api_key,
                latitude=self.settings.weather_latitude,
                longitude=self.settings.weather_longitude,
                units="metric"  # Always fetch in Celsius
            )
            self.logger.info("Weather service set to: OpenWeatherMap")
        elif service_type == "local_sensor":
            # Future: Local I2C sensor
            self.logger.info("Local sensor not yet implemented")
            if self.notification_manager:
                from ..notifications import NotificationType
                self.notification_manager.show_notification(
                    "Local sensor not yet available",
                    notification_type=NotificationType.INFO,
                    duration=3.0
                )
            self.service = None
        else:
            # Manual mode - use dummy values from settings
            self.logger.info("Weather service set to: Manual")
            self.service = None
    
    def _update_loop(self):
        """Background loop to update weather data."""
        # Initial fetch
        self.update_weather()
        
        while self._running:
            try:
                # Wait for configured interval
                interval_minutes = self.settings.weather_update_interval
                time.sleep(interval_minutes * 60)
                
                if self._running:
                    self.update_weather()
            except Exception as e:
                self.logger.error(f"Error in update loop: {e}")
                time.sleep(60)  # Wait 1 minute before retry
    
    def update_weather(self):
        """Fetch and update weather data, skipping concurrent fetches."""
        if not self._update_lock.acquire(blocking=False):
            self.logger.debug("Weather update already in progress; skipping concurrent request")
            return
        try:
            self._update_weather()
        finally:
            self._update_lock.release()

    def _update_weather(self):
        """Perform one weather fetch while holding the update lock."""
        service = self.service
        if service is None:
            self.logger.debug("No weather service configured, using manual values")
            return
        
        if not service.is_configured():
            self.logger.warning(f"{service.get_service_name()} not properly configured")
            return
        
        try:
            self.logger.info(f"Fetching weather from {service.get_service_name()}...")
            
            # Reuse a single event loop instead of creating a new one per fetch
            if self._loop is None or self._loop.is_closed():
                self._loop = asyncio.new_event_loop()
                asyncio.set_event_loop(self._loop)
            
            data = self._loop.run_until_complete(service.fetch_weather())
            
            if data:
                self.logger.info(f"Successfully fetched weather data: {data}")
                self.current_data = data
                
                # Update settings with new data
                self.settings.temperature_value = data.temperature
                self.settings.humidity_value = data.humidity
                self.settings.weather_text = data.weather_main
                self.settings.weather_description = data.weather_description
                self.settings.feels_like = data.feels_like
                self.settings.wind_speed = data.wind_speed
                self.settings.wind_gust = data.wind_gust
                self.settings.pressure = data.pressure
                self.settings.uvi = data.uvi
                self.settings.visibility = data.visibility
                self.settings.sunrise_time = data.sunrise
                self.settings.sunset_time = data.sunset
                self.settings.tomorrow_sunrise_time = data.tomorrow_sunrise
                self.settings.tomorrow_sunset_time = data.tomorrow_sunset
                self.settings.tomorrow_temp_max = data.tomorrow_temp_max
                self.settings.tomorrow_temp_min = data.tomorrow_temp_min
                self.settings.tomorrow_weather = data.tomorrow_weather
                self.settings.tomorrow_uvi = data.tomorrow_uvi
                self.settings.weather_last_update = data.timestamp
                self.logger.info(f"Updating settings with new weather data: temp={data.temperature}, humidity={data.humidity}, text='{data.weather_main}', feels_like={data.feels_like}, wind={data.wind_speed}, pressure={data.pressure}, uvi={data.uvi}, tomorrow={data.tomorrow_weather} {data.tomorrow_temp_max}°/{data.tomorrow_temp_min}°")
                
                # Auto-enable weather display when API data is successfully fetched
                if not self.settings.weather_enabled:
                    self.settings.weather_enabled = True
                    self.logger.info("Weather display auto-enabled after successful API fetch")
                
                self.logger.info("Weather settings updated successfully")
            else:
                self.logger.warning("Failed to fetch weather data (data is None)")
                
                # Optional: Show notification
                if self.notification_manager:
                    # Don't show notification for routine updates to avoid spam
                    pass
        except Exception as e:
            self.logger.error(f"Weather update failed: {e}")
    
    def force_update(self):
        """Force an immediate weather update (non-blocking)."""
        if self._running:
            # Update service to ensure we have the latest settings
            self._update_service()
            # Run update in a separate thread to avoid blocking
            threading.Thread(target=self.update_weather, daemon=True).start()
            self.logger.info("Force weather update triggered")
    
    def get_current_data(self) -> Optional[WeatherData]:
        """Get current cached weather data.
        
        Returns:
            WeatherData object if available, None otherwise
        """
        return self.current_data
    
    def is_data_stale(self) -> bool:
        """Check if cached weather data is stale (older than 2x update interval)."""
        if self.current_data is None:
            return True
        age = time.time() - self.current_data.timestamp
        max_age = self.settings.weather_update_interval * 60 * 2
        return age > max_age

    def get_last_update_age(self) -> Optional[float]:
        """Get age of last update in seconds.
        
        Returns:
            Seconds since last update, or None if never updated
        """
        if self.current_data:
            return time.time() - self.current_data.timestamp
        return None
