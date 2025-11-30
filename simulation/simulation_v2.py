"""
Bookstore Multi-Agent Simulation - Version 2
Clean implementation with Mesa 3.x integration
All features included without the bugs
"""

import sys
import os
import random
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

# Mesa 3.x imports
try:
    from mesa import Model
    from mesa.agent import AgentSet
    from mesa.datacollection import DataCollector
    import numpy as np
    MESA_AVAILABLE = True
except ImportError:
    MESA_AVAILABLE = False
    raise ImportError("Mesa 3.x is required. Install with: pip install mesa")

# Project imports
from agents.agents import CustomerAgent, EmployeeAgent, BookAgent, CustomerBehavior, EmployeeRole
from ontology.ontology import initialize_ontology, Book as OntoBook, Customer as OntoCustomer, Employee as OntoEmployee
from communication.message_bus import MessageBus, MessageType, MessagePriority
from communication.message_bus import create_purchase_notification, create_restock_alert, create_stock_update

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


@dataclass
class SimulationConfig:
    """Configuration for bookstore simulation"""
    num_customers: int = 5
    num_employees: int = 2
    max_steps: int = 100
    restock_threshold: int = 8
    initial_customer_budget_min: float = 5000.0
    initial_customer_budget_max: float = 15000.0
    seed: Optional[int] = None
    use_ontology: bool = True
    use_message_bus: bool = True


@dataclass
class SimulationMetrics:
    """Track simulation performance metrics"""
    total_steps: int = 0
    total_purchases: int = 0
    total_restocks: int = 0
    total_revenue: float = 0.0
    books_sold: int = 0
    active_customers: int = 0
    customer_satisfaction: float = 0.0


class BookstoreSimulation(Model):
    """
    Complete bookstore simulation with Mesa 3.x framework
    Features:
    - Multi-agent system (Customers, Employees, Books)
    - Ontology integration
    - Message bus communication
    - Automatic restocking
    - Comprehensive metrics tracking
    """
    
    def __init__(self, config: SimulationConfig = None):
        super().__init__()
        
        # Configuration
        self.config = config or SimulationConfig()
        
        # Set random seed
        if self.config.seed:
            random.seed(self.config.seed)
            self.random = np.random.default_rng(self.config.seed)
        else:
            self.random = np.random.default_rng()
        
        # Initialize Mesa scheduler with random generator
        self.schedule = AgentSet([], random=self.random)
        
        # Agent collections
        self.next_agent_id = 0
        self.book_agents: List[BookAgent] = []
        self.customer_agents: List[CustomerAgent] = []
        self.employee_agents: List[EmployeeAgent] = []
        
        # Simulation state
        self.running = True
        self.current_step = 0
        self.purchases = []
        self.restocks = []
        self.metrics = SimulationMetrics()
        
        # Low stock notification tracking (prevent spam)
        self.notified_low_stock: Dict[int, int] = {}
        
        # Initialize ontology
        self.ontology_data = None
        if self.config.use_ontology:
            try:
                self.ontology_data = initialize_ontology()
                logger.info("✓ Ontology initialized")
            except Exception as e:
                logger.warning(f"Ontology initialization failed: {e}")
                self.config.use_ontology = False
        
        # Initialize message bus
        self.message_bus = None
        if self.config.use_message_bus:
            try:
                self.message_bus = MessageBus(enable_threading=False)
                logger.info("✓ Message bus initialized")
            except Exception as e:
                logger.warning(f"Message bus initialization failed: {e}")
                self.config.use_message_bus = False
        
        # Data collector for Mesa
        self.datacollector = DataCollector(
            model_reporters={
                "Total_Purchases": lambda m: len(m.purchases),
                "Total_Revenue": lambda m: m.metrics.total_revenue,
                "Active_Customers": lambda m: sum(1 for c in m.customer_agents if c.is_active),
                "Books_Available": lambda m: sum(b.quantity for b in m.book_agents),
                "Total_Restocks": lambda m: len(m.restocks)
            }
        )
        
        # Initialize agents
        self._create_agents()
        
        logger.info(f"✓ Simulation initialized: {len(self.book_agents)} books, "
                   f"{len(self.customer_agents)} customers, {len(self.employee_agents)} employees")
    
    def _get_next_id(self) -> int:
        """Get next unique agent ID"""
        agent_id = self.next_agent_id
        self.next_agent_id += 1
        return agent_id
    
    def _create_agents(self):
        """Create all agents for the simulation"""
        self._create_book_agents()
        self._create_customer_agents()
        self._create_employee_agents()
        self.datacollector.collect(self)
    
    def _create_book_agents(self):
        """Create book agents from ontology or default data"""
        if self.config.use_ontology and self.ontology_data:
            # Load from ontology
            for onto_book in OntoBook.instances():
                book = BookAgent(
                    unique_id=self._get_next_id(),
                    model=self,
                    title=getattr(onto_book, 'hasTitle', f'Book_{self.next_agent_id}'),
                    author=getattr(onto_book, 'hasAuthor', 'Unknown'),
                    genre=getattr(onto_book, 'hasGenre', 'General'),
                    price=float(getattr(onto_book, 'hasPrice', 19.99)),
                    initial_quantity=int(getattr(onto_book, 'hasQuantity', 10))
                )
                self._add_agent(book, 'book')
        else:
            # Use default book data
            default_books = [
                {'title': '1984', 'author': 'George Orwell', 'genre': 'Dystopian Fiction', 'price': 19.99, 'initial_quantity': 15},
                {'title': 'Pride and Prejudice', 'author': 'Jane Austen', 'genre': 'Romance', 'price': 14.99, 'initial_quantity': 8},
                {'title': 'Python Programming', 'author': 'John Smith', 'genre': 'Technology', 'price': 45.99, 'initial_quantity': 12},
                {'title': 'The Great Gatsby', 'author': 'F. Scott Fitzgerald', 'genre': 'Fiction', 'price': 16.99, 'initial_quantity': 20},
                {'title': 'To Kill a Mockingbird', 'author': 'Harper Lee', 'genre': 'Fiction', 'price': 18.99, 'initial_quantity': 6}
            ]
            for data in default_books:
                book = BookAgent(unique_id=self._get_next_id(), model=self, **data)
                self._add_agent(book, 'book')
    
    def _create_customer_agents(self):
        """Create customer agents"""
        created_names = set()
        
        # From ontology
        if self.config.use_ontology and self.ontology_data:
            for onto_customer in OntoCustomer.instances():
                name = getattr(onto_customer, 'hasFullName', f'Customer_{self.next_agent_id}')
                if name in created_names:
                    name = f'{name}_{self.next_agent_id}'
                created_names.add(name)
                
                customer = CustomerAgent(
                    unique_id=self._get_next_id(),
                    model=self,
                    name=name,
                    budget=random.uniform(self.config.initial_customer_budget_min, 
                                        self.config.initial_customer_budget_max),
                    behavior=random.choices(list(CustomerBehavior), weights=[0.2, 0.5, 0.3])[0]
                )
                self._add_agent(customer, 'customer')
        
        # Create remaining customers
        while len(self.customer_agents) < self.config.num_customers:
            name = f'Customer_{self.next_agent_id}'
            customer = CustomerAgent(
                unique_id=self._get_next_id(),
                model=self,
                name=name,
                budget=random.uniform(self.config.initial_customer_budget_min,
                                    self.config.initial_customer_budget_max),
                behavior=random.choices(list(CustomerBehavior), weights=[0.2, 0.5, 0.3])[0]
            )
            self._add_agent(customer, 'customer')
    
    def _create_employee_agents(self):
        """Create employee agents"""
        created_names = set()
        
        # From ontology
        if self.config.use_ontology and self.ontology_data:
            for onto_employee in OntoEmployee.instances():
                name = getattr(onto_employee, 'hasFullName', f'Employee_{self.next_agent_id}')
                if name in created_names:
                    name = f'{name}_{self.next_agent_id}'
                created_names.add(name)
                
                employee = EmployeeAgent(
                    unique_id=self._get_next_id(),
                    model=self,
                    name=name,
                    role=random.choice(list(EmployeeRole)),
                    efficiency=random.uniform(0.7, 0.95)
                )
                self._add_agent(employee, 'employee')
        
        # Create remaining employees
        while len(self.employee_agents) < self.config.num_employees:
            name = f'Employee_{self.next_agent_id}'
            employee = EmployeeAgent(
                unique_id=self._get_next_id(),
                model=self,
                name=name,
                role=random.choice(list(EmployeeRole)),
                efficiency=random.uniform(0.7, 0.95)
            )
            self._add_agent(employee, 'employee')
    
    def _add_agent(self, agent, agent_type: str):
        """Add agent to schedule and collections"""
        self.schedule.add(agent)
        
        if agent_type == 'book':
            self.book_agents.append(agent)
            if self.message_bus:
                self.message_bus.register_agent(f"book_{agent.unique_id}", agent)
                self.message_bus.subscribe(f"book_{agent.unique_id}", 
                                          {MessageType.STOCK_UPDATE, MessageType.PRICE_UPDATE})
        
        elif agent_type == 'customer':
            self.customer_agents.append(agent)
            if self.message_bus:
                self.message_bus.register_agent(f"customer_{agent.unique_id}", agent)
                self.message_bus.subscribe(f"customer_{agent.unique_id}",
                                          {MessageType.PRICE_UPDATE, MessageType.RESTOCK_ALERT})
        
        elif agent_type == 'employee':
            self.employee_agents.append(agent)
            if self.message_bus:
                self.message_bus.register_agent(f"employee_{agent.unique_id}", agent)
                self.message_bus.subscribe(f"employee_{agent.unique_id}",
                                          {MessageType.RESTOCK_ALERT, MessageType.LOW_STOCK_WARNING})
    
    def step(self):
        """Execute one simulation step"""
        self.current_step += 1
        
        # Check max steps
        if self.current_step >= self.config.max_steps:
            self.running = False
            return
        
        # Execute all agent steps
        self.schedule.do("step")
        
        # Process messages
        if self.message_bus:
            try:
                self.message_bus.process_messages()
            except Exception as e:
                logger.error(f"Message processing error: {e}")
        
        # Update metrics
        self._update_metrics()
        
        # Collect data
        self.datacollector.collect(self)
        
        # Check end conditions
        self._check_end_conditions()
    
    def _update_metrics(self):
        """Update simulation metrics"""
        self.metrics.total_steps = self.current_step
        self.metrics.total_purchases = len(self.purchases)
        self.metrics.total_restocks = len(self.restocks)
        self.metrics.total_revenue = sum(p.price for p in self.purchases)
        self.metrics.books_sold = sum(p.quantity for p in self.purchases)
        self.metrics.active_customers = sum(1 for c in self.customer_agents if c.is_active)
        
        # Customer satisfaction
        if self.customer_agents:
            total_budget = sum(getattr(c, 'initial_budget', c.budget) for c in self.customer_agents)
            spent = sum(c.initial_budget - c.budget for c in self.customer_agents 
                       if hasattr(c, 'initial_budget'))
            self.metrics.customer_satisfaction = (spent / total_budget * 100) if total_budget > 0 else 0
    
    def _check_end_conditions(self):
        """Check if simulation should end"""
        # No active customers with budget
        active = [c for c in self.customer_agents if c.is_active and c.budget > 5.0]
        if not active:
            logger.info("Simulation ending: No active customers with budget")
            self.running = False
            return
        
        # No available books
        available = [b for b in self.book_agents if b.is_available()]
        if not available:
            logger.info("Simulation ending: No books available")
            self.running = False
            return
    
    def get_available_books(self) -> List[BookAgent]:
        """Get all available books"""
        return [b for b in self.book_agents if b.is_available()]
    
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
        """Record a purchase transaction"""
        self.purchases.append(purchase_record)
        logger.info(f"💰 Purchase: {purchase_record.book_title} by Customer {purchase_record.customer_id}")
        
        # Send messages
        if self.message_bus:
            # Purchase notification
            content = create_purchase_notification(
                f"customer_{purchase_record.customer_id}",
                purchase_record.book_title,
                purchase_record.price,
                purchase_record.quantity
            )
            self.message_bus.send_message(
                f"customer_{purchase_record.customer_id}", "customer",
                MessageType.PURCHASE_NOTIFICATION, content, MessagePriority.NORMAL
            )
            
            # Stock update
            book = self.get_book_by_title(purchase_record.book_title)
            if book:
                stock_content = create_stock_update(
                    purchase_record.book_title,
                    book.quantity + purchase_record.quantity,
                    book.quantity,
                    "purchase"
                )
                self.message_bus.send_message(
                    "system", "system", MessageType.STOCK_UPDATE,
                    stock_content, MessagePriority.NORMAL
                )
        
        # Check for low stock
        book = self.get_book_by_title(purchase_record.book_title)
        if book and book.quantity <= self.config.restock_threshold:
            self.notify_low_stock(book)
    
    def record_restock(self, restock_record):
        """Record a restock transaction"""
        self.restocks.append(restock_record)
        logger.info(f"📦 Restock: {restock_record.quantity_added}x {restock_record.book_title} "
                   f"by Employee {restock_record.employee_id}")
        
        # Reset low stock notification
        if restock_record.book_id in self.notified_low_stock:
            del self.notified_low_stock[restock_record.book_id]
        
        # Send messages
        if self.message_bus:
            # Send stock update notification (informational only - no action needed)
            stock_content = create_stock_update(
                restock_record.book_title,
                restock_record.new_total - restock_record.quantity_added,
                restock_record.new_total,
                "restock"
            )
            self.message_bus.send_message(
                f"employee_{restock_record.employee_id}", "employee",
                MessageType.STOCK_UPDATE, stock_content, MessagePriority.NORMAL
            )
            
            # REMOVED: Broadcasting RESTOCK_ALERT after restock causes feedback loop
            # where employees receive alerts for books they just restocked, potentially
            # causing duplicate restock attempts and message spam
    
    def notify_low_stock(self, book: BookAgent):
        """Notify about low stock (with spam prevention)"""
        book_id = book.unique_id
        last_notified = self.notified_low_stock.get(book_id, -999)
        
        # Only notify every 5 steps
        if self.current_step - last_notified < 5:
            return
        
        logger.warning(f"⚠️ Low stock: {book.title} has {book.quantity} left")
        self.notified_low_stock[book_id] = self.current_step
        
        # Send alerts
        if self.message_bus:
            alert_content = create_restock_alert(
                book.title, book.quantity,
                book.minimum_threshold, book.reorder_quantity
            )
            self.message_bus.broadcast_message(
                "system", "system", MessageType.RESTOCK_ALERT,
                alert_content, MessagePriority.HIGH
            )
            
            self.message_bus.broadcast_message(
                "system", "system", MessageType.LOW_STOCK_WARNING,
                {
                    'book_title': book.title,
                    'current_stock': book.quantity,
                    'threshold': book.minimum_threshold
                },
                MessagePriority.HIGH
            )
    
    def run(self, steps: int = None, verbose: bool = True) -> Dict[str, Any]:
        """Run the simulation"""
        target_steps = steps or self.config.max_steps
        
        if verbose:
            logger.info(f"🎬 Starting simulation for {target_steps} steps")
        
        step_count = 0
        while self.running and step_count < target_steps:
            self.step()
            step_count += 1
            
            if verbose and step_count % 10 == 0:
                logger.info(f"Step {step_count}/{target_steps} | "
                           f"Purchases: {len(self.purchases)} | "
                           f"Restocks: {len(self.restocks)}")
        
        if verbose:
            logger.info(f"🏁 Simulation completed after {step_count} steps")
        
        return self.get_report()
    
    def get_report(self) -> Dict[str, Any]:
        """Generate simulation report"""
        return {
            'config': {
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
                'customer_satisfaction': round(self.metrics.customer_satisfaction, 2)
            },
            'books': [
                {
                    'title': b.title,
                    'price': b.price,
                    'stock': b.quantity,
                    'sold': b.total_sold
                }
                for b in self.book_agents
            ],
            'customers': [
                {
                    'name': c.name,
                    'budget_remaining': round(c.budget, 2),
                    'purchases': len(c.purchase_history),
                    'active': c.is_active
                }
                for c in self.customer_agents
            ],
            'employees': [
                {
                    'name': e.name,
                    'role': e.role.value,
                    'restocks': len(e.restock_history)
                }
                for e in self.employee_agents
            ]
        }
    
    def register_agent(self, agent):
        """Required by Mesa Agent class"""
        pass


def create_simulation(config: SimulationConfig = None) -> BookstoreSimulation:
    """Factory function to create simulation"""
    return BookstoreSimulation(config=config)


def run_demo():
    """Run a demonstration simulation"""
    print("\n" + "="*70)
    print("BOOKSTORE MULTI-AGENT SIMULATION - Version 2")
    print("="*70 + "\n")
    
    config = SimulationConfig(
        num_customers=6,
        num_employees=3,
        max_steps=50,
        restock_threshold=8,
        seed=42
    )
    
    simulation = create_simulation(config)
    report = simulation.run(steps=30, verbose=True)
    
    print("\n" + "="*70)
    print("SIMULATION RESULTS")
    print("="*70)
    print(f"Steps: {report['metrics']['steps_completed']}")
    print(f"Revenue: Rs. {report['metrics']['total_revenue']:,.2f}")
    print(f"Purchases: {report['metrics']['total_purchases']}")
    print(f"Restocks: {report['metrics']['total_restocks']}")
    print(f"Satisfaction: {report['metrics']['customer_satisfaction']:.1f}%")
    print("="*70 + "\n")
    
    return simulation, report


if __name__ == "__main__":
    run_demo()
