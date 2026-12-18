"""Base classes for weather services."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class WeatherData:
    """Standardized weather data structure."""
    temperature: float          # Temperature in configured units
    feels_like: float          # Feels like temperature
    humidity: float            # Humidity percentage (0-100)
    weather_main: str          # Main weather condition (Clear, Clouds, Rain, etc.)
    weather_description: str   # Detailed description
    weather_icon: str          # Icon code
    wind_speed: float          # Wind speed in m/s or mph
    wind_gust: float           # Wind gust speed in m/s or mph
    pressure: int              # Atmospheric pressure in hPa
    uvi: float                 # UV index
    visibility: int            # Visibility in meters
    sunrise: int = 0           # Sunrise timestamp
    sunset: int = 0            # Sunset timestamp
    tomorrow_sunrise: int = 0  # Tomorrow's sunrise timestamp
    tomorrow_sunset: int = 0   # Tomorrow's sunset timestamp
    timestamp: float = 0.0     # When data was fetched
    # Tomorrow's forecast
    tomorrow_temp_max: float = 0.0    # Tomorrow's high temperature
    tomorrow_temp_min: float = 0.0    # Tomorrow's low temperature
    tomorrow_weather: str = ""        # Tomorrow's weather condition
    tomorrow_uvi: float = 0.0         # Tomorrow's UV index
    
    def __str__(self):
        """String representation of weather data."""
        return f"{self.temperature}°, {self.humidity}%, {self.weather_main}"


class WeatherService(ABC):
    """Abstract base class for weather services."""
    
    @abstractmethod
    async def fetch_weather(self) -> Optional[WeatherData]:
        """Fetch weather data from the service.
        
        Returns:
            WeatherData object if successful, None otherwise
        """
        pass
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if service is properly configured.
        
        Returns:
            True if service can be used, False otherwise
        """
        pass
    
    @abstractmethod
    def get_service_name(self) -> str:
        """Get the name of the weather service.
        
        Returns:
            Service name string
        """
        pass
