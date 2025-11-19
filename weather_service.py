import requests
from typing import Dict
from datetime import datetime, timedelta

class WeatherService:
    """Service for fetching weather data from OpenWeather API"""
    
    def __init__(self, api_key: str, base_url: str, cache_timeout: int = 300):
        self.api_key = api_key
        self.base_url = base_url
        self.cache_timeout = cache_timeout
        self._cache = {}
    
    def get_weather(self, city: str) -> Dict:
        """Fetch weather data for a city with caching"""
        # Check cache first
        cached_data = self._get_from_cache(city)
        if cached_data:
            return cached_data
        
        try:
            params = {
                "q": city,
                "appid": self.api_key,
                "units": "metric"
            }
            
            response = requests.get(self.base_url, params=params, timeout=10)
            data = response.json()
            
            # Check if request was successful
            if data.get("cod") != 200:
                return {
                    "success": False,
                    "error": data.get("message", "City not found")
                }
            
            # Parse and structure the data
            weather_data = self._parse_weather_data(data)
            
            # Cache the result
            self._add_to_cache(city, weather_data)
            
            return weather_data
            
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Request timed out. Please try again."}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Connection error. Check your internet."}
        except Exception as e:
            return {"success": False, "error": f"An error occurred: {str(e)}"}
    
    def _parse_weather_data(self, data: Dict) -> Dict:
        """Parse API response into a clean format"""
        return {
            "success": True,
            "city": data["name"],
            "country": data["sys"]["country"],
            "temp": round(data["main"]["temp"], 1),
            "feels_like": round(data["main"]["feels_like"], 1),
            "temp_min": round(data["main"]["temp_min"], 1),
            "temp_max": round(data["main"]["temp_max"], 1),
            "humidity": data["main"]["humidity"],
            "pressure": data["main"]["pressure"],
            "wind_speed": round(data["wind"]["speed"], 1),
            "wind_deg": data["wind"].get("deg", 0),
            "description": data["weather"][0]["description"].title(),
            "icon": data["weather"][0]["icon"],
            "clouds": data["clouds"]["all"],
            "visibility": data.get("visibility", 0) / 1000,
            "sunrise": datetime.fromtimestamp(data["sys"]["sunrise"]).strftime("%H:%M"),
            "sunset": datetime.fromtimestamp(data["sys"]["sunset"]).strftime("%H:%M"),
            "timestamp": datetime.now()
        }
    
    def _get_from_cache(self, city: str):
        """Get cached weather data if not expired"""
        if city.lower() in self._cache:
            cached_item = self._cache[city.lower()]
            if datetime.now() - cached_item["timestamp"] < timedelta(seconds=self.cache_timeout):
                return cached_item["data"]
            else:
                del self._cache[city.lower()]
        return None
    
    def _add_to_cache(self, city: str, data: Dict):
        """Add weather data to cache"""
        self._cache[city.lower()] = {
            "data": data,
            "timestamp": datetime.now()
        }
    
    def get_weather_icon_url(self, icon_code: str) -> str:
        """Get full URL for weather icon"""
        return f"https://openweathermap.org/img/wn/{icon_code}@2x.png"