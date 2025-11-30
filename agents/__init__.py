"""
Agents package for the Bookstore Management System
Contains agent implementations for multi-agent simulation using Mesa framework
"""

from .agents import (
    # Agent classes
    BookAgent, CustomerAgent, EmployeeAgent,
    
    # Enums and data structures
    AgentType, CustomerBehavior, EmployeeRole,
    PurchaseRecord, RestockRecord,
    
    # Utility functions
    create_sample_agents, integrate_with_ontology, setup_message_bus_communication
)

__all__ = [
    # Main agent classes
    'BookAgent', 'CustomerAgent', 'EmployeeAgent',
    
    # Enumerations
    'AgentType', 'CustomerBehavior', 'EmployeeRole',
    
    # Data structures
    'PurchaseRecord', 'RestockRecord',
    
    # Utilities
    'create_sample_agents', 'integrate_with_ontology', 'setup_message_bus_communication'
]