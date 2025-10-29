#!/usr/bin/env python3
"""
Test script for AI integration in P2P Solar Energy Trading System.
This script tests the basic functionality without requiring external dependencies.
"""

import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all modules can be imported."""
    print("🧪 Testing imports...")
    
    try:
        # Test basic model imports
        from p2p.models import Producer, Consumer, Location
        print("✅ Core models imported successfully")
        
        # Test orchestrator imports
        from p2p.orchestrator import AgentOrchestrator, OrchestratorConfig, TradingContext
        print("✅ Orchestrator components imported successfully")
        
        # Test interfaces
        from p2p.interfaces import Agent, MessageBus, EventSystem
        print("✅ Interface components imported successfully")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False

def test_orchestrator_config():
    """Test orchestrator configuration."""
    print("\n🧪 Testing orchestrator configuration...")
    
    try:
        from p2p.orchestrator import OrchestratorConfig
        
        # Test valid configuration
        config = OrchestratorConfig(
            max_agents=5,
            message_timeout=30.0,
            checkpoint_interval=5,
            enable_logging=True,
            log_level="INFO"
        )
        
        errors = config.validate()
        if not errors:
            print("✅ Valid orchestrator configuration created")
        else:
            print(f"❌ Configuration validation failed: {errors}")
            return False
        
        # Test invalid configuration
        invalid_config = OrchestratorConfig(
            max_agents=-1,  # Invalid
            message_timeout=0,  # Invalid
            log_level="INVALID"  # Invalid
        )
        
        errors = invalid_config.validate()
        if errors:
            print("✅ Invalid configuration properly detected")
        else:
            print("❌ Invalid configuration not detected")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Orchestrator config test failed: {e}")
        return False

def test_trading_context():
    """Test trading context creation."""
    print("\n🧪 Testing trading context...")
    
    try:
        from p2p.models import Producer, Consumer, Location
        from p2p.orchestrator import TradingContext
        
        # Create test data
        producer = Producer(
            producer_id="P1",
            forecast_solar_generation_kwh=20.0,
            base_price_per_kwh=5.0,
            location=Location(12.9716, 77.5946, "Bengaluru")
        )
        producer.define_producer_need(4.0)
        
        consumers = [
            Consumer(
                consumer_id="C1",
                demand_kwh=6.0,
                max_price_per_kwh=8.0,
                location=Location(12.9352, 77.6245, "Koramangala"),
                prepaid_amount_rs=1000.0
            )
        ]
        
        # Create trading context
        context = TradingContext(
            producer=producer,
            consumers=consumers,
            market_conditions={"test": True},
            agent_recommendations={"test_recommendation": "value"}
        )
        
        print("✅ Trading context created successfully")
        print(f"   Producer: {context.producer.producer_id}")
        print(f"   Consumers: {len(context.consumers)}")
        print(f"   Available for sale: {context.producer.available_for_sale_kwh} kWh")
        
        return True
        
    except Exception as e:
        print(f"❌ Trading context test failed: {e}")
        return False

def test_ai_orchestrator():
    """Test AI orchestrator initialization."""
    print("\n🧪 Testing AI orchestrator...")
    
    try:
        from p2p.orchestrator import AgentOrchestrator, OrchestratorConfig
        
        # Create configuration
        config = OrchestratorConfig(
            max_agents=3,
            message_timeout=10.0,
            enable_logging=False  # Disable logging for test
        )
        
        # Create orchestrator
        orchestrator = AgentOrchestrator(config)
        
        print("✅ AI orchestrator created successfully")
        print(f"   Max agents: {config.max_agents}")
        print(f"   Message timeout: {config.message_timeout}s")
        
        # Test agent metrics
        metrics = orchestrator.get_agent_metrics()
        print(f"   Initial metrics: {metrics}")
        
        return True
        
    except Exception as e:
        print(f"❌ AI orchestrator test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("🚀 Starting AI Integration Tests")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_orchestrator_config,
        test_trading_context,
        test_ai_orchestrator
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        else:
            break  # Stop on first failure
    
    print("\n" + "=" * 50)
    print(f"🏁 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! AI integration is working correctly.")
        return 0
    else:
        print("❌ Some tests failed. Please check the implementation.")
        return 1

if __name__ == "__main__":
    sys.exit(main())