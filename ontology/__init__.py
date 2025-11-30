"""
Ontology package for the Bookstore Management System
Provides ontology definitions and utilities for semantic modeling
"""

from .ontology import (
    onto,
    Book, Customer, Employee, Inventory, Order, Publisher,
    get_ontology, initialize_ontology, initialize_ontology_debug, 
    load_ontology, save_ontology,
    test_ontology, create_sample_data
)

__all__ = [
    'onto',
    'Book', 'Customer', 'Employee', 'Inventory', 'Order', 'Publisher',
    'get_ontology', 'initialize_ontology', 'initialize_ontology_debug',
    'load_ontology', 'save_ontology',
    'test_ontology', 'create_sample_data'
]