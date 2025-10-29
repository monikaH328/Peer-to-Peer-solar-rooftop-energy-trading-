#!/usr/bin/env python3
"""
Test script to demonstrate the Guardrails integration functionality.

This script shows how to use the Guardrails system with energy trading validators
and audit functionality.
"""

from datetime import datetime
from p2p.config import GuardrailsConfig
from p2p.guardrails_system import GuardrailsSystem
from p2p.interfaces import AgentDecision, AgentRecommendation


def test_guardrails_system():
    """Test the Guardrails system with energy trading validators."""
    print("Testing Guardrails System Integration")
    print("=" * 50)
    
    # Create Guardrails configuration
    config = GuardrailsConfig(
        enabled=True,
        validation_mode="strict",
        on_failure_action="warn",
        logging_enabled=True,
        audit_trail_enabled=True,
        metrics_collection=True
    )
    
    # Initialize Guardrails system
    guardrails = GuardrailsSystem(config)
    
    print(f"Initialized Guardrails system with {len(guardrails.get_validator_list())} validators:")
    for validator_name in guardrails.get_validator_list():
        print(f"  - {validator_name}")
    
    print("\n" + "=" * 50)
    
    # Test 1: Valid agent decision
    print("Test 1: Validating a valid agent decision")
    valid_decision = AgentDecision(
        agent_id="trading_agent_1",
        decision_type="energy_allocation",
        decision_data={
            "price_per_kwh": 5.0,
            "energy_kwh": 10.0,
            "allocations": [
                {"consumer_id": "consumer_1", "energy_kwh": 5.0, "distance_km": 2.0},
                {"consumer_id": "consumer_2", "energy_kwh": 5.0, "distance_km": 3.0}
            ]
        },
        confidence=0.85,
        reasoning="Optimal allocation based on distance and demand",
        timestamp=datetime.now()
    )
    
    report1 = guardrails.validate_agent_decision(valid_decision)
    print(f"Validation result: {report1.result.value}")
    print(f"Errors: {len(report1.errors)}")
    print(f"Warnings: {len(report1.warnings)}")
    print(f"Execution time: {report1.execution_time_ms:.2f}ms")
    
    print("\n" + "-" * 30)
    
    # Test 2: Invalid agent decision (price too high)
    print("Test 2: Validating an invalid agent decision (price too high)")
    invalid_decision = AgentDecision(
        agent_id="trading_agent_1",
        decision_type="energy_allocation",
        decision_data={
            "price_per_kwh": 100.0,  # Too high!
            "energy_kwh": 10.0,
            "allocations": [
                {"consumer_id": "consumer_1", "energy_kwh": 15.0, "distance_km": 2.0}  # Over-allocation!
            ]
        },
        confidence=0.85,
        reasoning="High price allocation",
        timestamp=datetime.now()
    )
    
    report2 = guardrails.validate_agent_decision(invalid_decision)
    print(f"Validation result: {report2.result.value}")
    print(f"Errors: {len(report2.errors)}")
    print(f"Warnings: {len(report2.warnings)}")
    
    if report2.errors:
        print("Validation errors:")
        for error in report2.errors:
            print(f"  - {error.error_code}: {error.message}")
    
    print("\n" + "-" * 30)
    
    # Test 3: Agent recommendation validation
    print("Test 3: Validating an agent recommendation")
    recommendation = AgentRecommendation(
        agent_id="pricing_agent_1",
        recommendation_type="dynamic_pricing",
        recommendation={
            "base_price_per_kwh": 4.5,
            "peak_price_per_kwh": 6.0,
            "off_peak_price_per_kwh": 3.0
        },
        priority=1,
        confidence=0.92,
        supporting_data={"market_analysis": "favorable_conditions"},
        timestamp=datetime.now()
    )
    
    report3 = guardrails.validate_agent_recommendation(recommendation)
    print(f"Validation result: {report3.result.value}")
    print(f"Errors: {len(report3.errors)}")
    print(f"Warnings: {len(report3.warnings)}")
    
    print("\n" + "=" * 50)
    
    # Display metrics
    print("Validation Metrics:")
    metrics = guardrails.get_metrics()
    if "summary" in metrics:
        summary = metrics["summary"]
        print(f"Total validations: {summary['total_validations']}")
        print(f"Success rate: {summary['success_rate']:.2%}")
        print(f"Failed validations: {summary['failed_validations']}")
    
    # Display dashboard data
    print("\nDashboard Data:")
    dashboard_data = guardrails.get_dashboard_data()
    if "real_time_stats" in dashboard_data:
        stats = dashboard_data["real_time_stats"]
        print(f"Recent validations: {stats.get('recent_validations', 0)}")
        print(f"Recent success rate: {stats.get('recent_success_rate', 0):.2%}")
    
    print("\n" + "=" * 50)
    print("Guardrails integration test completed successfully!")


if __name__ == "__main__":
    test_guardrails_system()