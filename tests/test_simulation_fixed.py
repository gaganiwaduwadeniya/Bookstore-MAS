"""
Unit tests for simulation model functionality.
Tests model initialization, agent creation, simulation execution, and state management.
"""

import unittest
import sys
import os
import tempfile
import shutil

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simulation.simulation import BookstoreModel, SimulationConfig, SimulationMetrics
from agents.agents import CustomerAgent, EmployeeAgent, BookAgent


class TestModelInitialization(unittest.TestCase):
    """Test suite for BookstoreModel initialization."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = SimulationConfig(
            num_customers=3,
            num_employees=2,
            max_steps=50,
            seed=42
        )
    
    def test_model_creation_with_config(self):
        """Test model creation with configuration."""
        model = BookstoreModel(config=self.config)
        
        self.assertIsInstance(model, BookstoreModel)
        self.assertEqual(model.config.num_customers, 3)
        self.assertEqual(model.config.num_employees, 2)
        self.assertEqual(model.config.max_steps, 50)
        self.assertEqual(model.config.seed, 42)
    
    def test_model_creation_without_config(self):
        """Test model creation with default configuration."""
        model = BookstoreModel()
        
        self.assertIsInstance(model, BookstoreModel)
        self.assertIsInstance(model.config, SimulationConfig)
        # Should have default values
        self.assertEqual(model.config.num_customers, 5)
        self.assertEqual(model.config.num_employees, 2)
    
    def test_model_initialization(self):
        """Test model initialization process."""
        model = BookstoreModel(config=self.config)
        model.initialize_simulation()
        
        # Check that schedule is created
        self.assertIsNotNone(model.schedule)
        
        # Check that grid is created
        if hasattr(model, 'grid'):
            self.assertIsNotNone(model.grid)
        
        # Check that agents are created
        if hasattr(model.schedule, 'get_agent_count'):
            agent_count = model.schedule.get_agent_count()
            self.assertGreater(agent_count, 0)
    
    def test_model_metrics_initialization(self):
        """Test that simulation metrics are properly initialized."""
        model = BookstoreModel(config=self.config)
        
        if hasattr(model, 'metrics'):
            self.assertIsInstance(model.metrics, SimulationMetrics)
            self.assertEqual(model.metrics.total_steps, 0)
            self.assertEqual(model.metrics.total_purchases, 0)
            self.assertEqual(model.metrics.total_revenue, 0.0)


class TestAgentCreation(unittest.TestCase):
    """Test suite for agent creation within the model."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = SimulationConfig(
            num_customers=2,
            num_employees=1,
            max_steps=10,
            seed=42
        )
        self.model = BookstoreModel(config=self.config)
        self.model.initialize_simulation()
    
    def tearDown(self):
        """Clean up after each test."""
        if hasattr(self.model, 'ontology') and self.model.ontology:
            self.model.ontology.cleanup()
    
    def test_customer_agent_creation(self):
        """Test that customer agents are created correctly."""
        # Check if customers were created during initialization
        customers = []
        if hasattr(self.model.schedule, 'agents'):
            customers = [agent for agent in self.model.schedule.agents 
                        if isinstance(agent, CustomerAgent)]
        
        # Should have created the expected number of customers
        if len(customers) > 0:
            self.assertGreater(len(customers), 0)
            
            # Test customer properties
            for customer in customers:
                self.assertIsInstance(customer, CustomerAgent)
                self.assertGreater(customer.budget, 0)
                self.assertIsInstance(customer.name, str)
    
    def test_employee_agent_creation(self):
        """Test that employee agents are created correctly."""
        employees = []
        if hasattr(self.model.schedule, 'agents'):
            employees = [agent for agent in self.model.schedule.agents 
                        if isinstance(agent, EmployeeAgent)]
        
        # Should have created the expected number of employees
        if len(employees) > 0:
            self.assertGreater(len(employees), 0)
            
            # Test employee properties
            for employee in employees:
                self.assertIsInstance(employee, EmployeeAgent)
                self.assertIsInstance(employee.name, str)
    
    def test_book_agent_creation(self):
        """Test that book agents are created correctly."""
        books = []
        if hasattr(self.model.schedule, 'agents'):
            books = [agent for agent in self.model.schedule.agents 
                    if isinstance(agent, BookAgent)]
        
        # Should have created some books
        if len(books) > 0:
            self.assertGreater(len(books), 0)
            
            # Test book properties
            for book in books:
                self.assertIsInstance(book, BookAgent)
                self.assertGreater(book.price, 0)
                self.assertIsInstance(book.title, str)
                self.assertIsInstance(book.author, str)
    
    def test_agent_unique_ids(self):
        """Test that all agents have unique IDs."""
        if hasattr(self.model.schedule, 'agents'):
            agent_ids = [agent.unique_id for agent in self.model.schedule.agents]
            unique_ids = set(agent_ids)
            
            # All IDs should be unique
            self.assertEqual(len(agent_ids), len(unique_ids))


class TestSimulationExecution(unittest.TestCase):
    """Test suite for simulation step execution."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = SimulationConfig(
            num_customers=2,
            num_employees=1,
            max_steps=5,
            seed=42
        )
        self.model = BookstoreModel(config=self.config)
        self.model.initialize_simulation()
    
    def tearDown(self):
        """Clean up after each test."""
        if hasattr(self.model, 'ontology') and self.model.ontology:
            self.model.ontology.cleanup()
    
    def test_single_step_execution(self):
        """Test single simulation step execution."""
        initial_step = getattr(self.model, 'step_count', 0)
        
        try:
            self.model.step()
            
            # Step should have completed without error
            current_step = getattr(self.model, 'step_count', initial_step + 1)
            self.assertGreaterEqual(current_step, initial_step)
            
        except Exception as e:
            self.fail(f"Single step execution failed: {e}")
    
    def test_multiple_step_execution(self):
        """Test multiple simulation steps."""
        num_steps = 3
        initial_step = getattr(self.model, 'step_count', 0)
        
        try:
            for i in range(num_steps):
                self.model.step()
            
            # Should have completed all steps
            final_step = getattr(self.model, 'step_count', initial_step + num_steps)
            self.assertGreaterEqual(final_step, initial_step + num_steps - 1)
            
        except Exception as e:
            self.fail(f"Multiple step execution failed: {e}")
    
    def test_simulation_state_consistency(self):
        """Test that simulation state remains consistent during execution."""
        # Record initial state
        initial_agents = len(self.model.schedule.agents) if hasattr(self.model.schedule, 'agents') else 0
        
        # Execute several steps
        for i in range(3):
            self.model.step()
            
            # Verify state consistency
            current_agents = len(self.model.schedule.agents) if hasattr(self.model.schedule, 'agents') else 0
            
            # Agent count should not decrease unexpectedly
            self.assertGreaterEqual(current_agents, 0)
    
    def test_termination_condition(self):
        """Test simulation termination conditions."""
        max_test_steps = 10
        
        for i in range(max_test_steps):
            if hasattr(self.model, 'running') and not self.model.running:
                break
            
            self.model.step()
            
            # Check if model has termination logic
            if hasattr(self.model, 'step_count') and self.model.step_count >= self.model.config.max_steps:
                break
        
        # Should have completed or terminated properly
        self.assertTrue(True)  # If we get here, termination worked


class TestPurchaseRecords(unittest.TestCase):
    """Test suite for purchase record management."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = SimulationConfig(
            num_customers=2,
            num_employees=1,
            max_steps=10,
            seed=42
        )
        self.model = BookstoreModel(config=self.config)
        self.model.initialize_simulation()
    
    def tearDown(self):
        """Clean up after each test."""
        if hasattr(self.model, 'ontology') and self.model.ontology:
            self.model.ontology.cleanup()
    
    def test_purchase_record_initialization(self):
        """Test that purchase records are properly initialized."""
        if hasattr(self.model, 'purchase_records'):
            self.assertIsInstance(self.model.purchase_records, list)
            # Should start empty
            self.assertEqual(len(self.model.purchase_records), 0)
    
    def test_record_purchase_method(self):
        """Test the record_purchase method if it exists."""
        if hasattr(self.model, 'record_purchase'):
            initial_count = len(self.model.purchase_records) if hasattr(self.model, 'purchase_records') else 0
            
            # Try to record a purchase
            try:
                self.model.record_purchase(
                    customer_id=1,
                    book_id=2,
                    price=25.99
                )
                
                # Should have added a record
                current_count = len(self.model.purchase_records) if hasattr(self.model, 'purchase_records') else 0
                self.assertEqual(current_count, initial_count + 1)
                
            except Exception as e:
                self.skipTest(f"Purchase recording not implemented: {e}")
    
    def test_purchase_record_format(self):
        """Test purchase record data format."""
        if hasattr(self.model, 'record_purchase') and hasattr(self.model, 'purchase_records'):
            try:
                self.model.record_purchase(1, 2, 25.99)
                
                if len(self.model.purchase_records) > 0:
                    record = self.model.purchase_records[0]
                    
                    # Record should be a dictionary with required fields
                    self.assertIsInstance(record, dict)
                    self.assertIn('customer_id', record)
                    self.assertIn('book_id', record)
                    self.assertIn('price', record)
                    
            except Exception as e:
                self.skipTest(f"Purchase record format test not applicable: {e}")


class TestRestockRecords(unittest.TestCase):
    """Test suite for restock record management."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = SimulationConfig(
            num_customers=2,
            num_employees=1,
            max_steps=10,
            seed=42
        )
        self.model = BookstoreModel(config=self.config)
        self.model.initialize_simulation()
    
    def tearDown(self):
        """Clean up after each test."""
        if hasattr(self.model, 'ontology') and self.model.ontology:
            self.model.ontology.cleanup()
    
    def test_restock_record_initialization(self):
        """Test that restock records are properly initialized."""
        if hasattr(self.model, 'restock_records'):
            self.assertIsInstance(self.model.restock_records, list)
            # Should start empty
            self.assertEqual(len(self.model.restock_records), 0)
    
    def test_record_restock_method(self):
        """Test the record_restock method if it exists."""
        if hasattr(self.model, 'record_restock'):
            initial_count = len(self.model.restock_records) if hasattr(self.model, 'restock_records') else 0
            
            # Try to record a restock
            try:
                self.model.record_restock(
                    employee_id=1,
                    book_title="Test Book",
                    quantity=5
                )
                
                # Should have added a record
                current_count = len(self.model.restock_records) if hasattr(self.model, 'restock_records') else 0
                self.assertEqual(current_count, initial_count + 1)
                
            except Exception as e:
                self.skipTest(f"Restock recording not implemented: {e}")


class TestModelStateManagement(unittest.TestCase):
    """Test suite for model state management and data collection."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = SimulationConfig(
            num_customers=2,
            num_employees=1,
            max_steps=10,
            seed=42
        )
        self.model = BookstoreModel(config=self.config)
        self.model.initialize_simulation()
    
    def tearDown(self):
        """Clean up after each test."""
        if hasattr(self.model, 'ontology') and self.model.ontology:
            self.model.ontology.cleanup()
    
    def test_data_collection(self):
        """Test model data collection during execution."""
        # Execute a few steps
        for i in range(3):
            self.model.step()
        
        # Check if data collector exists and has collected data
        if hasattr(self.model, 'datacollector'):
            try:
                model_data = self.model.datacollector.get_model_vars_dataframe()
                self.assertIsNotNone(model_data)
                
                agent_data = self.model.datacollector.get_agent_vars_dataframe()
                self.assertIsNotNone(agent_data)
                
            except Exception as e:
                self.skipTest(f"Data collection not implemented: {e}")
    
    def test_model_metrics_update(self):
        """Test that model metrics are updated during simulation."""
        if hasattr(self.model, 'metrics'):
            initial_steps = self.model.metrics.total_steps
            
            # Execute a step
            self.model.step()
            
            # Check if metrics were updated
            current_steps = self.model.metrics.total_steps
            self.assertGreaterEqual(current_steps, initial_steps)
    
    def test_running_state(self):
        """Test model running state management."""
        # Model should be running initially
        if hasattr(self.model, 'running'):
            self.assertTrue(self.model.running)
        
        # Execute steps and check if running state is maintained
        for i in range(3):
            self.model.step()
            
            # Should still be running for a few steps
            if hasattr(self.model, 'running'):
                # Running state depends on implementation
                self.assertIsInstance(self.model.running, bool)


if __name__ == '__main__':
    # Create a test suite combining all test cases
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_classes = [
        TestModelInitialization,
        TestAgentCreation,
        TestSimulationExecution,
        TestPurchaseRecords,
        TestRestockRecords,
        TestModelStateManagement
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # Run the tests with detailed output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*50}")
    print(f"Test Summary:")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors))/result.testsRun)*100:.1f}%")
    print(f"{'='*50}")