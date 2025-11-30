"""
Demo Ordering System for Bookstore MAS
Interactive terminal-based interface for testing the bookstore system with SWRL rules
"""

import sys
import os
from datetime import datetime

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import ontology and SWRL functions
from ontology.ontology import (
    onto, Book, Customer, Order, Publisher,
    apply_purchase_rule, apply_low_stock_rule, apply_restock_rule,
    get_books_needing_restock, get_purchase_transactions,
    validate_ontology_consistency, initialize_ontology
)


def clear_screen():
    """Clear the terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header():
    """Print the application header"""
    print("=" * 70)
    print(" " * 15 + "BOOKSTORE MANAGEMENT SYSTEM")
    print(" " * 20 + "Demo Ordering Interface")
    print("=" * 70)
    print()


def display_books():
    """Display all available books in the system"""
    print("\n📚 Available Books:")
    print("-" * 90)
    print(f"{'No.':<5} {'Title':<30} {'Author':<25} {'Price (Rs.)':<12} {'Stock':<8}")
    print("-" * 90)
    
    books = list(Book.instances())
    if not books:
        print("No books available in the system.")
        return []
    
    for idx, book in enumerate(books, 1):
        title = getattr(book, 'hasTitle', 'N/A')
        author = getattr(book, 'hasAuthor', 'Unknown')
        price = getattr(book, 'hasPrice', 0.0)
        stock = getattr(book, 'availableQuantity', 0)
        
        # Add warning for low stock
        stock_warning = " ⚠️ LOW STOCK" if stock <= getattr(book, 'restockThreshold', 5) else ""
        
        print(f"{idx:<5} {title:<30} {author:<25} Rs.{price:<10.2f} {stock:<8}{stock_warning}")
    
    print("-" * 90)
    return books


def display_customers():
    """Display all customers in the system"""
    print("\n👥 Registered Customers:")
    print("-" * 70)
    print(f"{'No.':<5} {'Name':<30} {'Email':<35}")
    print("-" * 70)
    
    customers = list(Customer.instances())
    if not customers:
        print("No customers in the system.")
        return []
    
    for idx, customer in enumerate(customers, 1):
        name = getattr(customer, 'customerName', 'N/A')
        email = getattr(customer, 'customerEmail', 'N/A')
        print(f"{idx:<5} {name:<30} {email:<35}")
    
    print("-" * 70)
    return customers


def display_low_stock_alerts():
    """Display books that need restocking based on SWRL rules"""
    print("\n⚠️  Low Stock Alerts (SWRL Rules Applied):")
    print("-" * 70)
    
    books_needing_restock = get_books_needing_restock()
    
    if not books_needing_restock:
        print("✅ All books have sufficient stock!")
        return
    
    print(f"{'Title':<30} {'Current Stock':<15} {'Threshold':<12} {'Alert Status'}")
    print("-" * 70)
    
    for book_info in books_needing_restock:
        title = book_info['title']
        current_stock = book_info['current_stock']
        threshold = book_info['threshold']
        alert_status = "🔴 ALERT ACTIVE" if book_info['alert_generated'] else "🟡 NEEDS RESTOCK"
        
        print(f"{title:<30} {current_stock:<15} {threshold:<12} {alert_status}")
    
    print("-" * 70)


def display_transactions():
    """Display all purchase transactions tracked by SWRL rules"""
    print("\n💰 Recent Purchase Transactions (SWRL Tracked):")
    print("-" * 90)
    
    transactions = get_purchase_transactions()
    
    if not transactions:
        print("No transactions recorded yet.")
        return
    
    print(f"{'Customer':<25} {'Book':<30} {'Amount (Rs.)':<15} {'Date'}")
    print("-" * 90)
    
    for trans in transactions:
        customer_name = getattr(trans['customer'], 'customerName', 'Unknown') if trans['customer'] else 'Unknown'
        book_title = getattr(trans['book'], 'hasTitle', 'Unknown') if trans['book'] else 'Unknown'
        amount = trans['amount']
        date = trans['date']
        
        print(f"{customer_name:<25} {book_title:<30} Rs.{amount:<13.2f} {date}")
    
    print("-" * 90)


def purchase_book():
    """Handle book purchase with SWRL rules"""
    print("\n" + "=" * 70)
    print(" " * 25 + "PURCHASE BOOK")
    print("=" * 70)
    
    # Display available books
    books = display_books()
    if not books:
        input("\nPress Enter to continue...")
        return
    
    # Display customers
    customers = display_customers()
    if not customers:
        input("\nPress Enter to continue...")
        return
    
    try:
        # Get customer selection
        print("\n")
        customer_idx = int(input("Select customer number: ")) - 1
        if customer_idx < 0 or customer_idx >= len(customers):
            print("❌ Invalid customer selection!")
            input("\nPress Enter to continue...")
            return
        
        customer = customers[customer_idx]
        
        # Get book selection
        book_idx = int(input("Select book number to purchase: ")) - 1
        if book_idx < 0 or book_idx >= len(books):
            print("❌ Invalid book selection!")
            input("\nPress Enter to continue...")
            return
        
        book = books[book_idx]
        
        # Get quantity
        quantity = int(input("Enter quantity: "))
        if quantity <= 0:
            print("❌ Quantity must be positive!")
            input("\nPress Enter to continue...")
            return
        
        # Apply SWRL purchase rule
        print("\n🔄 Processing purchase with SWRL rules...")
        success = apply_purchase_rule(customer, book, quantity)
        
        if success:
            book_title = getattr(book, 'hasTitle', 'Unknown')
            customer_name = getattr(customer, 'customerName', 'Unknown')
            price = getattr(book, 'hasPrice', 0.0)
            total = price * quantity
            
            print("\n✅ Purchase Successful!")
            print(f"   Customer: {customer_name}")
            print(f"   Book: {book_title}")
            print(f"   Quantity: {quantity}")
            print(f"   Total: Rs.{total:.2f}")
            print(f"   New Stock: {getattr(book, 'availableQuantity', 0)}")
            
            # Check if low stock alert was triggered
            if getattr(book, 'alertGenerated', False):
                print(f"\n⚠️  SWRL Rule Triggered: Low stock alert generated for '{book_title}'!")
        else:
            print("\n❌ Purchase Failed! Insufficient stock or error occurred.")
        
    except ValueError:
        print("❌ Invalid input! Please enter numbers only.")
    except Exception as e:
        print(f"❌ Error during purchase: {e}")
    
    input("\nPress Enter to continue...")


def restock_book():
    """Handle book restocking with SWRL rules"""
    print("\n" + "=" * 70)
    print(" " * 25 + "RESTOCK BOOK")
    print("=" * 70)
    
    # Display books needing restock
    display_low_stock_alerts()
    
    # Display all books
    books = display_books()
    if not books:
        input("\nPress Enter to continue...")
        return
    
    try:
        # Get book selection
        print("\n")
        book_idx = int(input("Select book number to restock: ")) - 1
        if book_idx < 0 or book_idx >= len(books):
            print("❌ Invalid book selection!")
            input("\nPress Enter to continue...")
            return
        
        book = books[book_idx]
        
        # Get restock quantity
        quantity = int(input("Enter restock quantity: "))
        if quantity <= 0:
            print("❌ Quantity must be positive!")
            input("\nPress Enter to continue...")
            return
        
        # Apply SWRL restock rule
        print("\n🔄 Processing restock with SWRL rules...")
        success = apply_restock_rule(book, quantity)
        
        if success:
            book_title = getattr(book, 'hasTitle', 'Unknown')
            new_stock = getattr(book, 'availableQuantity', 0)
            
            print("\n✅ Restock Successful!")
            print(f"   Book: {book_title}")
            print(f"   Quantity Added: {quantity}")
            print(f"   New Stock Level: {new_stock}")
            print(f"   SWRL Rules Applied: Alerts cleared, stock updated")
        else:
            print("\n❌ Restock Failed! Error occurred.")
        
    except ValueError:
        print("❌ Invalid input! Please enter numbers only.")
    except Exception as e:
        print(f"❌ Error during restock: {e}")
    
    input("\nPress Enter to continue...")


def add_new_customer():
    """Add a new customer to the system"""
    print("\n" + "=" * 70)
    print(" " * 25 + "ADD NEW CUSTOMER")
    print("=" * 70)
    
    try:
        name = input("\nEnter customer name: ").strip()
        if not name:
            print("❌ Name cannot be empty!")
            input("\nPress Enter to continue...")
            return
        
        email = input("Enter customer email: ").strip()
        if not email or '@' not in email:
            print("❌ Invalid email address!")
            input("\nPress Enter to continue...")
            return
        
        # Create unique customer ID
        customer_id = f"customer_{name.lower().replace(' ', '_')}"
        
        # Check if customer already exists
        existing = list(Customer.instances())
        for cust in existing:
            if getattr(cust, 'customerEmail', '') == email:
                print("❌ Customer with this email already exists!")
                input("\nPress Enter to continue...")
                return
        
        # Create new customer
        with onto:
            new_customer = Customer(customer_id)
            new_customer.customerName = name
            new_customer.customerEmail = email
            new_customer.customerID = f"CUST{len(existing) + 1:03d}"
        
        print("\n✅ Customer Added Successfully!")
        print(f"   Name: {name}")
        print(f"   Email: {email}")
        print(f"   Customer ID: {new_customer.customerID}")
        
    except Exception as e:
        print(f"❌ Error adding customer: {e}")
    
    input("\nPress Enter to continue...")


def view_system_status():
    """View overall system status with SWRL validation"""
    print("\n" + "=" * 70)
    print(" " * 20 + "SYSTEM STATUS & VALIDATION")
    print("=" * 70)
    
    # Count statistics
    total_books = len(list(Book.instances()))
    total_customers = len(list(Customer.instances()))
    total_transactions = len(get_purchase_transactions())
    books_needing_restock = len(get_books_needing_restock())
    
    print(f"\n📊 System Statistics:")
    print(f"   Total Books: {total_books}")
    print(f"   Total Customers: {total_customers}")
    print(f"   Total Transactions: {total_transactions}")
    print(f"   Books Needing Restock: {books_needing_restock}")
    
    # Validate ontology consistency with SWRL rules
    print(f"\n🔍 SWRL Rules Validation:")
    print("   Checking ontology consistency...")
    
    is_consistent = validate_ontology_consistency()
    
    if is_consistent:
        print("   ✅ Ontology is consistent - all SWRL rules properly applied")
    else:
        print("   ⚠️  Ontology has consistency issues - check logs for details")
    
    # Display low stock alerts
    display_low_stock_alerts()
    
    # Display recent transactions
    display_transactions()
    
    input("\nPress Enter to continue...")


def main_menu():
    """Display and handle the main menu"""
    while True:
        clear_screen()
        print_header()
        
        print("Main Menu:")
        print("-" * 70)
        print("1. 📚 View All Books")
        print("2. 👥 View All Customers")
        print("3. 🛒 Purchase Book (with SWRL rules)")
        print("4. 📦 Restock Book (with SWRL rules)")
        print("5. ➕ Add New Customer")
        print("6. ⚠️  View Low Stock Alerts")
        print("7. 💰 View Transaction History")
        print("8. 🔍 View System Status & Validation")
        print("9. 🚪 Exit")
        print("-" * 70)
        
        try:
            choice = input("\nEnter your choice (1-9): ").strip()
            
            if choice == '1':
                clear_screen()
                print_header()
                display_books()
                input("\nPress Enter to continue...")
            
            elif choice == '2':
                clear_screen()
                print_header()
                display_customers()
                input("\nPress Enter to continue...")
            
            elif choice == '3':
                clear_screen()
                print_header()
                purchase_book()
            
            elif choice == '4':
                clear_screen()
                print_header()
                restock_book()
            
            elif choice == '5':
                clear_screen()
                print_header()
                add_new_customer()
            
            elif choice == '6':
                clear_screen()
                print_header()
                display_low_stock_alerts()
                input("\nPress Enter to continue...")
            
            elif choice == '7':
                clear_screen()
                print_header()
                display_transactions()
                input("\nPress Enter to continue...")
            
            elif choice == '8':
                clear_screen()
                print_header()
                view_system_status()
            
            elif choice == '9':
                print("\n👋 Thank you for using the Bookstore Management System!")
                print("Goodbye!\n")
                sys.exit(0)
            
            else:
                print("❌ Invalid choice! Please enter a number between 1 and 9.")
                input("\nPress Enter to continue...")
        
        except KeyboardInterrupt:
            print("\n\n👋 Exiting... Goodbye!")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ Error: {e}")
            input("\nPress Enter to continue...")


def main():
    """Main entry point"""
    try:
        # Initialize the ontology with sample data
        print("🔄 Initializing Bookstore System...")
        print("   Loading ontology and SWRL rules...")
        
        initialize_ontology()
        
        print("✅ System initialized successfully!")
        print("   SWRL rules are active and ready")
        input("\nPress Enter to start...")
        
        # Start the main menu
        main_menu()
        
    except Exception as e:
        print(f"❌ Fatal Error: {e}")
        print("\nPlease ensure all dependencies are installed:")
        print("  pip install owlready2 mesa numpy")
        sys.exit(1)


if __name__ == "__main__":
    main()
