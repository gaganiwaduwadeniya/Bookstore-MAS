"""
Simulation Framework for Bookstore Multi-Agent System

This package provides comprehensive simulation capabilities including:
- Mesa-based simulation models
- Configuration management
- Performance metrics tracking
- Data collection and analysis
"""

from .simulation import (
    BookstoreModel,
    SimulationConfig,
    SimulationMetrics,
    create_simulation,
    run_demo_simulation
)

__all__ = [
    'BookstoreModel',
    'SimulationConfig', 
    'SimulationMetrics',
    'create_simulation',
    'run_demo_simulation'
]

__version__ = '1.0.0'