from flask import Flask, render_template, jsonify
import random
import time
import aiohttp
import asyncio
import datetime

app = Flask(__name__)

# Weather API Integration
class WeatherAPI:
    def __init__(self, api_key="fc43e1d0ee475b6b6ccf9342605cfb24"):
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/2.5"
    
    async def get_current_weather(self, lat=12.9716, lon=77.5946):
        """Get current weather data for Bangalore"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/weather"
                params = {
                    "lat": lat,
                    "lon": lon,
                    "appid": self.api_key,
                    "units": "metric"
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_weather_data(data)
                    else:
                        # Fallback to simulated data if API fails
                        return self._generate_fallback_weather()
        except Exception as e:
            print(f"Weather API Error: {e}")
            # Fallback to simulated data if network fails
            return self._generate_fallback_weather()
    
    def _parse_weather_data(self, data):
        """Parse OpenWeatherMap API response"""
        main = data.get("main", {})
        weather = data.get("weather", [{}])[0]
        clouds = data.get("clouds", {})
        
        temperature = main.get("temp", 25)
        cloud_cover = clouds.get("all", 0)
        humidity = main.get("humidity", 50)
        weather_condition = weather.get("description", "clear sky")
        
        # Calculate solar irradiance based on cloud cover and time
        base_irradiance = self._calculate_solar_irradiance()
        solar_irradiance = base_irradiance * (1 - cloud_cover / 100 * 0.8)
        
        # Calculate solar generation forecast
        base_generation = 22.0  # kWh for 5kW system
        cloud_factor = 1.0 - (cloud_cover / 100.0) * 0.6
        temp_factor = 1.0 - (abs(temperature - 25) * 0.01)
        forecast = base_generation * cloud_factor * temp_factor
        forecast = max(12.0, min(28.0, forecast))
        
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
        
        return {
            'temperature': round(temperature, 1),
            'cloud_cover': cloud_cover,
            'humidity': humidity,
            'weather_condition': weather_condition,
            'solar_irradiance': round(solar_irradiance, 1),
            'forecast': round(forecast, 2),
            'confidence': round(confidence, 1),
            'conditions': conditions
        }
    
    def _calculate_solar_irradiance(self):
        """Calculate theoretical solar irradiance based on time of day"""
        current_hour = datetime.datetime.now().hour
        
        # Simple solar irradiance model based on time of day
        if current_hour < 6 or current_hour > 18:
            return 0  # No sun
        elif current_hour < 8:
            return 200 * (current_hour - 6) / 2  # Morning ramp
        elif current_hour < 10:
            return 200 + 400 * (current_hour - 8) / 2  # Increasing
        elif current_hour < 14:
            return 600 + 400 * (1 - abs(current_hour - 12) / 2)  # Peak around noon
        elif current_hour < 16:
            return 600 - 300 * (current_hour - 14) / 2  # Afternoon decline
        else:
            return 300 - 300 * (current_hour - 16) / 2  # Evening decline
    
    def _generate_fallback_weather(self):
        """Generate realistic fallback weather when API is unavailable"""
        temperature = random.uniform(18, 32)
        cloud_cover = random.uniform(10, 70)
        
        # Calculate forecast based on simulated weather
        base_generation = 22.0
        cloud_factor = 1.0 - (cloud_cover / 100.0) * 0.6
        temp_factor = 1.0 - (abs(temperature - 25) * 0.01)
        forecast = base_generation * cloud_factor * temp_factor
        forecast = max(12.0, min(28.0, forecast))
        
        if cloud_cover < 20:
            confidence = random.uniform(85, 95)
            conditions = "clear sky - excellent solar conditions"
        elif cloud_cover < 50:
            confidence = random.uniform(75, 85)
            conditions = "partly cloudy - good solar conditions"
        else:
            confidence = random.uniform(60, 75)
            conditions = "cloudy - reduced solar conditions"
        
        return {
            'temperature': round(temperature, 1),
            'cloud_cover': round(cloud_cover, 0),
            'humidity': random.uniform(40, 80),
            'weather_condition': conditions,
            'solar_irradiance': random.uniform(200, 800),
            'forecast': round(forecast, 2),
            'confidence': round(confidence, 1),
            'conditions': conditions + " (simulated)"
        }

# Initialize Weather API
weather_api = WeatherAPI()

@app.route('/')
def index():
    return '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>P2P Solar Energy Trading System</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        body {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        .main-container {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            backdrop-filter: blur(10px);
            margin: 20px auto;
            max-width: 1200px;
        }
        .header {
            background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
            color: white;
            padding: 2rem;
            border-radius: 20px 20px 0 0;
            text-align: center;
        }
        .step-card {
            background: white;
            border-radius: 15px;
            padding: 1.5rem;
            margin: 1rem 0;
            box-shadow: 0 5px 15px rgba(0,0,0,0.08);
            border-left: 5px solid #28a745;
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        .step-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.15);
        }
        .step-btn {
            background: linear-gradient(135deg, #007bff 0%, #0056b3 100%);
            border: none;
            padding: 12px 30px;
            border-radius: 25px;
            color: white;
            font-weight: 600;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(0,123,255,0.3);
        }
        .step-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(0,123,255,0.4);
            background: linear-gradient(135deg, #0056b3 0%, #004085 100%);
        }
        .step-btn:disabled {
            background: #6c757d;
            cursor: not-allowed;
            transform: none;
            box-shadow: none;
        }
        .start-btn {
            background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
            border: none;
            padding: 15px 40px;
            border-radius: 30px;
            color: white;
            font-weight: 700;
            font-size: 1.1rem;
            transition: all 0.3s ease;
            box-shadow: 0 5px 20px rgba(40,167,69,0.3);
        }
        .start-btn:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 25px rgba(40,167,69,0.4);
        }
        .start-btn:disabled {
            background: #6c757d;
            cursor: not-allowed;
            transform: none;
            box-shadow: none;
        }
        .btn-outline-secondary {
            border: 2px solid #6c757d;
            color: #6c757d;
            font-weight: 600;
            padding: 12px 25px;
            border-radius: 25px;
            transition: all 0.3s ease;
        }
        .btn-outline-secondary:hover {
            background: #6c757d;
            color: white;
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(108,117,125,0.3);
        }
        .metric-card {
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            border-radius: 10px;
            padding: 1rem;
            text-align: center;
            margin: 0.5rem;
            border: 1px solid #dee2e6;
            min-height: 80px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            word-wrap: break-word;
            overflow: hidden;
        }
        .metric-value {
            font-size: 1.3rem;
            font-weight: bold;
            color: #495057;
            line-height: 1.1;
            word-break: break-word;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
            display: flex;
            align-items: baseline;
            justify-content: center;
            gap: 2px;
        }
        .metric-number {
            font-size: 1.3rem;
        }
        .metric-unit {
            font-size: 0.9rem;
            font-weight: normal;
            color: #6c757d;
        }
        .metric-label {
            font-size: 0.8rem;
            color: #6c757d;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-top: 0.25rem;
            line-height: 1.1;
        }
        @media (max-width: 768px) {
            .metric-value {
                font-size: 1.2rem;
            }
            .metric-label {
                font-size: 0.7rem;
            }
        }
        .result-card {
            background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
            border-radius: 10px;
            padding: 1.5rem;
            margin: 1rem 0;
            border-left: 4px solid #2196f3;
        }
        .success-card {
            background: linear-gradient(135deg, #e8f5e8 0%, #c8e6c9 100%);
            border-left-color: #4caf50;
        }
        .error-card {
            background: linear-gradient(135deg, #ffebee 0%, #ffcdd2 100%);
            border-left-color: #f44336;
        }
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 3px solid #f3f3f3;
            border-top: 3px solid #007bff;
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .step-number {
            background: linear-gradient(135deg, #007bff 0%, #0056b3 100%);
            color: white;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            margin-right: 1rem;
        }
        .step-number.completed {
            background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
        }
        .consumer-table {
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 3px 10px rgba(0,0,0,0.1);
        }
        .table th {
            background: linear-gradient(135deg, #343a40 0%, #495057 100%);
            color: white;
            border: none;
            padding: 1rem;
        }
        .table td {
            padding: 0.75rem;
            border-color: #dee2e6;
            vertical-align: middle;
        }
        .table-sm td {
            padding: 0.5rem;
            font-size: 0.875rem;
        }
        .table-responsive {
            border-radius: 10px;
            box-shadow: 0 3px 10px rgba(0,0,0,0.1);
            overflow-x: auto !important;
            overflow-y: auto !important;
            -webkit-overflow-scrolling: touch;
        }
        .sticky-top {
            position: sticky;
            top: 0;
            z-index: 10;
        }
        .consumer-table {
            background: white;
            border-radius: 10px;
            overflow: hidden;
        }
        
        /* Custom scrollbar for better UX */
        .table-responsive::-webkit-scrollbar {
            height: 8px;
            width: 8px;
        }
        .table-responsive::-webkit-scrollbar-track {
            background: #f1f1f1;
            border-radius: 4px;
        }
        .table-responsive::-webkit-scrollbar-thumb {
            background: #888;
            border-radius: 4px;
        }
        .table-responsive::-webkit-scrollbar-thumb:hover {
            background: #555;
        }
        .badge-custom {
            padding: 0.5rem 1rem;
            border-radius: 20px;
            font-weight: 600;
        }
        .status-indicator {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            display: inline-block;
            margin-right: 0.5rem;
        }
        .status-active { background: #28a745; }
        .status-pending { background: #ffc107; }
        .status-completed { background: #17a2b8; }
    </style>
</head>
<body>
    <div class="container-fluid p-4">
        <div class="main-container">
            <!-- Header -->
            <div class="header">
                <h1 class="mb-3">
                    <i class="fas fa-solar-panel me-3"></i>
                    P2P Solar Energy Trading System
                </h1>
                <p class="mb-0 opacity-90">Peer-to-Peer Solar Energy Trading with BESCOM Integration</p>
                <div class="mt-3">
                    <span class="status-indicator status-pending"></span>
                    <span id="sessionStatus">Ready to Start</span>
                </div>
            </div>

            <!-- Control Panel -->
            <div class="p-4">
                <div class="text-center mb-4">
                    <button class="btn start-btn" id="startBtn" onclick="startSession()">
                        <i class="fas fa-play me-2"></i>
                        Start New Trading Session
                    </button>
                    <button class="btn btn-outline-secondary ms-2" onclick="resetSession()" style="display: none;" id="resetBtn">
                        <i class="fas fa-refresh me-2"></i>
                        Reset Session
                    </button>
                </div>

                <!-- Trading Steps -->
                <div class="row">
                    <div class="col-md-6">
                        <div class="step-card">
                            <div class="d-flex align-items-center mb-3">
                                <div class="step-number" id="step1-number">1</div>
                                <div>
                                    <h5 class="mb-1"><i class="fas fa-sun me-2"></i>Morning Solar Forecasting</h5>
                                    <small class="text-muted">Generate weather-based solar prediction</small>
                                </div>
                            </div>
                            <button class="btn step-btn" id="step1-btn" onclick="runStep(1)" disabled>
                                <i class="fas fa-chart-line me-2"></i>Execute Step 1
                            </button>
                            <div id="step1-result"></div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="step-card">
                            <div class="d-flex align-items-center mb-3">
                                <div class="step-number" id="step2-number">2</div>
                                <div>
                                    <h5 class="mb-1"><i class="fas fa-home me-2"></i>Household Energy Deduction</h5>
                                    <small class="text-muted">Calculate producer's own consumption</small>
                                </div>
                            </div>
                            <button class="btn step-btn" id="step2-btn" onclick="runStep(2)" disabled>
                                <i class="fas fa-calculator me-2"></i>Execute Step 2
                            </button>
                            <div id="step2-result"></div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="step-card">
                            <div class="d-flex align-items-center mb-3">
                                <div class="step-number" id="step3-number">3</div>
                                <div>
                                    <h5 class="mb-1"><i class="fas fa-users me-2"></i>Consumer Bidding Process</h5>
                                    <small class="text-muted">Multiple consumers compete for energy</small>
                                </div>
                            </div>
                            <button class="btn step-btn" id="step3-btn" onclick="runStep(3)" disabled>
                                <i class="fas fa-gavel me-2"></i>Execute Step 3
                            </button>
                            <div id="step3-result"></div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="step-card">
                            <div class="d-flex align-items-center mb-3">
                                <div class="step-number" id="step4-number">4</div>
                                <div>
                                    <h5 class="mb-1"><i class="fas fa-trophy me-2"></i>Winner Selection</h5>
                                    <small class="text-muted">Select best consumers by profit margin</small>
                                </div>
                            </div>
                            <button class="btn step-btn" id="step4-btn" onclick="runStep(4)" disabled>
                                <i class="fas fa-award me-2"></i>Execute Step 4
                            </button>
                            <div id="step4-result"></div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="step-card">
                            <div class="d-flex align-items-center mb-3">
                                <div class="step-number" id="step5-number">5</div>
                                <div>
                                    <h5 class="mb-1"><i class="fas fa-bolt me-2"></i>Energy Delivery & Monitoring</h5>
                                    <small class="text-muted">Monitor actual vs forecasted generation</small>
                                </div>
                            </div>
                            <button class="btn step-btn" id="step5-btn" onclick="runStep(5)" disabled>
                                <i class="fas fa-shipping-fast me-2"></i>Execute Step 5
                            </button>
                            <div id="step5-result"></div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="step-card">
                            <div class="d-flex align-items-center mb-3">
                                <div class="step-number" id="step6-number">6</div>
                                <div>
                                    <h5 class="mb-1"><i class="fas fa-gavel me-2"></i>BESCOM Penalty Assessment</h5>
                                    <small class="text-muted">Calculate penalties for producer</small>
                                </div>
                            </div>
                            <button class="btn step-btn" id="step6-btn" onclick="runStep(6)" disabled>
                                <i class="fas fa-balance-scale me-2"></i>Execute Step 6
                            </button>
                            <div id="step6-result"></div>
                        </div>
                    </div>
                </div>

                <!-- Continuous Forecasting Section -->
                <div class="row mt-4" id="continuous-forecast-section" style="display: none;">
                    <div class="col-12">
                        <div class="step-card" style="border-left-color: #28a745;">
                            <div class="d-flex align-items-center mb-3">
                                <div class="step-number" style="background: linear-gradient(135deg, #28a745 0%, #20c997 100%);">
                                    <i class="fas fa-sync-alt"></i>
                                </div>
                                <div>
                                    <h5 class="mb-1"><i class="fas fa-cloud-sun me-2"></i>Continuous Weather Monitoring</h5>
                                    <small class="text-muted">Real-time forecast updates for additional bidding opportunities</small>
                                </div>
                            </div>
                            <button class="btn btn-success" id="forecast-check-btn" onclick="checkForecastUpdate()">
                                <i class="fas fa-search me-2"></i>Check for Forecast Updates
                            </button>
                            <div id="forecast-result"></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- Second Bid Confirmation Modal -->
    <div class="modal fade" id="secondBidModal" tabindex="-1" aria-labelledby="secondBidModalLabel" aria-hidden="true">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header bg-success text-white">
                    <h5 class="modal-title" id="secondBidModalLabel">
                        <i class="fas fa-bolt me-2"></i>Second Bidding Opportunity Detected!
                    </h5>
                    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body">
                    <div class="alert alert-success">
                        <h6><i class="fas fa-arrow-up me-2"></i>Improved Weather Forecast</h6>
                        <div id="forecast-improvement-details"></div>
                    </div>
                    <p>The weather conditions have improved significantly, allowing for higher solar generation than initially forecasted. Would you like to conduct a second bidding round to sell the additional energy?</p>
                    <div class="row" id="forecast-comparison">
                        <!-- Forecast comparison will be populated here -->
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">
                        <i class="fas fa-times me-2"></i>Skip Second Bid
                    </button>
                    <button type="button" class="btn btn-success" onclick="executeSecondBid()" data-bs-dismiss="modal">
                        <i class="fas fa-gavel me-2"></i>Start Second Bidding Round
                    </button>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        let currentStep = 0;
        
        async function startSession() {
            const startBtn = document.getElementById('startBtn');
            const resetBtn = document.getElementById('resetBtn');
            
            // If there's already an active session, ask for confirmation
            if (currentStep > 0) {
                if (!confirm('This will reset your current trading session. Are you sure you want to start a new session?')) {
                    return;
                }
            }
            
            // Reset all previous results first
            resetAllSteps();
            updateSessionStatus('Starting...', 'pending');
            
            // Update button states
            startBtn.innerHTML = '<span class="loading"></span> Starting...';
            startBtn.disabled = true;
            
            try {
                const response = await fetch('/api/start', { method: 'POST' });
                const result = await response.json();
                
                if (result.success) {
                    updateSessionStatus('Active', 'active');
                    enableStep(1);
                    
                    // Update button text and show reset option
                    startBtn.innerHTML = '<i class="fas fa-refresh me-2"></i>Start New Session';
                    startBtn.disabled = false;
                    resetBtn.style.display = 'inline-block';
                    
                    showAlert('New trading session started successfully!', 'success');
                } else {
                    updateSessionStatus('Error', 'error');
                    startBtn.innerHTML = '<i class="fas fa-play me-2"></i>Start New Trading Session';
                    startBtn.disabled = false;
                    showAlert('Failed to start session', 'error');
                }
            } catch (error) {
                updateSessionStatus('Error', 'error');
                startBtn.innerHTML = '<i class="fas fa-play me-2"></i>Start New Trading Session';
                startBtn.disabled = false;
                showAlert('Error: ' + error.message, 'error');
            }
        }
        
        function resetSession() {
            if (confirm('Are you sure you want to reset the current session? All progress will be lost.')) {
                resetAllSteps();
                updateSessionStatus('Ready to Start', 'pending');
                
                const startBtn = document.getElementById('startBtn');
                const resetBtn = document.getElementById('resetBtn');
                
                startBtn.innerHTML = '<i class="fas fa-play me-2"></i>Start New Trading Session';
                resetBtn.style.display = 'none';
                
                showAlert('Session reset successfully!', 'info');
            }
        }
        
        function resetAllSteps() {
            // Reset current step counter
            currentStep = 0;
            
            // Clear all result divs
            for (let i = 1; i <= 6; i++) {
                const resultDiv = document.getElementById('step' + i + '-result');
                const btn = document.getElementById('step' + i + '-btn');
                const numberDiv = document.getElementById('step' + i + '-number');
                
                // Clear results
                resultDiv.innerHTML = '';
                
                // Reset button states
                btn.disabled = i !== 1; // Only enable step 1
                btn.innerHTML = `<i class="fas fa-${getStepIcon(i)} me-2"></i>Execute Step ${i}`;
                
                // Reset step numbers
                numberDiv.classList.remove('completed');
                numberDiv.innerHTML = i;
            }
        }
        
        function getStepIcon(step) {
            const icons = {
                1: 'chart-line',
                2: 'calculator', 
                3: 'gavel',
                4: 'award',
                5: 'shipping-fast',
                6: 'balance-scale'
            };
            return icons[step] || 'play';
        }
        
        async function runStep(step) {
            if (step > currentStep + 1) {
                showAlert('Please complete previous steps first!', 'warning');
                return;
            }
            
            const btn = document.getElementById('step' + step + '-btn');
            const resultDiv = document.getElementById('step' + step + '-result');
            
            if (step === 1) {
                btn.innerHTML = '<span class="loading"></span> Getting real weather data...';
                showAlert('Fetching live weather data from Bangalore...', 'info');
            } else {
                btn.innerHTML = '<span class="loading"></span> Processing...';
            }
            btn.disabled = true;
            
            try {
                const response = await fetch('/api/step/' + step);
                const result = await response.json();
                
                if (result.success) {
                    currentStep = step;
                    updateStepUI(step, result.data);
                    markStepCompleted(step);
                    
                    if (step < 6) {
                        enableStep(step + 1);
                    }
                    
                    // Enable continuous forecasting after Step 4
                    if (step === 4) {
                        enableContinuousForecasting();
                    }
                    
                    showAlert('Step ' + step + ' completed successfully!', 'success');
                } else {
                    showAlert('Step ' + step + ' failed', 'error');
                }
            } catch (error) {
                showAlert('Error in step ' + step + ': ' + error.message, 'error');
            } finally {
                btn.innerHTML = '<i class="fas fa-check me-2"></i>Completed';
            }
        }
        
        function updateStepUI(step, data) {
            const resultDiv = document.getElementById('step' + step + '-result');
            
            if (step === 1) {
                resultDiv.innerHTML = `
                    <div class="result-card success-card mt-3">
                        <div class="alert alert-info mb-3">
                            <h6><i class="fas fa-cloud-sun me-2"></i>Real-time Bangalore Weather</h6>
                            <p class="mb-1"><strong>Conditions:</strong> ${data.conditions || data.weather_description || 'Clear sky'}</p>
                            ${data.humidity ? `<p class="mb-0"><strong>Humidity:</strong> ${data.humidity}% | <strong>Solar Irradiance:</strong> ${data.solar_irradiance} W/m²</p>` : ''}
                        </div>
                        <div class="row g-2">
                            <div class="col-6 col-md-3">
                                <div class="metric-card">
                                    <div class="metric-value">
                                        <span class="metric-number">${data.forecast}</span>
                                        <span class="metric-unit">kWh</span>
                                    </div>
                                    <div class="metric-label">Solar Forecast</div>
                                </div>
                            </div>
                            <div class="col-6 col-md-3">
                                <div class="metric-card">
                                    <div class="metric-value">
                                        <span class="metric-number">${data.temperature}</span>
                                        <span class="metric-unit">°C</span>
                                    </div>
                                    <div class="metric-label">Temperature</div>
                                </div>
                            </div>
                            <div class="col-6 col-md-3">
                                <div class="metric-card">
                                    <div class="metric-value">
                                        <span class="metric-number">${data.cloud_cover}</span>
                                        <span class="metric-unit">%</span>
                                    </div>
                                    <div class="metric-label">Cloud Cover</div>
                                </div>
                            </div>
                            <div class="col-6 col-md-3">
                                <div class="metric-card">
                                    <div class="metric-value">
                                        <span class="metric-number">${data.confidence}</span>
                                        <span class="metric-unit">%</span>
                                    </div>
                                    <div class="metric-label">Confidence</div>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
            } else if (step === 2) {
                resultDiv.innerHTML = `
                    <div class="result-card success-card mt-3">
                        <div class="row g-2">
                            <div class="col-12 col-md-4">
                                <div class="metric-card">
                                    <div class="metric-value">
                                        <span class="metric-number">${data.total_generation}</span>
                                        <span class="metric-unit">kWh</span>
                                    </div>
                                    <div class="metric-label">Total Generation</div>
                                </div>
                            </div>
                            <div class="col-12 col-md-4">
                                <div class="metric-card">
                                    <div class="metric-value">
                                        <span class="metric-number">${data.household_consumption}</span>
                                        <span class="metric-unit">kWh</span>
                                    </div>
                                    <div class="metric-label">Household Use</div>
                                </div>
                            </div>
                            <div class="col-12 col-md-4">
                                <div class="metric-card" style="background: linear-gradient(135deg, #e8f5e8 0%, #c8e6c9 100%);">
                                    <div class="metric-value">
                                        <span class="metric-number">${data.available_for_sale}</span>
                                        <span class="metric-unit">kWh</span>
                                    </div>
                                    <div class="metric-label">Available for Sale</div>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
            } else if (step === 3) {
                let tableRows = data.consumers.map(c => `
                    <tr>
                        <td><strong>${c.id}</strong></td>
                        <td><span class="badge badge-custom bg-primary">${c.area}</span></td>
                        <td>${c.demand} kWh</td>
                        <td>₹${c.price}/kWh</td>
                        <td>${c.distance} km</td>
                    </tr>
                `).join('');
                
                resultDiv.innerHTML = `
                    <div class="result-card success-card mt-3">
                        <div class="alert alert-info mb-3">
                            <h6><i class="fas fa-map-marker-alt me-2"></i>Producer Location: ${data.producer_location.area}</h6>
                            <p class="mb-0">Only consumers within ${data.max_distance} range are eligible for bidding. Found ${data.nearby_areas_count} nearby areas with ${data.consumers.length} active consumers.</p>
                        </div>
                        <div class="row g-2 mb-3">
                            <div class="col-6 col-md-3">
                                <div class="metric-card">
                                    <div class="metric-value">${data.consumers.length}</div>
                                    <div class="metric-label">Nearby Consumers</div>
                                </div>
                            </div>
                            <div class="col-6 col-md-3">
                                <div class="metric-card">
                                    <div class="metric-value">${data.total_demand}</div>
                                    <div class="metric-label">Total Demand (kWh)</div>
                                </div>
                            </div>
                            <div class="col-6 col-md-3">
                                <div class="metric-card">
                                    <div class="metric-value">${data.max_distance}</div>
                                    <div class="metric-label">Max Range</div>
                                </div>
                            </div>
                            <div class="col-6 col-md-3">
                                <div class="metric-card">
                                    <div class="metric-value">${data.competition_ratio}</div>
                                    <div class="metric-label">Competition</div>
                                </div>
                            </div>
                        </div>
                        <div class="consumer-table">
                            <table class="table table-hover mb-0">
                                <thead>
                                    <tr>
                                        <th>Consumer</th>
                                        <th>Location</th>
                                        <th>Demand</th>
                                        <th>Price</th>
                                        <th>Distance</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${tableRows}
                                </tbody>
                            </table>
                        </div>
                    </div>
                `;
            } else if (step === 4) {
                // Step 4: Winner Selection
                let selectedRows = data.selected_consumers.map(c => `
                    <tr>
                        <td><strong>${c.id}</strong></td>
                        <td><span class="badge badge-custom bg-success">${c.area}</span></td>
                        <td>${c.allocated} kWh</td>
                        <td>₹${c.price}/kWh</td>
                        <td class="text-success">₹${c.profit}</td>
                    </tr>
                `).join('');
                
                resultDiv.innerHTML = `
                    <div class="result-card success-card mt-3">
                        <div class="row g-2 mb-3">
                            <div class="col-6 col-lg-3">
                                <div class="metric-card">
                                    <div class="metric-value">${data.selected_consumers.length}</div>
                                    <div class="metric-label">Winners</div>
                                </div>
                            </div>
                            <div class="col-6 col-lg-3">
                                <div class="metric-card">
                                    <div class="metric-value">${data.total_allocated}</div>
                                    <div class="metric-label">Allocated (kWh)</div>
                                </div>
                            </div>
                            <div class="col-6 col-lg-3">
                                <div class="metric-card">
                                    <div class="metric-value">₹${data.total_revenue}</div>
                                    <div class="metric-label">Revenue</div>
                                </div>
                            </div>
                            <div class="col-6 col-lg-3">
                                <div class="metric-card" style="background: linear-gradient(135deg, #e8f5e8 0%, #c8e6c9 100%);">
                                    <div class="metric-value">₹${data.net_profit}</div>
                                    <div class="metric-label">Net Profit</div>
                                </div>
                            </div>
                        </div>
                        <div class="consumer-table">
                            <table class="table table-hover mb-0">
                                <thead>
                                    <tr>
                                        <th>Consumer</th>
                                        <th>Location</th>
                                        <th>Allocated</th>
                                        <th>Price</th>
                                        <th>Profit</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${selectedRows}
                                </tbody>
                            </table>
                        </div>
                        <div class="mt-3">
                            <small class="text-muted">
                                <i class="fas fa-info-circle me-1"></i>
                                Transmission Cost: ₹${data.total_transmission_cost} | 
                                Selection based on highest profit margins
                            </small>
                        </div>
                    </div>
                `;
            } else if (step === 5) {
                // Step 5: Energy Delivery & Monitoring
                const statusColor = data.delivery_status === 'success' ? 'success' : 'warning';
                const statusIcon = data.delivery_status === 'success' ? 'check-circle' : 'exclamation-triangle';
                const variationColor = data.variation >= 0 ? 'text-success' : 'text-warning';
                const variationIcon = data.variation >= 0 ? 'arrow-up' : 'arrow-down';
                
                resultDiv.innerHTML = `
                    <div class="result-card success-card mt-3">
                        <div class="row g-2 mb-3">
                            <div class="col-6 col-lg-3">
                                <div class="metric-card">
                                    <div class="metric-value">${data.forecasted_generation}</div>
                                    <div class="metric-label">Forecast (kWh)</div>
                                </div>
                            </div>
                            <div class="col-6 col-lg-3">
                                <div class="metric-card">
                                    <div class="metric-value">${data.actual_generation}</div>
                                    <div class="metric-label">Actual (kWh)</div>
                                </div>
                            </div>
                            <div class="col-6 col-lg-3">
                                <div class="metric-card">
                                    <div class="metric-value ${variationColor}">
                                        <i class="fas fa-${variationIcon}"></i>${data.variation > 0 ? '+' : ''}${data.variation}%
                                    </div>
                                    <div class="metric-label">Variation</div>
                                </div>
                            </div>
                            <div class="col-6 col-lg-3">
                                <div class="metric-card" style="background: linear-gradient(135deg, ${statusColor === 'success' ? '#e8f5e8 0%, #c8e6c9 100%' : '#fff3cd 0%, #ffeaa7 100%'});">
                                    <div class="metric-value">
                                        <i class="fas fa-${statusIcon}"></i>${data.delivery_status === 'success' ? 'OK' : 'Short'}
                                    </div>
                                    <div class="metric-label">Status</div>
                                </div>
                            </div>
                        </div>
                        <div class="alert ${data.delivery_shortfall > 0 ? 'alert-warning' : 'alert-success'} mb-3">
                            <h6><i class="fas fa-${data.delivery_shortfall > 0 ? 'exclamation-triangle' : 'check-circle'} me-2"></i>
                                ${data.delivery_shortfall > 0 ? 'Delivery Shortfall Analysis' : 'Successful Delivery'}
                            </h6>
                            <div class="row">
                                <div class="col-md-4"><strong>Available:</strong> ${data.actual_available.toFixed(2)} kWh</div>
                                <div class="col-md-4"><strong>Shortfall:</strong> ${data.delivery_shortfall.toFixed(2)} kWh</div>
                                <div class="col-md-4"><strong>Penalty:</strong> ₹${(data.delivery_shortfall * 10).toFixed(2)}</div>
                            </div>
                            ${data.delivery_shortfall > 0 ? `
                                <p class="mb-0 mt-2"><strong>Impact:</strong> Producer failed to deliver ${data.delivery_shortfall} kWh to committed consumers due to ${data.variation < 0 ? 'lower than expected' : 'insufficient'} generation.</p>
                            ` : `
                                <p class="mb-0 mt-2"><strong>Result:</strong> Producer successfully delivered all committed energy to consumers.</p>
                            `}
                        </div>
                        
                        ${data.selected_consumers && data.selected_consumers.length > 0 ? `
                            <div class="table-responsive mb-3">
                                <table class="table table-sm">
                                    <thead class="table-dark">
                                        <tr>
                                            <th>Consumer</th>
                                            <th>Committed</th>
                                            <th>Status</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        ${data.selected_consumers.map(c => `
                                            <tr>
                                                <td><strong>${c.id}</strong> (${c.area})</td>
                                                <td>${c.committed || c.allocated} kWh</td>
                                                <td>
                                                    <span class="badge ${data.delivery_shortfall > 0 ? 'bg-warning' : 'bg-success'}">
                                                        ${data.delivery_shortfall > 0 ? 'Partial Delivery' : 'Full Delivery'}
                                                    </span>
                                                </td>
                                            </tr>
                                        `).join('')}
                                    </tbody>
                                </table>
                            </div>
                        ` : ''}
                    </div>
                `;
            } else if (step === 6) {
                // Step 6: BESCOM Penalty Assessment
                const penaltyRows = data.penalty_breakdown.map(p => `
                    <tr>
                        <td style="white-space: nowrap;">
                            <i class="fas fa-${p.penalty_for === 'Producer' ? 'industry' : 'user'} me-2 ${p.penalty_for === 'Producer' ? 'text-danger' : 'text-warning'}"></i>
                            ${p.type}
                        </td>
                        <td style="white-space: nowrap;"><strong>₹${p.amount}</strong></td>
                        <td style="white-space: nowrap;">
                            <span class="badge ${p.penalty_for === 'Producer' ? 'bg-danger' : 'bg-warning'}" style="font-size: 0.75rem;">
                                ${p.rate}
                            </span>
                        </td>
                        <td style="white-space: nowrap; font-size: 0.8rem;">${p.calculation}</td>
                        <td style="font-size: 0.8rem; max-width: 250px; word-wrap: break-word;">
                            <span class="badge ${p.penalty_for === 'Producer' ? 'bg-danger' : 'bg-warning'} me-1">${p.penalty_for}</span>
                            ${p.reason}
                        </td>
                    </tr>
                `).join('');
                
                resultDiv.innerHTML = `
                    <div class="result-card mt-3" style="background: linear-gradient(135deg, ${data.total_penalties > 0 ? '#ffebee 0%, #ffcdd2 100%' : '#e8f5e8 0%, #c8e6c9 100%'});">
                        <div class="row g-2 mb-3">
                            <div class="col-12 col-md-4">
                                <div class="metric-card" style="background: ${data.total_penalties > 0 ? 'linear-gradient(135deg, #ffcdd2 0%, #ef9a9a 100%)' : 'linear-gradient(135deg, #c8e6c9 0%, #a5d6a7 100%)'};">
                                    <div class="metric-value ${data.total_penalties > 0 ? 'text-danger' : 'text-success'}">
                                        <span class="metric-number">₹${data.total_penalties}</span>
                                    </div>
                                    <div class="metric-label">Total Penalties</div>
                                </div>
                            </div>
                            <div class="col-6 col-md-4">
                                <div class="metric-card" style="background: linear-gradient(135deg, #ffebee 0%, #ffcdd2 100%);">
                                    <div class="metric-value text-danger">
                                        <span class="metric-number">₹${data.producer_penalty}</span>
                                    </div>
                                    <div class="metric-label">Producer (₹15/kWh)</div>
                                </div>
                            </div>
                            <div class="col-6 col-md-4">
                                <div class="metric-card" style="background: linear-gradient(135deg, #fff3e0 0%, #ffcc02 100%);">
                                    <div class="metric-value text-warning">
                                        <span class="metric-number">₹${data.consumer_penalties}</span>
                                    </div>
                                    <div class="metric-label">Consumer (₹5-20/kWh)</div>
                                </div>
                            </div>
                        </div>
                        
                        ${data.delivery_shortfall_kwh > 0 ? `
                            <div class="alert alert-danger mb-3">
                                <h6><i class="fas fa-exclamation-triangle me-2"></i>Producer Commitment Failure:</h6>
                                <div class="row">
                                    <div class="col-md-3"><strong>Forecasted:</strong> ${data.forecasted_generation.toFixed(2)} kWh</div>
                                    <div class="col-md-3"><strong>Actual:</strong> ${data.actual_generation.toFixed(2)} kWh</div>
                                    <div class="col-md-3"><strong>Available:</strong> ${data.actual_available.toFixed(2)} kWh</div>
                                    <div class="col-md-3"><strong>Shortfall:</strong> ${data.delivery_shortfall_kwh.toFixed(2)} kWh</div>
                                </div>
                                <p class="mb-0 mt-2">
                                    <strong>Penalty Reason:</strong> Producer committed to deliver energy to consumers but failed due to 
                                    ${data.actual_generation < data.forecasted_generation ? 'lower actual generation than forecasted' : 'poor energy management'}.
                                    BESCOM penalizes producer ₹15 per kWh for undelivered commitments.
                                </p>
                            </div>
                        ` : `
                            <div class="alert alert-success mb-3">
                                <h6><i class="fas fa-check-circle me-2"></i>Successful Commitment Fulfillment:</h6>
                                <p class="mb-0">Producer successfully delivered all committed energy to consumers. No delivery penalties applied.</p>
                            </div>
                        `}
                        
                        ${data.penalty_breakdown.length > 0 ? `
                            <div class="alert alert-info mb-3">
                                <h6><i class="fas fa-info-circle me-2"></i>BESCOM Fixed Penalty Rates:</h6>
                                <div class="row">
                                    <div class="col-md-4">
                                        <span class="badge bg-danger me-1">Producer</span>
                                        <strong>Delivery Shortfall:</strong> ₹${data.penalty_rates.producer_delivery}/kWh
                                    </div>
                                    <div class="col-md-4">
                                        <span class="badge bg-warning me-1">Consumer</span>
                                        <strong>Overuse:</strong> ₹${data.penalty_rates.consumer_overuse}/kWh
                                    </div>
                                    <div class="col-md-4">
                                        <span class="badge bg-warning me-1">Consumer</span>
                                        <strong>Underuse:</strong> ₹${data.penalty_rates.consumer_underuse}/kWh
                                    </div>
                                </div>
                            </div>
                            
                            <div class="table-responsive" style="overflow-x: auto; overflow-y: auto; max-height: 400px;">
                                <div class="consumer-table">
                                    <table class="table table-hover mb-0 table-sm" style="min-width: 800px;">
                                        <thead class="sticky-top" style="background: #343a40; color: white;">
                                            <tr>
                                                <th style="min-width: 140px; white-space: nowrap;"><i class="fas fa-gavel me-1"></i>Penalty Type</th>
                                                <th style="min-width: 100px; white-space: nowrap;">Amount</th>
                                                <th style="min-width: 120px; white-space: nowrap;">Rate</th>
                                                <th style="min-width: 180px; white-space: nowrap;">Calculation</th>
                                                <th style="min-width: 250px;">Details</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            ${penaltyRows}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                            <div class="alert alert-danger mt-3">
                                <i class="fas fa-exclamation-triangle me-2"></i>
                                <strong>BESCOM Penalties Applied:</strong> Producer is charged ₹${data.total_penalties} total. 
                                All penalties are charged to the producer as per BESCOM regulations.
                            </div>
                        ` : `
                            <div class="alert alert-success">
                                <i class="fas fa-check-circle me-2"></i>
                                <strong>No Penalties:</strong> All commitments met and consumers used energy as allocated.
                                <br><small class="text-muted">Delivery shortfall: ${data.delivery_shortfall_kwh} kWh | No consumer usage deviations detected.</small>
                            </div>
                        `}
                    </div>
                `;
            }
        }
        
        function enableStep(step) {
            const btn = document.getElementById('step' + step + '-btn');
            btn.disabled = false;
            btn.innerHTML = btn.innerHTML.replace('Execute', 'Execute');
        }
        
        function markStepCompleted(step) {
            const number = document.getElementById('step' + step + '-number');
            number.classList.add('completed');
            number.innerHTML = '<i class="fas fa-check"></i>';
        }
        
        function updateSessionStatus(status, type) {
            const statusElement = document.getElementById('sessionStatus');
            const indicator = statusElement.previousElementSibling;
            
            statusElement.textContent = status;
            indicator.className = 'status-indicator status-' + type;
        }
        
        function showAlert(message, type) {
            // Create toast notification
            const toast = document.createElement('div');
            toast.className = 'toast align-items-center text-white bg-' + (type === 'error' ? 'danger' : type === 'warning' ? 'warning' : 'success') + ' border-0';
            toast.style.position = 'fixed';
            toast.style.top = '20px';
            toast.style.right = '20px';
            toast.style.zIndex = '9999';
            toast.innerHTML = `
                <div class="d-flex">
                    <div class="toast-body">${message}</div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" onclick="this.parentElement.parentElement.remove()"></button>
                </div>
            `;
            
            document.body.appendChild(toast);
            
            // Auto remove after 3 seconds
            setTimeout(() => {
                if (toast.parentNode) {
                    toast.remove();
                }
            }, 3000);
        }
        
        // Continuous Forecasting Functions
        async function checkForecastUpdate() {
            // Show continuous forecast section after Step 4
            if (currentStep >= 4) {
                document.getElementById('continuous-forecast-section').style.display = 'block';
            }
            
            const btn = document.getElementById('forecast-check-btn');
            const resultDiv = document.getElementById('forecast-result');
            
            btn.innerHTML = '<span class="loading"></span> Checking weather updates...';
            btn.disabled = true;
            
            try {
                const response = await fetch('/api/continuous_forecast');
                const result = await response.json();
                
                if (result.success) {
                    const data = result.data;
                    
                    resultDiv.innerHTML = `
                        <div class="result-card mt-3" style="background: linear-gradient(135deg, ${data.recommend_second_bid ? '#e8f5e8 0%, #c8e6c9 100%' : '#fff3e0 0%, #ffcc02 100%'});">
                            <div class="row g-2 mb-3">
                                <div class="col-6 col-md-3">
                                    <div class="metric-card">
                                        <div class="metric-value">${data.original_forecast} kWh</div>
                                        <div class="metric-label">Original Forecast</div>
                                    </div>
                                </div>
                                <div class="col-6 col-md-3">
                                    <div class="metric-card">
                                        <div class="metric-value">${data.updated_forecast} kWh</div>
                                        <div class="metric-label">Updated Forecast</div>
                                    </div>
                                </div>
                                <div class="col-6 col-md-3">
                                    <div class="metric-card">
                                        <div class="metric-value ${data.improvement_percentage > 0 ? 'text-success' : 'text-warning'}">
                                            ${data.improvement_percentage > 0 ? '+' : ''}${data.improvement_percentage}%
                                        </div>
                                        <div class="metric-label">Improvement</div>
                                    </div>
                                </div>
                                <div class="col-6 col-md-3">
                                    <div class="metric-card">
                                        <div class="metric-value">${data.additional_available} kWh</div>
                                        <div class="metric-label">Additional Energy</div>
                                    </div>
                                </div>
                            </div>
                            
                            <div class="alert ${data.recommend_second_bid ? 'alert-success' : 'alert-info'} mb-3">
                                <h6><i class="fas fa-${data.recommend_second_bid ? 'bolt' : 'info-circle'} me-2"></i>
                                    ${data.recommend_second_bid ? 'Second Bidding Recommended!' : 'Forecast Update'}
                                </h6>
                                <p class="mb-2"><strong>Weather:</strong> ${data.weather_conditions}</p>
                                <p class="mb-2"><strong>Confidence:</strong> ${data.confidence}% | <strong>Cloud Cover:</strong> ${data.cloud_cover}% | <strong>Temperature:</strong> ${data.temperature}°C</p>
                                ${data.recommend_second_bid ? 
                                    `<p class="mb-0"><strong>Opportunity:</strong> Forecast improved by ${data.improvement_percentage}%! You can sell an additional ${data.additional_available} kWh through a second bidding round.</p>` :
                                    `<p class="mb-0"><strong>Status:</strong> Improvement of ${data.improvement_percentage}% is below the 15% threshold for second bidding.</p>`
                                }
                            </div>
                            
                            ${data.recommend_second_bid ? `
                                <button class="btn btn-success" onclick="showSecondBidModal(${JSON.stringify(data).replace(/"/g, '&quot;')})">
                                    <i class="fas fa-gavel me-2"></i>Start Second Bidding Round
                                </button>
                            ` : `
                                <button class="btn btn-outline-primary" onclick="checkForecastUpdate()">
                                    <i class="fas fa-refresh me-2"></i>Check Again
                                </button>
                            `}
                        </div>
                    `;
                    
                    // Auto-show modal if second bid is recommended
                    if (data.recommend_second_bid) {
                        showSecondBidModal(data);
                    }
                    
                } else {
                    resultDiv.innerHTML = `
                        <div class="alert alert-warning mt-3">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            Unable to fetch updated weather forecast. Please try again.
                        </div>
                    `;
                }
            } catch (error) {
                resultDiv.innerHTML = `
                    <div class="alert alert-danger mt-3">
                        <i class="fas fa-times me-2"></i>
                        Error checking forecast: ${error.message}
                    </div>
                `;
            } finally {
                btn.innerHTML = '<i class="fas fa-search me-2"></i>Check for Forecast Updates';
                btn.disabled = false;
            }
        }
        
        function showSecondBidModal(data) {
            // Populate modal with forecast data
            document.getElementById('forecast-improvement-details').innerHTML = `
                <div class="row">
                    <div class="col-6">
                        <strong>Original Forecast:</strong> ${data.original_forecast} kWh
                    </div>
                    <div class="col-6">
                        <strong>Updated Forecast:</strong> ${data.updated_forecast} kWh
                    </div>
                </div>
                <div class="row mt-2">
                    <div class="col-6">
                        <strong>Improvement:</strong> <span class="text-success">+${data.improvement_percentage}%</span>
                    </div>
                    <div class="col-6">
                        <strong>Additional Energy:</strong> ${data.additional_available} kWh
                    </div>
                </div>
            `;
            
            document.getElementById('forecast-comparison').innerHTML = `
                <div class="col-md-6">
                    <div class="metric-card">
                        <div class="metric-value">${data.original_forecast} kWh</div>
                        <div class="metric-label">Original Forecast</div>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="metric-card" style="background: linear-gradient(135deg, #e8f5e8 0%, #c8e6c9 100%);">
                        <div class="metric-value text-success">${data.updated_forecast} kWh</div>
                        <div class="metric-label">Updated Forecast</div>
                    </div>
                </div>
            `;
            
            // Show modal
            const modal = new bootstrap.Modal(document.getElementById('secondBidModal'));
            modal.show();
        }
        
        async function executeSecondBid() {
            showAlert('Starting second bidding round...', 'info');
            
            try {
                const response = await fetch('/api/second_bid');
                const result = await response.json();
                
                if (result.success) {
                    const data = result.data;
                    
                    // Update forecast result with second bid results
                    const resultDiv = document.getElementById('forecast-result');
                    resultDiv.innerHTML += `
                        <div class="result-card mt-3" style="background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%); border-left: 4px solid #2196f3;">
                            <h6><i class="fas fa-gavel me-2"></i>Second Bidding Round Results</h6>
                            
                            <div class="row g-2 mb-3">
                                <div class="col-6 col-md-3">
                                    <div class="metric-card">
                                        <div class="metric-value">${data.new_consumers.length}</div>
                                        <div class="metric-label">New Bidders</div>
                                    </div>
                                </div>
                                <div class="col-6 col-md-3">
                                    <div class="metric-card">
                                        <div class="metric-value">${data.total_allocated} kWh</div>
                                        <div class="metric-label">Energy Sold</div>
                                    </div>
                                </div>
                                <div class="col-6 col-md-3">
                                    <div class="metric-card">
                                        <div class="metric-value">₹${data.total_revenue}</div>
                                        <div class="metric-label">Additional Revenue</div>
                                    </div>
                                </div>
                                <div class="col-6 col-md-3">
                                    <div class="metric-card">
                                        <div class="metric-value">${data.improvement_utilized}%</div>
                                        <div class="metric-label">Opportunity Used</div>
                                    </div>
                                </div>
                            </div>
                            
                            <h6 class="mt-3"><i class="fas fa-users me-2"></i>All Second Bid Participants</h6>
                            <div class="consumer-table mb-3">
                                <table class="table table-hover mb-0 table-sm">
                                    <thead>
                                        <tr>
                                            <th>Consumer</th>
                                            <th>Location</th>
                                            <th>Demand</th>
                                            <th>Price</th>
                                            <th>Status</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        ${data.new_consumers.map(c => {
                                            const isWinner = data.selected_consumers.some(s => s.id === c.id);
                                            return `
                                                <tr class="${isWinner ? 'table-success' : ''}">
                                                    <td><strong>${c.id}</strong> <span class="badge bg-info">2nd Bid</span></td>
                                                    <td>${c.area}</td>
                                                    <td>${c.demand} kWh</td>
                                                    <td>₹${c.price}/kWh</td>
                                                    <td>
                                                        ${isWinner ? 
                                                            '<span class="badge bg-success">Winner</span>' : 
                                                            '<span class="badge bg-secondary">Not Selected</span>'
                                                        }
                                                    </td>
                                                </tr>
                                            `;
                                        }).join('')}
                                    </tbody>
                                </table>
                            </div>
                            
                            ${data.selected_consumers.length > 0 ? `
                                <h6><i class="fas fa-trophy me-2"></i>Selected Winners - Energy Allocation</h6>
                                <div class="consumer-table">
                                    <table class="table table-hover mb-0 table-sm">
                                        <thead class="table-success">
                                            <tr>
                                                <th>Consumer</th>
                                                <th>Location</th>
                                                <th>Allocated</th>
                                                <th>Price</th>
                                                <th>Revenue</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            ${data.selected_consumers.map(c => `
                                                <tr>
                                                    <td><strong>${c.id}</strong> <span class="badge bg-success">Winner</span></td>
                                                    <td>${c.area}</td>
                                                    <td>${c.allocated} kWh</td>
                                                    <td>₹${c.price}/kWh</td>
                                                    <td class="text-success">₹${(c.allocated * c.price).toFixed(2)}</td>
                                                </tr>
                                            `).join('')}
                                        </tbody>
                                    </table>
                                </div>
                            ` : `
                                <div class="alert alert-warning">
                                    <i class="fas fa-exclamation-triangle me-2"></i>
                                    No consumers were selected due to insufficient additional energy or low profit margins.
                                </div>
                            `}
                        </div>
                    `;
                    
                    showAlert('Second bidding round completed successfully!', 'success');
                } else {
                    showAlert('Failed to execute second bidding round', 'error');
                }
            } catch (error) {
                showAlert('Error: ' + error.message, 'error');
            }
        }
        
        // Auto-enable continuous forecasting after Step 4
        function enableContinuousForecasting() {
            if (currentStep >= 4) {
                document.getElementById('continuous-forecast-section').style.display = 'block';
                showAlert('Continuous weather monitoring is now available!', 'info');
            }
        }
    </script>
</body>
</html>
    '''

# Global session storage
session_data = {}

@app.route('/api/start', methods=['POST'])
def start_session():
    global session_data
    # Reset session data
    session_data = {
        'consumers': [],
        'available_energy': 0,
        'total_generation': 0,
        'household_consumption': 0
    }
    return jsonify({
        'success': True,
        'message': 'Trading session started successfully!'
    })

@app.route('/api/reset', methods=['POST'])
def reset_session():
    return jsonify({
        'success': True,
        'message': 'Session reset successfully!'
    })

@app.route('/api/step/<int:step>')
def run_step(step):
    # Simulate some processing time
    time.sleep(0.1)
    
    if step == 1:
        # Step 1: Morning Solar Forecasting (Real Weather API)
        try:
            # Get real weather data from OpenWeatherMap
            weather_data = asyncio.run(weather_api.get_current_weather())
            
            # Store forecast in session for later steps
            session_data['daily_forecast'] = weather_data['forecast']
            
            data = {
                'forecast': weather_data['forecast'],
                'temperature': weather_data['temperature'],
                'cloud_cover': weather_data['cloud_cover'],
                'confidence': weather_data['confidence'],
                'humidity': round(weather_data['humidity'], 1),
                'solar_irradiance': weather_data['solar_irradiance'],
                'weather_description': weather_data['weather_condition'],
                'conditions': weather_data['conditions']
            }
            
        except Exception as e:
            print(f"Weather API failed, using fallback: {e}")
            # Fallback to simulated data
            forecast = round(random.uniform(18.0, 24.0), 2)
            temperature = round(random.uniform(20, 30), 1)
            cloud_cover = round(random.uniform(10, 60), 0)
            confidence = round(random.uniform(70, 95), 1)
            
            session_data['daily_forecast'] = forecast
            
            data = {
                'forecast': forecast,
                'temperature': temperature,
                'cloud_cover': cloud_cover,
                'confidence': confidence,
                'humidity': round(random.uniform(40, 80), 1),
                'solar_irradiance': round(random.uniform(200, 800), 1),
                'weather_description': "simulated weather data",
                'conditions': "partly cloudy - good solar conditions (simulated)"
            }
        
    elif step == 2:
        # Step 2: Household Energy Deduction (Using Weather-based Forecast)
        # Use forecast from Step 1 if available, otherwise generate
        total_gen = session_data.get('daily_forecast', round(random.uniform(20.0, 25.0), 2))
        household = round(random.uniform(6.0, 8.0), 2)
        available = round(total_gen - household, 2)
        
        # Store in session for later steps
        session_data['total_generation'] = total_gen
        session_data['household_consumption'] = household
        session_data['available_energy'] = available
        
        data = {
            'total_generation': total_gen,
            'household_consumption': household,
            'available_for_sale': available
        }
        
    elif step == 3:
        # Step 3: Consumer Bidding Process with Location-Based Filtering
        
        # Fixed Producer Location: Koramangala, Bangalore
        producer_location = {
            'area': 'Koramangala',
            'coordinates': (12.9352, 77.6245),  # Koramangala coordinates
            'address': 'Koramangala, Bangalore'
        }
        
        # Define consumer areas with their coordinates and distances from producer
        consumer_areas = [
            {'area': 'BTM Layout', 'coordinates': (12.9165, 77.6101), 'distance': 1.2},
            {'area': 'HSR Layout', 'coordinates': (12.9116, 77.6473), 'distance': 1.8},
            {'area': 'Jayanagar', 'coordinates': (12.9279, 77.5937), 'distance': 2.1},
            {'area': 'JP Nagar', 'coordinates': (12.9077, 77.5955), 'distance': 2.4},
            {'area': 'Bannerghatta Road', 'coordinates': (12.9298, 77.6848), 'distance': 2.7},
            {'area': 'Bommanahalli', 'coordinates': (12.9067, 77.6162), 'distance': 2.9},
            {'area': 'Madiwala', 'coordinates': (12.9279, 77.6271), 'distance': 1.5},
            {'area': 'Ejipura', 'coordinates': (12.9445, 77.6156), 'distance': 1.1}
        ]
        
        # Filter areas within 3km range
        nearby_areas = [area for area in consumer_areas if area['distance'] <= 3.0]
        
        consumers = []
        total_demand = 0
        available_energy = session_data.get('available_energy', 15.0)
        
        # Generate dynamic consumers from nearby areas (within 3km)
        num_consumers = random.randint(6, 12)  # More dynamic range
        
        for i in range(num_consumers):
            # Randomly select area from nearby locations
            area_info = random.choice(nearby_areas)
            
            # Add some randomness to distance (±0.1km for micro-location variation)
            base_distance = area_info['distance']
            distance = round(base_distance + random.uniform(-0.1, 0.1), 1)
            distance = max(0.5, min(3.0, distance))  # Keep within bounds
            
            # Dynamic consumer characteristics
            demand = round(random.uniform(2.5, 15.0), 1)  # Wider demand range
            
            # Price varies based on urgency and location
            urgency_factor = random.uniform(0.8, 1.3)  # Some consumers pay more for urgency
            location_premium = 1.0 + (distance * 0.05)  # Slight premium for farther locations
            base_price = random.uniform(6.0, 11.0)
            price = round(base_price * urgency_factor * location_premium, 2)
            
            # Dynamic terrain based on actual distance and randomness
            terrain_chance = random.random()
            if distance < 1.5:
                terrain = 'Flat' if terrain_chance > 0.2 else 'Hilly'
            elif distance < 2.5:
                terrain = 'Flat' if terrain_chance > 0.4 else 'Hilly'
            else:
                terrain = 'Flat' if terrain_chance > 0.6 else 'Hilly'
            
            transmission_cost = distance * 3.0  # ₹3 per km regardless of terrain
            profit_per_kwh = price - 5.0 - transmission_cost  # Base price ₹5
            
            total_demand += demand
            
            # Generate dynamic consumer properties
            consumer_types = ['Residential', 'Small Business', 'Apartment', 'Office']
            consumer_type = random.choice(consumer_types)
            
            # Dynamic prepaid balance based on consumer type and demand
            if consumer_type == 'Small Business':
                prepaid_range = (800, 3000)
            elif consumer_type == 'Office':
                prepaid_range = (1200, 4000)
            elif consumer_type == 'Apartment':
                prepaid_range = (400, 1500)
            else:  # Residential
                prepaid_range = (200, 1200)
            
            prepaid = round(random.uniform(*prepaid_range), 2)
            
            # Add unique consumer ID with area prefix
            area_prefix = ''.join([c[0] for c in area_info['area'].split()])
            consumer_id = f'{area_prefix}{i+1}'
            
            consumer = {
                'id': consumer_id,
                'area': area_info['area'],
                'demand': demand,
                'price': price,
                'distance': distance,
                'terrain': terrain,
                'transmission_cost': transmission_cost,
                'profit_per_kwh': profit_per_kwh,
                'prepaid': prepaid,
                'consumer_type': consumer_type,
                'coordinates': area_info['coordinates'],
                'urgency_factor': urgency_factor,
                'location_premium': location_premium
            }
            consumers.append(consumer)
        
        # Store producer location and consumers in session
        session_data['producer_location'] = producer_location
        session_data['consumers'] = consumers
        
        data = {
            'producer_location': producer_location,
            'consumers': consumers,
            'total_demand': round(total_demand, 1),
            'available_supply': available_energy,
            'competition_ratio': f'{round(total_demand/max(available_energy, 0.1), 1)}:1' if available_energy > 0 else 'No Supply',
            'max_distance': '3.0 km',
            'nearby_areas_count': len(nearby_areas)
        }
        
    elif step == 4:
        # Step 4: Winner Selection - Use actual consumers from Step 3
        consumers = session_data.get('consumers', [])
        available_energy = session_data.get('available_energy', 15.0)
        
        if not consumers:
            # Fallback if no consumers stored
            consumers = [
                {'id': 'C1', 'area': 'Koramangala', 'demand': 8.2, 'price': 9.5, 'profit_per_kwh': 3.8, 'transmission_cost': 1.2},
                {'id': 'C2', 'area': 'Indiranagar', 'demand': 6.3, 'price': 8.9, 'profit_per_kwh': 2.2, 'transmission_cost': 1.8}
            ]
        
        # Sort consumers by profit per kWh (descending)
        sorted_consumers = sorted(consumers, key=lambda x: x['profit_per_kwh'], reverse=True)
        
        selected = []
        remaining_energy = available_energy
        total_revenue = 0
        total_transmission_cost = 0
        
        # REALISTIC COMMITMENT: Only commit to what can be delivered
        # Add 10% safety margin to account for forecast uncertainty
        safe_commitment_energy = available_energy * 0.9  # 90% of forecast to be safe
        
        for consumer in sorted_consumers:
            if remaining_energy <= 0 or len(selected) >= 2:
                break
                
            # Only select profitable consumers with sufficient prepaid balance
            if consumer['profit_per_kwh'] > 0 and consumer['prepaid'] >= (consumer['price'] * consumer['demand']):
                # Allocate energy but be conservative with commitments
                allocated = min(consumer['demand'], remaining_energy)
                
                selected_consumer = {
                    'id': consumer['id'],
                    'area': consumer['area'],
                    'allocated': round(allocated, 2),
                    'committed': round(allocated, 2),  # What producer commits to deliver
                    'price': consumer['price'],
                    'profit': round(consumer['profit_per_kwh'] * allocated, 2),
                    'transmission_cost': consumer['transmission_cost'],
                    'total_transmission_cost': round(consumer['transmission_cost'] * allocated, 2)
                }
                
                selected.append(selected_consumer)
                remaining_energy -= allocated
                total_revenue += allocated * consumer['price']
                total_transmission_cost += consumer['transmission_cost'] * allocated
        
        total_allocated = sum(c['allocated'] for c in selected)
        base_cost = total_allocated * 5.0  # Base production cost ₹5/kWh
        net_profit = total_revenue - total_transmission_cost - base_cost
        
        data = {
            'selected_consumers': selected,
            'total_allocated': round(total_allocated, 1),
            'total_revenue': round(total_revenue, 2),
            'total_transmission_cost': round(total_transmission_cost, 2),
            'net_profit': round(net_profit, 2)
        }
        
    elif step == 5:
        # Step 5: Energy Delivery & Monitoring
        forecasted = session_data.get('total_generation', 22.5)
        household = session_data.get('household_consumption', 7.0)
        
        # Simulate actual generation with realistic variance
        actual = round(forecasted * random.uniform(0.80, 1.20), 2)  # ±20% variance
        variation = round(((actual - forecasted) / forecasted) * 100, 1)
        
        # Calculate what's actually available after household consumption
        actual_available = round(max(0, actual - household), 2)
        
        # Get committed energy from selected consumers in Step 4
        selected_consumers = session_data.get('selected_consumers', [])
        total_committed = round(sum(c.get('committed', c.get('allocated', 0)) for c in selected_consumers), 2)
        
        # Calculate delivery shortfall (what producer failed to deliver)
        delivery_shortfall = round(max(0, total_committed - actual_available), 2)
        
        # Store shortfall for Step 6 penalty calculation
        session_data['delivery_shortfall'] = delivery_shortfall
        session_data['actual_generation'] = actual
        session_data['actual_available'] = actual_available
        session_data['total_committed'] = total_committed
        
        data = {
            'forecasted_generation': forecasted,
            'actual_generation': actual,
            'variation': variation,
            'household_consumption': household,
            'actual_available': actual_available,
            'delivery_shortfall': delivery_shortfall,
            'delivery_status': 'success' if delivery_shortfall == 0 else 'shortfall',
            'shortfall': delivery_shortfall,
            'selected_consumers': selected_consumers
        }
        
    elif step == 6:
        # Step 6: BESCOM Penalty Assessment with Fixed Rates
        
        # Fixed penalty rates per kWh
        PRODUCER_DELIVERY_PENALTY_RATE = 10.0  # ₹10 per kWh shortfall (PRODUCER penalty)
        CONSUMER_OVERUSE_PENALTY_RATE = 20.0   # ₹20 per kWh overuse (CONSUMER penalty)
        CONSUMER_UNDERUSE_PENALTY_RATE = 5.0   # ₹5 per kWh underuse (CONSUMER penalty)
        
        # Get data from previous steps (Step 5) - use exact same values
        delivery_shortfall_kwh = session_data.get('delivery_shortfall', 0)
        forecasted = session_data.get('total_generation', 20.0)
        actual_generation = session_data.get('actual_generation', forecasted)
        household = session_data.get('household_consumption', 7.0)
        total_committed = session_data.get('total_committed', 0)
        actual_available = session_data.get('actual_available', max(0, actual_generation - household))
        
        # Always use Step 5 data - no fallback generation to ensure consistency
        # If Step 5 hasn't been run, delivery_shortfall_kwh will be 0 (no penalty)
        
        # Ensure consistent rounding
        delivery_shortfall_kwh = round(delivery_shortfall_kwh, 2)
        actual_generation = round(actual_generation, 2)
        actual_available = round(actual_available, 2)
        total_committed = round(total_committed, 2)
        
        # Calculate PRODUCER penalty (only for delivery shortfall)
        producer_penalty = round(delivery_shortfall_kwh * PRODUCER_DELIVERY_PENALTY_RATE, 2)
        
        # Calculate transmission losses and costs (only charged if there's a shortfall)
        total_transmission_costs = 0
        total_transmission_losses_kwh = 0
        total_transmission_loss_cost = 0
        
        # Simulate CONSUMER usage deviations (separate from producer penalties)
        selected_consumers = session_data.get('selected_consumers', [])
        consumer_penalties = []
        total_consumer_penalties = 0
        
        # If no selected consumers in session, create sample data
        if not selected_consumers:
            selected_consumers = [
                {'id': 'C1', 'allocated': 8.5, 'area': 'Koramangala', 'distance': 1.2, 'transmission_cost': 3.6},
                {'id': 'C2', 'allocated': 6.2, 'area': 'Indiranagar', 'distance': 1.8, 'transmission_cost': 5.4}
            ]
        
        for consumer in selected_consumers:
            allocated = consumer.get('allocated', 5.0)
            transmission_cost_per_kwh = consumer.get('transmission_cost', 3.0)
            distance = consumer.get('distance', random.uniform(0.5, 3.0))
            
            # Calculate transmission losses (2-5% based on distance)
            transmission_loss_rate = min(0.05, 0.02 + (distance * 0.01))  # 2% base + 1% per km
            transmission_loss_kwh = round(allocated * transmission_loss_rate, 3)
            transmission_loss_cost = round(transmission_loss_kwh * 5.0, 2)  # ₹5/kWh for lost energy
            
            # Add to total transmission costs and losses (paid by producer)
            total_transmission_costs += round(allocated * transmission_cost_per_kwh, 2)
            total_transmission_losses_kwh += transmission_loss_kwh
            total_transmission_loss_cost += transmission_loss_cost
            
            # Simulate actual usage (85% to 115% of allocated)
            actual_usage = round(allocated * random.uniform(0.85, 1.15), 2)
            
            if actual_usage > allocated:
                # Consumer overuse - CONSUMER gets base penalty, PRODUCER pays transmission
                overuse_kwh = round(actual_usage - allocated, 2)
                base_penalty = round(overuse_kwh * CONSUMER_OVERUSE_PENALTY_RATE, 2)
                additional_transmission = round(overuse_kwh * transmission_cost_per_kwh, 2)
                
                # Consumer pays only the base penalty
                total_consumer_penalties += base_penalty
                # Producer pays the transmission cost only if there's a delivery shortfall
                if delivery_shortfall_kwh > 0:
                    producer_penalty += additional_transmission
                
                consumer_penalties.append({
                    'type': f'{consumer["id"]} Overuse',
                    'amount': base_penalty,
                    'base_penalty': base_penalty,
                    'transmission_cost': additional_transmission,
                    'transmission_loss': transmission_loss_kwh,
                    'overuse_kwh': overuse_kwh,
                    'reason': f'{consumer["id"]} used {overuse_kwh} kWh excess (actual: {actual_usage} kWh vs allocated: {allocated} kWh). Transmission cost (₹{additional_transmission:.2f}) + loss ({transmission_loss_kwh} kWh) charged to producer.',
                    'rate': f'₹{CONSUMER_OVERUSE_PENALTY_RATE}/kWh',
                    'calculation': f'{overuse_kwh} kWh × ₹{CONSUMER_OVERUSE_PENALTY_RATE} = ₹{base_penalty:.2f} (Consumer) + ₹{additional_transmission:.2f} transmission (Producer)'
                })
                
            elif actual_usage < allocated * 0.9:  # Significant underuse (less than 90%)
                # Consumer underuse - CONSUMER gets base penalty, PRODUCER pays wasted transmission
                underuse_kwh = round(allocated - actual_usage, 2)
                base_penalty = round(underuse_kwh * CONSUMER_UNDERUSE_PENALTY_RATE, 2)
                wasted_transmission = round(underuse_kwh * transmission_cost_per_kwh, 2)
                
                # Consumer pays only the base penalty
                total_consumer_penalties += base_penalty
                # Producer pays the wasted transmission cost only if there's a delivery shortfall
                if delivery_shortfall_kwh > 0:
                    producer_penalty += wasted_transmission
                
                consumer_penalties.append({
                    'type': f'{consumer["id"]} Underuse',
                    'amount': base_penalty,
                    'base_penalty': base_penalty,
                    'transmission_cost': wasted_transmission,
                    'transmission_loss': transmission_loss_kwh,
                    'underuse_kwh': underuse_kwh,
                    'reason': f'{consumer["id"]} wasted {underuse_kwh} kWh capacity (actual: {actual_usage} kWh vs allocated: {allocated} kWh). Wasted transmission cost (₹{wasted_transmission:.2f}) + loss ({transmission_loss_kwh} kWh) charged to producer.',
                    'rate': f'₹{CONSUMER_UNDERUSE_PENALTY_RATE}/kWh',
                    'calculation': f'{underuse_kwh} kWh × ₹{CONSUMER_UNDERUSE_PENALTY_RATE} = ₹{base_penalty:.2f} (Consumer) + ₹{wasted_transmission:.2f} transmission (Producer)'
                })
            else:
                # Normal usage - still has transmission costs and losses (paid by producer)
                consumer_penalties.append({
                    'type': f'{consumer["id"]} Normal Usage',
                    'amount': 0,
                    'base_penalty': 0,
                    'transmission_cost': round(allocated * transmission_cost_per_kwh, 2),
                    'transmission_loss': transmission_loss_kwh,
                    'reason': f'{consumer["id"]} used energy normally (actual: {actual_usage} kWh vs allocated: {allocated} kWh). Transmission cost and losses charged to producer.',
                    'rate': 'No penalty',
                    'calculation': f'No consumer penalty. Producer pays ₹{round(allocated * transmission_cost_per_kwh, 2):.2f} transmission + ₹{transmission_loss_cost:.2f} loss costs.'
                })
        
        # Add transmission costs and losses to producer penalty ONLY if there's a delivery shortfall
        if delivery_shortfall_kwh > 0:
            producer_penalty += total_transmission_costs + total_transmission_loss_cost
        
        # Create penalty breakdown with proper separation
        penalty_breakdown = []
        
        # Producer penalty breakdown (delivery shortfall + transmission costs + transmission losses)
        delivery_penalty_amount = round(delivery_shortfall_kwh * PRODUCER_DELIVERY_PENALTY_RATE, 2)
        
        if delivery_penalty_amount > 0:
            penalty_breakdown.append({
                'type': f'Energy Shortfall ({delivery_shortfall_kwh} kWh)',
                'amount': delivery_penalty_amount,
                'penalty_for': 'Producer',
                'shortfall_kwh': delivery_shortfall_kwh,
                'reason': f'Unable to deliver {delivery_shortfall_kwh} kWh to consumers due to insufficient generation',
                'rate': f'₹{PRODUCER_DELIVERY_PENALTY_RATE}/kWh',
                'calculation': f'{delivery_shortfall_kwh} kWh × ₹{PRODUCER_DELIVERY_PENALTY_RATE} = ₹{delivery_penalty_amount:.2f}'
            })
        
        if total_transmission_costs > 0 and delivery_shortfall_kwh > 0:
            penalty_breakdown.append({
                'type': 'Producer Transmission Costs',
                'amount': total_transmission_costs,
                'penalty_for': 'Producer',
                'reason': f'Transmission infrastructure costs due to delivery shortfall',
                'rate': 'Variable by distance',
                'calculation': f'Total transmission costs = ₹{total_transmission_costs:.2f}'
            })
        
        if total_transmission_loss_cost > 0 and delivery_shortfall_kwh > 0:
            penalty_breakdown.append({
                'type': 'Producer Transmission Losses',
                'amount': total_transmission_loss_cost,
                'penalty_for': 'Producer',
                'transmission_loss_kwh': total_transmission_losses_kwh,
                'reason': f'Energy losses during transmission ({total_transmission_losses_kwh:.3f} kWh lost)',
                'rate': '₹5/kWh for lost energy',
                'calculation': f'{total_transmission_losses_kwh:.3f} kWh × ₹5 = ₹{total_transmission_loss_cost:.2f}'
            })
        
        # Consumer penalties (separate from producer)
        penalty_breakdown.extend([{
            **penalty,
            'penalty_for': 'Consumer'
        } for penalty in consumer_penalties])
        
        data = {
            'producer_penalty': round(producer_penalty, 2),
            'consumer_penalties': round(total_consumer_penalties, 2),
            'total_penalties': round(producer_penalty + total_consumer_penalties, 2),
            'penalty_breakdown': penalty_breakdown,
            'penalty_rates': {
                'producer_delivery': PRODUCER_DELIVERY_PENALTY_RATE,
                'consumer_overuse': CONSUMER_OVERUSE_PENALTY_RATE,
                'consumer_underuse': CONSUMER_UNDERUSE_PENALTY_RATE
            },
            'transmission_costs': round(total_transmission_costs, 2),
            'transmission_losses_kwh': round(total_transmission_losses_kwh, 3),
            'transmission_loss_cost': round(total_transmission_loss_cost, 2),
            'delivery_shortfall_kwh': delivery_shortfall_kwh,
            'forecasted_generation': forecasted,
            'actual_generation': round(actual_generation, 2),
            'actual_available': round(actual_available, 2)
        }
    
    return jsonify({
        'success': True,
        'step': step,
        'data': data
    })

@app.route('/api/continuous_forecast')
def continuous_forecast():
    """Check for updated weather forecast and determine if second bidding is needed"""
    try:
        # Get current forecast from session
        original_forecast = session_data.get('daily_forecast', 20.0)
        
        # Get updated weather forecast
        updated_weather = asyncio.run(weather_api.get_current_weather())
        base_updated_forecast = updated_weather['forecast']
        
        # For demonstration purposes, simulate improved conditions
        # In real scenario, this would be actual weather changes
        improvement_factor = random.uniform(1.15, 1.30)  # 15% to 30% improvement for demo
        updated_forecast = original_forecast * improvement_factor
        
        # Calculate improvement percentage
        improvement = ((updated_forecast - original_forecast) / original_forecast) * 100
        
        # Determine if second bidding is recommended (>15% improvement)
        recommend_second_bid = improvement > 15.0
        
        # Calculate potential additional energy available (after household consumption)
        household = session_data.get('household_consumption', 7.0)
        original_available = max(0, original_forecast - household)
        updated_available = max(0, updated_forecast - household)
        additional_available = max(0, updated_available - original_available)
        
        data = {
            'original_forecast': round(original_forecast, 2),
            'updated_forecast': round(updated_forecast, 2),
            'improvement_percentage': round(improvement, 1),
            'additional_available': round(additional_available, 2),
            'recommend_second_bid': recommend_second_bid,
            'weather_conditions': updated_weather['conditions'],
            'confidence': updated_weather['confidence'],
            'cloud_cover': updated_weather['cloud_cover'],
            'temperature': updated_weather['temperature']
        }
        
        return jsonify({
            'success': True,
            'data': data
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'data': {
                'original_forecast': session_data.get('daily_forecast', 20.0),
                'updated_forecast': session_data.get('daily_forecast', 20.0),
                'improvement_percentage': 0,
                'additional_available': 0,
                'recommend_second_bid': False,
                'weather_conditions': 'Unable to fetch updated weather',
                'confidence': 70,
                'cloud_cover': 50,
                'temperature': 25
            }
        })

@app.route('/api/second_bid')
def second_bid():
    """Execute second bidding round with updated forecast"""
    # Get updated forecast
    forecast_response = continuous_forecast()
    forecast_data = forecast_response.get_json()
    
    if not forecast_data['success']:
        return jsonify({'success': False, 'error': 'Failed to get updated forecast'})
    
    updated_forecast = forecast_data['data']['updated_forecast']
    additional_available = forecast_data['data']['additional_available']
    
    # Update session with new forecast
    session_data['daily_forecast'] = updated_forecast
    session_data['second_bid_executed'] = True
    
    # Generate new consumer bids for additional energy
    areas = ["BTM Layout", "HSR Layout", "Jayanagar", "JP Nagar", "Bannerghatta Road", 
             "Bommanahalli", "Madiwala", "Ejipura"]
    
    new_consumers = []
    total_new_demand = 0
    
    # Generate 3-6 new consumers for second bid
    for i in range(random.randint(3, 6)):
        area = random.choice(areas)
        demand = round(random.uniform(2.0, 8.0), 1)  # Smaller demands for second bid
        price = round(random.uniform(7.0, 14.0), 2)  # Higher prices for urgent second bid
        distance = round(random.uniform(0.5, 3.0), 1)
        transmission_cost = distance * 3.0
        profit_per_kwh = price - 5.0 - transmission_cost
        
        consumer_types = ['Residential', 'Small Business', 'Apartment', 'Office']
        consumer_type = random.choice(consumer_types)
        
        total_new_demand += demand
        
        consumer = {
            'id': f'S{i+1}',  # S for Second bid
            'area': area,
            'demand': demand,
            'price': price,
            'distance': distance,
            'transmission_cost': transmission_cost,
            'profit_per_kwh': profit_per_kwh,
            'consumer_type': consumer_type,
            'prepaid': round(random.uniform(500, 2500), 2),
            'bid_round': 'Second'
        }
        new_consumers.append(consumer)
    
    # Select winners from second bid based on available additional energy
    selected_second_bid = []
    remaining_energy = additional_available
    
    # Sort by profit per kWh (descending)
    sorted_consumers = sorted(new_consumers, key=lambda x: x['profit_per_kwh'], reverse=True)
    
    for consumer in sorted_consumers:
        if remaining_energy <= 0:
            break
        
        allocated = min(consumer['demand'], remaining_energy)
        if allocated > 0.1:  # Minimum allocation threshold
            selected_consumer = {
                **consumer,
                'allocated': round(allocated, 2),
                'committed': round(allocated, 2)
            }
            selected_second_bid.append(selected_consumer)
            remaining_energy -= allocated
    
    # Store second bid results
    session_data['second_bid_consumers'] = new_consumers
    session_data['selected_second_bid'] = selected_second_bid
    
    total_allocated = sum(c['allocated'] for c in selected_second_bid)
    total_revenue = sum(c['allocated'] * c['price'] for c in selected_second_bid)
    
    data = {
        'updated_forecast': updated_forecast,
        'additional_available': additional_available,
        'new_consumers': new_consumers,
        'selected_consumers': selected_second_bid,
        'total_new_demand': round(total_new_demand, 1),
        'total_allocated': round(total_allocated, 2),
        'total_revenue': round(total_revenue, 2),
        'improvement_utilized': round((total_allocated / additional_available) * 100, 1) if additional_available > 0 else 0
    }
    
    return jsonify({
        'success': True,
        'data': data
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8080)