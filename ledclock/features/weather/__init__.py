"""Weather service module for fetching real-time weather data."""

from .base import WeatherService, WeatherData
from .openweathermap import OpenWeatherMapService
from .manager import WeatherManager

__all__ = [
    'WeatherService',
    'WeatherData',
    'OpenWeatherMapService',
    'WeatherManager',
]
