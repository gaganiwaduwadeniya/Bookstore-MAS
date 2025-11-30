# -*- coding: utf-8 -*-
"""
Phase 7: Run Simulation and Summarize Results (main.py)
Comprehensive simulation runner for the Bookstore Multi-Agent System
Integrates ontology, SWRL rules, agents, and message bus communication
"""

import sys
import os
import json
import time
from datetime import datetime

# Configure UTF-8 encoding for Windows console
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        # Python < 3.7 fallback
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')
from typing import Dict, List, Any, Optional

# Add project root to path
sys.path.append(os.path.dirname(__file__))

# Import simulation components
from simulation.simulation import BookstoreModel, SimulationConfig
from agents.agents import CustomerBehavior, EmployeeRole

def print_header(title: str, width: int = 80):
    """Print formatted header"""
    print("=" * width)
    print(f"{title:^{width}}")
    print("=" * width)

def print_section(title: str, width: int = 60):
    """Print formatted section header"""
    print("\n" + "-" * width)
    print(f"{title}")
    print("-" * width)

def initialize_model(config: SimulationConfig = None) -> BookstoreModel:
    """
    Step 1: Initialize Model and Run Steps
    Create and configure the simulation model with all components
    """
    print_section("🚀 INITIALIZING BOOKSTORE SIMULATION MODEL")
    
    # Use default config if none provided
    if config is None:
        config = SimulationConfig(
            num_customers=4,
            num_employees=3,
            max_steps=25,
            customer_arrival_rate=0.8,
            employee_work_rate=0.9,
            restock_threshold=3,
            initial_customer_budget_min=5000.0,
            initial_customer_budget_max=15000.0,
            seed=42  # For reproducible results
        )
    
    print(f"📋 Configuration:")
    print(f"   Customers: {config.num_customers}")
    print(f"   Employees: {config.num_employees}")
    print(f"   Max Steps: {config.max_steps}")
    print(f"   Restock Threshold: {config.restock_threshold}")
    print(f"   Customer Budget: Rs. {config.initial_customer_budget_min}-Rs. {config.initial_customer_budget_max}")
    print(f"   Random Seed: {config.seed}")
    
    # Initialize model with full feature set
    print(f"\n🔧 Initializing model components...")
    model = BookstoreModel(config=config, use_ontology=True)
    
    print(f"✅ Model initialized successfully:")
    print(f"   📚 Books: {len(model.book_agents)}")
    print(f"   👥 Customers: {len(model.customer_agents)}")
    print(f"   👷 Employees: {len(model.employee_agents)}")
    print(f"   🧠 Ontology: {'Enabled' if model.use_ontology else 'Disabled'}")
    print(f"   📡 Message Bus: {'Enabled' if model.message_bus else 'Disabled'}")
    
    return model

def run_simulation_steps(model: BookstoreModel, verbose: bool = True) -> Dict[str, Any]:
    """
    Step 2: Collect Data During Simulation
    Run simulation steps with detailed data collection and monitoring
    """
    print_section(f"🎬 RUNNING SIMULATION FOR {model.config.max_steps} STEPS")
    
    # Initialize tracking data
    step_data = []
    start_time = time.time()
    
    # Pre-simulation state
    initial_state = {
        'total_books': sum(book.quantity for book in model.book_agents),
        'total_customer_budget': sum(customer.budget for customer in model.customer_agents),
        'active_employees': len([emp for emp in model.employee_agents if emp.is_working])
    }
    
    if verbose:
        print(f"📊 Initial State:")
        print(f"   Total Books in Stock: {initial_state['total_books']}")
        print(f"   Total Customer Budget: Rs. {initial_state['total_customer_budget']:.2f}")
        print(f"   Active Employees: {initial_state['active_employees']}")
        print(f"\n⏱️  Starting simulation at {datetime.now().strftime('%H:%M:%S')}")
        print(f"{'':=<60}")
    
    # Run simulation steps
    step = 0
    while model.running and step < model.config.max_steps:
        step += 1
        
        # Record pre-step state
        pre_step_state = {
            'purchases': len(model.purchases),
            'restocks': len(model.restocks),
            'revenue': model.metrics.total_revenue,
            'active_customers': sum(1 for c in model.customer_agents if c.is_active),
            'message_stats': model.message_bus.get_stats() if model.message_bus else {}
        }
        
        # Execute simulation step
        model.step()
        
        # Record post-step state
        post_step_state = {
            'purchases': len(model.purchases),
            'restocks': len(model.restocks),
            'revenue': model.metrics.total_revenue,
            'active_customers': sum(1 for c in model.customer_agents if c.is_active),
            'message_stats': model.message_bus.get_stats() if model.message_bus else {}
        }
        
        # Calculate step changes
        step_changes = {
            'new_purchases': post_step_state['purchases'] - pre_step_state['purchases'],
            'new_restocks': post_step_state['restocks'] - pre_step_state['restocks'],
            'revenue_change': post_step_state['revenue'] - pre_step_state['revenue'],
            'customer_change': post_step_state['active_customers'] - pre_step_state['active_customers'],
            'messages_sent': (post_step_state['message_stats'].get('messages_sent', 0) - 
                            pre_step_state['message_stats'].get('messages_sent', 0))
        }
        
        # Store step data
        step_info = {
            'step': step,
            'pre_state': pre_step_state,
            'post_state': post_step_state,
            'changes': step_changes,
            'timestamp': datetime.now().isoformat()
        }
        step_data.append(step_info)
        
        # Print step summary if verbose
        if verbose and (step_changes['new_purchases'] > 0 or step_changes['new_restocks'] > 0 or step % 5 == 0):
            status = "📈" if step_changes['revenue_change'] > 0 else "📊"
            print(f"{status} Step {step:2d}: "
                  f"{step_changes['new_purchases']} purchases (+Rs. {step_changes['revenue_change']:.2f}), "
                  f"{step_changes['new_restocks']} restocks, "
                  f"{post_step_state['active_customers']} active customers")
            
            if model.message_bus and step_changes['messages_sent'] > 0:
                print(f"          📨 {step_changes['messages_sent']} messages sent")
        
        # Early termination if no active customers
        if post_step_state['active_customers'] == 0:
            print(f"🚫 No active customers remaining - ending simulation at step {step}")
            break
    
    simulation_time = time.time() - start_time
    
    if verbose:
        print(f"{'':=<60}")
        print(f"⏱️  Simulation completed in {simulation_time:.2f} seconds")
        print(f"📊 Final Step: {step}/{model.config.max_steps}")
    
    return {
        'step_data': step_data,
        'initial_state': initial_state,
        'final_step': step,
        'simulation_time': simulation_time,
        'completed_normally': model.running
    }

def output_comprehensive_results(model: BookstoreModel, simulation_data: Dict[str, Any]):
    """
    Step 3: Output Results
    Generate comprehensive simulation results and analysis
    """
    print_header("📊 COMPREHENSIVE SIMULATION RESULTS SUMMARY")
    
    # Get final simulation report
    final_report = model.get_simulation_report()
    
    # === EXECUTIVE SUMMARY ===
    print_section("🎯 EXECUTIVE SUMMARY")
    metrics = final_report['metrics']
    print(f"Simulation Duration: {simulation_data['final_step']} steps ({simulation_data['simulation_time']:.2f}s)")
    print(f"Total Revenue Generated: Rs. {metrics['total_revenue']:,.2f}")
    print(f"Books Sold: {metrics['books_sold']} units")
    print(f"Transactions Completed: {metrics['total_purchases']}")
    print(f"Restock Operations: {metrics['total_restocks']}")
    print(f"Average Transaction Value: Rs. {metrics['average_purchase_value']:.2f}")
    print(f"Customer Satisfaction: {metrics['customer_satisfaction']:.1f}%")
    
    # === DETAILED TRANSACTION ANALYSIS ===
    print_section("💰 DETAILED TRANSACTION ANALYSIS")
    
    print("📋 Purchase Summary:")
    if model.purchases:
        for i, purchase in enumerate(model.purchases, 1):
            customer = next((c for c in model.customer_agents if c.unique_id == purchase.customer_id), None)
            customer_name = customer.name if customer else f"Customer_{purchase.customer_id}"
            print(f"   {i:2d}. {customer_name} bought '{purchase.book_title}' "
                  f"for Rs. {purchase.price:.2f} (Step {purchase.timestamp})")
    else:
        print("   No purchases recorded")
    
    print(f"\n📦 Restock Summary:")
    if model.restocks:
        for i, restock in enumerate(model.restocks, 1):
            employee = next((e for e in model.employee_agents if e.unique_id == restock.employee_id), None)
            employee_name = employee.name if employee else f"Employee_{restock.employee_id}"
            print(f"   {i:2d}. {employee_name} restocked {restock.quantity_added}x '{restock.book_title}' "
                  f"-> {restock.new_total} total (Step {restock.timestamp})")
    else:
        print("   No restocks performed")
    
    # === AGENT PERFORMANCE ANALYSIS ===
    print_section("👥 AGENT PERFORMANCE ANALYSIS")
    
    print("📚 Book Inventory Status:")
    for book_info in final_report['books_status']:
        status_icon = "🔴" if book_info['current_stock'] <= 3 else "🟡" if book_info['current_stock'] <= 7 else "🟢"
        print(f"   {status_icon} '{book_info['title']}' by {book_info['author']}")
        print(f"      Stock: {book_info['current_stock']} | Sold: {book_info['total_sold']} | Revenue: Rs. {book_info['revenue_generated']:.2f}")
    
    print(f"\n👤 Customer Performance:")
    for customer_info in final_report['customer_status']:
        activity_icon = "🛒" if customer_info['is_active'] else "💤"
        behavior_icon = {"buyer": "💳", "browser": "👀", "researcher": "🔍"}.get(customer_info['behavior'], "👤")
        print(f"   {activity_icon}{behavior_icon} {customer_info['name']} ({customer_info['behavior'].title()})")
        print(f"      Budget: Rs. {customer_info['remaining_budget']:.2f} | Purchases: {customer_info['purchases_made']} | Spent: Rs. {customer_info['total_spent']:.2f}")
    
    print(f"\n👷 Employee Performance:")
    for employee_info in final_report['employee_status']:
        role_icon = {"manager": "👨‍💼", "inventory_clerk": "📦", "sales_associate": "🏪"}.get(employee_info['role'], "👷")
        efficiency_icon = "⭐" if employee_info['efficiency'] > 0.8 else "✅" if employee_info['efficiency'] > 0.6 else "➖"
        print(f"   {role_icon}{efficiency_icon} {employee_info['name']} ({employee_info['role'].replace('_', ' ').title()})")
        print(f"      Efficiency: {employee_info['efficiency']:.1%} | Restocks: {employee_info['restocks_performed']} | Items: {employee_info['items_restocked']}")
    
    # === TECHNOLOGY INTEGRATION STATUS ===
    print_section("🔧 TECHNOLOGY INTEGRATION STATUS")
    
    # SWRL Status
    swrl_status = final_report.get('swrl_status', {})
    swrl_icon = "✅" if swrl_status.get('enabled') and swrl_status.get('consistent') else "❌"
    print(f"🧠 SWRL Semantic Reasoning: {swrl_icon}")
    if swrl_status.get('enabled'):
        print(f"   Consistency: {'Valid' if swrl_status.get('consistent') else 'Issues Detected'}")
        if swrl_status.get('rules_applied'):
            for rule, status in swrl_status['rules_applied'].items():
                print(f"   {rule.replace('_', ' ').title()}: {status}")
    
    # Message Bus Status
    mb_status = final_report.get('message_bus_status', {})
    mb_icon = "✅" if mb_status.get('enabled') else "❌"
    print(f"\n📡 Message Bus Communication: {mb_icon}")
    if mb_status.get('enabled'):
        stats = mb_status.get('statistics', {})
        print(f"   Messages Sent: {stats.get('messages_sent', 0)}")
        print(f"   Messages Delivered: {stats.get('messages_delivered', 0)}")
        print(f"   Delivery Efficiency: {(stats.get('messages_delivered', 0) / max(1, stats.get('messages_sent', 1))) * 100:.1f}%")
        print(f"   Agents Connected: {stats.get('agents_registered', 0)}")
        print(f"   Active Subscriptions: {stats.get('subscriptions_count', 0)}")
    
    # === SIMULATION DYNAMICS ===
    print_section("📈 SIMULATION DYNAMICS")
    
    # Activity timeline
    active_steps = [step for step in simulation_data['step_data'] 
                   if step['changes']['new_purchases'] > 0 or step['changes']['new_restocks'] > 0]
    
    print(f"Activity Timeline ({len(active_steps)} active steps):")
    for step_info in active_steps:
        step_num = step_info['step']
        changes = step_info['changes']
        activity_desc = []
        
        if changes['new_purchases'] > 0:
            activity_desc.append(f"{changes['new_purchases']} purchase(s)")
        if changes['new_restocks'] > 0:
            activity_desc.append(f"{changes['new_restocks']} restock(s)")
        if changes['messages_sent'] > 0:
            activity_desc.append(f"{changes['messages_sent']} message(s)")
        
        print(f"   Step {step_num:2d}: {', '.join(activity_desc)}")
    
    # Performance metrics over time
    if len(simulation_data['step_data']) > 1:
        total_steps = len(simulation_data['step_data'])
        purchase_steps = len([s for s in simulation_data['step_data'] if s['changes']['new_purchases'] > 0])
        restock_steps = len([s for s in simulation_data['step_data'] if s['changes']['new_restocks'] > 0])
        
        print(f"\nActivity Distribution:")
        print(f"   Purchase Activity: {purchase_steps}/{total_steps} steps ({purchase_steps/total_steps*100:.1f}%)")
        print(f"   Restock Activity: {restock_steps}/{total_steps} steps ({restock_steps/total_steps*100:.1f}%)")
        print(f"   Peak Revenue Step: {max(simulation_data['step_data'], key=lambda x: x['changes']['revenue_change'])['step']}")

def save_simulation_results(model: BookstoreModel, simulation_data: Dict[str, Any], 
                          filename: str = None) -> str:
    """Save detailed simulation results to JSON file"""
    
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"simulation_results_{timestamp}.json"
    
    # Prepare comprehensive results data
    results_data = {
        'metadata': {
            'timestamp': datetime.now().isoformat(),
            'simulation_duration': simulation_data['simulation_time'],
            'steps_completed': simulation_data['final_step'],
            'version': '1.0',
            'features': {
                'ontology': model.use_ontology,
                'message_bus': model.message_bus is not None,
                'swrl_rules': True  # Always enabled in current version
            }
        },
        'configuration': {
            'num_customers': model.config.num_customers,
            'num_employees': model.config.num_employees,
            'max_steps': model.config.max_steps,
            'restock_threshold': model.config.restock_threshold,
            'seed': model.config.seed
        },
        'simulation_report': model.get_simulation_report(),
        'detailed_transactions': {
            'purchases': [
                {
                    'step': p.timestamp,
                    'customer_id': p.customer_id,
                    'book_title': p.book_title,
                    'price': p.price,
                    'quantity': p.quantity
                }
                for p in model.purchases
            ],
            'restocks': [
                {
                    'step': r.timestamp,
                    'employee_id': r.employee_id,
                    'book_title': r.book_title,
                    'quantity_added': r.quantity_added,
                    'new_total': r.new_total
                }
                for r in model.restocks
            ]
        },
        'step_by_step_data': simulation_data['step_data']
    }
    
    # Save to file
    filepath = os.path.join(os.path.dirname(__file__), filename)
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, indent=2, default=str)
        print(f"\n💾 Simulation results saved to: {filename}")
        return filepath
    except Exception as e:
        print(f"\n❌ Error saving results: {e}")
        return None

def run_bookstore_simulation(steps: int = 25, customers: int = 4, employees: int = 3, 
                           verbose: bool = True, save_results: bool = True) -> Dict[str, Any]:
    """
    Main function to run complete bookstore simulation with all features
    
    Args:
        steps: Number of simulation steps to run
        customers: Number of customer agents
        employees: Number of employee agents  
        verbose: Print detailed step-by-step output
        save_results: Save results to JSON file
    
    Returns:
        Dictionary containing complete simulation results
    """
    
    print_header("🏪 BOOKSTORE MULTI-AGENT SYSTEM SIMULATION")
    print(f"🕒 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Step 1: Initialize Model
    config = SimulationConfig(
        num_customers=customers,
        num_employees=employees,
        max_steps=steps,
        seed=42
    )
    
    model = initialize_model(config)
    
    # Step 2: Run Simulation with Data Collection
    simulation_data = run_simulation_steps(model, verbose=verbose)
    
    # Step 3: Output Comprehensive Results
    output_comprehensive_results(model, simulation_data)
    
    # Optional: Save detailed results
    saved_file = None
    if save_results:
        saved_file = save_simulation_results(model, simulation_data)
    
    print_header("✅ SIMULATION COMPLETED SUCCESSFULLY")
    
    return {
        'model': model,
        'simulation_data': simulation_data,
        'final_report': model.get_simulation_report(),
        'saved_file': saved_file
    }

# Predefined simulation scenarios
def run_quick_demo(verbose: bool = True):
    """Run a quick 10-step demo simulation"""
    print("🚀 Running Quick Demo Simulation...")
    return run_bookstore_simulation(steps=10, customers=2, employees=1, verbose=verbose)

def run_standard_simulation(verbose: bool = True):
    """Run standard 25-step simulation"""
    print("🚀 Running Standard Simulation...")
    return run_bookstore_simulation(steps=25, customers=4, employees=3, verbose=verbose)

def run_extended_simulation(verbose: bool = True):
    """Run extended 50-step simulation"""
    print("🚀 Running Extended Simulation...")
    return run_bookstore_simulation(steps=50, customers=6, employees=4, verbose=verbose)

if __name__ == "__main__":
    """
    Main execution block - Run comprehensive bookstore simulation
    """
    
    try:
        # Parse command line arguments (basic implementation)
        import sys
        
        if len(sys.argv) > 1:
            scenario = sys.argv[1].lower()
            
            if scenario == "manual":
                # Run manual ordering system
                print("🚀 Starting Manual Ordering System...")
                #from manual_ordering import ManualOrderingSystem
                #ordering_system = ManualOrderingSystem()
                #ordering_system.run_interactive_mode()
                sys.exit(0)
            elif scenario == "demo":
                results = run_quick_demo()
            elif scenario == "extended":
                results = run_extended_simulation()
            elif scenario == "standard":
                results = run_standard_simulation()
            else:
                print(f"Unknown scenario: {scenario}")
                print("Available scenarios: manual, demo, standard, extended")
                results = run_standard_simulation()
        else:
            # Default: run standard simulation
            results = run_standard_simulation()
        
        print(f"\n🎉 Bookstore simulation completed successfully!")
        print(f"📊 Total Revenue: Rs. {results['final_report']['metrics']['total_revenue']:.2f}")
        print(f"📚 Books Sold: {results['final_report']['metrics']['books_sold']}")
        print(f"🛒 Transactions: {results['final_report']['metrics']['total_purchases']}")
        
        if results['saved_file']:
            print(f"💾 Results saved to: {os.path.basename(results['saved_file'])}")
            
    except KeyboardInterrupt:
        print("\n🛑 Simulation interrupted by user")
    except Exception as e:
        print(f"\n❌ Simulation failed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print(f"\n🕒 Session ended at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")