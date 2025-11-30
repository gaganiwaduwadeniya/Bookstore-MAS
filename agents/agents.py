"""
Agent Classes Implementation for the Bookstore Management System
This file contains agent implementations using Mesa framework for multi-agent simulation
including CustomerAgent, EmployeeAgent, and BookAgent classes.
Enhanced with SWRL rule integration for semantic reasoning capabilities.
"""

import random
import logging
from enum import Enum
from typing import List, Dict, Optional, Any
from mesa import Agent
from dataclasses import dataclass
import sys
import os

# Add parent directory to path to import ontology
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import SWRL integration for semantic reasoning
try:
    from ontology.swrl_integration import (
        apply_swrl_purchase, apply_swrl_restock, get_swrl_stock_level,
        get_swrl_restock_alerts, sync_ontology_state
    )
    SWRL_ENABLED = True
    logger.info("SWRL integration enabled for agents")
except ImportError as e:
    SWRL_ENABLED = False
    logger.warning(f"SWRL integration disabled: {e}")

class AgentType(Enum):
    """Enumeration of different agent types in the bookstore simulation"""
    CUSTOMER = "customer"
    EMPLOYEE = "employee"
    BOOK = "book"

class CustomerBehavior(Enum):
    """Different customer behavior patterns"""
    BROWSER = "browser"  # Just browsing, low purchase probability
    BUYER = "buyer"     # Actively looking to buy, high purchase probability
    RESEARCHER = "researcher"  # Looking for specific genres/authors

class EmployeeRole(Enum):
    """Different employee roles and responsibilities"""
    MANAGER = "manager"
    INVENTORY_CLERK = "inventory_clerk"
    SALES_ASSOCIATE = "sales_associate"

@dataclass
class PurchaseRecord:
    """Data structure for tracking purchase transactions"""
    customer_id: int
    book_id: int
    book_title: str
    price: float
    quantity: int
    timestamp: int

@dataclass
class RestockRecord:
    """Data structure for tracking restocking activities"""
    employee_id: int
    book_id: int
    book_title: str
    quantity_added: int
    new_total: int
    timestamp: int

# Step 1: Define Agent Types

class BookAgent(Agent):
    """
    BookAgent represents individual books in the bookstore inventory.
    Stores book details and stock quantity, mostly passive but can track interactions.
    """
    
    def __init__(self, unique_id: int, model, title: str, author: str, genre: str, 
                 price: float, initial_quantity: int = 10, isbn: str = None, 
                 publication_year: int = None):
        """
        Initialize a BookAgent with book details and inventory information.
        
        Args:
            unique_id: Unique identifier for the agent
            model: Reference to the simulation model
            title: Book title
            author: Book author
            genre: Book genre/category
            price: Book price
            initial_quantity: Starting inventory quantity
            isbn: ISBN number (optional)
            publication_year: Year of publication (optional)
        """
        super().__init__(model)
        self.unique_id = unique_id
        
        # Book metadata
        self.title = title
        self.author = author
        self.genre = genre
        self.price = price
        self.isbn = isbn or f"ISBN-{unique_id:06d}"
        self.publication_year = publication_year or 2020
        
        # Inventory management
        self.quantity = initial_quantity
        self.initial_quantity = initial_quantity
        self.minimum_threshold = max(5, initial_quantity // 2)  # 50% of initial stock (increased from 20%)
        self.reorder_quantity = initial_quantity  # Restock to original level
        
        # Statistics tracking
        self.total_sold = 0
        self.times_restocked = 0
        self.customer_interactions = 0
        
        # Agent state
        self.agent_type = AgentType.BOOK
        self.last_interaction_step = 0
        
        logger.info(f"BookAgent created: '{self.title}' by {self.author} - Rs. {self.price} (Stock: {self.quantity})")
    
    def is_available(self) -> bool:
        """Check if book is available for purchase"""
        return self.quantity > 0
    
    def is_low_stock(self) -> bool:
        """Check if book stock is below minimum threshold"""
        return self.quantity <= self.minimum_threshold
    
    def purchase(self, quantity: int = 1) -> bool:
        """
        Attempt to purchase books from this agent.
        
        Args:
            quantity: Number of books to purchase
            
        Returns:
            bool: True if purchase successful, False otherwise
        """
        if self.quantity >= quantity:
            self.quantity -= quantity
            self.total_sold += quantity
            self.customer_interactions += 1
            self.last_interaction_step = self.model.current_step
            
            logger.info(f"Purchase: {quantity}x '{self.title}' - Remaining stock: {self.quantity}")
            
            # Notify model about low stock
            if self.is_low_stock():
                self.model.notify_low_stock(self)
            
            return True
        return False
    
    def restock(self, quantity: int) -> int:
        """
        Restock the book inventory.
        
        Args:
            quantity: Number of books to add to inventory
            
        Returns:
            int: New total quantity
        """
        self.quantity += quantity
        self.times_restocked += 1
        
        logger.info(f"Restocked: {quantity}x '{self.title}' - New stock: {self.quantity}")
        return self.quantity
    
    def get_book_info(self) -> Dict[str, Any]:
        """Return comprehensive book information"""
        return {
            'id': self.unique_id,
            'title': self.title,
            'author': self.author,
            'genre': self.genre,
            'price': self.price,
            'isbn': self.isbn,
            'publication_year': self.publication_year,
            'quantity': self.quantity,
            'total_sold': self.total_sold,
            'times_restocked': self.times_restocked,
            'customer_interactions': self.customer_interactions,
            'is_available': self.is_available(),
            'is_low_stock': self.is_low_stock()
        }
    
    def receive_message(self, message):
        """
        Handle incoming messages from the message bus.
        
        Args:
            message: Message object from communication system
        """
        try:
            # Import here to avoid circular imports
            from communication.message_bus import MessageType
            
            if message.message_type == MessageType.STOCK_UPDATE:
                # Handle stock update notifications
                if message.content.get('book_title') == self.title:
                    logger.debug(f"BookAgent '{self.title}' received stock update: {message.content}")
            
            elif message.message_type == MessageType.PRICE_UPDATE:
                # Handle price change notifications
                if (message.content.get('book_title') == self.title and 
                    'new_price' in message.content):
                    old_price = self.price
                    self.price = message.content['new_price']
                    logger.info(f"Price updated for '{self.title}': Rs. {old_price} -> Rs. {self.price}")
            
        except Exception as e:
            logger.error(f"Error processing message in BookAgent '{self.title}': {e}")
    
    def step(self):
        """
        BookAgent step behavior - mostly passive monitoring.
        Books don't take active actions but can update their status.
        """
        # Update any time-based properties or decay mechanisms
        # For now, books are passive entities
        pass

class CustomerAgent(Agent):
    """
    CustomerAgent simulates customer browsing and purchasing behavior.
    Randomly selects books and makes purchases if available.
    """
    
    def __init__(self, unique_id: int, model, name: str, email: str = None, 
                 budget: float = 100.0, behavior: CustomerBehavior = CustomerBehavior.BUYER,
                 preferred_genres: List[str] = None):
        """
        Initialize a CustomerAgent with personal preferences and budget.
        
        Args:
            unique_id: Unique identifier for the agent
            model: Reference to the simulation model
            name: Customer name
            email: Customer email (optional)
            budget: Available spending budget
            behavior: Customer behavior pattern
            preferred_genres: List of preferred book genres
        """
        super().__init__(model)
        self.unique_id = unique_id
        
        # Customer identity
        self.name = name
        self.email = email or f"{name.lower().replace(' ', '.')}@email.com"
        self.customer_id = f"CUST{unique_id:03d}"
        
        # Shopping preferences
        self.budget = budget
        self.initial_budget = budget
        self.behavior = behavior
        self.preferred_genres = preferred_genres or ['Fiction', 'Technology', 'Romance']
        
        # Behavior parameters
        self.purchase_probability = self._get_purchase_probability()
        self.max_books_per_visit = random.randint(1, 3)
        self.price_sensitivity = random.uniform(0.3, 1.0)  # Higher = more price sensitive
        
        # Shopping history
        self.purchase_history: List[PurchaseRecord] = []
        self.browsed_books: List[int] = []
        self.total_spent = 0.0
        
        # Agent state
        self.agent_type = AgentType.CUSTOMER
        self.is_active = True
        self.visit_count = 0
        
        logger.info(f"CustomerAgent created: {self.name} - Budget: Rs. {self.budget} - Behavior: {self.behavior.value}")
    
    def _get_purchase_probability(self) -> float:
        """Calculate purchase probability based on behavior type"""
        probabilities = {
            CustomerBehavior.BROWSER: 0.2,
            CustomerBehavior.BUYER: 0.7,
            CustomerBehavior.RESEARCHER: 0.5
        }
        return probabilities.get(self.behavior, 0.4)
    
    def browse_books(self) -> List[BookAgent]:
        """
        Browse available books and return a filtered list based on preferences.
        
        Returns:
            List[BookAgent]: List of books the customer is interested in
        """
        available_books = self.model.get_available_books()
        
        if not available_books:
            return []
        
        # Filter by preferences and budget
        interesting_books = []
        
        for book in available_books:
            # Check if book is within budget
            if book.price > self.budget:
                continue
            
            # Check genre preference with flexible matching (e.g., "Fiction" matches "Dystopian Fiction")
            genre_match = any(pref.lower() in book.genre.lower() or book.genre.lower() in pref.lower() 
                            for pref in self.preferred_genres)
            
            if self.behavior == CustomerBehavior.RESEARCHER:
                # Researchers are exploratory - skip non-matching genres only 70% of the time
                if not genre_match and random.random() > 0.3:
                    continue
            elif self.behavior == CustomerBehavior.BROWSER:
                # Browsers are random but not too restrictive - accept 70% of browsed books
                if not genre_match and random.random() > 0.7:
                    continue
            
            # Price sensitivity check - made less restrictive (50% instead of 70%)
            if book.price > (self.budget * self.price_sensitivity) and random.random() > 0.5:
                continue
            
            interesting_books.append(book)
            self.browsed_books.append(book.unique_id)
        
        # Limit to manageable number
        if len(interesting_books) > self.max_books_per_visit:
            interesting_books = random.sample(interesting_books, self.max_books_per_visit)
        
        return interesting_books
    
    def attempt_purchase(self, book: BookAgent) -> bool:
        """
        Attempt to purchase a book based on customer behavior and budget.
        Enhanced with SWRL rule integration for semantic validation.
        
        Args:
            book: BookAgent to purchase
            
        Returns:
            bool: True if purchase successful
        """
        # Check budget
        if book.price > self.budget:
            logger.debug(f"{self.name} cannot afford '{book.title}' (Rs. {book.price})")
            return False
        
        # Check availability - use SWRL if available
        if SWRL_ENABLED:
            ontology_stock = get_swrl_stock_level(book.title)
            if ontology_stock is not None and ontology_stock <= 0:
                logger.debug(f"'{book.title}' is out of stock according to ontology")
                return False
        elif not book.is_available():
            logger.debug(f"'{book.title}' is out of stock")
            return False
        
        # Behavioral purchase decision
        if random.random() > self.purchase_probability:
            logger.debug(f"{self.name} decided not to purchase '{book.title}'")
            return False
        
        # Attempt purchase with SWRL integration
        purchase_success = False
        
        if SWRL_ENABLED:
            # Use SWRL purchase rule for semantic validation
            swrl_success, swrl_message = apply_swrl_purchase(
                self.name, book.title, self.unique_id, book.unique_id, 1
            )
            if swrl_success:
                # Also update Mesa agent state
                purchase_success = book.purchase(1)
                if not purchase_success:
                    logger.warning(f"Mesa purchase failed after SWRL success for '{book.title}'")
                else:
                    logger.debug(f"SWRL purchase successful: {swrl_message}")
            else:
                logger.debug(f"SWRL purchase failed: {swrl_message}")
        else:
            # Fallback to regular Mesa purchase
            purchase_success = book.purchase(1)
        
        if purchase_success:
            # Update customer state
            self.budget -= book.price
            self.total_spent += book.price
            
            # Record purchase
            purchase = PurchaseRecord(
                customer_id=self.unique_id,
                book_id=book.unique_id,
                book_title=book.title,
                price=book.price,
                quantity=1,
                timestamp=self.model.current_step
            )
            self.purchase_history.append(purchase)
            
            # Notify model about purchase
            self.model.record_purchase(purchase)
            
            # Update purchase probability (satisfaction effect)
            self.purchase_probability = min(0.9, self.purchase_probability * 1.1)
            
            logger.info(f"{self.name} purchased '{book.title}' for Rs. {book.price}" +
                       (" [SWRL-validated]" if SWRL_ENABLED else ""))
            return True
        
        return False
    
    def get_customer_info(self) -> Dict[str, Any]:
        """Return comprehensive customer information"""
        return {
            'id': self.unique_id,
            'name': self.name,
            'email': self.email,
            'customer_id': self.customer_id,
            'budget': self.budget,
            'initial_budget': self.initial_budget,
            'total_spent': self.total_spent,
            'behavior': self.behavior.value,
            'preferred_genres': self.preferred_genres,
            'purchase_count': len(self.purchase_history),
            'browsed_books_count': len(set(self.browsed_books)),
            'visit_count': self.visit_count,
            'is_active': self.is_active
        }
    
    def receive_message(self, message):
        """
        Handle incoming messages from the message bus.
        
        Args:
            message: Message object from communication system
        """
        try:
            # Import here to avoid circular imports
            from communication.message_bus import MessageType
            
            if message.message_type == MessageType.PRICE_UPDATE:
                # Handle price update notifications
                book_title = message.content.get('book_title')
                new_price = message.content.get('new_price')
                if book_title and new_price:
                    logger.info(f"Customer {self.name} notified: '{book_title}' price changed to Rs. {new_price}")
                    # Adjust purchase probability based on price change
                    if new_price < message.content.get('old_price', new_price):
                        self.purchase_probability = min(0.9, self.purchase_probability * 1.1)
            
            elif message.message_type == MessageType.SYSTEM_NOTIFICATION:
                # Handle general system notifications
                notification = message.content.get('notification', '')
                logger.debug(f"Customer {self.name} received notification: {notification}")
            
            elif message.message_type == MessageType.RESTOCK_ALERT:
                # Handle restock notifications for books they're interested in
                book_title = message.content.get('book_title')
                if book_title:
                    # Check if this book matches customer preferences
                    books = self.model.get_available_books()
                    for book in books:
                        if (book.title == book_title and 
                            book.genre in self.preferred_genres and
                            book.price <= self.budget):
                            # Increase interest in visiting the store
                            self.purchase_probability = min(0.9, self.purchase_probability * 1.05)
                            logger.debug(f"Customer {self.name} interested in restocked '{book_title}'")
                            break
            
        except Exception as e:
            logger.error(f"Error processing message in CustomerAgent '{self.name}': {e}")
    
    def step(self):
        """
        CustomerAgent step behavior - browse books and attempt purchases.
        Performed each simulation tick when customer is active.
        """
        if not self.is_active or self.budget < 5.0:  # Minimum budget threshold
            self.is_active = False
            return
        
        self.visit_count += 1
        
        # Browse available books
        interesting_books = self.browse_books()
        
        if not interesting_books:
            logger.debug(f"{self.name} found no interesting books this step")
            return
        
        # Attempt to purchase books
        purchases_this_step = 0
        max_purchases = min(len(interesting_books), self.max_books_per_visit)
        
        for book in random.sample(interesting_books, min(len(interesting_books), max_purchases)):
            if purchases_this_step >= max_purchases:
                break
                
            if self.attempt_purchase(book):
                purchases_this_step += 1
                
                # Chance to stop shopping after successful purchase
                if random.random() < 0.4:
                    break

class EmployeeAgent(Agent):
    """
    EmployeeAgent is responsible for restocking when inventory is low.
    Monitors stock levels and manages inventory operations.
    """
    
    def __init__(self, unique_id: int, model, name: str, employee_id: str = None,
                 role: EmployeeRole = EmployeeRole.INVENTORY_CLERK, 
                 efficiency: float = 0.8, work_schedule: List[int] = None):
        """
        Initialize an EmployeeAgent with role and work parameters.
        
        Args:
            unique_id: Unique identifier for the agent
            model: Reference to the simulation model
            name: Employee name
            employee_id: Employee ID code
            role: Employee role/position
            efficiency: Work efficiency factor (0.0-1.0)
            work_schedule: List of hours when employee works (0-23)
        """
        super().__init__(model)
        self.unique_id = unique_id
        
        # Employee identity
        self.name = name
        self.employee_id = employee_id or f"EMP{unique_id:03d}"
        self.role = role
        
        # Work parameters
        self.efficiency = max(0.1, min(1.0, efficiency))
        self.work_schedule = work_schedule or list(range(9, 17))  # 9 AM to 5 PM
        
        # Role-specific parameters
        self.restock_capability = self._get_restock_capability()
        self.max_restocks_per_step = self._get_max_restocks()
        self.monitoring_frequency = self._get_monitoring_frequency()
        
        # Work tracking
        self.restock_history: List[RestockRecord] = []
        self.books_restocked = 0
        self.total_items_restocked = 0
        self.work_steps = 0
        
        # Agent state
        self.agent_type = AgentType.EMPLOYEE
        self.is_working = True
        self.current_task = "monitoring"
        
        logger.info(f"EmployeeAgent created: {self.name} ({self.role.value}) - Efficiency: {self.efficiency}")
    
    def _get_restock_capability(self) -> int:
        """Get restock capability based on role"""
        capabilities = {
            EmployeeRole.MANAGER: 50,
            EmployeeRole.INVENTORY_CLERK: 30,
            EmployeeRole.SALES_ASSOCIATE: 15
        }
        return int(capabilities.get(self.role, 20) * self.efficiency)
    
    def _get_max_restocks(self) -> int:
        """Get maximum restocks per step based on role"""
        max_restocks = {
            EmployeeRole.MANAGER: 5,
            EmployeeRole.INVENTORY_CLERK: 3,
            EmployeeRole.SALES_ASSOCIATE: 1
        }
        return max_restocks.get(self.role, 2)
    
    def _get_monitoring_frequency(self) -> float:
        """Get how often employee monitors inventory (0.0-1.0)"""
        frequencies = {
            EmployeeRole.MANAGER: 0.9,
            EmployeeRole.INVENTORY_CLERK: 1.0,
            EmployeeRole.SALES_ASSOCIATE: 0.3
        }
        return frequencies.get(self.role, 0.5)
    
    def is_working_now(self) -> bool:
        """Check if employee is currently working based on schedule"""
        # FIXED: For simulation purposes, treat all steps as working hours
        # The 24-hour modulo caused employees to be off-duty most of the time
        # causing restocks to never happen and purchases to stop after initial stock depletion
        return self.is_working  # Always working during simulation
        
        # Original buggy code (kept for reference):
        # current_hour = self.model.current_step % 24
        # return current_hour in self.work_schedule and self.is_working
    
    def monitor_inventory(self) -> List[BookAgent]:
        """
        Check all books and identify those needing restocking.
        Enhanced with SWRL rule integration for intelligent stock monitoring.
        
        Returns:
            List[BookAgent]: Books that need restocking
        """
        if random.random() > self.monitoring_frequency:
            return []
        
        low_stock_books = []
        
        # Use SWRL restock alerts if available
        if SWRL_ENABLED:
            try:
                ontology_alerts = get_swrl_restock_alerts()
                all_books = self.model.get_all_books()
                
                # Cross-reference SWRL alerts with Mesa agents
                for alert in ontology_alerts:
                    book_title = alert.get('title', '')
                    for book in all_books:
                        if book.title == book_title:
                            low_stock_books.append(book)
                            logger.debug(f"SWRL identified '{book_title}' for restock: "
                                       f"{alert.get('current_stock', 0)}/{alert.get('threshold', 0)}")
                            break
                
                # Also check traditional low stock as fallback
                for book in all_books:
                    if book.is_low_stock() and book not in low_stock_books:
                        low_stock_books.append(book)
                        
            except Exception as e:
                logger.warning(f"SWRL monitoring failed, using traditional method: {e}")
                # Fallback to traditional monitoring
                all_books = self.model.get_all_books()
                for book in all_books:
                    if book.is_low_stock():
                        low_stock_books.append(book)
        else:
            # Traditional monitoring when SWRL not available
            all_books = self.model.get_all_books()
            for book in all_books:
                if book.is_low_stock():
                    low_stock_books.append(book)
        
        if low_stock_books:
            self.current_task = "restocking"
            logger.debug(f"{self.name} identified {len(low_stock_books)} books needing restock" +
                        (" [SWRL-guided]" if SWRL_ENABLED else ""))
        
        return low_stock_books
    
    def restock_book(self, book: BookAgent) -> bool:
        """
        Restock a specific book based on employee capability.
        Enhanced with SWRL rule integration for semantic validation.
        
        Args:
            book: BookAgent to restock
            
        Returns:
            bool: True if restocking successful
        """
        if not self.is_working_now():
            return False
        
        # Calculate restock quantity based on employee capability and book needs
        base_restock = book.reorder_quantity
        employee_factor = self.restock_capability / 30.0  # Normalize to reasonable range
        efficiency_factor = self.efficiency
        
        restock_quantity = int(base_restock * employee_factor * efficiency_factor)
        restock_quantity = max(1, min(restock_quantity, 50))  # Reasonable bounds
        
        # Perform restock - SWRL disabled to prevent infinite loop
        new_total = book.restock(restock_quantity)
        
        # Verify restock was successful
        if new_total < book.quantity - restock_quantity:
            return False
        
        # Record restock activity
        restock_record = RestockRecord(
            employee_id=self.unique_id,
            book_id=book.unique_id,
            book_title=book.title,
            quantity_added=restock_quantity,
            new_total=new_total,
            timestamp=self.model.current_step
        )
        
        self.restock_history.append(restock_record)
        self.books_restocked += 1
        self.total_items_restocked += restock_quantity
        
        # Notify model about restock
        self.model.record_restock(restock_record)
        
        logger.info(f"{self.name} restocked {restock_quantity}x '{book.title}' (Total: {new_total})")
        return True
    
    def get_employee_info(self) -> Dict[str, Any]:
        """Return comprehensive employee information"""
        return {
            'id': self.unique_id,
            'name': self.name,
            'employee_id': self.employee_id,
            'role': self.role.value,
            'efficiency': self.efficiency,
            'restock_capability': self.restock_capability,
            'books_restocked': self.books_restocked,
            'total_items_restocked': self.total_items_restocked,
            'work_steps': self.work_steps,
            'is_working': self.is_working,
            'current_task': self.current_task,
            'work_schedule': self.work_schedule
        }
    
    def receive_message(self, message):
        """
        Handle incoming messages from the message bus.
        
        Args:
            message: Message object from communication system
        """
        try:
            # Import here to avoid circular imports
            from communication.message_bus import MessageType
            
            if message.message_type == MessageType.RESTOCK_ALERT:
                # Handle restock alerts - high priority task
                book_title = message.content.get('book_title')
                current_stock = message.content.get('current_stock', 0)
                threshold = message.content.get('threshold', 0)
                
                if book_title and current_stock <= threshold:
                    # Find the book and check if it STILL needs restocking
                    all_books = self.model.get_all_books()
                    target_book = next((book for book in all_books if book.title == book_title), None)
                    
                    if target_book and self.is_working_now():
                        # FIXED: Check if book STILL needs restocking (avoid duplicate restock)
                        if target_book.is_low_stock():
                            logger.info(f"Employee {self.name} received urgent restock alert for '{book_title}' "
                                      f"(Current stock: {target_book.quantity}/{threshold})")
                            # Immediate restock action
                            self.restock_book(target_book)
                        else:
                            logger.debug(f"Employee {self.name} skipped restock alert for '{book_title}' - already restocked (Stock: {target_book.quantity})")
            
            elif message.message_type == MessageType.EMPLOYEE_TASK:
                # Handle specific task assignments
                task_type = message.content.get('task_type')
                book_title = message.content.get('book_title')
                details = message.content.get('details', {})
                
                if task_type == 'restock' and book_title:
                    all_books = self.model.get_all_books()
                    target_book = next((book for book in all_books if book.title == book_title), None)
                    
                    if target_book and self.is_working_now():
                        logger.info(f"Employee {self.name} assigned task: {task_type} - '{book_title}'")
                        self.current_task = f"assigned_restock_{book_title}"
                        self.restock_book(target_book)
                
                elif task_type == 'inventory_check':
                    logger.info(f"Employee {self.name} assigned inventory check task")
                    self.current_task = "inventory_check"
                    # Trigger comprehensive inventory monitoring
                    self.monitor_inventory()
            
            elif message.message_type == MessageType.LOW_STOCK_WARNING:
                # Handle low stock warnings
                book_title = message.content.get('book_title')
                if book_title and self.role in [EmployeeRole.MANAGER, EmployeeRole.INVENTORY_CLERK]:
                    logger.debug(f"Employee {self.name} received low stock warning for '{book_title}'")
                    # Add to monitoring priority
                    self.current_task = "priority_monitoring"
            
            elif message.message_type == MessageType.EMERGENCY_ALERT:
                # Handle emergency situations (e.g., system failures)
                alert_type = message.content.get('alert_type')
                if alert_type and self.role == EmployeeRole.MANAGER:
                    logger.warning(f"Manager {self.name} received emergency alert: {alert_type}")
                    self.current_task = f"emergency_{alert_type}"
            
        except Exception as e:
            logger.error(f"Error processing message in EmployeeAgent '{self.name}': {e}")
    
    def step(self):
        """
        EmployeeAgent step behavior - monitor inventory and restock when needed.
        Performed each simulation tick during work hours.
        """
        if not self.is_working_now():
            self.current_task = "off_duty"
            return
        
        self.work_steps += 1
        self.current_task = "monitoring"
        
        # Monitor inventory for low stock items
        low_stock_books = self.monitor_inventory()
        
        if not low_stock_books:
            self.current_task = "idle"
            return
        
        # Restock books (limited by capability)
        restocks_this_step = 0
        
        # Prioritize books by how low their stock is
        low_stock_books.sort(key=lambda x: x.quantity)
        
        for book in low_stock_books:
            if restocks_this_step >= self.max_restocks_per_step:
                break
            
            if self.restock_book(book):
                restocks_this_step += 1
        
        if restocks_this_step == 0:
            self.current_task = "idle"

# Step 3: Integration Helper Functions

def create_sample_agents(model) -> Dict[str, List[Agent]]:
    """
    Create sample agents for testing and demonstration.
    
    Args:
        model: The simulation model instance
        
    Returns:
        Dict containing lists of created agents by type
    """
    agents = {
        'books': [],
        'customers': [],
        'employees': []
    }
    
    # Sample books data
    book_data = [
        {"title": "1984", "author": "George Orwell", "genre": "Dystopian Fiction", "price": 19.99, "initial_quantity": 15},
        {"title": "Pride and Prejudice", "author": "Jane Austen", "genre": "Romance", "price": 14.99, "initial_quantity": 8},
        {"title": "Python Programming", "author": "John Smith", "genre": "Technology", "price": 45.99, "initial_quantity": 12},
        {"title": "The Great Gatsby", "author": "F. Scott Fitzgerald", "genre": "Fiction", "price": 16.99, "initial_quantity": 20},
        {"title": "To Kill a Mockingbird", "author": "Harper Lee", "genre": "Fiction", "price": 18.99, "initial_quantity": 5}
    ]
    
    # Create BookAgents
    for i, book_info in enumerate(book_data, 1):
        book_agent = BookAgent(
            unique_id=i,
            model=model,
            **book_info
        )
        agents['books'].append(book_agent)
    
    # Create CustomerAgents
    customer_data = [
        {"name": "Alice Johnson", "budget": 75.0, "behavior": CustomerBehavior.BUYER, "preferred_genres": ["Fiction", "Romance"]},
        {"name": "Bob Wilson", "budget": 120.0, "behavior": CustomerBehavior.RESEARCHER, "preferred_genres": ["Technology", "Fiction"]},
        {"name": "Carol Davis", "budget": 50.0, "behavior": CustomerBehavior.BROWSER, "preferred_genres": ["Romance", "Fiction"]},
        {"name": "David Brown", "budget": 200.0, "behavior": CustomerBehavior.BUYER, "preferred_genres": ["Technology", "Dystopian Fiction"]}
    ]
    
    for i, customer_info in enumerate(customer_data, 101):
        customer_agent = CustomerAgent(
            unique_id=i,
            model=model,
            **customer_info
        )
        agents['customers'].append(customer_agent)
    
    # Create EmployeeAgents
    employee_data = [
        {"name": "Sarah Manager", "role": EmployeeRole.MANAGER, "efficiency": 0.9},
        {"name": "Mike Inventory", "role": EmployeeRole.INVENTORY_CLERK, "efficiency": 0.8},
        {"name": "Lisa Sales", "role": EmployeeRole.SALES_ASSOCIATE, "efficiency": 0.7}
    ]
    
    for i, employee_info in enumerate(employee_data, 201):
        employee_agent = EmployeeAgent(
            unique_id=i,
            model=model,
            **employee_info
        )
        agents['employees'].append(employee_agent)
    
    return agents

# Placeholder for communication integration
def integrate_with_ontology(agent: Agent, ontology_instance) -> None:
    """
    Placeholder function for integrating agents with the ontology system.
    
    Args:
        agent: The agent to integrate
        ontology_instance: The ontology instance from ontology.py
    """
    # TODO: Implement ontology integration
    # This will connect agent actions with semantic knowledge
    pass

def setup_message_bus_communication(agents: List[Agent]) -> None:
    """
    Placeholder function for setting up message bus communication between agents.
    
    Args:
        agents: List of agents to connect to the message bus
    """
    # TODO: Implement message bus integration
    # This will enable agents to communicate with each other
    pass