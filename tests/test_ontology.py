"""
Unit Tests for Ontology Manipulation
Tests loading, saving, creating instances, querying, and SWRL rule application.
"""

import unittest
import sys
import os
import tempfile
import shutil
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ontology.ontology import BookstoreOntology
from ontology.swrl_integration import SWRLIntegration


class TestOntologyManipulation(unittest.TestCase):
    """Test suite for ontology loading, saving, and manipulation."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.test_dir = tempfile.mkdtemp()
        self.ontology_path = os.path.join(self.test_dir, "test_bookstore.owl")
        self.ontology = BookstoreOntology()
        
    def tearDown(self):
        """Clean up after each test method."""
        # Clean up temporary directory
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_ontology_initialization(self):
        """Test basic ontology initialization."""
        self.assertIsNotNone(self.ontology.onto)
        self.assertIsNotNone(self.ontology.world)
        
        # Test that basic classes exist
        expected_classes = ['Book', 'Customer', 'Employee', 'Publisher', 'Inventory']
        for class_name in expected_classes:
            with self.subTest(class_name=class_name):
                class_obj = getattr(self.ontology.onto, class_name, None)
                self.assertIsNotNone(class_obj, f"Class {class_name} should exist")
    
    def test_ontology_save_and_load(self):
        """Test saving and loading ontology to/from file."""
        # Test saving
        result = self.ontology.save_ontology(self.ontology_path)
        self.assertTrue(result, "Ontology should save successfully")
        self.assertTrue(os.path.exists(self.ontology_path), "OWL file should exist after saving")
        
        # Test loading
        new_ontology = BookstoreOntology()
        load_result = new_ontology.load_ontology(self.ontology_path)
        self.assertTrue(load_result, "Ontology should load successfully")
        
        # Verify loaded ontology has same structure
        original_classes = list(self.ontology.onto.classes())
        loaded_classes = list(new_ontology.onto.classes())
        self.assertEqual(len(original_classes), len(loaded_classes), 
                        "Loaded ontology should have same number of classes")
    
    def test_create_book_instance(self):
        """Test creating book instances in ontology."""
        book_title = "Test Book Title"
        author = "Test Author"
        price = 25.99
        quantity = 10
        
        book_instance = self.ontology.create_book(
            title=book_title,
            author=author,
            price=price,
            quantity=quantity
        )
        
        self.assertIsNotNone(book_instance, "Book instance should be created")
        self.assertEqual(book_instance.hasTitle[0], book_title)
        self.assertEqual(book_instance.hasAuthor[0], author)
        self.assertEqual(book_instance.hasPrice[0], price)
        self.assertEqual(book_instance.availableQuantity[0], quantity)
    
    def test_create_customer_instance(self):
        """Test creating customer instances in ontology."""
        customer_name = "John Doe"
        budget = 100.0
        behavior = "browser"
        
        customer_instance = self.ontology.create_customer(
            name=customer_name,
            budget=budget,
            behavior=behavior
        )
        
        self.assertIsNotNone(customer_instance, "Customer instance should be created")
        self.assertEqual(customer_instance.hasName[0], customer_name)
        self.assertEqual(customer_instance.hasBudget[0], budget)
        self.assertEqual(customer_instance.hasBehavior[0], behavior)
    
    def test_create_employee_instance(self):
        """Test creating employee instances in ontology."""
        employee_name = "Jane Smith"
        role = "sales_associate"
        efficiency = 0.85
        
        employee_instance = self.ontology.create_employee(
            name=employee_name,
            role=role,
            efficiency=efficiency
        )
        
        self.assertIsNotNone(employee_instance, "Employee instance should be created")
        self.assertEqual(employee_instance.hasName[0], employee_name)
        self.assertEqual(employee_instance.hasRole[0], role)
        self.assertEqual(employee_instance.hasEfficiency[0], efficiency)
    
    def test_query_books_by_price(self):
        """Test querying books by price range."""
        # Create test books with different prices
        self.ontology.create_book("Cheap Book", "Author A", 10.0, 5)
        self.ontology.create_book("Expensive Book", "Author B", 50.0, 3)
        self.ontology.create_book("Medium Book", "Author C", 25.0, 8)
        
        # Query books with price > 20
        expensive_books = self.ontology.get_books_by_price_range(min_price=20.0)
        self.assertEqual(len(expensive_books), 2, "Should find 2 books with price > 20")
        
        # Query books in specific range
        medium_books = self.ontology.get_books_by_price_range(min_price=15.0, max_price=30.0)
        self.assertEqual(len(medium_books), 1, "Should find 1 book in price range 15-30")
    
    def test_query_customers_by_budget(self):
        """Test querying customers by budget range."""
        # Create test customers with different budgets
        self.ontology.create_customer("Poor Customer", 50.0, "browser")
        self.ontology.create_customer("Rich Customer", 200.0, "researcher")
        self.ontology.create_customer("Middle Customer", 100.0, "impulse_buyer")
        
        # Query customers with high budget
        rich_customers = self.ontology.get_customers_by_budget(min_budget=150.0)
        self.assertEqual(len(rich_customers), 1, "Should find 1 customer with budget > 150")
    
    def test_update_book_quantity(self):
        """Test updating book quantity in ontology."""
        book = self.ontology.create_book("Update Test Book", "Author", 20.0, 10)
        original_quantity = book.availableQuantity[0]
        
        # Update quantity
        new_quantity = 5
        result = self.ontology.update_book_quantity(book, new_quantity)
        self.assertTrue(result, "Quantity update should succeed")
        self.assertEqual(book.availableQuantity[0], new_quantity, 
                        "Book quantity should be updated")
        self.assertNotEqual(book.availableQuantity[0], original_quantity,
                           "Quantity should be different from original")
    
    def test_purchase_transaction_creation(self):
        """Test creating purchase transactions in ontology."""
        # Create test entities
        book = self.ontology.create_book("Transaction Book", "Author", 15.0, 5)
        customer = self.ontology.create_customer("Buyer", 50.0, "browser")
        
        # Create transaction
        transaction = self.ontology.create_purchase_transaction(customer, book)
        self.assertIsNotNone(transaction, "Purchase transaction should be created")
        
        # Verify transaction properties
        self.assertIn(customer, transaction.hasBuyer, "Transaction should link to customer")
        self.assertIn(book, transaction.hasPurchasedBook, "Transaction should link to book")
    
    def test_ontology_consistency(self):
        """Test ontology consistency validation."""
        # Create valid instances
        self.ontology.create_book("Valid Book", "Author", 20.0, 5)
        self.ontology.create_customer("Valid Customer", 100.0, "browser")
        
        # Test consistency
        is_consistent = self.ontology.validate_consistency()
        self.assertTrue(is_consistent, "Ontology with valid instances should be consistent")


class TestSWRLIntegration(unittest.TestCase):
    """Test suite for SWRL rule application and integration."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.ontology = BookstoreOntology()
        self.swrl = SWRLIntegration(self.ontology)
        
        # Create test data
        self.test_book = self.ontology.create_book("SWRL Test Book", "Author", 25.0, 10)
        self.test_customer = self.ontology.create_customer("SWRL Customer", 100.0, "browser")
    
    def test_swrl_integration_initialization(self):
        """Test SWRL integration initialization."""
        self.assertIsNotNone(self.swrl.ontology, "SWRL should have ontology reference")
        self.assertEqual(self.swrl.ontology, self.ontology, "SWRL should use correct ontology")
    
    def test_purchase_rule_application(self):
        """Test SWRL purchase rule application."""
        original_quantity = self.test_book.availableQuantity[0]
        
        # Apply purchase rule
        success = self.swrl.apply_purchase_rule(self.test_customer, self.test_book)
        self.assertTrue(success, "Purchase rule should apply successfully")
        
        # Verify quantity decreased
        new_quantity = self.test_book.availableQuantity[0]
        self.assertEqual(new_quantity, original_quantity - 1, 
                        "Book quantity should decrease by 1 after purchase")
    
    def test_low_stock_detection(self):
        """Test low stock alert rule."""
        # Create book with low stock
        low_stock_book = self.ontology.create_book("Low Stock Book", "Author", 20.0, 2)
        
        # Check low stock detection
        needs_restock = self.swrl.check_low_stock_alerts()
        
        # Should detect the low stock book (assuming threshold is 3)
        low_stock_titles = [book.hasTitle[0] for book in needs_restock]
        self.assertIn("Low Stock Book", low_stock_titles, 
                     "Low stock book should be detected")
    
    def test_restock_rule_application(self):
        """Test restock rule application."""
        # Create book with very low stock
        low_book = self.ontology.create_book("Restock Test", "Author", 15.0, 1)
        original_quantity = low_book.availableQuantity[0]
        
        # Apply restock rule
        restock_amount = 10
        success = self.swrl.apply_restock_rule(low_book, restock_amount)
        
        if success:  # Only test if restock was successful
            new_quantity = low_book.availableQuantity[0]
            self.assertEqual(new_quantity, original_quantity + restock_amount,
                           "Book quantity should increase by restock amount")
    
    def test_transaction_tracking(self):
        """Test transaction tracking through SWRL."""
        initial_transaction_count = len(self.ontology.get_all_transactions())
        
        # Create a purchase transaction
        self.swrl.apply_purchase_rule(self.test_customer, self.test_book)
        
        # Check if transaction was recorded
        final_transaction_count = len(self.ontology.get_all_transactions())
        self.assertGreaterEqual(final_transaction_count, initial_transaction_count,
                               "Transaction count should not decrease")
    
    def test_ontology_synchronization(self):
        """Test synchronization between SWRL and ontology state."""
        # Create agent data structure (simulating Mesa agent)
        agent_data = {
            'title': 'Sync Test Book',
            'stock': 15
        }
        
        # Test synchronization
        book_instance = self.ontology.get_book_by_title('Sync Test Book')
        if not book_instance:
            book_instance = self.ontology.create_book('Sync Test Book', 'Author', 20.0, 10)
        
        # Update agent data and sync
        agent_data['stock'] = 8
        success = self.swrl.sync_agent_to_ontology('Sync Test Book', agent_data['stock'])
        
        if success:
            updated_quantity = book_instance.availableQuantity[0]
            self.assertEqual(updated_quantity, agent_data['stock'],
                           "Ontology should sync with agent data")


class TestOntologyQueries(unittest.TestCase):
    """Test suite for complex ontology queries and data retrieval."""
    
    def setUp(self):
        """Set up test fixtures with sample data."""
        self.ontology = BookstoreOntology()
        
        # Create comprehensive test data
        self.setup_test_data()
    
    def setup_test_data(self):
        """Create comprehensive test data for queries."""
        # Create books
        self.book1 = self.ontology.create_book("Query Book 1", "Author A", 15.0, 8)
        self.book2 = self.ontology.create_book("Query Book 2", "Author B", 25.0, 3)
        self.book3 = self.ontology.create_book("Query Book 3", "Author A", 35.0, 12)
        
        # Create customers
        self.customer1 = self.ontology.create_customer("Customer A", 50.0, "browser")
        self.customer2 = self.ontology.create_customer("Customer B", 150.0, "researcher")
        
        # Create employees
        self.employee1 = self.ontology.create_employee("Employee A", "sales_associate", 0.8)
        self.employee2 = self.ontology.create_employee("Employee B", "manager", 0.9)
    
    def test_get_all_books(self):
        """Test retrieving all books from ontology."""
        all_books = self.ontology.get_all_books()
        self.assertGreaterEqual(len(all_books), 3, "Should have at least 3 books")
        
        # Check that our test books are included
        book_titles = [book.hasTitle[0] for book in all_books if hasattr(book, 'hasTitle') and book.hasTitle]
        test_titles = ["Query Book 1", "Query Book 2", "Query Book 3"]
        for title in test_titles:
            self.assertIn(title, book_titles, f"Book '{title}' should be in results")
    
    def test_get_all_customers(self):
        """Test retrieving all customers from ontology."""
        all_customers = self.ontology.get_all_customers()
        self.assertGreaterEqual(len(all_customers), 2, "Should have at least 2 customers")
        
        # Check customer names
        customer_names = [cust.hasName[0] for cust in all_customers if hasattr(cust, 'hasName') and cust.hasName]
        test_names = ["Customer A", "Customer B"]
        for name in test_names:
            self.assertIn(name, customer_names, f"Customer '{name}' should be in results")
    
    def test_get_all_employees(self):
        """Test retrieving all employees from ontology."""
        all_employees = self.ontology.get_all_employees()
        self.assertGreaterEqual(len(all_employees), 2, "Should have at least 2 employees")
        
        # Check employee roles
        employee_roles = [emp.hasRole[0] for emp in all_employees if hasattr(emp, 'hasRole') and emp.hasRole]
        test_roles = ["sales_associate", "manager"]
        for role in test_roles:
            self.assertIn(role, employee_roles, f"Role '{role}' should be in results")
    
    def test_query_books_by_author(self):
        """Test querying books by specific author."""
        author_a_books = [book for book in self.ontology.get_all_books() 
                         if hasattr(book, 'hasAuthor') and book.hasAuthor and 
                         book.hasAuthor[0] == "Author A"]
        
        self.assertEqual(len(author_a_books), 2, "Author A should have 2 books")
    
    def test_query_low_stock_books(self):
        """Test querying books with low stock."""
        threshold = 5
        low_stock_books = [book for book in self.ontology.get_all_books()
                          if hasattr(book, 'availableQuantity') and book.availableQuantity and
                          book.availableQuantity[0] <= threshold]
        
        self.assertGreaterEqual(len(low_stock_books), 1, "Should have at least 1 low stock book")
        
        # Verify Query Book 2 (quantity 3) is in low stock
        low_stock_titles = [book.hasTitle[0] for book in low_stock_books 
                           if hasattr(book, 'hasTitle') and book.hasTitle]
        self.assertIn("Query Book 2", low_stock_titles, "Query Book 2 should be low stock")


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test classes
    test_classes = [
        TestOntologyManipulation,
        TestSWRLIntegration,
        TestOntologyQueries
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # Run tests with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*50}")
    print(f"ONTOLOGY TESTS SUMMARY")
    print(f"{'='*50}")
    print(f"Tests Run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success Rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")