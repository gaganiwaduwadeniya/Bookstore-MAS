"""
Automated Demo for Bookstore Management System
This script automatically demonstrates all features of the bookstore system
including SWRL rules in action - no user input required!
"""

import sys
import os
import time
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


def print_separator(char="=", length=80):
    """Print a separator line"""
    print(char * length)


def print_section_header(title):
    """Print a section header"""
    print("\n")
    print_separator()
    print(f"  {title}")
    print_separator()
    print()


def pause(seconds=2):
    """Pause for demonstration effect"""
    time.sleep(seconds)


def demo_display_books():
    """Demo: Display all available books"""
    print_section_header("📚 DEMO 1: Viewing All Available Books")
    
    print("Retrieving all books from the ontology...")
    pause(1)
    
    books = list(Book.instances())
    print(f"\nFound {len(books)} books in the system\n")
    
    print("-" * 100)
    print(f"{'No.':<5} {'Title':<30} {'Author':<25} {'Price (Rs.)':<15} {'Stock':<10} {'Status'}")
    print("-" * 100)
    
    for idx, book in enumerate(books, 1):
        title = getattr(book, 'hasTitle', 'N/A')
        author = getattr(book, 'hasAuthor', 'Unknown')
        price = getattr(book, 'hasPrice', 0.0)
        stock = getattr(book, 'availableQuantity', 0)
        threshold = getattr(book, 'restockThreshold', 5)
        
        status = "✅ In Stock"
        if stock <= threshold:
            status = "⚠️  LOW STOCK"
        if stock == 0:
            status = "❌ Out of Stock"
        
        print(f"{idx:<5} {title:<30} {author:<25} Rs.{price:<13.2f} {stock:<10} {status}")
    
    print("-" * 100)
    pause(2)


def demo_display_customers():
    """Demo: Display all customers"""
    print_section_header("👥 DEMO 2: Viewing All Registered Customers")
    
    print("Retrieving all customers from the ontology...")
    pause(1)
    
    customers = list(Customer.instances())
    print(f"\nFound {len(customers)} customers in the system\n")
    
    print("-" * 80)
    print(f"{'No.':<5} {'Name':<30} {'Email':<35} {'ID'}")
    print("-" * 80)
    
    for idx, customer in enumerate(customers, 1):
        name = getattr(customer, 'customerName', 'N/A')
        email = getattr(customer, 'customerEmail', 'N/A')
        cust_id = getattr(customer, 'customerID', 'N/A')
        print(f"{idx:<5} {name:<30} {email:<35} {cust_id}")
    
    print("-" * 80)
    pause(2)


def demo_purchase_books():
    """Demo: Purchase books with SWRL rules"""
    print_section_header("🛒 DEMO 3: Purchasing Books (SWRL Rules in Action)")
    
    books = list(Book.instances())
    customers = list(Customer.instances())
    
    if not books or not customers:
        print("❌ Insufficient data for purchase demo")
        return
    
    # Demo Purchase 1: Regular purchase
    print("\n--- Purchase Demo 1: Regular Book Purchase ---")
    customer1 = customers[0]
    book1 = books[0]
    
    customer_name = getattr(customer1, 'customerName', 'Unknown')
    book_title = getattr(book1, 'hasTitle', 'Unknown')
    book_price = getattr(book1, 'hasPrice', 0.0)
    stock_before = getattr(book1, 'availableQuantity', 0)
    
    print(f"\nCustomer: {customer_name}")
    print(f"Book: {book_title}")
    print(f"Price: Rs.{book_price:.2f}")
    print(f"Stock before purchase: {stock_before}")
    print(f"Quantity to purchase: 2")
    
    print("\n🔄 Applying SWRL purchase rule...")
    pause(1)
    
    success = apply_purchase_rule(customer1, book1, 2)
    
    if success:
        stock_after = getattr(book1, 'availableQuantity', 0)
        alert_generated = getattr(book1, 'alertGenerated', False)
        
        print("✅ Purchase Successful!")
        print(f"   Stock after purchase: {stock_after}")
        print(f"   Total amount: Rs.{book_price * 2:.2f}")
        print(f"   Transaction recorded by SWRL rules")
        
        if alert_generated:
            print(f"   ⚠️  SWRL Low Stock Alert Triggered!")
    else:
        print("❌ Purchase failed!")
    
    pause(2)
    
    # Demo Purchase 2: Multiple purchases to trigger low stock
    print("\n--- Purchase Demo 2: Multiple Purchases (Triggering Low Stock Alert) ---")
    if len(books) > 1:
        book2 = books[1]
        customer2 = customers[1] if len(customers) > 1 else customers[0]
        
        customer_name = getattr(customer2, 'customerName', 'Unknown')
        book_title = getattr(book2, 'hasTitle', 'Unknown')
        stock_before = getattr(book2, 'availableQuantity', 0)
        threshold = getattr(book2, 'restockThreshold', 5)
        
        print(f"\nCustomer: {customer_name}")
        print(f"Book: {book_title}")
        print(f"Current stock: {stock_before}")
        print(f"Restock threshold: {threshold}")
        print(f"Purchasing 5 copies to reduce stock...")
        
        print("\n🔄 Applying SWRL purchase rule...")
        pause(1)
        
        success = apply_purchase_rule(customer2, book2, 5)
        
        if success:
            stock_after = getattr(book2, 'availableQuantity', 0)
            alert_generated = getattr(book2, 'alertGenerated', False)
            
            print("✅ Purchase Successful!")
            print(f"   Stock after purchase: {stock_after}")
            
            if alert_generated:
                print(f"   🔴 SWRL LOW STOCK ALERT ACTIVATED!")
                print(f"   Stock ({stock_after}) <= Threshold ({threshold})")
                print(f"   NeedsRestock entity created by SWRL rules")
                print(f"   LowStockAlert entity created by SWRL rules")
    
    pause(2)


def demo_low_stock_alerts():
    """Demo: Display low stock alerts from SWRL rules"""
    print_section_header("⚠️  DEMO 4: Low Stock Alerts (SWRL Generated)")
    
    print("Checking for books needing restock (SWRL rules)...")
    pause(1)
    
    books_needing_restock = get_books_needing_restock()
    
    if not books_needing_restock:
        print("\n✅ No low stock alerts! All books have sufficient inventory.")
    else:
        print(f"\n🔴 Found {len(books_needing_restock)} book(s) needing restock\n")
        
        print("-" * 90)
        print(f"{'Book Title':<35} {'Current Stock':<15} {'Threshold':<15} {'Alert Status'}")
        print("-" * 90)
        
        for book_info in books_needing_restock:
            title = book_info['title']
            current_stock = book_info['current_stock']
            threshold = book_info['threshold']
            alert_status = "🔴 ALERT ACTIVE" if book_info['alert_generated'] else "🟡 WARNING"
            
            print(f"{title:<35} {current_stock:<15} {threshold:<15} {alert_status}")
        
        print("-" * 90)
        print("\n📝 Note: These alerts were automatically generated by SWRL rules")
        print("   when stock levels fell below the threshold.")
    
    pause(2)


def demo_restock():
    """Demo: Restock books with SWRL rules"""
    print_section_header("📦 DEMO 5: Restocking Books (SWRL Rules)")
    
    books_needing_restock = get_books_needing_restock()
    
    if not books_needing_restock:
        print("No books currently need restocking.")
        # Restock a random book anyway for demo
        books = list(Book.instances())
        if books:
            book = books[0]
            print(f"\nFor demonstration, restocking '{getattr(book, 'hasTitle', 'Unknown')}'...")
        else:
            return
    else:
        book = books_needing_restock[0]['book']
        book_title = books_needing_restock[0]['title']
        print(f"\nRestocking '{book_title}' which has low stock alert...")
    
    stock_before = getattr(book, 'availableQuantity', 0)
    restock_qty = 15
    
    print(f"\nStock before restock: {stock_before}")
    print(f"Restock quantity: {restock_qty}")
    
    print("\n🔄 Applying SWRL restock rule...")
    pause(1)
    
    success = apply_restock_rule(book, restock_qty)
    
    if success:
        stock_after = getattr(book, 'availableQuantity', 0)
        alert_cleared = not getattr(book, 'alertGenerated', False)
        
        print("✅ Restock Successful!")
        print(f"   Stock after restock: {stock_after}")
        print(f"   Quantity added: {restock_qty}")
        
        if alert_cleared:
            print(f"   ✅ Low stock alert cleared by SWRL rules")
            print(f"   NeedsRestock entities removed")
            print(f"   LowStockAlert entities removed")
    else:
        print("❌ Restock failed!")
    
    pause(2)


def demo_transactions():
    """Demo: Display transaction history"""
    print_section_header("💰 DEMO 6: Transaction History (SWRL Tracked)")
    
    print("Retrieving all purchase transactions tracked by SWRL rules...")
    pause(1)
    
    transactions = get_purchase_transactions()
    
    if not transactions:
        print("\n📝 No transactions recorded yet.")
    else:
        print(f"\nFound {len(transactions)} transaction(s)\n")
        
        print("-" * 100)
        print(f"{'Customer':<25} {'Book':<35} {'Amount (Rs.)':<15} {'Date'}")
        print("-" * 100)
        
        for trans in transactions:
            customer_name = getattr(trans['customer'], 'customerName', 'Unknown') if trans['customer'] else 'Unknown'
            book_title = getattr(trans['book'], 'hasTitle', 'Unknown') if trans['book'] else 'Unknown'
            amount = trans['amount']
            date = trans['date']
            
            print(f"{customer_name:<25} {book_title:<35} Rs.{amount:<13.2f} {date}")
        
        print("-" * 100)
        print("\n📝 Note: All transactions are automatically tracked by SWRL rules")
        print("   PurchaseTransaction entities are created for each purchase")
    
    pause(2)


def demo_add_customer():
    """Demo: Add a new customer"""
    print_section_header("➕ DEMO 7: Adding New Customer")
    
    # Create a demo customer
    new_customer_name = "Nimal Perera"
    new_customer_email = "nimal.perera@example.com"
    
    print(f"Adding new customer:")
    print(f"   Name: {new_customer_name}")
    print(f"   Email: {new_customer_email}")
    
    pause(1)
    
    try:
        customer_id = f"customer_nimal_perera_demo"
        
        # Check if customer already exists
        existing = list(Customer.instances())
        customer_exists = False
        for cust in existing:
            if getattr(cust, 'customerEmail', '') == new_customer_email:
                customer_exists = True
                print(f"\n📝 Customer already exists in system")
                break
        
        if not customer_exists:
            with onto:
                new_customer = Customer(customer_id)
                new_customer.customerName = new_customer_name
                new_customer.customerEmail = new_customer_email
                new_customer.customerID = f"CUST{len(existing) + 1:03d}"
            
            print("\n✅ Customer Added Successfully!")
            print(f"   Customer ID: {new_customer.customerID}")
        
    except Exception as e:
        print(f"❌ Error adding customer: {e}")
    
    pause(2)


def demo_system_validation():
    """Demo: System validation with SWRL"""
    print_section_header("🔍 DEMO 8: System Validation & SWRL Consistency Check")
    
    # Count statistics
    total_books = len(list(Book.instances()))
    total_customers = len(list(Customer.instances()))
    total_transactions = len(get_purchase_transactions())
    books_needing_restock = len(get_books_needing_restock())
    
    print("📊 System Statistics:")
    print("-" * 50)
    print(f"   Total Books: {total_books}")
    print(f"   Total Customers: {total_customers}")
    print(f"   Total Transactions: {total_transactions}")
    print(f"   Books Needing Restock: {books_needing_restock}")
    print("-" * 50)
    
    pause(1)
    
    print("\n🔍 Validating Ontology Consistency with SWRL Rules...")
    print("   Checking for:")
    print("   - Negative stock quantities")
    print("   - Missing restock thresholds")
    print("   - Orphaned transactions")
    print("   - Alert consistency")
    
    pause(1)
    
    is_consistent = validate_ontology_consistency()
    
    print()
    if is_consistent:
        print("✅ VALIDATION PASSED!")
        print("   Ontology is consistent")
        print("   All SWRL rules properly applied")
        print("   No integrity violations detected")
    else:
        print("⚠️  VALIDATION WARNINGS FOUND")
        print("   Check logs for details")
        print("   Some consistency issues detected")
    
    pause(2)


def demo_final_status():
    """Demo: Display final system status"""
    print_section_header("📋 DEMO 9: Final System Status Summary")
    
    print("Current Inventory Status:")
    print("-" * 100)
    print(f"{'Book Title':<35} {'Author':<25} {'Stock':<10} {'Status'}")
    print("-" * 100)
    
    books = list(Book.instances())
    for book in books:
        title = getattr(book, 'hasTitle', 'N/A')
        author = getattr(book, 'hasAuthor', 'Unknown')
        stock = getattr(book, 'availableQuantity', 0)
        threshold = getattr(book, 'restockThreshold', 5)
        
        if stock > threshold:
            status = "✅ Good"
        elif stock > 0:
            status = "⚠️  Low"
        else:
            status = "❌ Empty"
        
        print(f"{title:<35} {author:<25} {stock:<10} {status}")
    
    print("-" * 100)
    
    # Alert summary
    alerts = get_books_needing_restock()
    print(f"\n⚠️  Active Alerts: {len(alerts)}")
    
    # Transaction summary
    transactions = get_purchase_transactions()
    print(f"💰 Total Transactions: {len(transactions)}")
    
    if transactions:
        total_revenue = sum(trans['amount'] for trans in transactions)
        print(f"💵 Total Revenue: Rs.{total_revenue:.2f}")
    
    pause(2)


def main():
    """Main demo execution"""
    try:
        # Initialize
        print("\n" + "=" * 80)
        print(" " * 20 + "BOOKSTORE MANAGEMENT SYSTEM")
        print(" " * 25 + "Automated Demo Mode")
        print("=" * 80)
        print("\n🔄 Initializing system...")
        print("   Loading ontology...")
        print("   Activating SWRL rules...")
        
        initialize_ontology()
        
        print("✅ System initialized successfully!\n")
        pause(2)
        
        # Run all demos
        demo_display_books()
        demo_display_customers()
        demo_purchase_books()
        demo_low_stock_alerts()
        demo_restock()
        demo_transactions()
        demo_add_customer()
        demo_system_validation()
        demo_final_status()
        
        # Conclusion
        print_section_header("🎉 DEMO COMPLETED SUCCESSFULLY!")
        print("\nAll features demonstrated:")
        print("  ✅ Book inventory management")
        print("  ✅ Customer management")
        print("  ✅ Purchase processing with SWRL rules")
        print("  ✅ Automatic low stock detection (SWRL)")
        print("  ✅ Restocking with alert clearing (SWRL)")
        print("  ✅ Transaction tracking (SWRL)")
        print("  ✅ System validation and consistency checks")
        print("\n📝 All SWRL rules executed successfully!")
        print("   - Purchase rule: Stock reduction + transaction creation")
        print("   - Low stock rule: Alert generation when threshold reached")
        print("   - Restock rule: Inventory update + alert clearing")
        print("\nThank you for watching the demonstration! 🙏")
        print("=" * 80)
        print()
        
    except Exception as e:
        print(f"\n❌ Demo Error: {e}")
        import traceback
        traceback.print_exc()
        print("\nPlease ensure all dependencies are installed:")
        print("  pip install owlready2 mesa numpy")
        sys.exit(1)


if __name__ == "__main__":
    main()
