# Google Maps API Integration Setup Guide

## Overview

Your P2P Solar Energy Trading System now includes Google Maps API integration for:

- **Accurate Distance Calculation**: Real transmission line distances between producers and consumers
- **BESCOM Transmission Cost Calculation**: Precise cost calculation based on actual routes and terrain
- **Consumer Selection Optimization**: Find nearest consumers within specified radius
- **Route Information**: Road distance, travel time, elevation, and terrain difficulty
- **Interactive Maps**: Direct Google Maps links for each route

## 🚀 Quick Setup

### 1. Get Google Maps API Key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing project
3. Enable the following APIs:
   - **Maps JavaScript API**
   - **Directions API** 
   - **Distance Matrix API**
   - **Elevation API**
4. Create credentials → API Key
5. Copy your API key

### 2. Configure API Key

**Option A: Environment Variable (Recommended)**
```bash
export GOOGLE_MAPS_API_KEY="your_actual_api_key_here"
```

**Option B: Direct in Code**
```python
# In main.py, SystemRunner.__init__ method:
google_maps_api_key = "your_actual_api_key_here"  # Replace demo_key
```

### 3. Test Integration

```bash
python3 test_google_maps.py
```

## 📊 Features Added

### Enhanced Distance Calculation
- **Transmission Line Distance**: Straight-line distance for power transmission
- **Road Distance**: Actual driving distance via roads
- **Terrain Analysis**: Flat, hilly, or mountainous terrain classification
- **Elevation Profile**: Height differences affecting transmission costs

### BESCOM Transmission Cost Calculation
```python
# Automatic cost calculation includes:
- Base transmission rate: ₹1.0 per kWh per km
- Terrain multiplier: 1.0x (flat), 1.3x (hilly), 1.8x (mountainous)
- Distance multiplier: 1.0x (≤1km), 1.2x (≤3km), 1.5x (≤5km), 2.0x (>5km)
- Grid loss compensation: 0.5% per km, max 15%
- Infrastructure costs: Distance and terrain dependent
- Maintenance costs: Terrain-specific rates
```

### Consumer Selection Optimization
- **Distance-based filtering**: Find consumers within specified radius
- **Cost efficiency ranking**: Sort by transmission cost per kWh
- **Profitability analysis**: Calculate profit potential for each consumer
- **Interactive maps**: Direct Google Maps links for route visualization

## 🗺️ Google Maps Integration Points

### 1. Morning Bidding (7 AM)
- Calculate accurate distances for all consumers
- Determine optimal consumer selection based on transmission costs
- Display Google Maps links for selected routes

### 2. Real-time Updates
- Recalculate transmission costs when new consumers join
- Update route information for additional generation allocation
- Show terrain and elevation data affecting costs

### 3. System Status Display
- Enhanced consumer details with road distances and travel times
- Interactive Google Maps links for each consumer location
- Route visualization between producer and consumers
- Terrain difficulty and elevation difference display

## 💰 BESCOM Cost Calculation Example

```
Producer: Bengaluru Central (12.9716, 77.5946)
Consumer: Whitefield (12.9352, 77.6245)

Transmission Distance: 5.18 km
Road Distance: 6.74 km
Terrain: Hilly
Elevation Difference: 45m

Cost Breakdown (per kWh):
- Base Rate: ₹5.18 (₹1.0 × 5.18km)
- Terrain Multiplier: 1.3x (hilly)
- Distance Multiplier: 1.5x (>3km)
- Grid Loss (2.6%): ₹0.52
- Infrastructure: ₹0.41
- Maintenance: ₹0.30
Total: ₹10.94 per kWh

Google Maps: https://maps.google.com/maps?saddr=12.9716,77.5946&daddr=12.9352,77.6245
```

## 🔧 API Usage Limits

### Free Tier Limits
- **Directions API**: 2,500 requests/day
- **Distance Matrix API**: 2,500 elements/day  
- **Elevation API**: 2,500 requests/day
- **Maps JavaScript API**: 28,000 loads/month

### Optimization Tips
- Cache route results for repeated calculations
- Use distance matrix for bulk calculations
- Implement fallback to Haversine calculation
- Monitor API usage in Google Cloud Console

## 🛠️ Fallback Behavior

If Google Maps API is unavailable:
- **Automatic Fallback**: System uses Haversine distance calculation
- **Estimated Terrain**: Assumes flat terrain for cost calculation
- **Basic Route Info**: Provides estimated road distance and travel time
- **No Service Interruption**: System continues operating normally

## 📱 Interactive Features

### Google Maps Links
- **Consumer Locations**: Direct links to consumer addresses
- **Route Visualization**: Producer to consumer route with directions
- **Elevation Profile**: Terrain visualization for transmission planning

### Example URLs Generated
```
Location: https://maps.google.com/?q=12.9352,77.6245
Route: https://maps.google.com/maps?saddr=12.9716,77.5946&daddr=12.9352,77.6245
```

## 🔒 Security Best Practices

1. **Restrict API Key**: Limit to specific APIs and domains
2. **Environment Variables**: Never commit API keys to code
3. **Usage Monitoring**: Set up billing alerts in Google Cloud
4. **Rate Limiting**: Implement request throttling if needed

## 📈 Benefits for Your System

### For Producers
- **Accurate Cost Calculation**: Know exact transmission costs before bidding
- **Optimal Consumer Selection**: Choose most profitable consumers automatically
- **Route Planning**: Visualize transmission infrastructure requirements

### For Consumers  
- **Transparent Pricing**: See breakdown of transmission costs
- **Location Optimization**: Understand how distance affects pricing
- **Service Reliability**: Multiple fallback options ensure system availability

### For BESCOM
- **Precise Revenue Calculation**: Accurate transmission cost recovery
- **Infrastructure Planning**: Real terrain and distance data
- **Grid Loss Management**: Proper compensation for transmission losses

## 🚀 Ready to Use!

Your system now automatically:
1. ✅ Calculates accurate distances using Google Maps
2. ✅ Determines optimal consumers based on transmission costs  
3. ✅ Provides interactive route visualization
4. ✅ Falls back gracefully if API is unavailable
5. ✅ Displays comprehensive cost breakdowns

Just add your Google Maps API key and start trading with precise location-based pricing!