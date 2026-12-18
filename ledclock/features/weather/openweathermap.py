"""OpenWeatherMap API implementation."""

import aiohttp
import asyncio
import logging
import time
from typing import Optional
from .base import WeatherService, WeatherData


class OpenWeatherMapService(WeatherService):
    """OpenWeatherMap API implementation using OneCall API 3.0."""
    
    BASE_URL = "https://api.openweathermap.org/data/3.0/onecall"
    
    def __init__(self, api_key: str, latitude: float, longitude: float, units: str = "metric"):
        """Initialize OpenWeatherMap service.
        
        Args:
            api_key: OpenWeatherMap API key
            latitude: Location latitude
            longitude: Location longitude
            units: Units system ("metric" or "imperial")
        """
        self.api_key = api_key
        self.latitude = latitude
        self.longitude = longitude
        self.units = units
        self.logger = logging.getLogger(__name__)
    
    def get_service_name(self) -> str:
        """Get service name."""
        return "OpenWeatherMap"
    
    def is_configured(self) -> bool:
        """Check if API key is provided."""
        return bool(self.api_key and len(self.api_key) > 0)
    
    async def fetch_weather(self) -> Optional[WeatherData]:
        """Fetch weather data from OpenWeatherMap API.
        
        Returns:
            WeatherData object if successful, None otherwise
        """
        if not self.is_configured():
            self.logger.warning("OpenWeatherMap API key not configured")
            return None
        
        params = {
            "lat": self.latitude,
            "lon": self.longitude,
            "units": self.units,
            "exclude": "minutely,alerts",
            "appid": self.api_key
        }
        
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(self.BASE_URL, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        weather_data = self._parse_response(data)
                        self.logger.info(f"Weather fetched: {weather_data}")
                        return weather_data
                    elif response.status == 401:
                        self.logger.error("Invalid API key")
                        return None
                    elif response.status == 429:
                        self.logger.error("API rate limit exceeded")
                        return None
                    else:
                        self.logger.error(f"API error: {response.status}")
                        return None
        except asyncio.TimeoutError:
            self.logger.error("API request timed out")
            return None
        except aiohttp.ClientError as e:
            self.logger.error(f"Network error: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Failed to fetch weather: {e}")
            return None
    
    def _parse_response(self, data: dict) -> WeatherData:
        """Parse OpenWeatherMap API response.
        
        Args:
            data: JSON response from API
            
        Returns:
            WeatherData object
        """
        current = data.get("current", {})
        weather_list = current.get("weather", [{}])
        weather = weather_list[0] if weather_list else {}
        
        # Get tomorrow's forecast from daily array (index 1 = tomorrow)
        daily = data.get("daily", [])
        tomorrow = daily[1] if len(daily) > 1 else {}
        tomorrow_weather_list = tomorrow.get("weather", [{}])
        tomorrow_weather = tomorrow_weather_list[0] if tomorrow_weather_list else {}
        tomorrow_temp = tomorrow.get("temp", {})
        
        # Get tomorrow's sunrise and sunset times
        tomorrow_sunrise = tomorrow.get("sunrise", 0)
        tomorrow_sunset = tomorrow.get("sunset", 0)
        
        return WeatherData(
            temperature=round(current.get("temp", 0.0), 1),
            feels_like=round(current.get("feels_like", 0.0), 1),
            humidity=round(current.get("humidity", 0.0), 0),
            weather_main=weather.get("main", "Unknown"),
            weather_description=weather.get("description", ""),
            weather_icon=weather.get("icon", ""),
            wind_speed=round(current.get("wind_speed", 0.0), 1),
            wind_gust=round(current.get("wind_gust", 0.0), 1),
            pressure=int(current.get("pressure", 0)),
            uvi=round(current.get("uvi", 0.0), 1),
            visibility=int(current.get("visibility", 0)),
            sunrise=int(current.get("sunrise", 0)),
            sunset=int(current.get("sunset", 0)),
            tomorrow_sunrise=tomorrow_sunrise,
            tomorrow_sunset=tomorrow_sunset,
            timestamp=time.time(),
            # Tomorrow's forecast
            tomorrow_temp_max=round(tomorrow_temp.get("max", 0.0), 1),
            tomorrow_temp_min=round(tomorrow_temp.get("min", 0.0), 1),
            tomorrow_weather=tomorrow_weather.get("main", ""),
            tomorrow_uvi=round(tomorrow.get("uvi", 0.0), 1)
        )
