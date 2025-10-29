P2P Solar Energy Trading (Modular)

Quick start:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python -m pip install --upgrade crewai langgraph  # optional, for real integrations
python main.py
```

Structure:

- p2p/models.py: Location, Consumer, Producer
- p2p/pricing.py: BESCOMPricingAgent
- p2p/penalties.py: PenaltyAgent, BESCOMVerifier
- p2p/optimizer.py: LogicOptimizer (distance, grid loss)
- p2p/agents.py: SupplyAgent, AuctionAgent
- p2p/workflow.py: CrewAI and LangGraph scaffolding
- p2p/runner.py: SystemRunner orchestration
- main.py: entry point

Notes:

- CrewAI and LangGraph are optional; imports are safely ignored if not installed.
- State display updates every 5 seconds. A rebid triggers when forecast increases by ≥2 kWh.


