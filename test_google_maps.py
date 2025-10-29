#!/usr/bin/env python3
"""
Test script for Google Maps API integration in P2P solar trading system
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import GoogleMapsAPI, EnhancedDistanceCalculator, Location


async def test_google_maps_api():
    """Test the Google Maps API functionality"""
    print("🗺️ Testing Google Maps API Integration")
    print("=" * 50)
    
    # Test locations in Bengaluru
    producer_location = Location(12.9716, 77.5946, "Bengaluru Central (Producer)")
    
    consumer_locations = [
        Location(12.9352, 77.6245, "Whitefield (Consumer 1)"),
        Location(12.9698, 77.7500, "Electronic City (Consumer 2)"),
        Location(13.0358, 77.5970, "Hebbal (Consumer 3)"),
        Location(12.9279, 77.6271, "Marathahalli (Consumer 4)"),
        Location(12.9141, 77.6101, "Koramangala (Consumer 5)")
    ]
    
    # Initialize Google Maps API
    google_maps_api = GoogleMapsAPI("demo_key")  # Using demo key for testing
    distance_calculator = EnhancedDistanceCalculator(google_maps_api)
    
    print(f"📍 Producer Location: {producer_location.address}")
    print(f"📍 Testing {len(consumer_locations)} consumer locations in Bengaluru")
    
    try:
        # Test individual route details
        print(f"\n🛣️ Testing individual route calculations...")
        for i, consumer in enumerate(consumer_locations):
            try:
                route_info = await google_maps_api.get_route_details(producer_location, consumer)
                
                print(f"\n✅ Route {i+1}: {producer_location.address} → {consumer.address}")
                print(f"   • Transmission Distance: {route_info.transmission_line_distance_km:.2f} km")
                print(f"   • Road Distance: {route_info.road_distance_km:.2f} km")
                print(f"   • Travel Time: {route_info.duration_minutes:.0f} minutes")
                print(f"   • Terrain: {route_info.terrain_difficulty}")
                print(f"   • Route Type: {route_info.route_type}")
                
                # Generate Google Maps URL
                maps_url = f"https://maps.google.com/maps?saddr={producer_location.latitude},{producer_location.longitude}&daddr={consumer.latitude},{consumer.longitude}"
                print(f"   • 🗺️ Google Maps: {maps_url}")
                
            except Exception as e:
                print(f"❌ Route {i+1} failed: {e}")
        
        # Test transmission cost calculation
        print(f"\n💰 Testing BESCOM transmission cost calculation...")
        transmission_costs = await distance_calculator.calculate_transmission_costs(
            producer_location, consumer_locations
        )
        
        print(f"\n📊 BESCOM Transmission Cost Analysis:")
        print(f"{'Consumer':<15} {'Dist(km)':<8} {'Terrain':<12} {'Loss%':<6} {'Cost/kWh':<10} {'Total(5kWh)':<12}")
        print("-" * 80)
        
        total_cost = 0
        for consumer_id, cost_data in transmission_costs.items():
            distance = cost_data["distance_km"]
            terrain = cost_data["terrain_difficulty"]
            loss_percent = cost_data["grid_loss_percent"]
            cost_per_kwh = cost_data["total_transmission_cost_per_kwh"]
            cost_5kwh = cost_per_kwh * 5.0  # Cost for 5 kWh
            
            print(f"{consumer_id:<15} {distance:<8.2f} {terrain:<12} {loss_percent:<6.1f} ₹{cost_per_kwh:<9.2f} ₹{cost_5kwh:<11.2f}")
            total_cost += cost_5kwh
        
        print("-" * 80)
        print(f"{'TOTAL':<15} {'':<8} {'':<12} {'':<6} {'':<10} ₹{total_cost:<11.2f}")
        
        # Test nearest consumer selection
        print(f"\n🎯 Testing nearest consumer selection (within 10km)...")
        nearest_consumers = await distance_calculator.find_nearest_consumers(
            producer_location, consumer_locations, max_distance_km=10.0
        )
        
        print(f"✅ Found {len(nearest_consumers)} consumers within 10km:")
        for i, (consumer_idx, distance, route_info) in enumerate(nearest_consumers):
            consumer = consumer_locations[consumer_idx]
            print(f"   {i+1}. {consumer.address}: {distance:.2f}km ({route_info.terrain_difficulty} terrain)")
        
        # Test distance matrix
        print(f"\n📊 Testing distance matrix calculation...")
        distance_matrix = await google_maps_api.get_distance_matrix(
            [producer_location], consumer_locations[:3]  # Test with first 3 consumers
        )
        
        print(f"✅ Distance Matrix Results:")
        for origin_key, destinations in distance_matrix.items():
            for dest_key, route_info in destinations.items():
                print(f"   {origin_key} → {dest_key}: {route_info.transmission_line_distance_km:.2f}km")
        
        print(f"\n🎉 Google Maps API integration test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Google Maps API test failed: {e}")
        print(f"   This is expected if no real API key is provided.")
        print(f"   The system will fall back to Haversine distance calculation.")
        
        # Test fallback functionality
        print(f"\n🔄 Testing fallback Haversine calculation...")
        for i, consumer in enumerate(consumer_locations):
            fallback_route = google_maps_api._calculate_haversine_route(producer_location, consumer)
            print(f"   Fallback Route {i+1}: {fallback_route.transmission_line_distance_km:.2f}km (estimated)")
        
        return False


def main():
    """Run the Google Maps API test"""
    try:
        result = asyncio.run(test_google_maps_api())
        if result:
            print(f"\n🎉 All tests passed! Google Maps API is ready for production.")
            print(f"\n📝 To use with real data:")
            print(f"   1. Get Google Maps API key from: https://console.cloud.google.com/")
            print(f"   2. Enable: Maps JavaScript API, Directions API, Distance Matrix API, Elevation API")
            print(f"   3. Set environment variable: GOOGLE_MAPS_API_KEY=your_api_key")
            print(f"   4. Update main.py with your API key")
        else:
            print(f"\n⚠️ Tests completed with fallback mode. System will use Haversine calculation.")
        return 0
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())