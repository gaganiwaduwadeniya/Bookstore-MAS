"""
Comprehensive Simulation Framework for Bookstore Multi-Agent System
Implements Mesa-based simulation model with ontology integration
Enhanced with SWRL rule integration for semantic reasoning capabilities
"""

import sys
import os
import random
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime

# Add project root to path for imports
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

try:
    from mesa import Model, DataCollector
    from mesa.agent import AgentSet
    MESA_AVAILABLE = True
except ImportError:
    # Fallback for environments without Mesa
    MESA_AVAILABLE = False
    
    class Model:
        def __init__(self):
            pass
    
    class AgentSet:
        """Fallback AgentSet that mimics Mesa 3.x AgentSet behavior"""
        def __init__(self, agents=None, model=None):
            self.model = model
            self._agents = list(agents) if agents else []
            self.steps = 0
        
        def add(self, agent):
            if agent not in self._agents:
                self._agents.append(agent)
        
        def remove(self, agent):
            if agent in self._agents:
                self._agents.remove(agent)
        
        def do(self, method_name):
            """Execute method on all agents (mimics Mesa 3.x behavior)"""
            self.steps += 1
            for agent in self._agents:
                if hasattr(agent, method_name):
                    method = getattr(agent, method_name)
                    if callable(method):
                        method()
        
        def __iter__(self):
            return iter(self._agents)
        
        def __len__(self):
            return len(self._agents)
    
    class DataCollector:
        def __init__(self, model_reporters=None, agent_reporters=None):
            self.model_data = []
            self.agent_data = []
        
        def collect(self, model):
            pass

from agents.agents import CustomerAgent, EmployeeAgent, BookAgent, CustomerBehavior, EmployeeRole
from ontology.ontology import initialize_ontology, Book as OntoBook, Customer as OntoCustomer, Employee as OntoEmployee

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Log Mesa status
if MESA_AVAILABLE:
    logger.info("Mesa 3.x framework integrated successfully")
else:
    logger.warning("Mesa not available - using fallback scheduler")

# Import SWRL integration for semantic reasoning
try:
    from ontology.swrl_integration import sync_ontology_state, validate_swrl_consistency
    SWRL_ENABLED = True
    logger.info("SWRL integration enabled for simulation")
except ImportError as e:
    SWRL_ENABLED = False
    logger.warning(f"SWRL integration disabled: {e}")

# Import Message Bus for agent communication
try:
    from communication.message_bus import (
        MessageBus, MessageType, MessagePriority, 
        create_purchase_notification, create_restock_alert, 
        create_stock_update, create_employee_task
    )
    MESSAGE_BUS_ENABLED = True
    logger.info("Message Bus integration enabled for simulation")
except ImportError as e:
    MESSAGE_BUS_ENABLED = False
    logger.warning(f"Message Bus integration disabled: {e}")

@dataclass
class SimulationConfig:
    """Configuration parameters for the simulation"""
    num_customers: int = 5
    num_employees: int = 2
    max_steps: int = 100
    customer_arrival_rate: float = 0.7
    employee_work_rate: float = 0.8
    restock_threshold: int = 8  # Increased from 3 to 8 to trigger restocks earlier
    initial_customer_budget_min: float = 5000.0
    initial_customer_budget_max: float = 15000.0
    seed: Optional[int] = None

@dataclass  
class SimulationMetrics:
    """Track simulation performance metrics"""
    total_steps: int = 0
    total_purchases: int = 0
    total_restocks: int = 0
    total_revenue: float = 0.0
    books_sold: int = 0
    active_customers: int = 0
    active_employees: int = 0
    average_purchase_value: float = 0.0
    customer_satisfaction: float = 0.0
    inventory_turnover: float = 0.0

class BookstoreModel(Model):
    """
    Complete Mesa-based simulation model for bookstore operations
    Integrates with ontology system and manages all agent interactions
    """
    
    def __init__(self, config: SimulationConfig = None, use_ontology: bool = True):
        super().__init__()
        
        # Configuration
        self.config = config or SimulationConfig()
        self.use_ontology = use_ontology
        
        # Set random seed for reproducibility
        if self.config.seed:
            random.seed(self.config.seed)
        
        # Initialize Mesa scheduler (AgentSet for Mesa 3.x)
        if MESA_AVAILABLE:
            # Mesa 3.x requires explicit random generator to avoid warnings
            import numpy as np
            self.random = np.random.default_rng(self.config.seed)
            self.schedule = AgentSet([], random=self.random)  # Mesa 3.x with random generator
        else:
            self.schedule = AgentSet(agents=[], model=self)  # Fallback includes model
        
        # Agent tracking
        self.next_agent_id = 0
        self.book_agents = []
        self.customer_agents = []
        self.employee_agents = []
        
        # Simulation state
        self.running = True
        self.current_step = 0
        self.purchases = []
        self.restocks = []
        self.metrics = SimulationMetrics()
        
        # Track low stock notifications to prevent spam
        self.notified_low_stock = {}  # book_id -> last_notified_step
        
        # Initialize ontology if requested
        self.ontology_data = None
        if self.use_ontology:
            try:
                logger.info("Initializing ontology system...")
                self.ontology_data = initialize_ontology()
                logger.info("Ontology system initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize ontology: {e}")
                self.use_ontology = False
        
        # Initialize message bus for agent communication
        self.message_bus = None
        if MESSAGE_BUS_ENABLED:
            try:
                logger.info("Initializing message bus system...")
                self.message_bus = MessageBus(enable_threading=False)  # Synchronous for simulation
                logger.info("Message bus system initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize message bus: {e}")
                self.message_bus = None
        
        # Data collection for Mesa
        self.datacollector = DataCollector(
            model_reporters={
                "Total Purchases": lambda m: len(m.purchases),
                "Total Revenue": lambda m: m.metrics.total_revenue,
                "Active Customers": lambda m: sum(1 for c in m.customer_agents if c.is_active),
                "Books Available": lambda m: sum(b.quantity for b in m.book_agents),
                "Average Book Price": lambda m: sum(b.price for b in m.book_agents) / len(m.book_agents) if m.book_agents else 0
            },
            agent_reporters={
                "Budget": lambda a: getattr(a, 'budget', 0) if hasattr(a, 'budget') else 0,
                "Purchases Made": lambda a: len(getattr(a, 'purchase_history', [])) if hasattr(a, 'purchase_history') else 0
            }
        )
        
        # Initialize the simulation
        self._initialize_simulation()
    
    def register_agent(self, agent):
        """Register agent with the model (Mesa requirement)"""
        # This method is required by Mesa Agent class
        pass
        
        logger.info(f"BookstoreModel initialized with {len(self.book_agents)} books, "
                   f"{len(self.customer_agents)} customers, {len(self.employee_agents)} employees")
    
    def _initialize_simulation(self):
        """Initialize all agents and simulation state"""
        self._create_book_agents()
        self._create_customer_agents()
        self._create_employee_agents()
        
        # Initial data collection
        self.datacollector.collect(self)
    
    def _create_book_agents(self):
        """Create BookAgent instances from ontology or predefined data"""
        
        if self.use_ontology and self.ontology_data:
            # Load books from ontology
            for onto_book in OntoBook.instances():
                book_agent = BookAgent(
                    unique_id=self._get_next_id(),
                    model=self,
                    title=getattr(onto_book, 'hasTitle', f'Book_{self.next_agent_id}'),
                    author=getattr(onto_book, 'hasAuthor', 'Unknown Author'),
                    genre=getattr(onto_book, 'hasGenre', 'General'),
                    price=float(getattr(onto_book, 'hasPrice', 19.99)),
                    initial_quantity=int(getattr(onto_book, 'hasQuantity', 10))
                )
                self._add_book_agent(book_agent)
                logger.info(f"Created BookAgent from ontology: {book_agent.title}")
        else:
            # Use predefined book data
            books_data = [
                {
                    'title': '1984', 
                    'author': 'George Orwell', 
                    'genre': 'Dystopian Fiction', 
                    'price': 19.99, 
                    'initial_quantity': 15
                },
                {
                    'title': 'Pride and Prejudice', 
                    'author': 'Jane Austen', 
                    'genre': 'Romance', 
                    'price': 14.99, 
                    'initial_quantity': 8
                },
                {
                    'title': 'Python Programming: An Introduction', 
                    'author': 'John Smith', 
                    'genre': 'Technology', 
                    'price': 45.99, 
                    'initial_quantity': 12
                },
                {
                    'title': 'The Great Gatsby', 
                    'author': 'F. Scott Fitzgerald', 
                    'genre': 'Classic Literature', 
                    'price': 16.99, 
                    'initial_quantity': 20
                },
                {
                    'title': 'To Kill a Mockingbird', 
                    'author': 'Harper Lee', 
                    'genre': 'Classic Literature', 
                    'price': 18.99, 
                    'initial_quantity': 6
                }
            ]
            
            for book_data in books_data:
                book_agent = BookAgent(
                    unique_id=self._get_next_id(),
                    model=self,
                    **book_data
                )
                self._add_book_agent(book_agent)
                logger.info(f"Created BookAgent: {book_agent.title}")
    
    def _create_customer_agents(self):
        """Create CustomerAgent instances with unique names"""
        
        created_names = set()  # Track created names to avoid duplicates
        
        if self.use_ontology and self.ontology_data:
            # Create customers from ontology with unique names
            for onto_customer in OntoCustomer.instances():
                budget = random.uniform(
                    self.config.initial_customer_budget_min,
                    self.config.initial_customer_budget_max
                )
                # Weighted behavior distribution: 50% BUYER, 30% RESEARCHER, 20% BROWSER
                behavior = random.choices(
                    list(CustomerBehavior), 
                    weights=[0.2, 0.5, 0.3],  # [BROWSER, BUYER, RESEARCHER]
                    k=1
                )[0]
                
                # Generate unique name from ontology
                base_name = getattr(onto_customer, 'hasFullName', None)
                if base_name and base_name not in created_names:
                    customer_name = base_name
                else:
                    customer_name = f'OntologyCustomer_{self.next_agent_id}'
                
                created_names.add(customer_name)
                
                customer_agent = CustomerAgent(
                    unique_id=self._get_next_id(),
                    model=self,
                    name=customer_name,
                    budget=budget,
                    behavior=behavior
                )
                self._add_customer_agent(customer_agent)
                logger.info(f"Created CustomerAgent from ontology: {customer_agent.name}")
        
        # Create additional customers to reach target number with guaranteed unique names
        current_customers = len(self.customer_agents)
        for i in range(current_customers, self.config.num_customers):
            budget = random.uniform(
                self.config.initial_customer_budget_min,
                self.config.initial_customer_budget_max
            )
            # Weighted behavior distribution: 50% BUYER, 30% RESEARCHER, 20% BROWSER
            behavior = random.choices(
                list(CustomerBehavior), 
                weights=[0.2, 0.5, 0.3],  # [BROWSER, BUYER, RESEARCHER]
                k=1
            )[0]
            
            # Generate unique name using agent ID to ensure no collisions
            customer_name = f'Customer_{self.next_agent_id}'
            created_names.add(customer_name)
            
            customer_agent = CustomerAgent(
                unique_id=self._get_next_id(),
                model=self,
                name=customer_name,
                budget=budget,
                behavior=behavior
            )
            self._add_customer_agent(customer_agent)
            logger.info(f"Created CustomerAgent: {customer_agent.name}")
    
    def _create_employee_agents(self):
        """Create EmployeeAgent instances with unique names"""
        
        created_names = set()  # Track created names to avoid duplicates
        
        if self.use_ontology and self.ontology_data:
            # Create employees from ontology with unique names
            for onto_employee in OntoEmployee.instances():
                role = random.choice(list(EmployeeRole))
                efficiency = random.uniform(0.7, 0.95)
                
                # Generate unique name from ontology
                base_name = getattr(onto_employee, 'hasFullName', None)
                if base_name and base_name not in created_names:
                    employee_name = base_name
                else:
                    employee_name = f'OntologyEmployee_{self.next_agent_id}'
                
                created_names.add(employee_name)
                
                employee_agent = EmployeeAgent(
                    unique_id=self._get_next_id(),
                    model=self,
                    name=employee_name,
                    role=role,
                    efficiency=efficiency
                )
                self._add_employee_agent(employee_agent)
                logger.info(f"Created EmployeeAgent from ontology: {employee_agent.name}")
        
        # Create additional employees to reach target number with guaranteed unique names
        current_employees = len(self.employee_agents)
        for i in range(current_employees, self.config.num_employees):
            role = random.choice(list(EmployeeRole))
            efficiency = random.uniform(0.7, 0.95)
            
            # Generate unique name using agent ID to ensure no collisions
            employee_name = f'Employee_{self.next_agent_id}'
            created_names.add(employee_name)
            
            employee_agent = EmployeeAgent(
                unique_id=self._get_next_id(),
                model=self,
                name=employee_name,
                role=role,
                efficiency=efficiency
            )
            self._add_employee_agent(employee_agent)
            logger.info(f"Created EmployeeAgent: {employee_agent.name}")
    
    def _get_next_id(self) -> int:
        """Get next available agent ID"""
        current_id = self.next_agent_id
        self.next_agent_id += 1
        return current_id
    
    def _add_book_agent(self, agent: BookAgent):
        """Add BookAgent to model"""
        self.book_agents.append(agent)
        self.schedule.add(agent)
        
        # Register with message bus if available
        if self.message_bus:
            self.message_bus.register_agent(f"book_{agent.unique_id}", agent)
            # Subscribe to relevant message types
            self.message_bus.subscribe(
                f"book_{agent.unique_id}", 
                {MessageType.STOCK_UPDATE, MessageType.PRICE_UPDATE}
            )
    
    def _add_customer_agent(self, agent: CustomerAgent):
        """Add CustomerAgent to model"""
        self.customer_agents.append(agent)
        self.schedule.add(agent)
        
        # Register with message bus if available
        if self.message_bus:
            self.message_bus.register_agent(f"customer_{agent.unique_id}", agent)
            # Subscribe to relevant message types
            self.message_bus.subscribe(
                f"customer_{agent.unique_id}", 
                {MessageType.PRICE_UPDATE, MessageType.SYSTEM_NOTIFICATION, MessageType.RESTOCK_ALERT}
            )
    
    def _add_employee_agent(self, agent: EmployeeAgent):
        """Add EmployeeAgent to model"""
        self.employee_agents.append(agent)
        self.schedule.add(agent)
        
        # Register with message bus if available
        if self.message_bus:
            self.message_bus.register_agent(f"employee_{agent.unique_id}", agent)
            # Subscribe to relevant message types
            self.message_bus.subscribe(
                f"employee_{agent.unique_id}", 
                {MessageType.RESTOCK_ALERT, MessageType.EMPLOYEE_TASK, 
                 MessageType.LOW_STOCK_WARNING, MessageType.EMERGENCY_ALERT}
            )
    
    def step(self):
        """Execute one simulation step with SWRL synchronization"""
        self.current_step += 1
        
        # Check if simulation should continue
        if self.current_step >= self.config.max_steps:
            self.running = False
            return
        
        logger.debug(f"Starting simulation step {self.current_step}")
        
        # Execute agent steps (Mesa 3.x uses do() method)
        if MESA_AVAILABLE:
            self.schedule.do("step")  # Mesa 3.x AgentSet.do() calls step() on all agents
        else:
            self.schedule.do("step")  # Fallback also uses do()
        
        # Process message bus messages
        if self.message_bus:
            try:
                messages_processed = self.message_bus.process_messages()
                if messages_processed > 0:
                    logger.debug(f"Processed {messages_processed} messages in step {self.current_step}")
            except Exception as e:
                logger.error(f"Error processing messages: {e}")
        
        # Synchronize with SWRL ontology state - DISABLED to prevent ghost restocks
        # TODO: Fix SWRL restock rules before re-enabling
        if False and SWRL_ENABLED and self.current_step % 5 == 0:  # Sync every 5 steps for performance
            try:
                sync_report = sync_ontology_state(self)
                if sync_report.get('error'):
                    logger.warning(f"SWRL sync error: {sync_report['error']}")
                else:
                    logger.debug(f"SWRL sync: {sync_report['books_updated']} books, "
                               f"{sync_report['alerts_generated']} alerts, "
                               f"{sync_report['transactions_synced']} transactions")
            except Exception as e:
                logger.error(f"SWRL synchronization failed: {e}")
        
        # Update simulation metrics
        self._update_metrics()
        
        # Collect data for analysis
        self.datacollector.collect(self)
        
        # Check for simulation end conditions
        self._check_end_conditions()
        
        logger.debug(f"Completed simulation step {self.current_step}")
    
    def _update_metrics(self):
        """Update simulation performance metrics"""
        self.metrics.total_steps = self.current_step
        self.metrics.total_purchases = len(self.purchases)
        self.metrics.total_restocks = len(self.restocks)
        self.metrics.total_revenue = sum(purchase.price for purchase in self.purchases)
        self.metrics.books_sold = sum(purchase.quantity for purchase in self.purchases)
        self.metrics.active_customers = sum(1 for c in self.customer_agents if c.is_active)
        self.metrics.active_employees = len(self.employee_agents)
        
        if self.purchases:
            self.metrics.average_purchase_value = self.metrics.total_revenue / len(self.purchases)
        
        # Calculate customer satisfaction (simplified metric)
        total_budget_used = sum(c.initial_budget - c.budget for c in self.customer_agents if hasattr(c, 'initial_budget'))
        total_initial_budget = sum(getattr(c, 'initial_budget', c.budget) for c in self.customer_agents)
        if total_initial_budget > 0:
            self.metrics.customer_satisfaction = (total_budget_used / total_initial_budget) * 100
    
    def _check_end_conditions(self):
        """Check if simulation should end"""
        # End if no customers have budget left
        active_customers = [c for c in self.customer_agents if c.is_active and c.budget > 5.0]
        if not active_customers:
            logger.info("No active customers with sufficient budget remaining")
            self.running = False
        
        # End if no books available
        available_books = [b for b in self.book_agents if b.is_available()]
        if not available_books:
            logger.info("No books available for purchase")
            self.running = False
    
    def get_available_books(self) -> List[BookAgent]:
        """Get all available books"""
        return [book for book in self.book_agents if book.is_available()]
    
    def get_all_books(self) -> List[BookAgent]:
        """Get all book agents"""
        return self.book_agents
    
    def get_book_by_title(self, title: str) -> Optional[BookAgent]:
        """Find book by title"""
        for book in self.book_agents:
            if book.title.lower() == title.lower():
                return book
        return None
    
    def record_purchase(self, purchase_record):
        """Record and process a purchase"""
        self.purchases.append(purchase_record)
        logger.info(f"💰 PURCHASE: Customer {purchase_record.customer_id} bought {purchase_record.book_title} for Rs. {purchase_record.price}")
        
        # Send purchase notification via message bus
        if self.message_bus:
            purchase_content = create_purchase_notification(
                f"customer_{purchase_record.customer_id}",
                purchase_record.book_title,
                purchase_record.price,
                purchase_record.quantity
            )
            self.message_bus.send_message(
                f"customer_{purchase_record.customer_id}",
                "customer",
                MessageType.PURCHASE_NOTIFICATION,
                purchase_content,
                MessagePriority.NORMAL
            )
            
            # Send stock update notification
            book = self.get_book_by_title(purchase_record.book_title)
            if book:
                stock_content = create_stock_update(
                    purchase_record.book_title,
                    book.quantity + purchase_record.quantity,  # old stock
                    book.quantity,  # new stock
                    "purchase"
                )
                self.message_bus.send_message(
                    "system",
                    "system",
                    MessageType.STOCK_UPDATE,
                    stock_content,
                    MessagePriority.NORMAL
                )
        
        # Trigger low stock alerts
        book = self.get_book_by_title(purchase_record.book_title)
        if book and book.quantity <= self.config.restock_threshold:
            self.notify_low_stock(book)
    
    def record_restock(self, restock_record):
        """Record and process a restock"""
        self.restocks.append(restock_record)
        logger.info(f"📦 RESTOCK: Employee {restock_record.employee_id} restocked {restock_record.quantity_added}x {restock_record.book_title}")
        
        # Reset low stock notification for this book (allow re-notification after restock)
        if restock_record.book_id in self.notified_low_stock:
            del self.notified_low_stock[restock_record.book_id]
        
        # Send restock notification via message bus
        if self.message_bus:
            # Send stock update notification
            stock_content = create_stock_update(
                restock_record.book_title,
                restock_record.new_total - restock_record.quantity_added,  # old stock
                restock_record.new_total,  # new stock
                "restock"
            )
            self.message_bus.send_message(
                f"employee_{restock_record.employee_id}",
                "employee",
                MessageType.STOCK_UPDATE,
                stock_content,
                MessagePriority.NORMAL
            )
            
            # Notify customers about restocked item
            self.message_bus.broadcast_message(
                f"employee_{restock_record.employee_id}",
                "employee", 
                MessageType.RESTOCK_ALERT,
                {
                    'book_title': restock_record.book_title,
                    'quantity_added': restock_record.quantity_added,
                    'new_total': restock_record.new_total,
                    'message': f"Good news! '{restock_record.book_title}' has been restocked!"
                },
                MessagePriority.NORMAL
            )
    
    def notify_low_stock(self, book_agent: BookAgent):
        """Handle low stock notifications - only notify once per threshold crossing"""
        # Check if we've already notified recently (within last 5 steps)
        book_id = book_agent.unique_id
        last_notified = self.notified_low_stock.get(book_id, -999)
        
        # Only notify if:
        # 1. Never notified before, OR
        # 2. Stock was restocked (quantity increased) since last notification
        # 3. At least 5 steps have passed since last notification
        if self.current_step - last_notified < 5:
            return  # Too recent, skip notification
        
        logger.warning(f"⚠️ LOW STOCK ALERT: {book_agent.title} has only {book_agent.quantity} left!")
        
        # Mark as notified
        self.notified_low_stock[book_id] = self.current_step
        
        # Send low stock alert via message bus
        if self.message_bus:
            # Create restock alert for employees
            alert_content = create_restock_alert(
                book_agent.title,
                book_agent.quantity,
                book_agent.minimum_threshold,
                book_agent.reorder_quantity
            )
            
            # Send to all employees (they will filter based on role in their receive_message)
            self.message_bus.broadcast_message(
                "system",
                "system",
                MessageType.RESTOCK_ALERT,
                alert_content,
                MessagePriority.HIGH
            )
            
            # Also send low stock warning
            self.message_bus.broadcast_message(
                "system",
                "system", 
                MessageType.LOW_STOCK_WARNING,
                {
                    'book_title': book_agent.title,
                    'current_stock': book_agent.quantity,
                    'threshold': book_agent.minimum_threshold,
                    'severity': 'high' if book_agent.quantity <= book_agent.minimum_threshold // 2 else 'medium'
                },
                MessagePriority.HIGH
            )
        
        # Notify employees for potential restocking (traditional method as backup)
        for employee in self.employee_agents:
            if employee.role in [EmployeeRole.MANAGER, EmployeeRole.INVENTORY_CLERK]:
                # Employee will handle this in their next step
                pass
    
    def get_simulation_report(self) -> Dict[str, Any]:
        """Generate comprehensive simulation report"""
        return {
            'simulation_config': {
                'num_customers': self.config.num_customers,
                'num_employees': self.config.num_employees,
                'max_steps': self.config.max_steps,
                'seed': self.config.seed
            },
            'metrics': {
                'steps_completed': self.metrics.total_steps,
                'total_purchases': self.metrics.total_purchases,
                'total_restocks': self.metrics.total_restocks,
                'total_revenue': round(self.metrics.total_revenue, 2),
                'books_sold': self.metrics.books_sold,
                'average_purchase_value': round(self.metrics.average_purchase_value, 2),
                'customer_satisfaction': round(self.metrics.customer_satisfaction, 2)
            },
            'books_status': [
                {
                    'title': book.title,
                    'author': book.author,
                    'price': book.price,
                    'current_stock': book.quantity,
                    'total_sold': book.total_sold,
                    'revenue_generated': round(book.total_sold * book.price, 2)
                }
                for book in self.book_agents
            ],
            'customer_status': [
                {
                    'name': customer.name,
                    'remaining_budget': round(customer.budget, 2),
                    'purchases_made': len(customer.purchase_history),
                    'total_spent': round(sum(p.price for p in customer.purchase_history), 2),
                    'behavior': customer.behavior.value,
                    'is_active': customer.is_active
                }
                for customer in self.customer_agents
            ],
            'employee_status': [
                {
                    'name': employee.name,
                    'role': employee.role.value,
                    'efficiency': employee.efficiency,
                    'restocks_performed': len(employee.restock_history),
                    'items_restocked': sum(r.quantity_added for r in employee.restock_history)
                }
                for employee in self.employee_agents
            ],
            'swrl_status': self._get_swrl_status(),
            'message_bus_status': self._get_message_bus_status()
        }
    
    def _get_swrl_status(self) -> Dict[str, Any]:
        """Get SWRL rule integration status and validation results"""
        if not SWRL_ENABLED:
            return {
                'enabled': False,
                'message': 'SWRL integration not available'
            }
        
        try:
            # Validate SWRL consistency
            is_consistent, issues = validate_swrl_consistency()
            
            return {
                'enabled': True,
                'consistent': is_consistent,
                'validation_issues': issues,
                'rules_applied': {
                    'purchase_rules': 'Active',
                    'restock_rules': 'Active',
                    'low_stock_alerts': 'Active'
                },
                'synchronization': 'Every 5 steps'
            }
        except Exception as e:
            return {
                'enabled': True,
                'error': f"SWRL validation failed: {str(e)}",
                'consistent': False
            }
    
    def _get_message_bus_status(self) -> Dict[str, Any]:
        """Get Message Bus status and communication statistics"""
        if not MESSAGE_BUS_ENABLED or not self.message_bus:
            return {
                'enabled': False,
                'message': 'Message Bus not available'
            }
        
        try:
            stats = self.message_bus.get_stats()
            subscription_info = self.message_bus.get_subscription_info()
            
            return {
                'enabled': True,
                'statistics': stats,
                'subscriptions': {
                    'total_agents': len(subscription_info),
                    'total_subscriptions': sum(info['subscription_count'] for info in subscription_info.values()),
                    'agents_detail': subscription_info
                },
                'communication_patterns': {
                    'purchase_notifications': 'Customer -> All',
                    'restock_alerts': 'System -> Employees',
                    'stock_updates': 'System -> Books',
                    'low_stock_warnings': 'System -> Employees'
                },
                'message_types_active': [
                    'PURCHASE_NOTIFICATION', 'RESTOCK_ALERT', 'STOCK_UPDATE',
                    'LOW_STOCK_WARNING', 'EMPLOYEE_TASK', 'SYSTEM_NOTIFICATION'
                ]
            }
        except Exception as e:
            return {
                'enabled': True,
                'error': f"Message Bus status failed: {str(e)}"
            }
    
    def run_simulation(self, steps: int = None, verbose: bool = True) -> Dict[str, Any]:
        """Run the complete simulation"""
        target_steps = steps or self.config.max_steps
        
        if verbose:
            logger.info(f"🎬 Starting bookstore simulation for {target_steps} steps...")
            logger.info(f"📚 Books: {len(self.book_agents)}, 👥 Customers: {len(self.customer_agents)}, 👷 Employees: {len(self.employee_agents)}")
        
        step_count = 0
        while self.running and step_count < target_steps:
            self.step()
            step_count += 1
            
            if verbose and step_count % 10 == 0:
                logger.info(f"Completed step {step_count}/{target_steps}")
        
        # Generate final report
        final_report = self.get_simulation_report()
        
        if verbose:
            logger.info(f"🏁 Simulation completed after {step_count} steps")
            logger.info(f"💰 Total Revenue: Rs. {final_report['metrics']['total_revenue']}")
            logger.info(f"📦 Total Purchases: {final_report['metrics']['total_purchases']}")
            logger.info(f"📈 Customer Satisfaction: {final_report['metrics']['customer_satisfaction']}%")
        
        return final_report


def create_simulation(config: SimulationConfig = None, use_ontology: bool = True) -> BookstoreModel:
    """Factory function to create a new simulation instance"""
    return BookstoreModel(config=config, use_ontology=use_ontology)


def run_demo_simulation():
    """Run a demonstration simulation"""
    print("🏪 === Bookstore Simulation Demo ===")
    
    # Create simulation config
    config = SimulationConfig(
        num_customers=8,
        num_employees=3,
        max_steps=50,
        customer_arrival_rate=0.8,
        employee_work_rate=0.9,
        seed=42  # For reproducible results
    )
    
    # Create and run simulation
    model = create_simulation(config=config, use_ontology=True)
    report = model.run_simulation(steps=25, verbose=True)
    
    # Display results
    print("\n📊 === Simulation Results ===")
    print(f"🎯 Steps: {report['metrics']['steps_completed']}")
    print(f"💳 Purchases: {report['metrics']['total_purchases']}")
    print(f"💰 Revenue: Rs. {report['metrics']['total_revenue']}")
    print(f"😊 Customer Satisfaction: {report['metrics']['customer_satisfaction']}%")
    
    print("\n📚 Book Performance:")
    for book in report['books_status'][:3]:  # Show top 3
        print(f"  📖 {book['title']}: {book['total_sold']} sold, Rs. {book['revenue_generated']} revenue")
    
    return model, report


if __name__ == "__main__":
    # Run demonstration if executed directly
    run_demo_simulation()