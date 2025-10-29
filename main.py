import time
import threading
import random
import datetime
import aiohttp
import asyncio
import json
import os
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple

# Core domain models

@dataclass
class Location:
    latitude: float
    longitude: float
    address: str = ""


@dataclass
class WeatherData:
    """Weather data for solar forecasting"""
    location: Location
    temperature_celsius: float
    humidity_percent: float
    cloud_cover_percent: float
    solar_irradiance_wm2: float
    wind_speed_ms: float
    visibility_km: float
    weather_condition: str
    timestamp: datetime.datetime
    
    def get_solar_efficiency_factor(self) -> float:
        """Calculate solar panel efficiency based on weather conditions"""
        # Base efficiency factor
        efficiency = 1.0
        
        # Temperature effect (optimal around 25°C)
        temp_factor = 1.0 - (abs(self.temperature_celsius - 25) * 0.004)
        efficiency *= max(0.7, temp_factor)
        
        # Cloud cover effect
        cloud_factor = 1.0 - (self.cloud_cover_percent / 100.0) * 0.8
        efficiency *= max(0.2, cloud_factor)
        
        # Solar irradiance effect (normalized to 1000 W/m²)
        irradiance_factor = self.solar_irradiance_wm2 / 1000.0
        efficiency *= min(1.2, irradiance_factor)
        
        return max(0.1, min(1.2, efficiency))


@dataclass
class RouteInfo:
    """Information about a route between two locations"""
    distance_km: float
    duration_minutes: float
    route_type: str  # "driving", "walking", etc.
    transmission_line_distance_km: float  # Straight-line distance for power transmission
    road_distance_km: float  # Actual road distance
    elevation_difference_m: float
    terrain_difficulty: str  # "flat", "hilly", "mountainous"
    
    def get_transmission_cost_multiplier(self) -> float:
        """Calculate transmission cost multiplier based on terrain and distance"""
        base_multiplier = 1.0
        
        # Terrain difficulty multiplier
        terrain_multipliers = {
            "flat": 1.0,
            "hilly": 1.3,
            "mountainous": 1.8
        }
        terrain_multiplier = terrain_multipliers.get(self.terrain_difficulty, 1.0)
        
        # Distance-based multiplier (longer distances have higher per-km costs)
        if self.transmission_line_distance_km <= 1.0:
            distance_multiplier = 1.0
        elif self.transmission_line_distance_km <= 3.0:
            distance_multiplier = 1.2
        elif self.transmission_line_distance_km <= 5.0:
            distance_multiplier = 1.5
        else:
            distance_multiplier = 2.0
        
        return base_multiplier * terrain_multiplier * distance_multiplier


class GoogleMapsAPI:
    """Google Maps API client for accurate distance and route calculation"""
    
    def __init__(self, api_key: str = "demo_key"):
        self.api_key = api_key
        self.base_url = "https://maps.googleapis.com/maps/api"
        
    async def get_distance_matrix(self, origins: List[Location], destinations: List[Location]) -> Dict[str, Dict[str, RouteInfo]]:
        """Get distance matrix between multiple origins and destinations"""
        try:
            async with aiohttp.ClientSession() as session:
                # Prepare origins and destinations
                origins_str = "|".join([f"{loc.latitude},{loc.longitude}" for loc in origins])
                destinations_str = "|".join([f"{loc.latitude},{loc.longitude}" for loc in destinations])
                
                url = f"{self.base_url}/distancematrix/json"
                params = {
                    "origins": origins_str,
                    "destinations": destinations_str,
                    "units": "metric",
                    "mode": "driving",
                    "key": self.api_key
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_distance_matrix(data, origins, destinations)
                    else:
                        # Fallback to Haversine calculation
                        return self._calculate_haversine_matrix(origins, destinations)
        except Exception:
            # Fallback to Haversine calculation
            return self._calculate_haversine_matrix(origins, destinations)
    
    async def get_route_details(self, origin: Location, destination: Location) -> RouteInfo:
        """Get detailed route information between two locations"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/directions/json"
                params = {
                    "origin": f"{origin.latitude},{origin.longitude}",
                    "destination": f"{destination.latitude},{destination.longitude}",
                    "mode": "driving",
                    "key": self.api_key
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_route_details(data, origin, destination)
                    else:
                        # Fallback to Haversine calculation
                        return self._calculate_haversine_route(origin, destination)
        except Exception:
            # Fallback to Haversine calculation
            return self._calculate_haversine_route(origin, destination)
    
    async def get_elevation_profile(self, origin: Location, destination: Location) -> Dict[str, float]:
        """Get elevation profile between two locations"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/elevation/json"
                params = {
                    "locations": f"{origin.latitude},{origin.longitude}|{destination.latitude},{destination.longitude}",
                    "key": self.api_key
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_elevation_data(data)
                    else:
                        # Fallback to estimated elevation
                        return {"elevation_difference": 0.0, "terrain": "flat"}
        except Exception:
            # Fallback to estimated elevation
            return {"elevation_difference": 0.0, "terrain": "flat"}
    
    def _parse_distance_matrix(self, data: dict, origins: List[Location], destinations: List[Location]) -> Dict[str, Dict[str, RouteInfo]]:
        """Parse Google Maps Distance Matrix API response"""
        result = {}
        
        rows = data.get("rows", [])
        for i, row in enumerate(rows):
            if i >= len(origins):
                break
                
            origin_key = f"origin_{i}"
            result[origin_key] = {}
            
            elements = row.get("elements", [])
            for j, element in enumerate(elements):
                if j >= len(destinations):
                    break
                    
                dest_key = f"dest_{j}"
                
                if element.get("status") == "OK":
                    distance_m = element.get("distance", {}).get("value", 0)
                    duration_s = element.get("duration", {}).get("value", 0)
                    
                    road_distance_km = distance_m / 1000.0
                    transmission_distance_km = self._calculate_haversine_distance(origins[i], destinations[j])
                    
                    route_info = RouteInfo(
                        distance_km=transmission_distance_km,  # Use straight-line for transmission
                        duration_minutes=duration_s / 60.0,
                        route_type="driving",
                        transmission_line_distance_km=transmission_distance_km,
                        road_distance_km=road_distance_km,
                        elevation_difference_m=0.0,  # Will be updated with elevation API
                        terrain_difficulty="flat"  # Default, will be updated
                    )
                else:
                    # Fallback to Haversine
                    route_info = self._calculate_haversine_route(origins[i], destinations[j])
                
                result[origin_key][dest_key] = route_info
        
        return result
    
    def _parse_route_details(self, data: dict, origin: Location, destination: Location) -> RouteInfo:
        """Parse Google Maps Directions API response"""
        routes = data.get("routes", [])
        if not routes:
            return self._calculate_haversine_route(origin, destination)
        
        route = routes[0]
        legs = route.get("legs", [])
        if not legs:
            return self._calculate_haversine_route(origin, destination)
        
        leg = legs[0]
        distance_m = leg.get("distance", {}).get("value", 0)
        duration_s = leg.get("duration", {}).get("value", 0)
        
        road_distance_km = distance_m / 1000.0
        transmission_distance_km = self._calculate_haversine_distance(origin, destination)
        
        return RouteInfo(
            distance_km=transmission_distance_km,
            duration_minutes=duration_s / 60.0,
            route_type="driving",
            transmission_line_distance_km=transmission_distance_km,
            road_distance_km=road_distance_km,
            elevation_difference_m=0.0,
            terrain_difficulty=self._estimate_terrain_difficulty(transmission_distance_km)
        )
    
    def _parse_elevation_data(self, data: dict) -> Dict[str, float]:
        """Parse Google Maps Elevation API response"""
        results = data.get("results", [])
        if len(results) < 2:
            return {"elevation_difference": 0.0, "terrain": "flat"}
        
        elevation_start = results[0].get("elevation", 0)
        elevation_end = results[-1].get("elevation", 0)
        elevation_diff = abs(elevation_end - elevation_start)
        
        # Determine terrain difficulty based on elevation difference
        if elevation_diff < 50:
            terrain = "flat"
        elif elevation_diff < 200:
            terrain = "hilly"
        else:
            terrain = "mountainous"
        
        return {
            "elevation_difference": elevation_diff,
            "terrain": terrain
        }
    
    def _calculate_haversine_distance(self, origin: Location, destination: Location) -> float:
        """Calculate straight-line distance using Haversine formula"""
        from math import cos, sin, asin, sqrt, radians
        
        # Convert to radians
        lat1, lon1, lat2, lon2 = map(radians, [
            origin.latitude, origin.longitude,
            destination.latitude, destination.longitude
        ])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        r = 6371  # Earth's radius in kilometers
        
        return c * r
    
    def _calculate_haversine_matrix(self, origins: List[Location], destinations: List[Location]) -> Dict[str, Dict[str, RouteInfo]]:
        """Calculate distance matrix using Haversine formula as fallback"""
        result = {}
        
        for i, origin in enumerate(origins):
            origin_key = f"origin_{i}"
            result[origin_key] = {}
            
            for j, destination in enumerate(destinations):
                dest_key = f"dest_{j}"
                route_info = self._calculate_haversine_route(origin, destination)
                result[origin_key][dest_key] = route_info
        
        return result
    
    def _calculate_haversine_route(self, origin: Location, destination: Location) -> RouteInfo:
        """Calculate route info using Haversine formula as fallback"""
        distance_km = self._calculate_haversine_distance(origin, destination)
        
        # Estimate road distance (typically 1.2-1.5x straight-line distance)
        road_distance_km = distance_km * 1.3
        
        # Estimate duration (assuming 40 km/h average speed in city)
        duration_minutes = (road_distance_km / 40.0) * 60.0
        
        return RouteInfo(
            distance_km=distance_km,
            duration_minutes=duration_minutes,
            route_type="estimated",
            transmission_line_distance_km=distance_km,
            road_distance_km=road_distance_km,
            elevation_difference_m=0.0,
            terrain_difficulty=self._estimate_terrain_difficulty(distance_km)
        )
    
    def _estimate_terrain_difficulty(self, distance_km: float) -> str:
        """Estimate terrain difficulty based on distance (simple heuristic)"""
        # This is a simple heuristic - in reality, you'd use elevation data
        if distance_km < 2.0:
            return "flat"
        elif distance_km < 5.0:
            return "hilly"
        else:
            return "mountainous"


class EnhancedDistanceCalculator:
    """Enhanced distance calculator using Google Maps API with BESCOM transmission cost calculation"""
    
    def __init__(self, google_maps_api: GoogleMapsAPI):
        self.google_maps_api = google_maps_api
        
    async def calculate_transmission_costs(self, producer: Location, consumers: List[Location]) -> Dict[str, Dict[str, float]]:
        """Calculate BESCOM transmission costs for all consumers"""
        transmission_costs = {}
        
        # Get route details for all consumers
        for i, consumer in enumerate(consumers):
            consumer_id = f"C{i+1}"
            
            try:
                route_info = await self.google_maps_api.get_route_details(producer, consumer)
                elevation_data = await self.google_maps_api.get_elevation_profile(producer, consumer)
                
                # Update route info with elevation data
                route_info.elevation_difference_m = elevation_data.get("elevation_difference", 0.0)
                route_info.terrain_difficulty = elevation_data.get("terrain", "flat")
                
                # Calculate BESCOM transmission costs
                costs = self._calculate_bescom_costs(route_info)
                transmission_costs[consumer_id] = costs
                
            except Exception as e:
                # Fallback to simple calculation
                fallback_route = self.google_maps_api._calculate_haversine_route(producer, consumer)
                costs = self._calculate_bescom_costs(fallback_route)
                transmission_costs[consumer_id] = costs
        
        return transmission_costs
    
    def _calculate_bescom_costs(self, route_info: RouteInfo) -> Dict[str, float]:
        """Calculate detailed BESCOM transmission costs"""
        # Base transmission rate (₹ per kWh per km)
        base_rate_per_kwh_per_km = 1.0
        
        # Get terrain and distance multipliers
        cost_multiplier = route_info.get_transmission_cost_multiplier()
        
        # Distance-based costs
        distance_km = route_info.transmission_line_distance_km
        
        # Infrastructure costs (higher for longer distances)
        infrastructure_cost_per_km = 0.5 if distance_km <= 2.0 else 0.8
        
        # Grid loss compensation (producer pays for transmission losses)
        grid_loss_percent = min(15.0, distance_km * 0.5)  # 0.5% loss per km, max 15%
        loss_compensation_per_kwh = grid_loss_percent / 100.0 * 2.0  # ₹2 per % loss
        
        # Maintenance costs (terrain-dependent)
        terrain_maintenance_costs = {
            "flat": 0.1,
            "hilly": 0.3,
            "mountainous": 0.6
        }
        maintenance_cost_per_kwh = terrain_maintenance_costs.get(route_info.terrain_difficulty, 0.1)
        
        # Total cost per kWh
        total_cost_per_kwh = (
            (base_rate_per_kwh_per_km * distance_km * cost_multiplier) +
            (infrastructure_cost_per_km * distance_km / 10.0) +  # Amortized over usage
            loss_compensation_per_kwh +
            maintenance_cost_per_kwh
        )
        
        return {
            "distance_km": distance_km,
            "road_distance_km": route_info.road_distance_km,
            "elevation_difference_m": route_info.elevation_difference_m,
            "terrain_difficulty": route_info.terrain_difficulty,
            "grid_loss_percent": grid_loss_percent,
            "cost_multiplier": cost_multiplier,
            "base_rate_per_kwh": base_rate_per_kwh_per_km * distance_km,
            "infrastructure_cost_per_kwh": infrastructure_cost_per_km * distance_km / 10.0,
            "loss_compensation_per_kwh": loss_compensation_per_kwh,
            "maintenance_cost_per_kwh": maintenance_cost_per_kwh,
            "total_transmission_cost_per_kwh": total_cost_per_kwh,
            "google_maps_url": f"https://maps.google.com/maps?saddr={route_info.transmission_line_distance_km}&daddr={distance_km}"
        }
    
    async def find_nearest_consumers(self, producer: Location, consumers: List[Location], max_distance_km: float = 5.0) -> List[Tuple[int, float, RouteInfo]]:
        """Find consumers within maximum distance, sorted by proximity"""
        consumer_distances = []
        
        for i, consumer in enumerate(consumers):
            try:
                route_info = await self.google_maps_api.get_route_details(producer, consumer)
                
                if route_info.transmission_line_distance_km <= max_distance_km:
                    consumer_distances.append((i, route_info.transmission_line_distance_km, route_info))
                    
            except Exception:
                # Fallback calculation
                fallback_route = self.google_maps_api._calculate_haversine_route(producer, consumer)
                if fallback_route.transmission_line_distance_km <= max_distance_km:
                    consumer_distances.append((i, fallback_route.transmission_line_distance_km, fallback_route))
        
        # Sort by distance (nearest first)
        consumer_distances.sort(key=lambda x: x[1])
        return consumer_distances


class WeatherAPI:
    """Weather API client for accurate solar forecasting"""
    
    def __init__(self, api_key: str = "fc43e1d0ee475b6b6ccf9342605cfb24"):
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/2.5"
        
    async def get_current_weather(self, location: Location) -> WeatherData:
        """Get current weather data for a location"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/weather"
                params = {
                    "lat": location.latitude,
                    "lon": location.longitude,
                    "appid": self.api_key,
                    "units": "metric"
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_weather_data(data, location)
                    else:
                        # Fallback to simulated data if API fails
                        return self._generate_realistic_weather(location)
        except Exception:
            # Fallback to simulated data if network fails
            return self._generate_realistic_weather(location)
    
    async def get_solar_forecast(self, location: Location, hours_ahead: int = 24) -> List[WeatherData]:
        """Get solar forecast for next N hours"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/forecast"
                params = {
                    "lat": location.latitude,
                    "lon": location.longitude,
                    "appid": self.api_key,
                    "units": "metric",
                    "cnt": min(40, hours_ahead // 3)  # API returns 3-hour intervals
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_forecast_data(data, location)
                    else:
                        # Fallback to simulated forecast
                        return self._generate_realistic_forecast(location, hours_ahead)
        except Exception:
            # Fallback to simulated forecast
            return self._generate_realistic_forecast(location, hours_ahead)
    
    def _parse_weather_data(self, data: dict, location: Location) -> WeatherData:
        """Parse OpenWeatherMap API response"""
        main = data.get("main", {})
        weather = data.get("weather", [{}])[0]
        clouds = data.get("clouds", {})
        wind = data.get("wind", {})
        visibility = data.get("visibility", 10000) / 1000  # Convert to km
        
        # Estimate solar irradiance based on cloud cover and time
        cloud_cover = clouds.get("all", 0)
        base_irradiance = self._calculate_solar_irradiance(location)
        solar_irradiance = base_irradiance * (1 - cloud_cover / 100 * 0.8)
        
        return WeatherData(
            location=location,
            temperature_celsius=main.get("temp", 25),
            humidity_percent=main.get("humidity", 50),
            cloud_cover_percent=cloud_cover,
            solar_irradiance_wm2=solar_irradiance,
            wind_speed_ms=wind.get("speed", 2),
            visibility_km=visibility,
            weather_condition=weather.get("description", "clear sky"),
            timestamp=datetime.datetime.now()
        )
    
    def _parse_forecast_data(self, data: dict, location: Location) -> List[WeatherData]:
        """Parse OpenWeatherMap forecast API response"""
        forecast_list = []
        
        for item in data.get("list", []):
            main = item.get("main", {})
            weather = item.get("weather", [{}])[0]
            clouds = item.get("clouds", {})
            wind = item.get("wind", {})
            dt = datetime.datetime.fromtimestamp(item.get("dt", 0))
            
            cloud_cover = clouds.get("all", 0)
            base_irradiance = self._calculate_solar_irradiance(location, dt)
            solar_irradiance = base_irradiance * (1 - cloud_cover / 100 * 0.8)
            
            weather_data = WeatherData(
                location=location,
                temperature_celsius=main.get("temp", 25),
                humidity_percent=main.get("humidity", 50),
                cloud_cover_percent=cloud_cover,
                solar_irradiance_wm2=solar_irradiance,
                wind_speed_ms=wind.get("speed", 2),
                visibility_km=10.0,
                weather_condition=weather.get("description", "clear sky"),
                timestamp=dt
            )
            forecast_list.append(weather_data)
        
        return forecast_list
    
    def _calculate_solar_irradiance(self, location: Location, dt: datetime.datetime = None) -> float:
        """Calculate theoretical solar irradiance based on location and time"""
        if dt is None:
            dt = datetime.datetime.now()
        
        hour = dt.hour
        
        # Simple solar irradiance model based on time of day
        if hour < 6 or hour > 18:
            return 0  # No sun
        elif hour < 8:
            return 200 * (hour - 6) / 2  # Morning ramp
        elif hour < 10:
            return 200 + 400 * (hour - 8) / 2  # Increasing
        elif hour < 14:
            return 600 + 400 * (1 - abs(hour - 12) / 2)  # Peak around noon
        elif hour < 16:
            return 600 - 300 * (hour - 14) / 2  # Afternoon decline
        else:
            return 300 - 300 * (hour - 16) / 2  # Evening decline
    
    def _generate_realistic_weather(self, location: Location) -> WeatherData:
        """Generate realistic weather data when API is unavailable"""
        current_hour = datetime.datetime.now().hour
        
        # Bangalore weather patterns
        if 6 <= current_hour <= 18:  # Daytime
            temperature = random.uniform(22, 32)
            cloud_cover = random.choices([10, 30, 50, 70, 90], weights=[0.3, 0.25, 0.2, 0.15, 0.1])[0]
            conditions = ["clear sky", "few clouds", "scattered clouds", "broken clouds", "overcast"]
            condition = random.choices(conditions, weights=[0.3, 0.25, 0.2, 0.15, 0.1])[0]
        else:  # Nighttime
            temperature = random.uniform(18, 25)
            cloud_cover = random.uniform(20, 60)
            condition = "clear sky"
        
        solar_irradiance = self._calculate_solar_irradiance(location) * (1 - cloud_cover / 100 * 0.8)
        
        return WeatherData(
            location=location,
            temperature_celsius=temperature,
            humidity_percent=random.uniform(40, 80),
            cloud_cover_percent=cloud_cover,
            solar_irradiance_wm2=solar_irradiance,
            wind_speed_ms=random.uniform(1, 5),
            visibility_km=random.uniform(8, 15),
            weather_condition=condition,
            timestamp=datetime.datetime.now()
        )
    
    def _generate_realistic_forecast(self, location: Location, hours_ahead: int) -> List[WeatherData]:
        """Generate realistic forecast when API is unavailable"""
        forecast = []
        base_time = datetime.datetime.now()
        
        for i in range(0, hours_ahead, 3):  # 3-hour intervals
            forecast_time = base_time + datetime.timedelta(hours=i)
            
            # Simulate weather progression
            if 6 <= forecast_time.hour <= 18:
                temperature = random.uniform(22, 32)
                cloud_cover = random.uniform(10, 80)
            else:
                temperature = random.uniform(18, 25)
                cloud_cover = random.uniform(20, 60)
            
            solar_irradiance = self._calculate_solar_irradiance(location, forecast_time)
            solar_irradiance *= (1 - cloud_cover / 100 * 0.8)
            
            weather_data = WeatherData(
                location=location,
                temperature_celsius=temperature,
                humidity_percent=random.uniform(40, 80),
                cloud_cover_percent=cloud_cover,
                solar_irradiance_wm2=solar_irradiance,
                wind_speed_ms=random.uniform(1, 5),
                visibility_km=random.uniform(8, 15),
                weather_condition="partly cloudy",
                timestamp=forecast_time
            )
            forecast.append(weather_data)
        
        return forecast


class SolarForecastEngine:
    """Enhanced solar forecasting using weather data"""
    
    def __init__(self, weather_api: WeatherAPI):
        self.weather_api = weather_api
        
    async def get_accurate_solar_forecast(self, location: Location, panel_capacity_kw: float = 5.0) -> Dict[str, float]:
        """Get accurate solar generation forecast for a location"""
        try:
            # Get current weather and 24-hour forecast
            current_weather = await self.weather_api.get_current_weather(location)
            forecast_data = await self.weather_api.get_solar_forecast(location, 24)
            
            # Calculate daily generation potential
            daily_generation = 0.0
            hourly_breakdown = {}
            
            # Current hour
            current_efficiency = current_weather.get_solar_efficiency_factor()
            current_generation = panel_capacity_kw * current_efficiency
            daily_generation += current_generation
            
            # Forecast hours
            for weather_data in forecast_data:
                efficiency = weather_data.get_solar_efficiency_factor()
                hourly_generation = panel_capacity_kw * efficiency
                daily_generation += hourly_generation
                
                hour_key = weather_data.timestamp.strftime("%H:00")
                hourly_breakdown[hour_key] = hourly_generation
            
            return {
                "daily_total_kwh": daily_generation,
                "current_conditions": current_weather.weather_condition,
                "current_efficiency": current_efficiency,
                "current_irradiance": current_weather.solar_irradiance_wm2,
                "hourly_forecast": hourly_breakdown,
                "confidence_score": self._calculate_confidence(current_weather, forecast_data)
            }
            
        except Exception as e:
            # Fallback to basic calculation
            return {
                "daily_total_kwh": random.uniform(15.0, 22.0),
                "current_conditions": "data unavailable",
                "current_efficiency": 0.8,
                "current_irradiance": 600.0,
                "hourly_forecast": {},
                "confidence_score": 0.5
            }
    
    def _calculate_confidence(self, current: WeatherData, forecast: List[WeatherData]) -> float:
        """Calculate forecast confidence based on weather stability"""
        if not forecast:
            return 0.5
        
        # Check weather stability (less variation = higher confidence)
        cloud_variations = [abs(w.cloud_cover_percent - current.cloud_cover_percent) for w in forecast]
        avg_variation = sum(cloud_variations) / len(cloud_variations)
        
        # High confidence for stable weather, low for variable
        confidence = max(0.3, min(0.95, 1.0 - avg_variation / 100.0))
        return confidence


@dataclass
class Consumer:
    consumer_id: str
    demand_kwh: float
    max_price_per_kwh: float
    location: Location
    prepaid_amount_rs: float = 0.0
    allocated_kwh: float = 0.0


@dataclass
class Producer:
    producer_id: str
    forecast_solar_generation_kwh: float
    base_price_per_kwh: float = 5.0  # ₹5/unit
    self_need_kwh: float = 0.0
    location: Location = field(default_factory=lambda: Location(0.0, 0.0, ""))
    allocated_total_kwh: float = 0.0
    committed_kwh: float = 0.0

    def define_producer_need(self, self_need_kwh: float) -> None:
        self.self_need_kwh = max(0.0, self_need_kwh)

    @property
    def available_for_sale_kwh(self) -> float:
        return max(0.0, self.forecast_solar_generation_kwh - self.self_need_kwh)


# Pricing and system agents

class BESCOMPricingAgent:
    def __init__(self, transfer_cost_per_kwh_per_km_rs: float = 1.0) -> None:
        self.transfer_cost_per_kwh_per_km_rs = transfer_cost_per_kwh_per_km_rs

    def transfer_cost(self, energy_kwh: float, distance_km: float) -> float:
        return energy_kwh * distance_km * self.transfer_cost_per_kwh_per_km_rs


class PenaltyAgent:
    OVERUSE_RS_PER_KWH = 15.0
    UNDERUSE_RS_PER_KWH = 12.0
    PRODUCER_SHORTFALL_RS_PER_KWH = 10.0

    def calculate_consumer_penalty(self, allocated_kwh: float, consumed_kwh: float) -> float:
        if consumed_kwh > allocated_kwh:
            return (consumed_kwh - allocated_kwh) * self.OVERUSE_RS_PER_KWH
        if consumed_kwh < allocated_kwh:
            return (allocated_kwh - consumed_kwh) * self.UNDERUSE_RS_PER_KWH
        return 0.0

    def calculate_producer_penalty(self, committed_kwh: float, generated_kwh: float) -> float:
        if generated_kwh < committed_kwh:
            return (committed_kwh - generated_kwh) * self.PRODUCER_SHORTFALL_RS_PER_KWH
        return 0.0


class LogicOptimizer:
    def __init__(self, google_maps_api: GoogleMapsAPI = None):
        self.google_maps_api = google_maps_api
        self.distance_calculator = EnhancedDistanceCalculator(google_maps_api) if google_maps_api else None
        
    def calculate_distance(self, a: Location, b: Location) -> float:
        """Calculate distance between two locations (fallback to Haversine if Google Maps unavailable)"""
        if self.google_maps_api:
            try:
                # Use Google Maps for accurate distance
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                route_info = loop.run_until_complete(
                    self.google_maps_api.get_route_details(a, b)
                )
                loop.close()
                return route_info.transmission_line_distance_km
            except Exception:
                # Fallback to Haversine
                pass
        
        # Haversine approximation for fallback
        from math import cos, radians, sqrt
        lat1, lon1, lat2, lon2 = map(radians, [a.latitude, a.longitude, b.latitude, b.longitude])
        x = (lon2 - lon1) * cos((lat1 + lat2) / 2.0)
        y = (lat2 - lat1)
        R = 6371.0  # km
        return sqrt(x * x + y * y) * R

    async def get_accurate_route_info(self, a: Location, b: Location) -> RouteInfo:
        """Get detailed route information using Google Maps"""
        if self.google_maps_api:
            try:
                return await self.google_maps_api.get_route_details(a, b)
            except Exception:
                pass
        
        # Fallback to Haversine calculation
        distance = self.calculate_distance(a, b)
        return RouteInfo(
            distance_km=distance,
            duration_minutes=(distance / 40.0) * 60.0,  # Assume 40 km/h
            route_type="estimated",
            transmission_line_distance_km=distance,
            road_distance_km=distance * 1.3,
            elevation_difference_m=0.0,
            terrain_difficulty="flat"
        )

    def calculate_grid_loss(self, distance_km: float, terrain_difficulty: str = "flat") -> float:
        """Enhanced grid loss calculation considering terrain"""
        # Base loss: 0.5% per km, capped at 15%
        base_loss = min(0.15, 0.005 * distance_km)
        
        # Terrain multiplier for transmission losses
        terrain_multipliers = {
            "flat": 1.0,
            "hilly": 1.2,
            "mountainous": 1.5
        }
        terrain_multiplier = terrain_multipliers.get(terrain_difficulty, 1.0)
        
        return min(0.20, base_loss * terrain_multiplier)  # Cap at 20% total loss

    def effective_delivered_kwh(self, requested_kwh: float, loss_fraction: float) -> float:
        return requested_kwh * (1.0 - loss_fraction)
    
    async def find_optimal_consumers_by_distance(self, producer_location: Location, consumers: List, max_distance_km: float = 5.0) -> List[Tuple[int, float, Dict]]:
        """Find and rank consumers by distance and transmission cost efficiency"""
        if not self.distance_calculator:
            # Fallback to simple distance calculation
            consumer_distances = []
            for i, consumer in enumerate(consumers):
                distance = self.calculate_distance(producer_location, consumer.location)
                if distance <= max_distance_km:
                    consumer_distances.append((i, distance, {"terrain": "flat", "cost_multiplier": 1.0}))
            return sorted(consumer_distances, key=lambda x: x[1])
        
        # Use Google Maps for accurate routing
        consumer_locations = [consumer.location for consumer in consumers]
        transmission_costs = await self.distance_calculator.calculate_transmission_costs(
            producer_location, consumer_locations
        )
        
        optimal_consumers = []
        for i, consumer in enumerate(consumers):
            consumer_id = f"C{i+1}"
            if consumer_id in transmission_costs:
                cost_data = transmission_costs[consumer_id]
                distance = cost_data["distance_km"]
                
                if distance <= max_distance_km:
                    # Calculate efficiency score (lower cost per kWh = better)
                    efficiency_score = 1.0 / cost_data["total_transmission_cost_per_kwh"]
                    
                    optimal_consumers.append((i, distance, {
                        "transmission_cost_per_kwh": cost_data["total_transmission_cost_per_kwh"],
                        "terrain": cost_data["terrain_difficulty"],
                        "cost_multiplier": cost_data["cost_multiplier"],
                        "efficiency_score": efficiency_score,
                        "grid_loss_percent": cost_data["grid_loss_percent"]
                    }))
        
        # Sort by efficiency score (highest first), then by distance (lowest first)
        return sorted(optimal_consumers, key=lambda x: (-x[2]["efficiency_score"], x[1]))


class SupplyAgent:
    def __init__(self, producer: Producer) -> None:
        self.producer = producer

    def generate_bid(self) -> Dict[str, float]:
        # Base price logic at ₹5/unit; producer can set different base price if needed
        return {
            "producer_id": self.producer.producer_id,
            "available_kwh": self.producer.available_for_sale_kwh,
            "base_price_per_kwh": self.producer.base_price_per_kwh,
        }


class ConsumerSelectionAgent:
    """Intelligent agent that decides which consumers should receive energy allocation."""
    
    def __init__(self, optimizer: LogicOptimizer, bescom: BESCOMPricingAgent) -> None:
        self.optimizer = optimizer
        self.bescom = bescom
    
    def calculate_consumer_profitability(self, producer: Producer, consumer: Consumer, bid_price: float) -> Dict[str, float]:
        """Calculate profitability metrics for a consumer."""
        distance = self.optimizer.calculate_distance(producer.location, consumer.location)
        loss = self.optimizer.calculate_grid_loss(distance)
        
        # Calculate costs
        transfer_cost_per_kwh = self.bescom.transfer_cost(1.0, distance)
        total_cost_per_kwh = transfer_cost_per_kwh + (loss * 2.0)  # Loss penalty
        
        # Calculate profit per kWh
        profit_per_kwh = bid_price - total_cost_per_kwh
        
        # Calculate total potential profit
        potential_profit = profit_per_kwh * consumer.demand_kwh
        
        # Calculate efficiency score (profit per unit distance)
        efficiency_score = profit_per_kwh / max(0.1, distance) if distance > 0 else profit_per_kwh * 10
        
        return {
            "profit_per_kwh": profit_per_kwh,
            "total_potential_profit": potential_profit,
            "efficiency_score": efficiency_score,
            "distance": distance,
            "loss": loss,
            "transfer_cost": transfer_cost_per_kwh
        }
    
    def select_optimal_consumers(
        self, 
        producer: Producer, 
        consumers: List[Consumer], 
        bidding_prices: Dict[str, float],
        available_energy: float
    ) -> List[Tuple[Consumer, float, float]]:
        """
        Select optimal consumers for energy allocation based on:
        1. Profitability (higher bid, lower costs)
        2. Demand matching (exact or close matches preferred)
        3. Efficiency (profit per distance)
        4. Prepayment sufficiency
        """
        consumer_metrics = []
        
        for consumer in consumers:
            bid_price = max(bidding_prices.get(consumer.consumer_id, producer.base_price_per_kwh), producer.base_price_per_kwh)
            metrics = self.calculate_consumer_profitability(producer, consumer, bid_price)
            
            # Check if consumer has sufficient prepayment
            distance = metrics["distance"]
            loss = metrics["loss"]
            required_send_kwh = consumer.demand_kwh / max(1e-6, 1.0 - loss)
            transfer_cost_total = self.bescom.transfer_cost(required_send_kwh, distance)
            energy_cost = consumer.demand_kwh * bid_price
            total_required = energy_cost + transfer_cost_total
            
            if consumer.prepaid_amount_rs >= total_required:
                consumer_metrics.append((consumer, metrics, bid_price))
        
        # Sort by multiple criteria
        def sort_key(item):
            consumer, metrics, bid_price = item
            # Primary: Total potential profit
            # Secondary: Efficiency score
            # Tertiary: Higher bid price
            return (
                metrics["total_potential_profit"],
                metrics["efficiency_score"], 
                bid_price
            )
        
        consumer_metrics.sort(key=sort_key, reverse=True)
        
        # Select consumers that fit within available energy
        selected_consumers = []
        remaining_energy = available_energy
        
        for consumer, metrics, bid_price in consumer_metrics:
            if remaining_energy <= 0:
                break
                
            # Check if we can fulfill this consumer's demand
            if consumer.demand_kwh <= remaining_energy:
                selected_consumers.append((consumer, consumer.demand_kwh, bid_price))
                remaining_energy -= consumer.demand_kwh
            else:
                # Partial allocation if beneficial
                if metrics["profit_per_kwh"] > 0 and remaining_energy > 0:
                    partial_allocation = min(remaining_energy, consumer.demand_kwh)
                    selected_consumers.append((consumer, partial_allocation, bid_price))
                    remaining_energy -= partial_allocation
        
        return selected_consumers
    
    def explain_selection_decision(
        self, 
        selected_consumers: List[Tuple[Consumer, float, float]], 
        rejected_consumers: List[Consumer]
    ) -> None:
        """Explain why certain consumers were selected or rejected."""
        print("\n🧠 Consumer Selection Agent Decision:")
        print("=" * 50)
        
        if selected_consumers:
            print("✅ SELECTED CONSUMERS:")
            for consumer, allocated_kwh, bid_price in selected_consumers:
                distance = self.optimizer.calculate_distance(
                    Location(12.9716, 77.5946, "Producer"), consumer.location
                )
                loss = self.optimizer.calculate_grid_loss(distance)
                transfer_cost = self.bescom.transfer_cost(allocated_kwh, distance)
                profit = (bid_price - transfer_cost/allocated_kwh) * allocated_kwh if allocated_kwh > 0 else 0
                
                print(f"  • {consumer.consumer_id}: {allocated_kwh:.2f} kWh @ ₹{bid_price:.2f}/kWh")
                print(f"    Distance: {distance:.2f}km, Loss: {loss:.1%}, Profit: ₹{profit:.2f}")
        
        if rejected_consumers:
            print("\n❌ REJECTED CONSUMERS:")
            for consumer in rejected_consumers:
                distance = self.optimizer.calculate_distance(
                    Location(12.9716, 77.5946, "Producer"), consumer.location
                )
                print(f"  • {consumer.consumer_id}: Distance {distance:.2f}km, Demand {consumer.demand_kwh:.2f} kWh")
                print(f"    Reason: Insufficient prepayment or low profitability")
        
        print("=" * 50)


class AuctionAgent:
    def __init__(
        self,
        bescom: BESCOMPricingAgent,
        optimizer: LogicOptimizer,
        penalty_agent: PenaltyAgent,
    ) -> None:
        self.bescom = bescom
        self.optimizer = optimizer
        self.penalty_agent = penalty_agent
        self.selection_agent = ConsumerSelectionAgent(optimizer, bescom)

    def _score_consumer(
        self,
        producer: Producer,
        consumer: Consumer,
        bid_price_per_kwh: float,
    ) -> Tuple[float, float, float]:
        distance = self.optimizer.calculate_distance(producer.location, consumer.location)
        loss = self.optimizer.calculate_grid_loss(distance)
        # Net price after expected transfer cost per delivered kWh
        # Approx transfer cost per delivered kWh: cost for requested_kwh normalized by delivered energy
        transfer_per_kwh = self.bescom.transfer_cost(1.0, distance)  # per kWh for 1 km distance
        # Higher bid price is better, higher loss and distance are worse
        score = bid_price_per_kwh - transfer_per_kwh - (loss * 2.0)
        return score, distance, loss

    def run_allocation(
        self,
        producer: Producer,
        consumers: List[Consumer],
        bidding_prices: Dict[str, float],
    ) -> List[Tuple[str, float, float]]:
        """Run intelligent allocation using Consumer Selection Agent."""
        available = producer.available_for_sale_kwh
        if available <= 0:
            return []

        # Filter consumers within 3km
        nearby_consumers = []
        for consumer in consumers:
            distance = self.optimizer.calculate_distance(producer.location, consumer.location)
            if distance <= 3.0:
                nearby_consumers.append(consumer)

        # Use Consumer Selection Agent for intelligent allocation
        selected_consumers = self.selection_agent.select_optimal_consumers(
            producer, nearby_consumers, bidding_prices, available
        )

        # Convert to allocation format and handle losses
        allocations: List[Tuple[str, float, float]] = []
        remaining = available
        
        for consumer, allocated_kwh, bid_price in selected_consumers:
            if remaining <= 0:
                break
                
            distance = self.optimizer.calculate_distance(producer.location, consumer.location)
            loss = self.optimizer.calculate_grid_loss(distance)
            
            # Account for transmission losses
            required_send_kwh = allocated_kwh / max(1e-6, 1.0 - loss)
            actual_send_kwh = min(remaining, required_send_kwh)
            delivered_kwh = self.optimizer.effective_delivered_kwh(actual_send_kwh, loss)
            
            # Verify prepayment
            transfer_cost_total = self.bescom.transfer_cost(actual_send_kwh, distance)
            amount_due_rs = delivered_kwh * bid_price + transfer_cost_total
            
            if consumer.prepaid_amount_rs >= amount_due_rs:
                allocations.append((consumer.consumer_id, delivered_kwh, bid_price))
                consumer.allocated_kwh = delivered_kwh
                remaining -= actual_send_kwh

        # Show selection agent's decision
        rejected_consumers = [c for c in nearby_consumers if c.consumer_id not in [cid for cid, _, _ in allocations]]
        self.selection_agent.explain_selection_decision(selected_consumers, rejected_consumers)

        producer.committed_kwh = available - remaining
        return allocations

    def finalize_contract(
        self,
        producer: Producer,
        consumers: Dict[str, Consumer],
        allocations: List[Tuple[str, float, float]],
    ) -> Dict[str, Dict[str, float]]:
        # Deduct prepaid and prepare receipts
        receipts: Dict[str, Dict[str, float]] = {}
        for consumer_id, delivered_kwh, price_per_kwh in allocations:
            consumer = consumers[consumer_id]
            distance = self.optimizer.calculate_distance(producer.location, consumer.location)
            loss = self.optimizer.calculate_grid_loss(distance)
            required_send_kwh = delivered_kwh / max(1e-6, 1.0 - loss)
            transfer_cost_total = self.bescom.transfer_cost(required_send_kwh, distance)
            energy_cost = delivered_kwh * price_per_kwh
            total_cost = energy_cost + transfer_cost_total
            consumer.prepaid_amount_rs = max(0.0, consumer.prepaid_amount_rs - total_cost)
            receipts[consumer_id] = {
                "delivered_kwh": delivered_kwh,
                "price_per_kwh": price_per_kwh,
                "transfer_cost_rs": transfer_cost_total,
                "total_deducted_rs": total_cost,
            }
        return receipts


class BESCOMVerifier:
    def __init__(self, penalty_agent: PenaltyAgent) -> None:
        self.penalty_agent = penalty_agent

    def verify_and_apply_penalties(
        self,
        producer: Producer,
        actual_generation_kwh: float,
        consumers: Dict[str, Consumer],
        actual_consumption_map: Dict[str, float],
    ) -> Dict[str, float]:
        penalties_to_bescom: Dict[str, float] = {}

        # Producer penalty
        producer_penalty = self.penalty_agent.calculate_producer_penalty(producer.committed_kwh, actual_generation_kwh)
        if producer_penalty > 0:
            penalties_to_bescom["producer"] = producer_penalty

        # Consumer penalties
        for consumer_id, consumer in consumers.items():
            allocated = consumer.allocated_kwh
            consumed = actual_consumption_map.get(consumer_id, 0.0)
            penalty = self.penalty_agent.calculate_consumer_penalty(allocated, consumed)
            if penalty > 0:
                penalties_to_bescom[consumer_id] = penalty

        return penalties_to_bescom


# Minimal CrewAI scaffolding (no network calls)
try:
    from crewai import Agent as CrewAgent, Task as CrewTask, Crew  # type: ignore[import-not-found]
except ImportError:  # If not installed, define no-op fallbacks
    class CrewAgent:  # type: ignore
        def __init__(self, name: str, role: str, goal: str, backstory: str = "") -> None:
            self.name = name
            self.role = role
            self.goal = goal
            self.backstory = backstory

    class CrewTask:  # type: ignore
        def __init__(self, description: str, agent: CrewAgent) -> None:
            self.description = description
            self.agent = agent

    class Crew:  # type: ignore
        def __init__(self, agents: List[CrewAgent], tasks: List[CrewTask]) -> None:
            self.agents = agents
            self.tasks = tasks
        def kickoff(self) -> None:
            return None


def build_crewai_layer() -> Crew:
    producer_agent = CrewAgent(
        name="ProducerAgent",
        role="Supply and Bidding",
        goal="Generate bids from forecast minus self-need and support rebids.",
        backstory="Local rooftop solar producer participating in P2P energy market.",
    )
    market_agent = CrewAgent(
        name="AuctionAgent",
        role="Market Allocation",
        goal="Allocate energy to highest net value consumers considering distance and losses.",
        backstory="Optimizing allocation for social welfare and fairness.",
    )
    compliance_agent = CrewAgent(
        name="BESCOMCompliance",
        role="Regulation & Penalties",
        goal="Verify metering and apply penalties automatically.",
        backstory="Ensures grid stability and compliance.",
    )

    tasks = [
        CrewTask("Prepare daily bid from producer.", producer_agent),
        CrewTask("Run allocation with loss and distance optimization.", market_agent),
        CrewTask("Verify actuals and settle penalties.", compliance_agent),
    ]
    return Crew(agents=[producer_agent, market_agent, compliance_agent], tasks=tasks)


# Minimal LangGraph workflow
try:
    from langgraph.graph import StateGraph, END  # type: ignore[import-not-found]
except ImportError:
    StateGraph = None  # type: ignore
    END = "END"  # type: ignore


def build_langgraph_workflow():
    if StateGraph is None:
        return None

    class State(dict):
        pass

    sg = StateGraph(State)

    def node_prepare_bid(state: State) -> State:
        producer: Producer = state["producer"]
        state["bid"] = {
            "available": producer.available_for_sale_kwh,
            "base_price": producer.base_price_per_kwh,
        }
        return state

    def node_allocate(state: State) -> State:
        auction: AuctionAgent = state["auction"]
        allocations = auction.run_allocation(
            state["producer"], state["consumers_list"], state["bidding_prices"]
        )
        state["allocations"] = allocations
        return state

    def node_finalize(state: State) -> State:
        auction: AuctionAgent = state["auction"]
        receipts = auction.finalize_contract(
            state["producer"], state["consumers_map"], state.get("allocations", [])
        )
        state["receipts"] = receipts
        return state

    sg.add_node("prepare_bid", node_prepare_bid)
    sg.add_node("allocate", node_allocate)
    sg.add_node("finalize", node_finalize)
    sg.set_entry_point("prepare_bid")
    sg.add_edge("prepare_bid", "allocate")
    sg.add_edge("allocate", "finalize")
    sg.add_edge("finalize", END)
    return sg.compile()


# Runner and display
class SystemRunner:
    def __init__(self, enable_ai: bool = True) -> None:
        # Google Maps API integration
        google_maps_api_key = os.getenv("GOOGLE_MAPS_API_KEY", "demo_key")
        self.google_maps_api = GoogleMapsAPI(google_maps_api_key)
        
        # Initialize optimizer with Google Maps
        self.optimizer = LogicOptimizer(self.google_maps_api)
        self.bescom = BESCOMPricingAgent()
        self.penalties = PenaltyAgent()
        self.auction = AuctionAgent(self.bescom, self.optimizer, self.penalties)
        self.verifier = BESCOMVerifier(self.penalties)
        self.crewai = build_crewai_layer()
        self.workflow = build_langgraph_workflow()
        
        # Weather API integration
        weather_api_key = os.getenv("OPENWEATHERMAP_API_KEY", "fc43e1d0ee475b6b6ccf9342605cfb24")
        self.weather_api = WeatherAPI(weather_api_key)
        self.solar_forecast_engine = SolarForecastEngine(self.weather_api)
        
        # Enhanced distance calculator
        self.distance_calculator = EnhancedDistanceCalculator(self.google_maps_api)

        # Dynamic demo data with fluctuations
        self.producer = Producer(
            producer_id="P1",
            forecast_solar_generation_kwh=random.uniform(15.0, 22.0),  # Capped below 29 kWh
            base_price_per_kwh=5.0,
            location=Location(12.9716, 77.5946, "Bengaluru"),
        )
        self.producer.define_producer_need(random.uniform(2.0, 8.0))  # Random self-need

        # Generate random consumers with varying demand patterns
        self.consumers: Dict[str, Consumer] = self._generate_random_consumers()

        # Initial bidding prices (5-minute window simulated)
        self.bidding_prices: Dict[str, float] = {
            cid: self.consumers[cid].max_price_per_kwh for cid in self.consumers
        }

        self._stop = False
        self._state_lock = threading.Lock()
        self._current_allocations: List[Tuple[str, float, float]] = []
        self._receipts: Dict[str, Dict[str, float]] = {}
        self._last_forecast_kwh: float = self.producer.forecast_solar_generation_kwh
        self._forecast_fluctuation_enabled = True
        
        # Day-long trading system
        self._morning_forecast_kwh: float = self.producer.forecast_solar_generation_kwh
        self._morning_allocations: List[Tuple[str, float, float]] = []
        self._morning_receipts: Dict[str, Dict[str, float]] = {}
        self._additional_allocations: List[Tuple[str, float, float]] = []
        self._additional_receipts: Dict[str, Dict[str, float]] = {}
        self._morning_bidding_done = False
        self._forecast_file_path = "solar_forecast.txt"

    def _generate_random_consumers(self) -> Dict[str, Consumer]:
        """Generate consumers with high demand (35-40 kWh total) to create competition for limited supply (18 kWh)."""
        num_consumers = random.randint(8, 12)  # More consumers for competition
        consumers = {}
        
        # Producer location (Bengaluru Central)
        producer_lat, producer_lon = 12.9716, 77.5946
        
        # Generate locations within 3km radius of producer
        for i in range(num_consumers):
            # Generate random location within 3km radius
            angle = random.uniform(0, 2 * 3.14159)  # Random angle
            distance_km = random.uniform(0.5, 3.0)  # 0.5 to 3.0 km from producer
            
            # Convert to lat/lon offset (approximate)
            lat_offset = (distance_km * random.uniform(-1, 1)) / 111.0  # ~111 km per degree
            lon_offset = (distance_km * random.uniform(-1, 1)) / (111.0 * 0.866)  # Adjust for latitude
            
            consumer_lat = producer_lat + lat_offset
            consumer_lon = producer_lon + lon_offset
            
            # Verify distance is within 3km (double-check)
            temp_location = Location(consumer_lat, consumer_lon, f"Area {i+1}")
            distance = self.optimizer.calculate_distance(
                Location(producer_lat, producer_lon, "Producer"), 
                temp_location
            )
            
            # If distance > 3km, regenerate closer
            if distance > 3.0:
                consumer_lat = producer_lat + random.uniform(-0.02, 0.02)  # ~2km max
                consumer_lon = producer_lon + random.uniform(-0.02, 0.02)
            
            location = Location(consumer_lat, consumer_lon, f"Area {i+1}")
            
            # Create competitive demand patterns (total demand 35-40 kWh vs 18 kWh supply)
            consumer_type = random.random()
            if consumer_type < 0.2:  # 20% premium consumers (high bid, high demand)
                demand_kwh = random.uniform(8.0, 12.0)
                max_price = random.uniform(8.0, 12.0)  # High bidders
                prepaid = random.uniform(1200.0, 2000.0)
            elif consumer_type < 0.4:  # 20% medium-high consumers
                demand_kwh = random.uniform(6.0, 10.0)
                max_price = random.uniform(6.5, 8.5)
                prepaid = random.uniform(800.0, 1500.0)
            elif consumer_type < 0.7:  # 30% medium consumers
                demand_kwh = random.uniform(4.0, 8.0)
                max_price = random.uniform(5.5, 7.5)
                prepaid = random.uniform(500.0, 1200.0)
            else:  # 30% budget consumers (low bid, but still competitive)
                demand_kwh = random.uniform(3.0, 6.0)
                max_price = random.uniform(5.0, 6.5)  # Lower bids
                prepaid = random.uniform(300.0, 800.0)
            
            consumer_id = f"C{i+1}"
            consumers[consumer_id] = Consumer(
                consumer_id=consumer_id,
                demand_kwh=demand_kwh,
                max_price_per_kwh=max_price,
                location=location,
                prepaid_amount_rs=prepaid,
            )
        
        return consumers

    def _write_forecast_file(self, timestamp: str, forecast_kwh: float, actual_kwh: float = None) -> None:
        """Write forecast data to dummy file for monitoring."""
        with open(self._forecast_file_path, "a") as f:
            if actual_kwh is not None:
                f.write(f"{timestamp} | Forecast: {forecast_kwh:.2f} kWh | Actual: {actual_kwh:.2f} kWh\n")
            else:
                f.write(f"{timestamp} | Forecast: {forecast_kwh:.2f} kWh\n")

    async def get_weather_based_forecast(self, location: Location) -> Dict[str, any]:
        """Get accurate weather-based solar forecast for a specific location"""
        try:
            forecast_data = await self.solar_forecast_engine.get_accurate_solar_forecast(location, 5.0)
            return forecast_data
        except Exception as e:
            print(f"Weather API error: {e}, falling back to simulation")
            return self._get_simulated_forecast()
    
    def _get_simulated_forecast(self) -> Dict[str, any]:
        """Fallback simulated forecast when weather API is unavailable"""
        return {
            "daily_total_kwh": random.uniform(15.0, 22.0),
            "current_conditions": "simulated data",
            "current_efficiency": random.uniform(0.7, 0.9),
            "current_irradiance": random.uniform(400, 800),
            "hourly_forecast": {},
            "confidence_score": 0.6
        }

    def _get_realistic_solar_forecast(self, hour: int, minute: int) -> float:
        """Generate realistic solar forecast based on time of day."""
        # Convert to decimal hours for easier calculation
        time_decimal = hour + minute / 60.0
        
        # Solar generation curve (peak around 12:00 PM)
        if time_decimal < 6.0 or time_decimal > 18.0:
            # No generation before 6 AM or after 6 PM
            return 0.0
        elif time_decimal < 8.0:
            # Early morning: 6-8 AM (low generation)
            factor = (time_decimal - 6.0) / 2.0 * 0.3
        elif time_decimal < 10.0:
            # Morning: 8-10 AM (increasing)
            factor = 0.3 + (time_decimal - 8.0) / 2.0 * 0.4
        elif time_decimal < 14.0:
            # Peak hours: 10 AM - 2 PM (high generation)
            factor = 0.7 + 0.3 * (1 - abs(time_decimal - 12.0) / 2.0)
        elif time_decimal < 16.0:
            # Afternoon: 2-4 PM (decreasing)
            factor = 0.7 - (time_decimal - 14.0) / 2.0 * 0.4
        else:
            # Evening: 4-6 PM (low generation)
            factor = 0.3 - (time_decimal - 16.0) / 2.0 * 0.3
        
        # Base daily generation (15-22 kWh) - capped below 29 kWh
        base_generation = random.uniform(15.0, 22.0)
        
        # Weather factor (clouds, clear sky, etc.)
        weather_conditions = [
            ("Clear Sky", 1.0),
            ("Partly Cloudy", 0.8),
            ("Cloudy", 0.6),
            ("Overcast", 0.4),
            ("Light Rain", 0.3),
            ("Heavy Rain", 0.1)
        ]
        
        # Weighted random selection (clear sky more likely)
        weather_weights = [0.3, 0.25, 0.2, 0.15, 0.08, 0.02]
        weather_condition, weather_factor = random.choices(weather_conditions, weights=weather_weights)[0]
        
        # Calculate hourly generation
        hourly_generation = base_generation * factor * weather_factor
        
        # Convert to daily equivalent (sum of all hours)
        return max(0.0, hourly_generation)

    def _simulate_15min_forecast_updates(self) -> None:
        """Get accurate weather-based solar forecast updates every 15 minutes."""
        if not self._forecast_fluctuation_enabled:
            return
            
        # Get current time
        current_time = datetime.datetime.now()
        timestamp = current_time.strftime("%H:%M")
        
        # Morning forecast (7 AM) - conservative estimate
        if not self._morning_bidding_done:
            # Get weather-based morning forecast
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                forecast_data = loop.run_until_complete(
                    self.get_weather_based_forecast(self.producer.location)
                )
                loop.close()
                
                morning_forecast = forecast_data["daily_total_kwh"]
                weather_condition = forecast_data["current_conditions"]
                confidence = forecast_data["confidence_score"]
                
                self.producer.forecast_solar_generation_kwh = morning_forecast
                self._morning_forecast_kwh = morning_forecast
                self._write_forecast_file(timestamp, morning_forecast)
                
                print(f"\n🌅 Weather-Based Morning Forecast (7:00 AM):")
                print(f"   • Generation: {morning_forecast:.2f} kWh/day")
                print(f"   • Conditions: {weather_condition}")
                print(f"   • Confidence: {confidence:.1%}")
                print(f"   • Irradiance: {forecast_data['current_irradiance']:.0f} W/m²")
                
            except Exception as e:
                # Fallback to simulated forecast
                morning_forecast = random.uniform(15.0, 20.0)
                self.producer.forecast_solar_generation_kwh = morning_forecast
                self._morning_forecast_kwh = morning_forecast
                self._write_forecast_file(timestamp, morning_forecast)
                print(f"\n🌅 Morning Forecast (7:00 AM): {morning_forecast:.2f} kWh/day (simulated)")
            return
        
        # Get updated weather-based forecast
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            forecast_data = loop.run_until_complete(
                self.get_weather_based_forecast(self.producer.location)
            )
            loop.close()
            
            updated_forecast = forecast_data["daily_total_kwh"]
            weather_condition = forecast_data["current_conditions"]
            confidence = forecast_data["confidence_score"]
            irradiance = forecast_data["current_irradiance"]
            efficiency = forecast_data["current_efficiency"]
            
            # Write to forecast file with weather info
            self._write_forecast_file(timestamp, updated_forecast)
            
            # Calculate transmission costs for all consumers
            transmission_costs = self._calculate_transmission_costs()
            
            # Check if new forecast is significantly higher than morning forecast
            if updated_forecast > self._morning_forecast_kwh + 2.0:
                print(f"\n☀️ Weather Update ({timestamp}):")
                print(f"   • Forecast: {updated_forecast:.2f} kWh/day (+{updated_forecast - self._morning_forecast_kwh:.2f} vs morning)")
                print(f"   • Conditions: {weather_condition}")
                print(f"   • Confidence: {confidence:.1%}")
                print(f"   • Irradiance: {irradiance:.0f} W/m²")
                print(f"   • Efficiency: {efficiency:.1%}")
                
                # Get AI-driven pricing strategy for additional generation
                if hasattr(self, 'enable_ai') and self.enable_ai and hasattr(self, '_get_ai_pricing_strategy_for_update'):
                    pricing_strategy = self._get_ai_pricing_strategy_for_update(updated_forecast, self._morning_forecast_kwh)
                    print(f"   • AI Pricing Strategy: {pricing_strategy.get('strategy_name', 'Dynamic')}")
                
                self._display_transmission_costs(transmission_costs)
                self._handle_additional_generation(updated_forecast)
            elif updated_forecast > self._morning_forecast_kwh + 1.0:
                print(f"\n📈 Weather Update ({timestamp}):")
                print(f"   • Forecast: {updated_forecast:.2f} kWh/day (+{updated_forecast - self._morning_forecast_kwh:.2f} vs morning)")
                print(f"   • Conditions: {weather_condition}")
                print(f"   • Confidence: {confidence:.1%}")
                
                # Get AI pricing insights for moderate increases
                if hasattr(self, 'enable_ai') and self.enable_ai and hasattr(self, '_get_ai_pricing_insights'):
                    insights = self._get_ai_pricing_insights(updated_forecast, self._morning_forecast_kwh)
                    if insights:
                        print(f"   • AI Insight: {insights}")
                
                self._display_transmission_costs(transmission_costs)
            else:
                print(f"\n📊 Weather Update ({timestamp}): {updated_forecast:.2f} kWh/day | {weather_condition}")
                
        except Exception as e:
            # Fallback to simulated forecast
            realistic_forecast = self._get_realistic_solar_forecast(current_time.hour, current_time.minute)
            uncertainty = random.uniform(-0.1, 0.1)
            forecast_with_uncertainty = realistic_forecast * (1 + uncertainty)
            forecast_with_uncertainty = max(5.0, min(29.0, forecast_with_uncertainty))
            
            self._write_forecast_file(timestamp, forecast_with_uncertainty)
            print(f"\n📊 Forecast Update ({timestamp}): {forecast_with_uncertainty:.2f} kWh/day (simulated)")
    
    def _calculate_transmission_costs(self) -> Dict[str, Dict[str, float]]:
        """Calculate BESCOM transmission costs for all consumers using Google Maps"""
        transmission_costs = {}
        
        try:
            # Use Google Maps for accurate transmission cost calculation
            consumer_locations = [consumer.location for consumer in self.consumers.values()]
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            google_costs = loop.run_until_complete(
                self.distance_calculator.calculate_transmission_costs(
                    self.producer.location, consumer_locations
                )
            )
            loop.close()
            
            # Map Google Maps results to consumer IDs
            for i, (consumer_id, consumer) in enumerate(self.consumers.items()):
                google_consumer_id = f"C{i+1}"
                if google_consumer_id in google_costs:
                    cost_data = google_costs[google_consumer_id]
                    
                    # Calculate total cost for consumer's demand
                    total_cost = cost_data["total_transmission_cost_per_kwh"] * consumer.demand_kwh
                    
                    transmission_costs[consumer_id] = {
                        "distance_km": cost_data["distance_km"],
                        "road_distance_km": cost_data["road_distance_km"],
                        "elevation_difference_m": cost_data["elevation_difference_m"],
                        "terrain_difficulty": cost_data["terrain_difficulty"],
                        "grid_loss_percent": cost_data["grid_loss_percent"],
                        "cost_multiplier": cost_data["cost_multiplier"],
                        "base_rate_per_kwh": cost_data["base_rate_per_kwh"],
                        "infrastructure_cost_per_kwh": cost_data["infrastructure_cost_per_kwh"],
                        "loss_compensation_per_kwh": cost_data["loss_compensation_per_kwh"],
                        "maintenance_cost_per_kwh": cost_data["maintenance_cost_per_kwh"],
                        "total_transmission_cost_per_kwh": cost_data["total_transmission_cost_per_kwh"],
                        "consumer_demand_kwh": consumer.demand_kwh,
                        "total_transmission_cost": total_cost,
                        "google_maps_data": True
                    }
                    
        except Exception as e:
            print(f"Google Maps API unavailable, using fallback calculation: {e}")
            # Fallback to simple distance calculation
            for consumer_id, consumer in self.consumers.items():
                distance = self.optimizer.calculate_distance(self.producer.location, consumer.location)
                
                # Simple BESCOM transmission cost calculation
                base_transmission_rate = 1.0
                distance_multiplier = 1.0 if distance <= 1.0 else (1.2 if distance <= 2.0 else 1.5)
                grid_loss = self.optimizer.calculate_grid_loss(distance)
                loss_compensation = grid_loss * 2.0
                
                transmission_cost_per_kwh = (base_transmission_rate * distance * distance_multiplier) + loss_compensation
                total_transmission_cost = transmission_cost_per_kwh * consumer.demand_kwh
                
                transmission_costs[consumer_id] = {
                    "distance_km": distance,
                    "road_distance_km": distance * 1.3,
                    "elevation_difference_m": 0.0,
                    "terrain_difficulty": "flat",
                    "grid_loss_percent": grid_loss * 100,
                    "cost_multiplier": distance_multiplier,
                    "base_rate_per_kwh": base_transmission_rate * distance,
                    "infrastructure_cost_per_kwh": 0.0,
                    "loss_compensation_per_kwh": loss_compensation,
                    "maintenance_cost_per_kwh": 0.1,
                    "total_transmission_cost_per_kwh": transmission_cost_per_kwh,
                    "consumer_demand_kwh": consumer.demand_kwh,
                    "total_transmission_cost": total_transmission_cost,
                    "google_maps_data": False
                }
        
        return transmission_costs
    
    def _display_transmission_costs(self, transmission_costs: Dict[str, Dict[str, float]]) -> None:
        """Display BESCOM transmission costs breakdown with Google Maps data"""
        print(f"\n💸 BESCOM Transmission Costs (Producer → Consumer):")
        
        # Check if we have Google Maps data
        has_google_data = any(costs.get("google_maps_data", False) for costs in transmission_costs.values())
        
        if has_google_data:
            print(f"{'Consumer':<10} {'Dist(km)':<8} {'Road(km)':<8} {'Terrain':<12} {'Loss%':<6} {'Rate/kWh':<9} {'Total':<8}")
            print("-" * 75)
        else:
            print(f"{'Consumer':<10} {'Distance':<8} {'Loss%':<6} {'Rate/kWh':<9} {'Total Cost':<10}")
            print("-" * 55)
        
        total_transmission_revenue = 0
        
        for consumer_id, costs in transmission_costs.items():
            distance = costs["distance_km"]
            loss_percent = costs["grid_loss_percent"]
            rate_per_kwh = costs["total_transmission_cost_per_kwh"]
            total_cost = costs["total_transmission_cost"]
            
            if has_google_data and costs.get("google_maps_data", False):
                road_distance = costs["road_distance_km"]
                terrain = costs["terrain_difficulty"]
                print(f"{consumer_id:<10} {distance:<8.2f} {road_distance:<8.2f} {terrain:<12} {loss_percent:<6.1f} ₹{rate_per_kwh:<8.2f} ₹{total_cost:<7.2f}")
                
                # Show Google Maps link
                consumer = self.consumers.get(consumer_id)
                if consumer:
                    maps_url = f"https://maps.google.com/maps?saddr={self.producer.location.latitude},{self.producer.location.longitude}&daddr={consumer.location.latitude},{consumer.location.longitude}"
                    print(f"           🗺️  Maps: {maps_url}")
                    
                    # Show elevation info if available
                    if costs["elevation_difference_m"] > 0:
                        print(f"           ⛰️  Elevation Δ: {costs['elevation_difference_m']:.0f}m")
            else:
                print(f"{consumer_id:<10} {distance:<8.2f} {loss_percent:<6.1f} ₹{rate_per_kwh:<8.2f} ₹{total_cost:<9.2f}")
            
            total_transmission_revenue += total_cost
        
        if has_google_data:
            print("-" * 75)
            print(f"{'TOTAL':<10} {'':<8} {'':<8} {'':<12} {'':<6} {'':<9} ₹{total_transmission_revenue:<7.2f}")
        else:
            print("-" * 55)
            print(f"{'TOTAL':<10} {'':<8} {'':<6} {'':<9} ₹{total_transmission_revenue:<9.2f}")
        
        print(f"📊 Total BESCOM Transmission Revenue: ₹{total_transmission_revenue:.2f}")
        
        if has_google_data:
            print(f"🗺️  Powered by Google Maps API for accurate distance calculation")
        else:
            print(f"📐 Using Haversine distance calculation (Google Maps API unavailable)")

    def _handle_additional_generation(self, new_forecast_kwh: float) -> None:
        """Handle additional generation beyond morning forecast with AI enhancement."""
        additional_kwh = new_forecast_kwh - self._morning_forecast_kwh
        
        # Update producer forecast
        self.producer.forecast_solar_generation_kwh = new_forecast_kwh
        
        ai_mode = " (AI-Enhanced)" if hasattr(self, 'enable_ai') and self.enable_ai else ""
        print(f"🔄 Additional bidding{ai_mode} for {additional_kwh:.2f} kWh extra generation...")
        
        # Get AI-enhanced allocation strategy if available
        if hasattr(self, 'enable_ai') and self.enable_ai and hasattr(self, '_get_ai_additional_allocation_strategy'):
            allocation_strategy = self._get_ai_additional_allocation_strategy(additional_kwh)
            self._apply_ai_additional_allocation_strategy(allocation_strategy)
        else:
            # Traditional approach - rebid all consumers at max price
            for cid, c in self.consumers.items():
                self.bidding_prices[cid] = c.max_price_per_kwh
        
        # Run allocation for additional energy
        if hasattr(self, 'enable_ai') and self.enable_ai and hasattr(self, '_run_ai_enhanced_allocation'):
            additional_allocations, _ = self._run_ai_enhanced_allocation()
        else:
            additional_allocations = self.auction.run_allocation(
                self.producer, list(self.consumers.values()), self.bidding_prices
            )
        
        # Filter to only new allocations (not already allocated in morning)
        morning_consumers = {cid for cid, _, _ in self._morning_allocations}
        new_allocations = []
        for cid, kwh, price in additional_allocations:
            if cid not in morning_consumers:  # Only new consumers
                new_allocations.append((cid, kwh, price))
        
        if new_allocations:
            additional_receipts = self.auction.finalize_contract(
                self.producer, self.consumers, new_allocations
            )
            self._additional_allocations.extend(new_allocations)
            self._additional_receipts.update(additional_receipts)
            
            print(f"✅ Additional allocation completed for {len(new_allocations)} new consumers")
            for cid, kwh, price in new_allocations:
                ai_indicator = "🤖" if hasattr(self, 'enable_ai') and self.enable_ai else "📊"
                print(f"   {ai_indicator} {cid}: {kwh:.2f} kWh @ ₹{price:.2f}/kWh")
        else:
            print("ℹ️ No new consumers available for additional allocation")

    def _simulate_forecast_fluctuation(self) -> None:
        """Legacy method - now calls 15-minute updates."""
        self._simulate_15min_forecast_updates()

    def display_current_state(self) -> None:
        with self._state_lock:
            print("=" * 80)
            ai_status_text = " (AI-ENHANCED)" if hasattr(self, 'enable_ai') and self.enable_ai else " (TRADITIONAL)"
            print(f"🌞 P2P SOLAR ENERGY TRADING SYSTEM{ai_status_text} - COMPREHENSIVE STATUS")
            print("=" * 80)
            
            # Display AI status if available
            if hasattr(self, 'enable_ai') and hasattr(self, 'display_ai_status'):
                self.display_ai_status()
                print()
            
            # Producer Information with Weather Data
            print(f"\n🏭 PRODUCER STATUS:")
            print(f"  • Forecast Generation: {self.producer.forecast_solar_generation_kwh:.2f} kWh/day")
            print(f"  • Self Need: {self.producer.self_need_kwh:.2f} kWh/day")
            print(f"  • Available for Sale: {self.producer.available_for_sale_kwh:.2f} kWh/day")
            print(f"  • Base Price: ₹{self.producer.base_price_per_kwh:.2f}/kWh")
            print(f"  • Location: Bengaluru Central (12.9716, 77.5946)")
            
            # Display current weather conditions
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                weather_data = loop.run_until_complete(
                    self.weather_api.get_current_weather(self.producer.location)
                )
                loop.close()
                
                print(f"\n🌤️ CURRENT WEATHER CONDITIONS:")
                print(f"  • Condition: {weather_data.weather_condition}")
                print(f"  • Temperature: {weather_data.temperature_celsius:.1f}°C")
                print(f"  • Cloud Cover: {weather_data.cloud_cover_percent:.0f}%")
                print(f"  • Solar Irradiance: {weather_data.solar_irradiance_wm2:.0f} W/m²")
                print(f"  • Solar Efficiency: {weather_data.get_solar_efficiency_factor():.1%}")
                print(f"  • Humidity: {weather_data.humidity_percent:.0f}%")
                print(f"  • Wind Speed: {weather_data.wind_speed_ms:.1f} m/s")
                
            except Exception:
                print(f"\n🌤️ WEATHER: Data unavailable (using simulated forecasts)")
            
            # Trading Status
            if self._morning_bidding_done:
                print(f"\n📅 TRADING STATUS:")
                print(f"  • Morning Forecast: {self._morning_forecast_kwh:.2f} kWh/day")
                print(f"  • Morning Allocations: {len(self._morning_allocations)} consumers")
                if self._additional_allocations:
                    print(f"  • Additional Allocations: {len(self._additional_allocations)} consumers")
                print(f"  • Total Committed: {self.producer.committed_kwh:.2f} kWh")
            
            # Consumer Information
            print(f"\n👥 CONSUMER INFORMATION:")
            self.display_consumer_demand()
            
            # Allocation Details
            if self._morning_allocations:
                print(f"\n🌅 MORNING ALLOCATIONS (Fixed for the day):")
                total_morning = 0
                for cid, kwh, price in self._morning_allocations:
                    consumer = self.consumers.get(cid)
                    if consumer:
                        distance = self.optimizer.calculate_distance(self.producer.location, consumer.location)
                        loss = self.optimizer.calculate_grid_loss(distance)
                        transfer_cost = self.bescom.transfer_cost(kwh, distance)
                        profit = (price - transfer_cost/kwh) * kwh if kwh > 0 else 0
                        print(f"  • {cid}: {kwh:.2f} kWh @ ₹{price:.2f}/kWh")
                        print(f"    Distance: {distance:.2f}km, Loss: {loss:.1%}, Transfer: ₹{transfer_cost:.2f}, Profit: ₹{profit:.2f}")
                        total_morning += kwh
                print(f"  📊 Total Morning Allocation: {total_morning:.2f} kWh")
            
            if self._additional_allocations:
                print(f"\n⚡ ADDITIONAL ALLOCATIONS (From extra generation):")
                total_additional = 0
                for cid, kwh, price in self._additional_allocations:
                    consumer = self.consumers.get(cid)
                    if consumer:
                        distance = self.optimizer.calculate_distance(self.producer.location, consumer.location)
                        loss = self.optimizer.calculate_grid_loss(distance)
                        transfer_cost = self.bescom.transfer_cost(kwh, distance)
                        profit = (price - transfer_cost/kwh) * kwh if kwh > 0 else 0
                        print(f"  • {cid}: {kwh:.2f} kWh @ ₹{price:.2f}/kWh")
                        print(f"    Distance: {distance:.2f}km, Loss: {loss:.1%}, Transfer: ₹{transfer_cost:.2f}, Profit: ₹{profit:.2f}")
                        total_additional += kwh
                print(f"  📊 Total Additional Allocation: {total_additional:.2f} kWh")
            
            # Financial Summary
            all_receipts = {**self._morning_receipts, **self._additional_receipts}
            if all_receipts:
                print(f"\n💰 FINANCIAL SUMMARY:")
                total_energy_revenue = 0
                total_transfer_revenue = 0
                total_deducted = 0
                
                for cid, r in all_receipts.items():
                    energy_revenue = r['delivered_kwh'] * r['price_per_kwh']
                    total_energy_revenue += energy_revenue
                    total_transfer_revenue += r['transfer_cost_rs']
                    total_deducted += r['total_deducted_rs']
                    
                    print(f"  • {cid}:")
                    print(f"    - Delivered: {r['delivered_kwh']:.2f} kWh")
                    print(f"    - Energy Price: ₹{r['price_per_kwh']:.2f}/kWh")
                    print(f"    - Energy Revenue: ₹{energy_revenue:.2f}")
                    print(f"    - Transfer Cost: ₹{r['transfer_cost_rs']:.2f}")
                    print(f"    - Total Deducted: ₹{r['total_deducted_rs']:.2f}")
                    print(f"    - Remaining Prepaid: ₹{self.consumers[cid].prepaid_amount_rs:.2f}")
                
                print(f"\n📈 REVENUE BREAKDOWN:")
                print(f"  • Total Energy Revenue: ₹{total_energy_revenue:.2f}")
                print(f"  • Total Transfer Revenue: ₹{total_transfer_revenue:.2f}")
                print(f"  • Total Revenue: ₹{total_energy_revenue + total_transfer_revenue:.2f}")
                print(f"  • Total Deducted from Consumers: ₹{total_deducted:.2f}")
            
            # Demand vs Supply Competition
            total_demand = sum(c.demand_kwh for c in self.consumers.values())
            competition_ratio = total_demand / self.producer.available_for_sale_kwh if self.producer.available_for_sale_kwh > 0 else 0
            
            print(f"\n⚔️ DEMAND vs SUPPLY COMPETITION:")
            print(f"  • Total Consumer Demand: {total_demand:.2f} kWh")
            print(f"  • Available Supply: {self.producer.available_for_sale_kwh:.2f} kWh")
            print(f"  • Competition Ratio: {competition_ratio:.1f}:1 (demand:supply)")
            print(f"  • Scarcity Level: {'HIGH' if competition_ratio > 2.0 else 'MEDIUM' if competition_ratio > 1.5 else 'LOW'}")
            
            # Show top bidders
            sorted_consumers = sorted(self.consumers.values(), key=lambda c: c.max_price_per_kwh, reverse=True)
            print(f"\n🏆 TOP BIDDERS (by price):")
            for i, c in enumerate(sorted_consumers[:5]):  # Top 5 bidders
                distance = self.optimizer.calculate_distance(self.producer.location, c.location)
                loss = self.optimizer.calculate_grid_loss(distance)
                transfer_cost = self.bescom.transfer_cost(1.0, distance)
                profit_per_kwh = c.max_price_per_kwh - transfer_cost - (loss * 2.0)
                print(f"  {i+1}. {c.consumer_id}: ₹{c.max_price_per_kwh:.2f}/kWh, {c.demand_kwh:.1f} kWh, Profit: ₹{profit_per_kwh:.2f}/kWh")
            
            # System Metrics
            print(f"\n📊 SYSTEM METRICS:")
            total_allocated = sum(kwh for _, kwh, _ in self._morning_allocations) + sum(kwh for _, kwh, _ in self._additional_allocations)
            utilization_rate = (total_allocated / self.producer.available_for_sale_kwh * 100) if self.producer.available_for_sale_kwh > 0 else 0
            print(f"  • Energy Utilization Rate: {utilization_rate:.1f}%")
            print(f"  • Total Consumers: {len(self.consumers)}")
            print(f"  • Allocated Consumers: {len(all_receipts)}")
            print(f"  • Rejected Consumers: {len(self.consumers) - len(all_receipts)}")
            print(f"  • Average Distance: {sum(self.optimizer.calculate_distance(self.producer.location, c.location) for c in self.consumers.values()) / len(self.consumers):.2f} km")
            
            print("=" * 80)
            print()

    def display_consumer_demand(self) -> None:
        print("  📍 Consumer Details (within 3km of producer):")
        
        for c in self.consumers.values():
            try:
                # Try to get Google Maps route information
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                route_info = loop.run_until_complete(
                    self.optimizer.get_accurate_route_info(self.producer.location, c.location)
                )
                loop.close()
                
                distance = route_info.transmission_line_distance_km
                road_distance = route_info.road_distance_km
                terrain = route_info.terrain_difficulty
                duration = route_info.duration_minutes
                
                # Enhanced loss calculation with terrain
                loss = self.optimizer.calculate_grid_loss(distance, terrain)
                transfer_cost_per_kwh = self.bescom.transfer_cost(1.0, distance)
                
                # Google Maps URLs
                location_url = f"https://maps.google.com/?q={c.location.latitude},{c.location.longitude}"
                route_url = f"https://maps.google.com/maps?saddr={self.producer.location.latitude},{self.producer.location.longitude}&daddr={c.location.latitude},{c.location.longitude}"
                
                # Calculate profitability for this consumer
                profit_per_kwh = c.max_price_per_kwh - transfer_cost_per_kwh - (loss * 2.0)
                total_potential_profit = profit_per_kwh * c.demand_kwh
                
                print(f"    • {c.consumer_id}:")
                print(f"      - Demand: {c.demand_kwh:.2f} kWh")
                print(f"      - Max Price: ₹{c.max_price_per_kwh:.2f}/kWh")
                print(f"      - Prepaid: ₹{c.prepaid_amount_rs:.2f}")
                print(f"      - Transmission Distance: {distance:.2f}km")
                print(f"      - Road Distance: {road_distance:.2f}km")
                print(f"      - Terrain: {terrain.title()}")
                print(f"      - Travel Time: {duration:.0f} minutes")
                print(f"      - Grid Loss: {loss:.1%}")
                print(f"      - Transfer Cost: ₹{transfer_cost_per_kwh:.2f}/kWh")
                print(f"      - Profit/kWh: ₹{profit_per_kwh:.2f}")
                print(f"      - Total Profit Potential: ₹{total_potential_profit:.2f}")
                print(f"      - Location: {c.location.address}")
                print(f"      - 📍 Location: {location_url}")
                print(f"      - 🗺️  Route: {route_url}")
                
                if route_info.elevation_difference_m > 0:
                    print(f"      - ⛰️  Elevation Δ: {route_info.elevation_difference_m:.0f}m")
                
            except Exception:
                # Fallback to simple calculation
                distance = self.optimizer.calculate_distance(self.producer.location, c.location)
                loss = self.optimizer.calculate_grid_loss(distance)
                transfer_cost_per_kwh = self.bescom.transfer_cost(1.0, distance)
                maps_url = f"https://maps.google.com/?q={c.location.latitude},{c.location.longitude}"
                
                profit_per_kwh = c.max_price_per_kwh - transfer_cost_per_kwh - (loss * 2.0)
                total_potential_profit = profit_per_kwh * c.demand_kwh
                
                print(f"    • {c.consumer_id}:")
                print(f"      - Demand: {c.demand_kwh:.2f} kWh")
                print(f"      - Max Price: ₹{c.max_price_per_kwh:.2f}/kWh")
                print(f"      - Prepaid: ₹{c.prepaid_amount_rs:.2f}")
                print(f"      - Distance: {distance:.2f}km (estimated)")
                print(f"      - Loss: {loss:.1%}")
                print(f"      - Transfer Cost: ₹{transfer_cost_per_kwh:.2f}/kWh")
                print(f"      - Profit/kWh: ₹{profit_per_kwh:.2f}")
                print(f"      - Total Profit Potential: ₹{total_potential_profit:.2f}")
                print(f"      - Location: {c.location.address}")
                print(f"      - Maps: {maps_url}")
            
            print()

    def run_morning_bidding(self) -> None:
        """Run AI-enhanced morning bidding at 7 AM for the entire day."""
        with self._state_lock:
            ai_mode = " (AI-Enhanced)" if hasattr(self, 'enable_ai') and self.enable_ai else ""
            print(f"\n🌅 Morning Bidding Session{ai_mode} (7:00 AM)")
            print("=" * 50)
            
            # Get AI-enhanced forecast if available
            if hasattr(self, 'enable_ai') and self.enable_ai and hasattr(self, '_get_ai_enhanced_forecast'):
                morning_forecast = self._get_ai_enhanced_forecast()
            else:
                # Traditional forecast (conservative)
                morning_forecast = random.uniform(18.0, 22.0)
            
            self.producer.forecast_solar_generation_kwh = morning_forecast
            self._morning_forecast_kwh = morning_forecast
            
            # Get AI-enhanced bidding strategy if available
            if hasattr(self, 'enable_ai') and self.enable_ai and hasattr(self, '_get_ai_bidding_strategy'):
                bidding_strategy = self._get_ai_bidding_strategy()
                self._apply_ai_morning_bidding_strategy(bidding_strategy)
            else:
                # Traditional bidding - consumers bid at their max price
                for cid, c in self.consumers.items():
                    self.bidding_prices[cid] = c.max_price_per_kwh
            
            # Run morning allocation with AI enhancement if available
            if hasattr(self, 'enable_ai') and self.enable_ai and hasattr(self, '_run_ai_enhanced_allocation'):
                self._morning_allocations, self._morning_receipts = self._run_ai_enhanced_allocation()
            else:
                # Traditional allocation
                self._morning_allocations = self.auction.run_allocation(
                    self.producer, list(self.consumers.values()), self.bidding_prices
                )
                self._morning_receipts = self.auction.finalize_contract(
                    self.producer, self.consumers, self._morning_allocations
                )
            
            self._morning_bidding_done = True
            
            print(f"Morning forecast: {morning_forecast:.2f} kWh/day")
            print(f"Morning allocations: {len(self._morning_allocations)} consumers")
            for cid, kwh, price in self._morning_allocations:
                print(f" - {cid}: {kwh:.2f} kWh @ ₹{price:.2f}/kWh")
            print("✅ Morning bidding completed - allocations fixed for the day")
            print("=" * 50)

    def run_bidding_and_allocation(self) -> None:
        """Legacy method - now calls morning bidding."""
        self.run_morning_bidding()

    def bescom_verify_and_penalize(self) -> None:
        with self._state_lock:
            # Dummy actuals: assume producer generates as forecast, and consumers consume slightly varied amounts
            actual_generation = self.producer.forecast_solar_generation_kwh
            actual_consumption = {
                cid: max(0.0, c.allocated_kwh * 0.9) for cid, c in self.consumers.items()
            }
            penalties = self.verifier.verify_and_apply_penalties(
                self.producer, actual_generation, self.consumers, actual_consumption
            )
            if penalties:
                print("Penalties applied to BESCOM:")
                for party, amount in penalties.items():
                    print(f" - {party}: ₹{amount:.2f}")

    def rebid_if_additional_generation(self, extra_kwh: float) -> None:
        with self._state_lock:
            self.producer.forecast_solar_generation_kwh += max(0.0, extra_kwh)
            allocations = self.auction.run_allocation(
                self.producer, list(self.consumers.values()), self.bidding_prices
            )
            receipts = self.auction.finalize_contract(self.producer, self.consumers, allocations)
            self._current_allocations = allocations
            self._receipts = receipts

    def auto_rebid_on_forecast_change(
        self,
        new_forecast_kwh: float,
        candidate_new_consumers: Optional[List[Consumer]] = None,
        join_radius_km: float = 3.0,
    ) -> bool:
        """Trigger rebid if new forecast exceeds current by > 2.0 kWh.

        - Recalculate available_for_sale_kwh via updated forecast
        - Rebid all existing consumers at max price
        - Optionally add new consumers within join_radius_km
        - Run fresh allocation and print comparison report
        Returns True if a rebid occurred
        """
        with self._state_lock:
            prev_forecast = self.producer.forecast_solar_generation_kwh
            if new_forecast_kwh <= prev_forecast + 2.0:
                return False

            delta = new_forecast_kwh - prev_forecast
            print(f"Rebid triggered: Forecast increased by {delta:.1f} kWh")

            # Optionally add new consumers within radius
            if candidate_new_consumers:
                for c in candidate_new_consumers:
                    dist = self.optimizer.calculate_distance(self.producer.location, c.location)
                    if dist <= join_radius_km and c.consumer_id not in self.consumers:
                        self.consumers[c.consumer_id] = c
                        self.bidding_prices[c.consumer_id] = c.max_price_per_kwh

            # Snapshot previous allocations
            prev_allocs: List[Tuple[str, float, float]] = list(self._current_allocations)
            prev_delivered: Dict[str, float] = {cid: kwh for cid, kwh, _ in prev_allocs}

            # Update forecast and rebid existing consumers at max price
            self.producer.forecast_solar_generation_kwh = new_forecast_kwh
            for cid, c in self.consumers.items():
                self.bidding_prices[cid] = c.max_price_per_kwh

            # Fresh allocation
            new_allocs = self.auction.run_allocation(
                self.producer, list(self.consumers.values()), self.bidding_prices
            )
            new_receipts = self.auction.finalize_contract(self.producer, self.consumers, new_allocs)
            self._current_allocations = new_allocs
            self._receipts = new_receipts

            # Build and print comparison report
            new_delivered: Dict[str, Tuple[float, float]] = {cid: (kwh, price) for cid, kwh, price in new_allocs}
            all_cids = sorted(set(prev_delivered.keys()) | set(new_delivered.keys()))

            header = (
                f"{'Consumer':<10}\t{'Previous Delivered (kWh)':>24}\t{'New Delivered (kWh)':>20}\t"
                f"{'Change (kWh)':>13}\t{'Distance (km)':>14}\t{'Loss (kWh)':>11}\t{'Price (₹/kWh)':>14}"
            )
            print(header)
            for cid in all_cids:
                prev_kwh = prev_delivered.get(cid, 0.0)
                new_kwh, price = new_delivered.get(cid, (0.0, self.producer.base_price_per_kwh))
                c = self.consumers.get(cid)
                if c is not None:
                    dist_km = self.optimizer.calculate_distance(self.producer.location, c.location)
                    loss_frac = self.optimizer.calculate_grid_loss(dist_km)
                else:
                    dist_km = 0.0
                    loss_frac = 0.0
                loss_kwh = (new_kwh * loss_frac) / max(1e-6, 1.0 - loss_frac) if new_kwh > 0 else 0.0
                change = new_kwh - prev_kwh
                print(
                    f"{cid:<10}\t{prev_kwh:>24.2f}\t{new_kwh:>20.2f}\t{change:>+13.2f}\t{dist_km:>14.1f}\t{loss_kwh:>11.2f}\t{price:>14.2f}"
                )

            print(f"\n⚡ Rebid Event Triggered: +{delta:.1f} kWh Additional Generation")
            print("✅ All available energy has been reallocated based on updated bids.\n")

            return True
    def detect_and_rebid_if_increase(
        self,
        new_forecast_kwh: float,
        candidate_new_consumers: Optional[List[Consumer]] = None,
        join_radius_km: float = 3.0,
    ) -> bool:
        """Detect >=2 kWh increase vs last forecast; if triggered, auto-rebid and reallocate.

        - Updates producer forecast
        - Re-bids all existing consumers at their max price
        - Optionally adds new consumers within join_radius_km
        - Re-runs allocation and prints comparison table
        Returns True if rebid was triggered.
        """
        with self._state_lock:
            previous_forecast = self.producer.forecast_solar_generation_kwh
            if new_forecast_kwh - previous_forecast < 2.0:
                return False

            # Update forecast
            self.producer.forecast_solar_generation_kwh = new_forecast_kwh
            self._last_forecast_kwh = new_forecast_kwh

            # Re-bid existing consumers at their max price
            for cid, c in self.consumers.items():
                self.bidding_prices[cid] = c.max_price_per_kwh

            # Optionally allow new consumers within radius
            if candidate_new_consumers:
                for c in candidate_new_consumers:
                    dist = self.optimizer.calculate_distance(self.producer.location, c.location)
                    if dist <= join_radius_km and c.consumer_id not in self.consumers:
                        self.consumers[c.consumer_id] = c
                        self.bidding_prices[c.consumer_id] = c.max_price_per_kwh

            # Capture previous delivered map
            prev_delivered: Dict[str, float] = {cid: kwh for cid, kwh, _ in self._current_allocations}

            # Re-run allocation
            new_allocations = self.auction.run_allocation(
                self.producer, list(self.consumers.values()), self.bidding_prices
            )
            new_receipts = self.auction.finalize_contract(self.producer, self.consumers, new_allocations)

            self._current_allocations = new_allocations
            self._receipts = new_receipts

            # Build comparison table
            new_delivered: Dict[str, Tuple[float, float]] = {cid: (kwh, price) for cid, kwh, price in new_allocations}
            all_cids = set(prev_delivered.keys()) | set(new_delivered.keys())

            print("Rebid triggered: forecast increased by >= 2 kWh")
            header = (
                f"{'Consumer':<10} | {'Prev(kWh)':>9} | {'New(kWh)':>8} | {'Δ(kWh)':>7} | "
                f"{'Dist(km)':>8} | {'Loss(kWh)':>9} | {'Price(₹/kWh)':>12}"
            )
            print(header)
            print("-" * len(header))
            for cid in sorted(all_cids):
                prev_kwh = prev_delivered.get(cid, 0.0)
                new_kwh, price = new_delivered.get(cid, (0.0, self.producer.base_price_per_kwh))
                # Distance and loss based on new allocation (if zero new, compute distance but loss 0)
                c = self.consumers.get(cid)
                if c is not None:
                    dist = self.optimizer.calculate_distance(self.producer.location, c.location)
                    loss_fraction = self.optimizer.calculate_grid_loss(dist)
                else:
                    dist = 0.0
                    loss_fraction = 0.0
                loss_kwh = (new_kwh * loss_fraction) / max(1e-6, 1.0 - loss_fraction) if new_kwh > 0 else 0.0
                delta = new_kwh - prev_kwh
                print(
                    f"{cid:<10} | {prev_kwh:>9.2f} | {new_kwh:>8.2f} | {delta:>7.2f} | "
                    f"{dist:>8.2f} | {loss_kwh:>9.2f} | {price:>12.2f}"
                )

            return True

    def start_state_display_loop(self) -> None:
        def loop():
            while not self._stop:
                self.display_current_state()
                # Simulate 15-minute forecast updates
                self._simulate_15min_forecast_updates()
                time.sleep(15)  # 15-minute intervals

        t = threading.Thread(target=loop, daemon=True)
        t.start()

    def stop(self) -> None:
        self._stop = True
    
    def morning_solar_forecast(self) -> None:
        """Step 1: Generate morning solar forecast"""
        print("🌅 Generating solar forecast for today...")
        
        # Use fast dummy data instead of API calls
        # Simulate realistic Bangalore weather conditions
        temperature = random.uniform(18.0, 32.0)
        cloud_cover = random.uniform(10, 70)
        
        # Calculate realistic daily generation based on simulated weather
        base_generation = 22.0  # kWh for 5kW system
        
        # Weather impact factors
        cloud_factor = 1.0 - (cloud_cover / 100.0) * 0.6
        temp_factor = 1.0 - (abs(temperature - 25) * 0.01)
        
        # Calculate final forecast
        self.daily_forecast = base_generation * cloud_factor * temp_factor
        self.daily_forecast = max(12.0, min(28.0, self.daily_forecast))  # Realistic bounds
        
        # Calculate confidence based on weather stability
        if cloud_cover < 20:
            confidence = random.uniform(85, 95)
            conditions = "clear sky - excellent solar conditions"
        elif cloud_cover < 50:
            confidence = random.uniform(75, 85)
            conditions = "partly cloudy - good solar conditions"
        else:
            confidence = random.uniform(60, 75)
            conditions = "cloudy - reduced solar conditions"
        
        print(f"📈 Solar Generation Forecast: {self.daily_forecast:.2f} kWh")
        print(f"🌤️  Weather Conditions: {conditions}")
        print(f"🌡️  Temperature: {temperature:.1f}°C")
        print(f"☁️  Cloud Cover: {cloud_cover:.0f}%")
        print(f"📊 Forecast Confidence: {confidence:.1f}%")
    
    def calculate_household_consumption(self) -> None:
        """Step 2: Calculate and deduct household energy needs"""
        print("🏠 Calculating household energy consumption...")
        
        # Producer's household consumption (6-8 kWh typical)
        self.household_consumption = random.uniform(6.0, 8.0)
        self.available_for_sale = max(0, self.daily_forecast - self.household_consumption)
        
        print(f"⚡ Total Forecasted Generation: {self.daily_forecast:.2f} kWh")
        print(f"🏠 Household Consumption: {self.household_consumption:.2f} kWh")
        print(f"💡 Available for Sale: {self.available_for_sale:.2f} kWh")
        
        if self.available_for_sale <= 0:
            print("❌ No surplus energy available for trading today")
        else:
            print(f"✅ {self.available_for_sale:.2f} kWh available for P2P trading")
    
    def consumer_bidding_session(self) -> None:
        """Step 3: Conduct consumer bidding session"""
        print("📢 Opening bidding session for available energy...")
        
        if self.available_for_sale <= 0:
            print("❌ No energy available for bidding")
            return
        
        # Generate consumer bids
        self.consumer_bids = []
        num_consumers = random.randint(5, 10)
        
        print(f"👥 {num_consumers} consumers participating in bidding:")
        print("-" * 50)
        
        for i in range(num_consumers):
            consumer_id = f"C{i+1}"
            demand = random.uniform(3.0, 12.0)
            max_price = random.uniform(5.0, 12.0)
            distance = random.uniform(0.2, 3.0)
            prepaid = random.uniform(300, 2000)
            
            # Generate realistic Bangalore location data (dummy)
            areas = ["Koramangala", "Indiranagar", "Whitefield", "Jayanagar", "Malleshwaram", 
                    "HSR Layout", "BTM Layout", "Electronic City", "Marathahalli", "Banashankari"]
            area_name = random.choice(areas)
            
            # Calculate transmission cost based on distance and terrain
            terrain = "Flat" if distance < 2.0 else "Hilly"
            base_transmission_rate = 1.2 if terrain == "Flat" else 1.8  # ₹ per km
            transmission_cost_per_kwh = distance * base_transmission_rate
            
            profit_per_kwh = max_price - 5.0 - transmission_cost_per_kwh  # Base price ₹5
            total_profit = profit_per_kwh * min(demand, self.available_for_sale)
            
            bid = {
                'id': consumer_id,
                'demand': demand,
                'max_price': max_price,
                'distance': distance,
                'area': area_name,
                'terrain': terrain,
                'prepaid': prepaid,
                'transmission_cost': transmission_cost_per_kwh,
                'profit_per_kwh': profit_per_kwh,
                'total_profit': total_profit
            }
            self.consumer_bids.append(bid)
            
            print(f"  {consumer_id}: {demand:.1f} kWh @ ₹{max_price:.2f}/kWh | "
                  f"{area_name} ({distance:.1f}km, {terrain}) | Profit: ₹{profit_per_kwh:.2f}/kWh")
        
        print(f"\n📊 Total Demand: {sum(bid['demand'] for bid in self.consumer_bids):.1f} kWh")
        print(f"📊 Available Supply: {self.available_for_sale:.1f} kWh")
    
    def select_winning_consumers(self) -> None:
        """Step 4: Select winning consumers based on profit margins"""
        print("🧮 Analyzing bids and selecting winners...")
        
        if not hasattr(self, 'consumer_bids') or not self.consumer_bids:
            print("❌ No valid bids to process")
            return
        
        # Sort by profit per kWh (descending)
        sorted_bids = sorted(self.consumer_bids, key=lambda x: x['profit_per_kwh'], reverse=True)
        
        self.selected_consumers = []
        remaining_energy = self.available_for_sale
        
        print("🔍 Bid Analysis (sorted by profitability):")
        print("-" * 60)
        
        for bid in sorted_bids:
            if remaining_energy <= 0:
                print(f"  ❌ {bid['id']}: Rejected - No energy remaining")
                continue
            
            if bid['profit_per_kwh'] <= 0:
                print(f"  ❌ {bid['id']}: Rejected - Negative profit margin")
                continue
            
            if bid['prepaid'] < (bid['max_price'] * bid['demand']):
                print(f"  ❌ {bid['id']}: Rejected - Insufficient prepaid balance")
                continue
            
            # Allocate energy
            allocated_energy = min(bid['demand'], remaining_energy)
            bid['allocated_energy'] = allocated_energy
            remaining_energy -= allocated_energy
            
            self.selected_consumers.append(bid)
            transmission_total = allocated_energy * bid['transmission_cost']
            energy_revenue = allocated_energy * bid['max_price']
            
            print(f"  ✅ {bid['id']}: Selected - {allocated_energy:.1f} kWh @ ₹{bid['max_price']:.2f}/kWh")
            print(f"      📍 Location: {bid['area']} ({bid['distance']:.1f}km, {bid['terrain']} terrain)")
            print(f"      💰 Energy Revenue: ₹{energy_revenue:.2f}")
            print(f"      🚚 Transmission Cost: ₹{transmission_total:.2f}")
            print(f"      📈 Net Profit: ₹{bid['profit_per_kwh'] * allocated_energy:.2f}")
            
            if len(self.selected_consumers) >= 2:  # Limit to 2 consumers max
                break
        
        print(f"\n🏆 SELECTED CONSUMERS: {len(self.selected_consumers)}")
        total_allocated = sum(c['allocated_energy'] for c in self.selected_consumers)
        total_energy_revenue = sum(c['allocated_energy'] * c['max_price'] for c in self.selected_consumers)
        total_transmission_cost = sum(c['allocated_energy'] * c['transmission_cost'] for c in self.selected_consumers)
        total_net_profit = total_energy_revenue - (total_allocated * 5.0) - total_transmission_cost
        
        print(f"📊 Total Energy Allocated: {total_allocated:.1f} kWh")
        print(f"💰 Total Energy Revenue: ₹{total_energy_revenue:.2f}")
        print(f"🚚 Total Transmission Cost: ₹{total_transmission_cost:.2f}")
        print(f"📈 Total Net Profit: ₹{total_net_profit:.2f}")
    
    def energy_delivery_simulation(self) -> None:
        """Step 5: Simulate energy delivery and monitor actual vs forecast"""
        print("⚡ Simulating energy delivery...")
        
        if not hasattr(self, 'selected_consumers') or not self.selected_consumers:
            print("❌ No consumers selected for delivery")
            return
        
        # Simulate actual generation (can vary from forecast)
        variation = random.uniform(-0.15, 0.10)  # -15% to +10% variation
        self.actual_generation = self.daily_forecast * (1 + variation)
        self.actual_available = max(0, self.actual_generation - self.household_consumption)
        
        print(f"📊 Forecasted Generation: {self.daily_forecast:.2f} kWh")
        print(f"⚡ Actual Generation: {self.actual_generation:.2f} kWh")
        print(f"📈 Variation: {variation*100:+.1f}%")
        
        # Calculate delivery status
        total_committed = sum(c['allocated_energy'] for c in self.selected_consumers)
        
        print(f"\n📦 DELIVERY STATUS:")
        print(f"  Committed: {total_committed:.2f} kWh")
        print(f"  Available: {self.actual_available:.2f} kWh")
        
        if self.actual_available >= total_committed:
            print("  ✅ Sufficient energy for all commitments")
            self.delivery_shortfall = 0
        else:
            self.delivery_shortfall = total_committed - self.actual_available
            print(f"  ⚠️  Shortfall: {self.delivery_shortfall:.2f} kWh")
        
        # Show detailed delivery breakdown with transmission costs
        print(f"\n💰 DELIVERY FINANCIAL BREAKDOWN:")
        for consumer in self.selected_consumers:
            energy_cost = consumer['allocated_energy'] * consumer['max_price']
            transmission_cost = consumer['allocated_energy'] * consumer['transmission_cost']
            total_cost = energy_cost + transmission_cost
            
            print(f"  {consumer['id']} ({consumer['area']}):")
            print(f"    ⚡ Energy: {consumer['allocated_energy']:.1f} kWh × ₹{consumer['max_price']:.2f} = ₹{energy_cost:.2f}")
            print(f"    🚚 Transmission: {consumer['allocated_energy']:.1f} kWh × ₹{consumer['transmission_cost']:.2f} = ₹{transmission_cost:.2f}")
            print(f"    🗺️  Route: Bengaluru Central → {consumer['area']} ({consumer['distance']:.1f}km via {consumer['terrain'].lower()} terrain)")
            print(f"    💳 Total Charged: ₹{total_cost:.2f}")
    
    def bescom_penalty_assessment(self) -> None:
        """Step 6: Calculate BESCOM penalties for producer"""
        print("⚖️  Calculating BESCOM penalties...")
        
        total_producer_penalties = 0
        
        # 1. Producer penalty for delivery shortfall (not meeting committed energy)
        if hasattr(self, 'delivery_shortfall') and self.delivery_shortfall > 0:
            delivery_penalty = self.delivery_shortfall * 15.0  # ₹15 per kWh shortfall
            total_producer_penalties += delivery_penalty
            print(f"🚨 PRODUCER DELIVERY PENALTY: ₹{delivery_penalty:.2f}")
            print(f"   Reason: Failed to deliver {self.delivery_shortfall:.2f} kWh as committed")
        
        # 2. Producer penalties for consumer overuse/underuse (BESCOM charges producer)
        if hasattr(self, 'selected_consumers'):
            consumer_deviation_penalties = 0
            
            print(f"\n📊 CONSUMER USAGE ANALYSIS:")
            for consumer in self.selected_consumers:
                # Simulate actual consumption vs allocated
                actual_usage = consumer['allocated_energy'] * random.uniform(0.85, 1.15)
                allocated = consumer['allocated_energy']
                
                if actual_usage > allocated:
                    # Consumer overuse - BESCOM charges producer
                    overuse = actual_usage - allocated
                    overuse_penalty = overuse * 20.0  # ₹20 per kWh overuse
                    additional_transmission = overuse * consumer['transmission_cost']
                    total_overuse_penalty = overuse_penalty + additional_transmission
                    consumer_deviation_penalties += total_overuse_penalty
                    
                    print(f"  {consumer['id']}: OVERUSE - {actual_usage:.2f} kWh used vs {allocated:.2f} kWh allocated")
                    print(f"    🚨 Producer charged ₹{overuse_penalty:.2f} (overuse penalty)")
                    print(f"    🚨 Producer charged ₹{additional_transmission:.2f} (extra transmission)")
                    print(f"    💸 Total penalty to producer: ₹{total_overuse_penalty:.2f}")
                    
                elif actual_usage < allocated * 0.9:
                    # Consumer underuse - BESCOM charges producer for wasted capacity
                    underuse = allocated - actual_usage
                    underuse_penalty = underuse * 5.0  # ₹5 per kWh underuse
                    wasted_transmission = underuse * consumer['transmission_cost']
                    total_underuse_penalty = underuse_penalty + wasted_transmission
                    consumer_deviation_penalties += total_underuse_penalty
                    
                    print(f"  {consumer['id']}: UNDERUSE - {actual_usage:.2f} kWh used vs {allocated:.2f} kWh allocated")
                    print(f"    🚨 Producer charged ₹{underuse_penalty:.2f} (capacity waste penalty)")
                    print(f"    🚨 Producer charged ₹{wasted_transmission:.2f} (wasted transmission)")
                    print(f"    💸 Total penalty to producer: ₹{total_underuse_penalty:.2f}")
                else:
                    print(f"  {consumer['id']}: COMPLIANT - {actual_usage:.2f} kWh used vs {allocated:.2f} kWh allocated ✅")
            
            total_producer_penalties += consumer_deviation_penalties
            
            if consumer_deviation_penalties > 0:
                print(f"\n🚨 TOTAL CONSUMER DEVIATION PENALTIES (charged to producer): ₹{consumer_deviation_penalties:.2f}")
        
        # Final summary
        if total_producer_penalties > 0:
            print(f"\n💸 TOTAL BESCOM PENALTIES TO PRODUCER: ₹{total_producer_penalties:.2f}")
            print(f"📋 Penalty Breakdown:")
            if hasattr(self, 'delivery_shortfall') and self.delivery_shortfall > 0:
                print(f"   • Delivery shortfall: ₹{self.delivery_shortfall * 15.0:.2f}")
            if hasattr(self, 'selected_consumers'):
                deviation_penalty = total_producer_penalties - (self.delivery_shortfall * 15.0 if hasattr(self, 'delivery_shortfall') else 0)
                if deviation_penalty > 0:
                    print(f"   • Consumer usage deviations: ₹{deviation_penalty:.2f}")
        else:
            print(f"\n✅ NO PENALTIES - Producer met all commitments and consumers used energy as allocated")


def main() -> None:
    # Initialize SystemRunner with AI enhancement enabled
    runner = SystemRunner(enable_ai=True)
    
    print("=" * 80)
    print("🌞 P2P SOLAR ENERGY TRADING SYSTEM - DAILY WORKFLOW")
    print("=" * 80)
    
    # STEP 1: Morning Solar Forecasting (7:00 AM)
    print("\n📊 STEP 1: MORNING SOLAR FORECASTING (7:00 AM)")
    print("=" * 60)
    runner.morning_solar_forecast()
    
    # STEP 2: Household Energy Deduction
    print("\n🏠 STEP 2: HOUSEHOLD ENERGY DEDUCTION")
    print("=" * 60)
    runner.calculate_household_consumption()
    
    # STEP 3: Consumer Bidding Process
    print("\n💰 STEP 3: CONSUMER BIDDING PROCESS")
    print("=" * 60)
    runner.consumer_bidding_session()
    
    # STEP 4: Winner Selection Based on Profit Margins
    print("\n🏆 STEP 4: WINNER SELECTION (PROFIT-BASED)")
    print("=" * 60)
    runner.select_winning_consumers()
    
    # STEP 5: Energy Delivery & Real-time Monitoring
    print("\n⚡ STEP 5: ENERGY DELIVERY & MONITORING")
    print("=" * 60)
    runner.energy_delivery_simulation()
    
    # STEP 6: BESCOM Penalty Assessment
    print("\n⚖️ STEP 6: BESCOM PENALTY ASSESSMENT")
    print("=" * 60)
    runner.bescom_penalty_assessment()
    
    print("\n" + "=" * 80)
    print("✅ DAILY P2P TRADING CYCLE COMPLETED")
    print("=" * 80)


if __name__ == "__main__":
    main()

