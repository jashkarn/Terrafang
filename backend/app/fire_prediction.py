"""
Fire Spread Prediction Module
==============================
Uses real-time weather data (OpenWeatherMap API) + simplified Rothermel fire spread model
to predict fire behavior when smoke/fire is detected.

Provides:
  - Wind speed and direction at camera location
  - Fire spread rate and direction estimate
  - Time-to-reach radius predictions
  - Overall fire risk assessment
"""

import math
import asyncio
from datetime import datetime
from typing import Optional
from dataclasses import dataclass

import requests

from .config import settings


@dataclass
class WeatherData:
    """Real-time weather conditions at camera location."""
    temperature: float = 0.0       # Celsius
    humidity: float = 0.0          # Percentage (0-100)
    wind_speed: float = 0.0        # km/h
    wind_direction: float = 0.0    # Degrees (0=N, 90=E, 180=S, 270=W)
    wind_direction_name: str = ""  # "Northwest", "East", etc.
    description: str = ""          # "clear sky", "haze", etc.
    visibility: float = 10.0       # km
    fetched_at: str = ""


@dataclass
class FirePrediction:
    """Predicted fire behavior based on weather and terrain."""
    # Spread info
    spread_rate_kmh: float = 0.0       # How fast fire moves (km/h)
    spread_direction: str = ""          # "Southeast" (opposite to wind)
    spread_direction_degrees: float = 0.0

    # Time predictions
    radius_30min_km: float = 0.0
    radius_60min_km: float = 0.0
    radius_120min_km: float = 0.0

    # Risk assessment
    risk_level: str = "moderate"        # low, moderate, high, extreme
    risk_score: int = 0                 # 0-100
    risk_factors: list = None

    # Weather context
    weather: WeatherData = None

    # Human-readable summary
    summary: str = ""
    recommended_action: str = ""

    def __post_init__(self):
        if self.risk_factors is None:
            self.risk_factors = []


# Wind direction degrees to compass name
WIND_DIRECTIONS = [
    (0, "North"), (22.5, "North-Northeast"), (45, "Northeast"),
    (67.5, "East-Northeast"), (90, "East"), (112.5, "East-Southeast"),
    (135, "Southeast"), (157.5, "South-Southeast"), (180, "South"),
    (202.5, "South-Southwest"), (225, "Southwest"), (247.5, "West-Southwest"),
    (270, "West"), (292.5, "West-Northwest"), (315, "Northwest"),
    (337.5, "North-Northwest"), (360, "North"),
]


def _degrees_to_compass(degrees: float) -> str:
    """Convert wind direction in degrees to compass name."""
    for threshold, name in reversed(WIND_DIRECTIONS):
        if degrees >= threshold - 11.25:
            return name
    return "North"


def _opposite_direction(degrees: float) -> tuple:
    """Fire spreads in the direction the wind is blowing TO (opposite of 'from')."""
    # Wind direction in weather data means "wind coming FROM this direction"
    # Fire spreads in the direction wind is going TO
    spread_degrees = (degrees + 180) % 360
    spread_name = _degrees_to_compass(spread_degrees)
    return spread_degrees, spread_name


async def fetch_weather(lat: float = None, lon: float = None) -> Optional[WeatherData]:
    """
    Fetch real-time weather data from OpenWeatherMap API.
    Free tier: 1000 calls/day, no credit card needed.
    Sign up: https://openweathermap.org/api
    """
    api_key = settings.OPENWEATHER_API_KEY if hasattr(settings, 'OPENWEATHER_API_KEY') else ""
    if not api_key:
        print("[FIRE-PREDICT] No OPENWEATHER_API_KEY configured — using estimated weather")
        return None

    lat = lat or float(settings.GPS_LATITUDE or 28.6139)
    lon = lon or float(settings.GPS_LONGITUDE or 77.2090)

    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={api_key}&units=metric"

    try:
        def _fetch():
            resp = requests.get(url, timeout=5)
            resp.raise_for_status()
            return resp.json()

        data = await asyncio.to_thread(_fetch)

        wind_speed_ms = data.get("wind", {}).get("speed", 0)
        wind_speed_kmh = wind_speed_ms * 3.6  # m/s to km/h
        wind_deg = data.get("wind", {}).get("deg", 0)

        weather = WeatherData(
            temperature=data.get("main", {}).get("temp", 30),
            humidity=data.get("main", {}).get("humidity", 50),
            wind_speed=round(wind_speed_kmh, 1),
            wind_direction=wind_deg,
            wind_direction_name=_degrees_to_compass(wind_deg),
            description=data.get("weather", [{}])[0].get("description", ""),
            visibility=data.get("visibility", 10000) / 1000,  # meters to km
            fetched_at=datetime.now().isoformat(),
        )

        print(f"[FIRE-PREDICT] Weather fetched: {weather.temperature}°C, "
              f"Wind {weather.wind_speed} km/h from {weather.wind_direction_name}, "
              f"Humidity {weather.humidity}%")
        return weather

    except Exception as e:
        print(f"[FIRE-PREDICT] Weather API failed: {e}")
        return None


def _estimate_weather() -> WeatherData:
    """Fallback: estimate weather based on time of day (when API key not available)."""
    hour = datetime.now().hour
    # Rough estimates for North India
    if 10 <= hour <= 16:  # Hot afternoon
        return WeatherData(
            temperature=38, humidity=25, wind_speed=12,
            wind_direction=315, wind_direction_name="Northwest",
            description="hot and dry (estimated)",
            fetched_at=datetime.now().isoformat(),
        )
    elif 6 <= hour <= 9:  # Morning
        return WeatherData(
            temperature=28, humidity=55, wind_speed=8,
            wind_direction=90, wind_direction_name="East",
            description="morning conditions (estimated)",
            fetched_at=datetime.now().isoformat(),
        )
    else:  # Night
        return WeatherData(
            temperature=24, humidity=65, wind_speed=5,
            wind_direction=180, wind_direction_name="South",
            description="night conditions (estimated)",
            fetched_at=datetime.now().isoformat(),
        )


def calculate_fire_spread(weather: WeatherData, terrain: str = "mixed") -> FirePrediction:
    """
    Calculate fire spread using simplified Rothermel model.

    Rothermel (1972) model factors:
    - Wind speed (dominant factor — doubles spread per 10 km/h)
    - Humidity (dry = fast spread)
    - Temperature (hot = fast spread)
    - Terrain/vegetation (forest vs grassland)
    - Slope (uphill = faster)

    Reference: Anderson, H.E. (1982). Aids to Determining Fuel Models For Estimating Fire Behavior.
    """

    # Base spread rates by terrain (km/h in calm conditions)
    terrain_rates = {
        "grassland": 0.8,
        "shrubland": 0.5,
        "forest": 0.3,
        "mixed": 0.5,  # default
    }
    base_rate = terrain_rates.get(terrain, 0.5)

    # === Wind Factor ===
    # Fire spread increases exponentially with wind speed
    # Rothermel: R = R0 * (1 + phi_w) where phi_w = C * (U^B)
    # Simplified: doubles roughly every 10 km/h
    wind_factor = 1.0 + (weather.wind_speed / 8.0)  # More aggressive scaling

    # === Humidity Factor ===
    # Low humidity = dry fuel = burns faster
    # Dead fuel moisture correlates with relative humidity
    # Below 30% humidity = extreme fire weather
    if weather.humidity < 20:
        humidity_factor = 2.0   # Extreme dry
    elif weather.humidity < 30:
        humidity_factor = 1.6   # Very dry
    elif weather.humidity < 40:
        humidity_factor = 1.3   # Dry
    elif weather.humidity < 60:
        humidity_factor = 1.0   # Normal
    else:
        humidity_factor = 0.6   # Moist — slows spread

    # === Temperature Factor ===
    # Higher temps = drier fuel = faster spread
    if weather.temperature > 40:
        temp_factor = 1.5
    elif weather.temperature > 35:
        temp_factor = 1.3
    elif weather.temperature > 30:
        temp_factor = 1.1
    else:
        temp_factor = 1.0

    # === Calculate spread rate ===
    spread_rate = base_rate * wind_factor * humidity_factor * temp_factor
    spread_rate = round(spread_rate, 2)

    # === Fire spread direction (opposite of wind source) ===
    spread_degrees, spread_direction = _opposite_direction(weather.wind_direction)

    # === Radius predictions ===
    radius_30 = round(spread_rate * 0.5, 2)   # 30 min
    radius_60 = round(spread_rate * 1.0, 2)   # 60 min
    radius_120 = round(spread_rate * 2.0, 2)  # 120 min

    # === Risk Score (0-100) ===
    risk_score = 0
    risk_factors = []

    # Wind contribution (0-35 points)
    wind_points = min(35, int(weather.wind_speed * 1.5))
    risk_score += wind_points
    if weather.wind_speed > 20:
        risk_factors.append(f"High wind: {weather.wind_speed} km/h")
    elif weather.wind_speed > 10:
        risk_factors.append(f"Moderate wind: {weather.wind_speed} km/h")

    # Humidity contribution (0-35 points)
    humidity_points = max(0, int((100 - weather.humidity) * 0.35))
    risk_score += humidity_points
    if weather.humidity < 30:
        risk_factors.append(f"Very low humidity: {weather.humidity}%")
    elif weather.humidity < 50:
        risk_factors.append(f"Low humidity: {weather.humidity}%")

    # Temperature contribution (0-20 points)
    temp_points = max(0, min(20, int((weather.temperature - 25) * 1.5)))
    risk_score += temp_points
    if weather.temperature > 35:
        risk_factors.append(f"High temperature: {weather.temperature}°C")

    # Base fire detected = +10
    risk_score += 10
    risk_score = min(100, risk_score)

    # Risk level
    if risk_score >= 75:
        risk_level = "extreme"
    elif risk_score >= 55:
        risk_level = "high"
    elif risk_score >= 35:
        risk_level = "moderate"
    else:
        risk_level = "low"

    # === Summary ===
    summary = (
        f"Fire spreading {spread_direction} at ~{spread_rate} km/h. "
        f"Wind {weather.wind_speed} km/h from {weather.wind_direction_name}. "
        f"Humidity {weather.humidity}%, Temp {weather.temperature}°C. "
        f"Risk: {risk_level.upper()} ({risk_score}/100)."
    )

    # === Recommended action ===
    if risk_level == "extreme":
        action = "IMMEDIATE EVACUATION of downwind zones. Contact fire department NOW. Fire spreading rapidly."
    elif risk_level == "high":
        action = "Prepare for evacuation. Alert nearby settlements. Fire department should be notified."
    elif risk_level == "moderate":
        action = "Monitor closely. Prepare firebreaks. Alert local authorities."
    else:
        action = "Continue monitoring. Low spread conditions. Keep fire department informed."

    return FirePrediction(
        spread_rate_kmh=spread_rate,
        spread_direction=spread_direction,
        spread_direction_degrees=spread_degrees,
        radius_30min_km=radius_30,
        radius_60min_km=radius_60,
        radius_120min_km=radius_120,
        risk_level=risk_level,
        risk_score=risk_score,
        risk_factors=risk_factors,
        weather=weather,
        summary=summary,
        recommended_action=action,
    )


async def predict_fire_spread() -> FirePrediction:
    """
    Main entry point: fetch weather + calculate fire prediction.
    Called when fire/smoke is detected.
    """
    # Try to get real weather data
    weather = await fetch_weather()

    # Fallback to estimates if API unavailable
    if weather is None:
        weather = _estimate_weather()

    # Calculate fire spread prediction
    prediction = calculate_fire_spread(weather)

    print(f"[FIRE-PREDICT] {prediction.summary}")
    return prediction
