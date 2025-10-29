from flask import Flask, render_template, jsonify, request
import json
import random
import datetime

app = Flask(__name__)

# Global variable to store the current trading session
current_session = None

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/api/start_trading', methods=['POST'])
def start_trading():
    """Start a new P2P trading session"""
    global current_session
    
    try:
        # Initialize new trading session with simple data structure
        current_session = {
            'step': 0,
            'data': {},
            'daily_forecast': 0,
            'household_consumption': 0,
            'available_for_sale': 0,
            'consumer_bids': [],
            'selected_consumers': []
        }
        
        return jsonify({
            'success': True,
            'message': 'Trading session started successfully',
            'session_id': id(current_session)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/execute_step/<int:step>')
def execute_step(step):
    """Execute a specific step in the trading workflow"""
    global current_session
    
    if not current_session:
        return jsonify({'success': False, 'error': 'No active trading session'})
    
    try:
        if step == 1:
            # Step 1: Morning Solar Forecasting (Fast version)
            current_session['daily_forecast'] = random.uniform(18.0, 24.0)
            temperature = random.uniform(18, 32)
            cloud_cover = random.uniform(10, 70)
            
            if cloud_cover < 20:
                conditions = "clear sky - excellent solar conditions"
                confidence = random.uniform(85, 95)
            elif cloud_cover < 50:
                conditions = "partly cloudy - good solar conditions"
                confidence = random.uniform(75, 85)
            else:
                conditions = "cloudy - reduced solar conditions"
                confidence = random.uniform(60, 75)
            
            data = {
                'forecast': current_session['daily_forecast'],
                'weather_conditions': conditions,
                'temperature': temperature,
                'cloud_cover': cloud_cover,
                'confidence': confidence
            }
            
        elif step == 2:
            # Step 2: Household Energy Deduction (Fast version)
            current_session['household_consumption'] = random.uniform(6.0, 8.0)
            current_session['available_for_sale'] = max(0, current_session['daily_forecast'] - current_session['household_consumption'])
            
            data = {
                'total_generation': current_session['daily_forecast'],
                'household_consumption': current_session['household_consumption'],
                'available_for_sale': current_session['available_for_sale']
            }
            
        elif step == 3:
            # Step 3: Consumer Bidding Process (Fast version)
            current_session['consumer_bids'] = []
            areas = ["Koramangala", "Indiranagar", "Whitefield", "Jayanagar", "Malleshwaram", 
                    "HSR Layout", "BTM Layout", "Electronic City", "Marathahalli", "Banashankari"]
            
            num_consumers = random.randint(5, 8)
            for i in range(num_consumers):
                consumer_id = f"C{i+1}"
                demand = random.uniform(3.0, 12.0)
                max_price = random.uniform(5.0, 12.0)
                distance = random.uniform(0.2, 3.0)
                area_name = random.choice(areas)
                terrain = "Flat" if distance < 2.0 else "Hilly"
                prepaid = random.uniform(300, 2000)
                
                transmission_cost_per_kwh = distance * (1.2 if terrain == "Flat" else 1.8)
                profit_per_kwh = max_price - 5.0 - transmission_cost_per_kwh
                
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
                    'total_profit': profit_per_kwh * min(demand, current_session['available_for_sale'])
                }
                current_session['consumer_bids'].append(bid)
            
            data = {
                'consumer_bids': current_session['consumer_bids'],
                'total_demand': sum(bid['demand'] for bid in current_session['consumer_bids']),
                'available_supply': current_session['available_for_sale']
            }
            
        elif step == 4:
            # Step 4: Winner Selection (Fast version)
            # Sort by profit per kWh (descending)
            sorted_bids = sorted(current_session['consumer_bids'], key=lambda x: x['profit_per_kwh'], reverse=True)
            
            current_session['selected_consumers'] = []
            remaining_energy = current_session['available_for_sale']
            
            for bid in sorted_bids:
                if remaining_energy <= 0 or len(current_session['selected_consumers']) >= 2:
                    break
                
                if bid['profit_per_kwh'] <= 0:
                    continue
                
                if bid['prepaid'] < (bid['max_price'] * bid['demand']):
                    continue
                
                # Allocate energy
                allocated_energy = min(bid['demand'], remaining_energy)
                bid['allocated_energy'] = allocated_energy
                remaining_energy -= allocated_energy
                
                current_session['selected_consumers'].append(bid)
            
            data = {
                'selected_consumers': current_session['selected_consumers'],
                'total_allocated': sum(c['allocated_energy'] for c in current_session['selected_consumers']),
                'total_revenue': sum(c['allocated_energy'] * c['max_price'] for c in current_session['selected_consumers']),
                'total_transmission_cost': sum(c['allocated_energy'] * c['transmission_cost'] for c in current_session['selected_consumers'])
            }
            
        elif step == 5:
            # Step 5: Energy Delivery & Monitoring (Fast version)
            variation = random.uniform(-0.15, 0.10)  # -15% to +10% variation
            actual_generation = current_session['daily_forecast'] * (1 + variation)
            actual_available = max(0, actual_generation - current_session['household_consumption'])
            
            total_committed = sum(c['allocated_energy'] for c in current_session['selected_consumers'])
            delivery_shortfall = max(0, total_committed - actual_available)
            
            data = {
                'forecasted_generation': current_session['daily_forecast'],
                'actual_generation': actual_generation,
                'variation': variation * 100,
                'delivery_status': 'success' if delivery_shortfall == 0 else 'shortfall',
                'shortfall': delivery_shortfall
            }
            
            current_session['delivery_shortfall'] = delivery_shortfall
            
        elif step == 6:
            # Step 6: BESCOM Penalty Assessment (Fast version)
            delivery_penalty = current_session.get('delivery_shortfall', 0) * 15.0
            
            # Simulate consumer usage deviations
            consumer_deviation_penalty = 0
            for consumer in current_session['selected_consumers']:
                actual_usage = consumer['allocated_energy'] * random.uniform(0.85, 1.15)
                allocated = consumer['allocated_energy']
                
                if actual_usage > allocated:
                    overuse = actual_usage - allocated
                    penalty = overuse * 20.0
                    additional_transmission = overuse * consumer['transmission_cost']
                    consumer_deviation_penalty += penalty + additional_transmission
                elif actual_usage < allocated * 0.9:
                    underuse = allocated - actual_usage
                    penalty = underuse * 5.0
                    wasted_transmission = underuse * consumer['transmission_cost']
                    consumer_deviation_penalty += penalty + wasted_transmission
            
            total_penalties = delivery_penalty + consumer_deviation_penalty
            
            data = {
                'total_penalties': total_penalties,
                'delivery_penalty': delivery_penalty,
                'consumer_deviation_penalty': consumer_deviation_penalty
            }
        
        current_session['data'][f'step_{step}'] = data
        current_session['step'] = step
        
        return jsonify({
            'success': True,
            'step': step,
            'data': data
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/get_session_data')
def get_session_data():
    """Get all data from current trading session"""
    global current_session
    
    if not current_session:
        return jsonify({'success': False, 'error': 'No active trading session'})
    
    return jsonify({
        'success': True,
        'current_step': current_session['step'],
        'data': current_session['data']
    })

@app.route('/api/reset_session', methods=['POST'])
def reset_session():
    """Reset the current trading session"""
    global current_session
    current_session = None
    
    return jsonify({
        'success': True,
        'message': 'Session reset successfully'
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)