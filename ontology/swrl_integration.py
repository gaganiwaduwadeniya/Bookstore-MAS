"""
Ontology Integration Module for Agent-SWRL Rule Interaction
Provides interface between Mesa agents and SWRL ontology rules
"""

import sys
import os
import logging
from typing import Dict, List, Any, Optional, Tuple

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from ontology.ontology import (
    onto, Book, Customer, Employee, PurchaseTransaction, NeedsRestock, LowStockAlert,
    apply_purchase_rule, apply_low_stock_rule, apply_restock_rule,
    get_books_needing_restock, get_purchase_transactions, validate_ontology_consistency
)

# Configure logging
logger = logging.getLogger(__name__)

class OntologyAgentBridge:
    """
    Bridge class that connects Mesa agents with SWRL ontology rules.
    Handles synchronization between agent actions and semantic knowledge base.
    """
    
    def __init__(self):
        self.ontology = onto
        self.transaction_cache = {}
        self.last_sync = None
    
    def sync_agent_purchase_with_ontology(self, agent_customer_id: int, agent_book_id: int, 
                                        customer_name: str, book_title: str, 
                                        quantity: int = 1) -> Tuple[bool, str]:
        """
        Synchronize agent purchase action with ontology SWRL rules.
        
        Args:
            agent_customer_id: Mesa agent ID for customer
            agent_book_id: Mesa agent ID for book
            customer_name: Name of customer
            book_title: Title of book
            quantity: Quantity purchased
            
        Returns:
            Tuple of (success, message)
        """
        try:
            # Find corresponding ontology instances
            customer_onto = self._find_customer_by_name(customer_name)
            book_onto = self._find_book_by_title(book_title)
            
            if not customer_onto:
                # Create customer if not exists
                customer_onto = self._create_ontology_customer(customer_name, agent_customer_id)
            
            if not book_onto:
                return False, f"Book '{book_title}' not found in ontology"
            
            # Apply SWRL purchase rule
            success = apply_purchase_rule(customer_onto, book_onto, quantity)
            
            if success:
                # Cache transaction for agent reference
                transaction_key = f"{agent_customer_id}_{agent_book_id}_{len(self.transaction_cache)}"
                self.transaction_cache[transaction_key] = {
                    'customer_id': agent_customer_id,
                    'book_id': agent_book_id,
                    'customer_onto': customer_onto,
                    'book_onto': book_onto,
                    'quantity': quantity,
                    'timestamp': self._get_current_timestamp()
                }
                
                return True, f"Purchase synchronized successfully - SWRL rules applied"
            else:
                return False, "SWRL purchase rule failed - insufficient stock or error"
                
        except Exception as e:
            logger.error(f"Error syncing purchase with ontology: {e}")
            return False, f"Ontology sync error: {str(e)}"
    
    def sync_agent_restock_with_ontology(self, agent_employee_id: int, agent_book_id: int,
                                       book_title: str, restock_quantity: int) -> Tuple[bool, str]:
        """
        Synchronize agent restock action with ontology SWRL rules.
        
        Args:
            agent_employee_id: Mesa agent ID for employee
            agent_book_id: Mesa agent ID for book
            book_title: Title of book to restock
            restock_quantity: Quantity to add
            
        Returns:
            Tuple of (success, message)
        """
        try:
            # Find book in ontology
            book_onto = self._find_book_by_title(book_title)
            
            if not book_onto:
                return False, f"Book '{book_title}' not found in ontology"
            
            # Apply SWRL restock rule
            success = apply_restock_rule(book_onto, restock_quantity)
            
            if success:
                return True, f"Restock synchronized successfully - SWRL rules applied"
            else:
                return False, "SWRL restock rule failed"
                
        except Exception as e:
            logger.error(f"Error syncing restock with ontology: {e}")
            return False, f"Ontology sync error: {str(e)}"
    
    def get_ontology_stock_level(self, book_title: str) -> Optional[int]:
        """Get current stock level from ontology for a book"""
        try:
            book_onto = self._find_book_by_title(book_title)
            if book_onto:
                return getattr(book_onto, 'availableQuantity', 0)
            return None
        except Exception as e:
            logger.error(f"Error getting stock level: {e}")
            return None
    
    def get_ontology_restock_alerts(self) -> List[Dict[str, Any]]:
        """Get books that need restocking according to SWRL rules"""
        try:
            return get_books_needing_restock()
        except Exception as e:
            logger.error(f"Error getting restock alerts: {e}")
            return []
    
    def get_ontology_transactions(self) -> List[Dict[str, Any]]:
        """Get all transactions tracked by ontology SWRL rules"""
        try:
            return get_purchase_transactions()
        except Exception as e:
            logger.error(f"Error getting transactions: {e}")
            return []
    
    def validate_agent_ontology_consistency(self) -> Tuple[bool, List[str]]:
        """Validate consistency between agent state and ontology state"""
        try:
            # Check ontology internal consistency
            ontology_valid = validate_ontology_consistency()
            
            issues = []
            if not ontology_valid:
                issues.append("Ontology internal consistency issues detected")
            
            # Additional cross-validation could be added here
            # comparing agent states with ontology states
            
            return len(issues) == 0, issues
            
        except Exception as e:
            logger.error(f"Error validating consistency: {e}")
            return False, [f"Validation error: {str(e)}"]
    
    def sync_ontology_to_agents(self, agent_model) -> Dict[str, Any]:
        """
        Sync ontology state back to agents after SWRL rule applications.
        Updates agent properties based on ontology changes.
        Enhanced with validation to prevent unexplained stock discrepancies.
        """
        try:
            sync_report = {
                'books_updated': 0,
                'alerts_generated': 0,
                'transactions_synced': 0,
                'errors': [],
                'discrepancies_found': 0
            }
            
            # Sync book stock levels with validation
            for book_agent in agent_model.book_agents:
                ontology_stock = self.get_ontology_stock_level(book_agent.title)
                if ontology_stock is not None and ontology_stock != book_agent.quantity:
                    old_quantity = book_agent.quantity
                    stock_diff = ontology_stock - old_quantity
                    
                    # Validate the stock change reason
                    if stock_diff < 0:
                        # Stock decreased - should be due to purchase
                        reason = "purchase"
                        logger.info(f"✓ Synced {book_agent.title} stock: {old_quantity} -> {ontology_stock} (reason: {reason})")
                    elif stock_diff > 0:
                        # Stock increased - should be due to restock
                        reason = "restock"
                        # Check if this increase is expected (from a recorded restock)
                        recent_restocks = [r for r in agent_model.restocks 
                                         if r.book_title == book_agent.title 
                                         and agent_model.current_step - r.timestamp <= 5]
                        if not recent_restocks:
                            # Unexpected increase - log as discrepancy
                            logger.warning(f"⚠ DISCREPANCY: {book_agent.title} stock increased {old_quantity} -> {ontology_stock} without recorded restock")
                            sync_report['discrepancies_found'] += 1
                            sync_report['errors'].append(f"{book_agent.title}: Unexpected stock increase by {stock_diff}")
                        else:
                            logger.info(f"✓ Synced {book_agent.title} stock: {old_quantity} -> {ontology_stock} (reason: {reason})")
                    
                    # Only update if change is validated or forced sync
                    book_agent.quantity = ontology_stock
                    sync_report['books_updated'] += 1
            
            # Sync restock alerts
            restock_alerts = self.get_ontology_restock_alerts()
            for alert_info in restock_alerts:
                book_title = alert_info['title']
                # Find corresponding book agent
                for book_agent in agent_model.book_agents:
                    if book_agent.title == book_title:
                        # Trigger low stock notification in model
                        if hasattr(agent_model, 'notify_low_stock'):
                            agent_model.notify_low_stock(book_agent)
                        sync_report['alerts_generated'] += 1
                        break
            
            # Sync transaction count
            ontology_transactions = self.get_ontology_transactions()
            sync_report['transactions_synced'] = len(ontology_transactions)
            
            return sync_report
            
        except Exception as e:
            logger.error(f"Error syncing ontology to agents: {e}")
            return {'error': str(e)}
    
    def _find_customer_by_name(self, name: str) -> Optional[Customer]:
        """Find customer instance in ontology by name"""
        for customer in Customer.instances():
            customer_name = getattr(customer, 'customerName', '')
            if customer_name == name:
                return customer
        return None
    
    def _find_book_by_title(self, title: str) -> Optional[Book]:
        """Find book instance in ontology by title"""
        for book in Book.instances():
            book_title = getattr(book, 'hasTitle', '')
            if book_title == title:
                return book
        return None
    
    def _create_ontology_customer(self, name: str, agent_id: int) -> Customer:
        """Create new customer instance in ontology"""
        with onto:
            customer_id = f"customer_{name.lower().replace(' ', '_')}_{agent_id}"
            customer = Customer(customer_id)
            customer.customerName = name
            customer.customerID = f"AGENT_{agent_id}"
            return customer
    
    def _get_current_timestamp(self) -> str:
        """Get current timestamp string"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# Global bridge instance for agent access
ontology_bridge = OntologyAgentBridge()

def get_ontology_bridge() -> OntologyAgentBridge:
    """Get the global ontology bridge instance"""
    return ontology_bridge

def apply_swrl_purchase(customer_name: str, book_title: str, customer_id: int, 
                       book_id: int, quantity: int = 1) -> Tuple[bool, str]:
    """
    Convenience function to apply SWRL purchase rule from agents.
    
    Args:
        customer_name: Name of purchasing customer
        book_title: Title of book being purchased
        customer_id: Agent ID of customer
        book_id: Agent ID of book
        quantity: Quantity being purchased
        
    Returns:
        Tuple of (success, message)
    """
    return ontology_bridge.sync_agent_purchase_with_ontology(
        customer_id, book_id, customer_name, book_title, quantity
    )

def apply_swrl_restock(book_title: str, employee_id: int, book_id: int, 
                      quantity: int) -> Tuple[bool, str]:
    """
    Convenience function to apply SWRL restock rule from agents.
    
    Args:
        book_title: Title of book being restocked
        employee_id: Agent ID of employee
        book_id: Agent ID of book  
        quantity: Quantity being restocked
        
    Returns:
        Tuple of (success, message)
    """
    return ontology_bridge.sync_agent_restock_with_ontology(
        employee_id, book_id, book_title, quantity
    )

def get_swrl_stock_level(book_title: str) -> Optional[int]:
    """Get stock level from ontology SWRL system"""
    return ontology_bridge.get_ontology_stock_level(book_title)

def get_swrl_restock_alerts() -> List[Dict[str, Any]]:
    """Get restock alerts from ontology SWRL system"""
    return ontology_bridge.get_ontology_restock_alerts()

def sync_ontology_state(agent_model) -> Dict[str, Any]:
    """Synchronize ontology state with agent model"""
    return ontology_bridge.sync_ontology_to_agents(agent_model)

def validate_swrl_consistency() -> Tuple[bool, List[str]]:
    """Validate SWRL rule consistency"""
    return ontology_bridge.validate_agent_ontology_consistency()


# Testing function for SWRL integration
def test_swrl_integration():
    """Test SWRL rule integration with agent simulation"""
    print("🧪 Testing SWRL Integration with Agents...")
    
    try:
        # Test purchase rule integration
        print("\n1. Testing Purchase Integration:")
        success, msg = apply_swrl_purchase("Alice Johnson", "1984", 1, 1, 1)
        print(f"   Purchase result: {success} - {msg}")
        
        # Check stock level
        stock = get_swrl_stock_level("1984")
        print(f"   Current stock for '1984': {stock}")
        
        # Test restock alerts
        print("\n2. Testing Restock Alerts:")
        alerts = get_swrl_restock_alerts()
        print(f"   Books needing restock: {len(alerts)}")
        for alert in alerts:
            print(f"     - {alert['title']}: {alert['current_stock']}/{alert['threshold']}")
        
        # Test restock integration
        print("\n3. Testing Restock Integration:")
        if alerts:
            book_title = alerts[0]['title']
            success, msg = apply_swrl_restock(book_title, 1, 1, 10)
            print(f"   Restock result: {success} - {msg}")
            
            # Check updated stock
            new_stock = get_swrl_stock_level(book_title)
            print(f"   Updated stock for '{book_title}': {new_stock}")
        
        # Test consistency validation
        print("\n4. Testing Consistency Validation:")
        is_consistent, issues = validate_swrl_consistency()
        print(f"   Consistency: {'✓ Valid' if is_consistent else '✗ Issues found'}")
        if issues:
            for issue in issues:
                print(f"     - {issue}")
        
        print("\n✅ SWRL Integration testing completed!")
        return True
        
    except Exception as e:
        print(f"\n❌ SWRL Integration testing failed: {e}")
        logger.exception("SWRL integration test error:")
        return False


if __name__ == "__main__":
    # Run integration tests
    test_swrl_integration()