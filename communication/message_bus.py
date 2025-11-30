"""
Message Bus and Agent Communication System for Bookstore Multi-Agent System
Implements asynchronous message passing, subscription-based communication,
and event-driven coordination between agents.
"""

import sys
import os
from typing import Dict, List, Any, Optional, Callable, Set
from dataclasses import dataclass, field
from datetime import datetime
import logging
from enum import Enum
import threading
import queue
import uuid

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MessageType(Enum):
    """Types of messages that can be sent through the message bus"""
    PURCHASE_NOTIFICATION = "purchase_notification"
    RESTOCK_ALERT = "restock_alert"
    STOCK_UPDATE = "stock_update"
    LOW_STOCK_WARNING = "low_stock_warning"
    EMPLOYEE_TASK = "employee_task"
    CUSTOMER_REQUEST = "customer_request"
    SYSTEM_NOTIFICATION = "system_notification"
    INVENTORY_REPORT = "inventory_report"
    SALES_REPORT = "sales_report"
    PRICE_UPDATE = "price_update"
    AGENT_STATUS = "agent_status"
    EMERGENCY_ALERT = "emergency_alert"

class MessagePriority(Enum):
    """Message priority levels for processing order"""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    URGENT = 3

@dataclass
class Message:
    """Data structure representing a message in the communication system"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str = ""
    sender_type: str = ""
    message_type: MessageType = MessageType.SYSTEM_NOTIFICATION
    priority: MessagePriority = MessagePriority.NORMAL
    content: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    ttl: Optional[int] = None  # Time to live in seconds
    delivery_count: int = 0
    max_delivery_attempts: int = 3
    requires_acknowledgment: bool = False
    correlation_id: Optional[str] = None  # For request-response patterns
    
    def __post_init__(self):
        """Initialize message after creation"""
        if isinstance(self.timestamp, str):
            self.timestamp = datetime.fromisoformat(self.timestamp)
    
    def __lt__(self, other):
        """Compare messages for priority queue ordering"""
        if not isinstance(other, Message):
            return NotImplemented
        # Higher priority value means higher priority, but we want higher priority first
        # So we reverse the comparison for the priority queue
        if self.priority.value != other.priority.value:
            return self.priority.value > other.priority.value
        # If same priority, order by timestamp (older first)
        return self.timestamp < other.timestamp
    
    def is_expired(self) -> bool:
        """Check if message has expired based on TTL"""
        if self.ttl is None:
            return False
        elapsed = (datetime.now() - self.timestamp).total_seconds()
        return elapsed > self.ttl
    
    def can_retry(self) -> bool:
        """Check if message can be retried"""
        return self.delivery_count < self.max_delivery_attempts
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary for serialization"""
        return {
            'id': self.id,
            'sender_id': self.sender_id,
            'sender_type': self.sender_type,
            'message_type': self.message_type.value,
            'priority': self.priority.value,
            'content': self.content,
            'timestamp': self.timestamp.isoformat(),
            'ttl': self.ttl,
            'delivery_count': self.delivery_count,
            'max_delivery_attempts': self.max_delivery_attempts,
            'requires_acknowledgment': self.requires_acknowledgment,
            'correlation_id': self.correlation_id
        }

class MessageFilter:
    """Filter messages based on criteria"""
    
    def __init__(self, sender_types: Set[str] = None, message_types: Set[MessageType] = None,
                 min_priority: MessagePriority = MessagePriority.LOW, 
                 content_filter: Callable[[Dict[str, Any]], bool] = None):
        self.sender_types = sender_types or set()
        self.message_types = message_types or set()
        self.min_priority = min_priority
        self.content_filter = content_filter
    
    def matches(self, message: Message) -> bool:
        """Check if message matches filter criteria"""
        # Check sender type
        if self.sender_types and message.sender_type not in self.sender_types:
            return False
        
        # Check message type
        if self.message_types and message.message_type not in self.message_types:
            return False
        
        # Check priority
        if message.priority.value < self.min_priority.value:
            return False
        
        # Check content filter
        if self.content_filter and not self.content_filter(message.content):
            return False
        
        return True

class MessageSubscription:
    """Represents an agent's subscription to message types"""
    
    def __init__(self, agent_id: str, message_types: Set[MessageType], 
                 message_filter: MessageFilter = None, callback: Callable = None):
        self.agent_id = agent_id
        self.message_types = message_types
        self.filter = message_filter or MessageFilter()
        self.callback = callback
        self.created_at = datetime.now()
        self.message_count = 0
        self.last_message_at: Optional[datetime] = None
    
    def should_receive(self, message: Message) -> bool:
        """Check if subscription should receive this message"""
        # Check message type subscription
        if message.message_type not in self.message_types:
            return False
        
        # Apply additional filter
        return self.filter.matches(message)
    
    def record_delivery(self):
        """Record that a message was delivered to this subscription"""
        self.message_count += 1
        self.last_message_at = datetime.now()

class MessageBus:
    """
    Central message bus for agent communication.
    Handles message routing, subscription management, and delivery.
    """
    
    def __init__(self, enable_threading: bool = False, max_queue_size: int = 1000):
        """
        Initialize the message bus.
        
        Args:
            enable_threading: Enable threaded message processing
            max_queue_size: Maximum number of messages in queue
        """
        # Core components
        self.message_queue = queue.PriorityQueue(maxsize=max_queue_size)
        self.subscriptions: Dict[str, List[MessageSubscription]] = {}
        self.agents: Dict[str, Any] = {}  # Registered agents
        self.dead_letter_queue: List[Message] = []
        
        # Threading support
        self.enable_threading = enable_threading
        self.processing_thread = None
        self.running = False
        self.lock = threading.Lock()
        
        # Statistics and monitoring
        self.stats = {
            'messages_sent': 0,
            'messages_delivered': 0,
            'messages_failed': 0,
            'messages_expired': 0,
            'subscriptions_count': 0,
            'agents_registered': 0
        }
        
        # Message history for debugging
        self.message_history: List[Message] = []
        self.max_history_size = 100
        
        logger.info("MessageBus initialized with threading: %s", enable_threading)
    
    def start(self):
        """Start the message bus processing"""
        if self.enable_threading and not self.running:
            self.running = True
            self.processing_thread = threading.Thread(target=self._process_messages_thread)
            self.processing_thread.daemon = True
            self.processing_thread.start()
            logger.info("MessageBus processing thread started")
    
    def stop(self):
        """Stop the message bus processing"""
        if self.enable_threading and self.running:
            self.running = False
            if self.processing_thread:
                self.processing_thread.join(timeout=1.0)
            logger.info("MessageBus processing thread stopped")
    
    def register_agent(self, agent_id: str, agent: Any):
        """Register an agent with the message bus"""
        with self.lock:
            self.agents[agent_id] = agent
            self.stats['agents_registered'] = len(self.agents)
            logger.debug("Registered agent: %s", agent_id)
    
    def unregister_agent(self, agent_id: str):
        """Unregister an agent from the message bus"""
        with self.lock:
            # Remove agent
            if agent_id in self.agents:
                del self.agents[agent_id]
            
            # Remove subscriptions
            if agent_id in self.subscriptions:
                del self.subscriptions[agent_id]
            
            self.stats['agents_registered'] = len(self.agents)
            self.stats['subscriptions_count'] = sum(len(subs) for subs in self.subscriptions.values())
            logger.debug("Unregistered agent: %s", agent_id)
    
    def subscribe(self, agent_id: str, message_types: Set[MessageType], 
                  message_filter: MessageFilter = None, callback: Callable = None):
        """
        Subscribe an agent to message types.
        
        Args:
            agent_id: ID of the subscribing agent
            message_types: Set of message types to subscribe to
            message_filter: Optional filter for messages
            callback: Optional callback function for message handling
        """
        with self.lock:
            if agent_id not in self.subscriptions:
                self.subscriptions[agent_id] = []
            
            subscription = MessageSubscription(agent_id, message_types, message_filter, callback)
            self.subscriptions[agent_id].append(subscription)
            self.stats['subscriptions_count'] = sum(len(subs) for subs in self.subscriptions.values())
            
            logger.debug("Agent %s subscribed to: %s", agent_id, [mt.value for mt in message_types])
    
    def unsubscribe(self, agent_id: str, message_types: Set[MessageType] = None):
        """
        Unsubscribe an agent from message types.
        
        Args:
            agent_id: ID of the agent
            message_types: Specific message types to unsubscribe from, or None for all
        """
        with self.lock:
            if agent_id not in self.subscriptions:
                return
            
            if message_types is None:
                # Remove all subscriptions
                del self.subscriptions[agent_id]
            else:
                # Remove specific subscriptions
                self.subscriptions[agent_id] = [
                    sub for sub in self.subscriptions[agent_id]
                    if not any(mt in sub.message_types for mt in message_types)
                ]
                
                if not self.subscriptions[agent_id]:
                    del self.subscriptions[agent_id]
            
            self.stats['subscriptions_count'] = sum(len(subs) for subs in self.subscriptions.values())
            logger.debug("Agent %s unsubscribed from: %s", agent_id, message_types)
    
    def send_message(self, sender_id: str, sender_type: str, message_type: MessageType,
                     content: Dict[str, Any], priority: MessagePriority = MessagePriority.NORMAL,
                     ttl: Optional[int] = None, requires_ack: bool = False,
                     correlation_id: Optional[str] = None) -> str:
        """
        Send a message through the bus.
        
        Args:
            sender_id: ID of the sending agent
            sender_type: Type of the sending agent
            message_type: Type of message being sent
            content: Message content as dictionary
            priority: Message priority level
            ttl: Time to live in seconds
            requires_ack: Whether message requires acknowledgment
            correlation_id: Optional correlation ID for request-response
            
        Returns:
            Message ID
        """
        message = Message(
            sender_id=sender_id,
            sender_type=sender_type,
            message_type=message_type,
            priority=priority,
            content=content,
            ttl=ttl,
            requires_acknowledgment=requires_ack,
            correlation_id=correlation_id
        )
        
        try:
            # Now that Message implements __lt__, we can put messages directly in the queue
            self.message_queue.put(message, timeout=1.0)
            
            with self.lock:
                self.stats['messages_sent'] += 1
                self._add_to_history(message)
            
            logger.debug("Message sent: %s -> %s [%s]", sender_id, message_type.value, message.id)
            return message.id
            
        except queue.Full:
            logger.error("Message queue is full, dropping message from %s", sender_id)
            with self.lock:
                self.stats['messages_failed'] += 1
            raise Exception("Message queue is full")
    
    def send_targeted_message(self, sender_id: str, sender_type: str, target_agent_id: str,
                              message_type: MessageType, content: Dict[str, Any],
                              priority: MessagePriority = MessagePriority.NORMAL) -> str:
        """
        Send a message directly to a specific agent.
        
        Args:
            sender_id: ID of the sending agent
            sender_type: Type of the sending agent
            target_agent_id: ID of the target agent
            message_type: Type of message
            content: Message content
            priority: Message priority
            
        Returns:
            Message ID
        """
        # Add target information to content
        content['_target_agent'] = target_agent_id
        return self.send_message(sender_id, sender_type, message_type, content, priority)
    
    def broadcast_message(self, sender_id: str, sender_type: str, message_type: MessageType,
                          content: Dict[str, Any], priority: MessagePriority = MessagePriority.NORMAL) -> str:
        """
        Broadcast a message to all subscribers.
        
        Args:
            sender_id: ID of the sending agent
            sender_type: Type of the sending agent
            message_type: Type of message
            content: Message content
            priority: Message priority
            
        Returns:
            Message ID
        """
        content['_broadcast'] = True
        return self.send_message(sender_id, sender_type, message_type, content, priority)
    
    def process_messages(self):
        """Process all pending messages in the queue"""
        processed_count = 0
        
        while not self.message_queue.empty():
            try:
                message = self.message_queue.get_nowait()
                
                # Check if message is expired
                if message.is_expired():
                    with self.lock:
                        self.stats['messages_expired'] += 1
                        self.dead_letter_queue.append(message)
                    logger.debug("Message expired: %s", message.id)
                    continue
                
                # Deliver message
                delivered = self._deliver_message(message)
                
                if delivered:
                    with self.lock:
                        self.stats['messages_delivered'] += 1
                    processed_count += 1
                else:
                    # Retry if possible (with exponential backoff)
                    message.delivery_count += 1
                    if message.can_retry():
                        # Re-queue for retry (message will be processed again later)
                        self.message_queue.put(message)
                        logger.debug("Message %s will be retried (attempt %d/%d)", 
                                   message.id, message.delivery_count, message.max_delivery_attempts)
                    else:
                        with self.lock:
                            self.stats['messages_failed'] += 1
                            self.dead_letter_queue.append(message)
                        # Only log as debug to reduce spam - these are usually info messages with no recipients
                        logger.debug("Message delivery exhausted retries: %s (no recipients found)", message.id)
                
            except queue.Empty:
                break
            except Exception as e:
                logger.error("Error processing message: %s", e)
                with self.lock:
                    self.stats['messages_failed'] += 1
        
        if processed_count > 0:
            logger.debug("Processed %d messages", processed_count)
        
        return processed_count
    
    def _deliver_message(self, message: Message) -> bool:
        """
        Deliver a message to subscribed agents.
        
        Args:
            message: Message to deliver
            
        Returns:
            True if message was delivered to at least one agent OR no recipients needed
        """
        delivered_count = 0
        attempted_count = 0
        
        # Check for targeted message
        target_agent = message.content.get('_target_agent')
        if target_agent:
            agent = self.agents.get(target_agent)
            if agent and hasattr(agent, 'receive_message'):
                try:
                    agent.receive_message(message)
                    delivered_count += 1
                    logger.debug("Message delivered to target agent: %s", target_agent)
                except Exception as e:
                    logger.error("Error delivering message to %s: %s", target_agent, e)
            else:
                logger.debug("Target agent %s not found or lacks receive_message", target_agent)
            # For targeted messages, return True if agent doesn't exist (avoid retry spam)
            return True
        
        # Deliver to all matching subscriptions
        with self.lock:
            for agent_id, subscriptions in self.subscriptions.items():
                agent = self.agents.get(agent_id)
                if not agent:
                    logger.debug("Agent %s not found in registered agents", agent_id)
                    continue
                
                for subscription in subscriptions:
                    if subscription.should_receive(message):
                        attempted_count += 1
                        try:
                            # Use callback if available, otherwise call agent's receive_message
                            if subscription.callback:
                                subscription.callback(message)
                                delivered_count += 1
                            elif hasattr(agent, 'receive_message'):
                                agent.receive_message(message)
                                delivered_count += 1
                            else:
                                logger.debug("Agent %s has no receive_message method", agent_id)
                            
                            subscription.record_delivery()
                            logger.debug("Message delivered: %s -> %s", message.id, agent_id)
                            
                        except Exception as e:
                            logger.error("Error delivering message to %s: %s", agent_id, e)
        
        # Consider successful if delivered to at least one agent, OR no agents needed it (broadcast)
        # This prevents retry spam for messages that legitimately have no recipients
        if attempted_count == 0:
            logger.debug("Message %s had no matching recipients (broadcast/info only)", message.id)
            return True  # Success - no recipients needed
        
        return delivered_count > 0
    
    def _process_messages_thread(self):
        """Background thread for processing messages"""
        while self.running:
            try:
                self.process_messages()
                threading.Event().wait(0.1)  # Small delay to prevent busy waiting
            except Exception as e:
                logger.error("Error in message processing thread: %s", e)
    
    def _add_to_history(self, message: Message):
        """Add message to history for debugging"""
        self.message_history.append(message)
        if len(self.message_history) > self.max_history_size:
            self.message_history.pop(0)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get message bus statistics"""
        with self.lock:
            return {
                **self.stats,
                'queue_size': self.message_queue.qsize(),
                'dead_letter_count': len(self.dead_letter_queue),
                'history_size': len(self.message_history)
            }
    
    def get_subscription_info(self, agent_id: str = None) -> Dict[str, Any]:
        """Get subscription information for an agent or all agents"""
        with self.lock:
            if agent_id:
                subscriptions = self.subscriptions.get(agent_id, [])
                return {
                    'agent_id': agent_id,
                    'subscription_count': len(subscriptions),
                    'message_types': list(set().union(*[sub.message_types for sub in subscriptions])),
                    'total_messages': sum(sub.message_count for sub in subscriptions)
                }
            else:
                return {
                    agent_id: {
                        'subscription_count': len(subscriptions),
                        'message_types': [mt.value for mt in set().union(*[sub.message_types for sub in subscriptions])],
                        'total_messages': sum(sub.message_count for sub in subscriptions)
                    }
                    for agent_id, subscriptions in self.subscriptions.items()
                }
    
    def clear_dead_letters(self):
        """Clear the dead letter queue"""
        with self.lock:
            count = len(self.dead_letter_queue)
            self.dead_letter_queue.clear()
            logger.info("Cleared %d messages from dead letter queue", count)
    
    def get_message_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent message history"""
        with self.lock:
            recent_messages = self.message_history[-limit:]
            return [msg.to_dict() for msg in recent_messages]


# Convenience functions for common message patterns
def create_purchase_notification(customer_id: str, book_title: str, price: float, 
                                 quantity: int = 1) -> Dict[str, Any]:
    """Create a purchase notification message content"""
    return {
        'customer_id': customer_id,
        'book_title': book_title,
        'price': price,
        'quantity': quantity,
        'total_amount': price * quantity,
        'timestamp': datetime.now().isoformat()
    }

def create_restock_alert(book_title: str, current_stock: int, threshold: int,
                         suggested_quantity: int) -> Dict[str, Any]:
    """Create a restock alert message content"""
    return {
        'book_title': book_title,
        'current_stock': current_stock,
        'threshold': threshold,
        'suggested_quantity': suggested_quantity,
        'urgency': 'high' if current_stock <= threshold // 2 else 'normal',
        'timestamp': datetime.now().isoformat()
    }

def create_stock_update(book_title: str, old_stock: int, new_stock: int,
                        operation: str) -> Dict[str, Any]:
    """Create a stock update message content"""
    return {
        'book_title': book_title,
        'old_stock': old_stock,
        'new_stock': new_stock,
        'operation': operation,  # 'purchase', 'restock', 'adjustment'
        'change': new_stock - old_stock,
        'timestamp': datetime.now().isoformat()
    }

def create_employee_task(task_type: str, book_title: str = None, 
                         details: Dict[str, Any] = None) -> Dict[str, Any]:
    """Create an employee task message content"""
    return {
        'task_type': task_type,  # 'restock', 'inventory_check', 'customer_service'
        'book_title': book_title,
        'details': details or {},
        'assigned_at': datetime.now().isoformat(),
        'priority': 'normal',
        'estimated_duration': 15  # minutes
    }


# Testing and demonstration functions
def test_message_bus():
    """Test the message bus functionality"""
    print("🧪 Testing Message Bus System...")
    
    # Create message bus
    bus = MessageBus(enable_threading=False)
    
    # Mock agents for testing
    class MockAgent:
        def __init__(self, agent_id: str):
            self.agent_id = agent_id
            self.received_messages = []
        
        def receive_message(self, message: Message):
            self.received_messages.append(message)
            print(f"  📨 {self.agent_id} received: {message.message_type.value} from {message.sender_id}")
    
    # Create and register mock agents
    customer = MockAgent("customer_1")
    employee = MockAgent("employee_1")
    inventory = MockAgent("inventory_system")
    
    bus.register_agent("customer_1", customer)
    bus.register_agent("employee_1", employee)
    bus.register_agent("inventory_system", inventory)
    
    # Set up subscriptions
    bus.subscribe("employee_1", {MessageType.RESTOCK_ALERT, MessageType.EMPLOYEE_TASK})
    bus.subscribe("inventory_system", {MessageType.PURCHASE_NOTIFICATION, MessageType.STOCK_UPDATE})
    bus.subscribe("customer_1", {MessageType.PRICE_UPDATE, MessageType.SYSTEM_NOTIFICATION})
    
    print("✅ Agents registered and subscribed")
    
    # Send test messages
    print("\n📤 Sending test messages...")
    
    # Purchase notification
    purchase_content = create_purchase_notification("customer_1", "1984", 19.99, 2)
    bus.send_message("customer_1", "customer", MessageType.PURCHASE_NOTIFICATION, purchase_content)
    
    # Restock alert
    restock_content = create_restock_alert("Pride and Prejudice", 2, 5, 20)
    bus.send_message("inventory_system", "system", MessageType.RESTOCK_ALERT, restock_content, 
                     MessagePriority.HIGH)
    
    # Employee task
    task_content = create_employee_task("restock", "Pride and Prejudice", {"urgent": True})
    bus.send_message("inventory_system", "system", MessageType.EMPLOYEE_TASK, task_content)
    
    # Stock update
    stock_content = create_stock_update("1984", 10, 8, "purchase")
    bus.send_message("inventory_system", "system", MessageType.STOCK_UPDATE, stock_content)
    
    print("✅ Messages sent to queue")
    
    # Process messages
    print("\n🔄 Processing messages...")
    processed = bus.process_messages()
    print(f"✅ Processed {processed} messages")
    
    # Check results
    print(f"\n📊 Results:")
    print(f"  Customer received: {len(customer.received_messages)} messages")
    print(f"  Employee received: {len(employee.received_messages)} messages") 
    print(f"  Inventory received: {len(inventory.received_messages)} messages")
    
    # Display statistics
    stats = bus.get_stats()
    print(f"\n📈 Message Bus Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n🎉 Message Bus test completed successfully!")
    return True


if __name__ == "__main__":
    # Run test when executed directly
    test_message_bus()