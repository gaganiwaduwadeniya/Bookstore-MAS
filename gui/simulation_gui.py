"""
Elegant GUI for Bookstore Multi-Agent System Simulation
Interactive control panel for running and monitoring simulations
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import sys
import os
import threading
from datetime import datetime
import json

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from simulation.simulation import BookstoreModel, SimulationConfig
from agents.agents import CustomerBehavior, EmployeeRole


class BookstoreSimulationGUI:
    """Elegant GUI for bookstore simulation control"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("🏪 Bookstore Multi-Agent System - Simulation Control")
        self.root.geometry("1000x750")
        self.root.configure(bg='#f0f4f8')
        
        # Simulation state
        self.simulation_running = False
        self.current_model = None
        self.simulation_thread = None
        
        # Create UI
        self._create_header()
        self._create_configuration_panel()
        self._create_control_panel()
        self._create_output_panel()
        self._create_results_panel()
        self._create_status_bar()
        
    def _create_header(self):
        """Create elegant header"""
        header_frame = tk.Frame(self.root, bg='#2c3e50', height=80)
        header_frame.pack(fill=tk.X, padx=0, pady=0)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(
            header_frame,
            text="🏪 Bookstore Multi-Agent System",
            font=("Segoe UI", 24, "bold"),
            fg="white",
            bg="#2c3e50"
        )
        title_label.pack(pady=20)
        
        subtitle_label = tk.Label(
            header_frame,
            text="Advanced Simulation Control & Monitoring",
            font=("Segoe UI", 11),
            fg="#ecf0f1",
            bg="#2c3e50"
        )
        subtitle_label.pack()
    
    def _create_configuration_panel(self):
        """Create configuration input panel"""
        config_frame = tk.LabelFrame(
            self.root,
            text="⚙️ Simulation Configuration",
            font=("Segoe UI", 12, "bold"),
            bg='#ecf0f1',
            fg='#2c3e50',
            padx=15,
            pady=15
        )
        config_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Create grid layout
        inner_frame = tk.Frame(config_frame, bg='#ecf0f1')
        inner_frame.pack(fill=tk.X)
        
        # Row 1: Customers and Employees
        self._create_labeled_spinbox(inner_frame, "👥 Number of Customers:", 1, 50, 4, 0, 0)
        self.customers_var = self.spinbox_vars[-1]
        
        self._create_labeled_spinbox(inner_frame, "👷 Number of Employees:", 1, 20, 3, 0, 2)
        self.employees_var = self.spinbox_vars[-1]
        
        # Row 2: Books and Steps
        self._create_labeled_spinbox(inner_frame, "📚 Number of Books:", 3, 20, 8, 1, 0)
        self.books_var = self.spinbox_vars[-1]
        
        self._create_labeled_spinbox(inner_frame, "⏱️ Simulation Steps:", 10, 200, 25, 1, 2)
        self.steps_var = self.spinbox_vars[-1]
        
        # Row 3: Budget range
        self._create_labeled_entry(inner_frame, "💰 Min Budget (Rs.):", "5000", 2, 0)
        self.min_budget_var = self.entry_vars[-1]
        
        self._create_labeled_entry(inner_frame, "💰 Max Budget (Rs.):", "15000", 2, 2)
        self.max_budget_var = self.entry_vars[-1]
        
        # Row 4: Advanced settings
        self._create_labeled_spinbox(inner_frame, "📦 Restock Threshold:", 1, 10, 3, 3, 0)
        self.threshold_var = self.spinbox_vars[-1]
        
        self._create_labeled_entry(inner_frame, "🎲 Random Seed (optional):", "42", 3, 2)
        self.seed_var = self.entry_vars[-1]
        
    def _create_labeled_spinbox(self, parent, label_text, from_, to_, default, row, col):
        """Helper to create labeled spinbox"""
        if not hasattr(self, 'spinbox_vars'):
            self.spinbox_vars = []
        
        label = tk.Label(
            parent,
            text=label_text,
            font=("Segoe UI", 10),
            bg='#ecf0f1',
            fg='#34495e'
        )
        label.grid(row=row, column=col, sticky='w', padx=10, pady=8)
        
        var = tk.IntVar(value=default)
        spinbox = ttk.Spinbox(
            parent,
            from_=from_,
            to=to_,
            textvariable=var,
            width=15,
            font=("Segoe UI", 10)
        )
        spinbox.grid(row=row, column=col+1, sticky='w', padx=10, pady=8)
        
        self.spinbox_vars.append(var)
    
    def _create_labeled_entry(self, parent, label_text, default, row, col):
        """Helper to create labeled entry"""
        if not hasattr(self, 'entry_vars'):
            self.entry_vars = []
        
        label = tk.Label(
            parent,
            text=label_text,
            font=("Segoe UI", 10),
            bg='#ecf0f1',
            fg='#34495e'
        )
        label.grid(row=row, column=col, sticky='w', padx=10, pady=8)
        
        var = tk.StringVar(value=default)
        entry = ttk.Entry(
            parent,
            textvariable=var,
            width=17,
            font=("Segoe UI", 10)
        )
        entry.grid(row=row, column=col+1, sticky='w', padx=10, pady=8)
        
        self.entry_vars.append(var)
    
    def _create_control_panel(self):
        """Create control buttons"""
        control_frame = tk.Frame(self.root, bg='#f0f4f8')
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Start button
        self.start_button = tk.Button(
            control_frame,
            text="▶️  Start Simulation",
            font=("Segoe UI", 12, "bold"),
            bg='#27ae60',
            fg='white',
            activebackground='#229954',
            activeforeground='white',
            relief=tk.RAISED,
            bd=3,
            padx=20,
            pady=10,
            cursor='hand2',
            command=self.start_simulation
        )
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        # Stop button
        self.stop_button = tk.Button(
            control_frame,
            text="⏹️  Stop Simulation",
            font=("Segoe UI", 12, "bold"),
            bg='#e74c3c',
            fg='white',
            activebackground='#c0392b',
            activeforeground='white',
            relief=tk.RAISED,
            bd=3,
            padx=20,
            pady=10,
            cursor='hand2',
            state=tk.DISABLED,
            command=self.stop_simulation
        )
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        # Clear button
        clear_button = tk.Button(
            control_frame,
            text="🗑️  Clear Output",
            font=("Segoe UI", 12, "bold"),
            bg='#95a5a6',
            fg='white',
            activebackground='#7f8c8d',
            activeforeground='white',
            relief=tk.RAISED,
            bd=3,
            padx=20,
            pady=10,
            cursor='hand2',
            command=self.clear_output
        )
        clear_button.pack(side=tk.LEFT, padx=5)
        
        # Export button
        export_button = tk.Button(
            control_frame,
            text="💾 Export Results",
            font=("Segoe UI", 12, "bold"),
            bg='#3498db',
            fg='white',
            activebackground='#2980b9',
            activeforeground='white',
            relief=tk.RAISED,
            bd=3,
            padx=20,
            pady=10,
            cursor='hand2',
            command=self.export_results
        )
        export_button.pack(side=tk.LEFT, padx=5)
    
    def _create_output_panel(self):
        """Create output console"""
        output_frame = tk.LabelFrame(
            self.root,
            text="📊 Simulation Output & Progress",
            font=("Segoe UI", 12, "bold"),
            bg='#ecf0f1',
            fg='#2c3e50',
            padx=10,
            pady=10
        )
        output_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Create scrolled text widget
        self.output_text = scrolledtext.ScrolledText(
            output_frame,
            wrap=tk.WORD,
            font=("Consolas", 9),
            bg='#1e1e1e',
            fg='#d4d4d4',
            insertbackground='white',
            selectbackground='#264f78'
        )
        self.output_text.pack(fill=tk.BOTH, expand=True)
        
        # Configure text tags for colored output
        self.output_text.tag_config('success', foreground='#4ec9b0')
        self.output_text.tag_config('warning', foreground='#dcdcaa')
        self.output_text.tag_config('error', foreground='#f48771')
        self.output_text.tag_config('info', foreground='#9cdcfe')
        self.output_text.tag_config('header', foreground='#c586c0', font=("Consolas", 9, "bold"))
    
    def _create_results_panel(self):
        """Create results summary panel"""
        results_frame = tk.LabelFrame(
            self.root,
            text="📈 Quick Results Summary",
            font=("Segoe UI", 11, "bold"),
            bg='#ecf0f1',
            fg='#2c3e50',
            padx=10,
            pady=10
        )
        results_frame.pack(fill=tk.X, padx=20, pady=5)
        
        # Create result labels
        inner = tk.Frame(results_frame, bg='#ecf0f1')
        inner.pack(fill=tk.X)
        
        self.revenue_label = self._create_result_label(inner, "💰 Revenue:", "Rs. 0.00", 0)
        self.books_sold_label = self._create_result_label(inner, "📚 Books Sold:", "0", 1)
        self.transactions_label = self._create_result_label(inner, "🛒 Transactions:", "0", 2)
        self.satisfaction_label = self._create_result_label(inner, "😊 Satisfaction:", "0%", 3)
    
    def _create_result_label(self, parent, label_text, default_value, col):
        """Helper to create result display label"""
        frame = tk.Frame(parent, bg='#ecf0f1')
        frame.grid(row=0, column=col, padx=15, pady=5)
        
        label = tk.Label(
            frame,
            text=label_text,
            font=("Segoe UI", 10, "bold"),
            bg='#ecf0f1',
            fg='#34495e'
        )
        label.pack()
        
        value = tk.Label(
            frame,
            text=default_value,
            font=("Segoe UI", 14, "bold"),
            bg='#ecf0f1',
            fg='#27ae60'
        )
        value.pack()
        
        return value
    
    def _create_status_bar(self):
        """Create status bar at bottom"""
        status_frame = tk.Frame(self.root, bg='#34495e', height=30)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        status_frame.pack_propagate(False)
        
        self.status_label = tk.Label(
            status_frame,
            text="🟢 Ready to start simulation",
            font=("Segoe UI", 9),
            bg='#34495e',
            fg='#ecf0f1',
            anchor='w'
        )
        self.status_label.pack(side=tk.LEFT, padx=10)
        
        self.time_label = tk.Label(
            status_frame,
            text=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            font=("Segoe UI", 9),
            bg='#34495e',
            fg='#ecf0f1',
            anchor='e'
        )
        self.time_label.pack(side=tk.RIGHT, padx=10)
        
        # Update time periodically
        self._update_time()
    
    def _update_time(self):
        """Update time display"""
        self.time_label.config(text=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.root.after(1000, self._update_time)
    
    def log(self, message, tag='info'):
        """Log message to output console"""
        self.output_text.insert(tk.END, message + '\n', tag)
        self.output_text.see(tk.END)
        self.root.update_idletasks()
    
    def update_status(self, message, emoji='🟢'):
        """Update status bar"""
        self.status_label.config(text=f"{emoji} {message}")
    
    def start_simulation(self):
        """Start the simulation in a separate thread"""
        if self.simulation_running:
            messagebox.showwarning("Already Running", "Simulation is already running!")
            return
        
        try:
            # Validate inputs
            num_customers = self.customers_var.get()
            num_employees = self.employees_var.get()
            num_books = self.books_var.get()
            max_steps = self.steps_var.get()
            min_budget = float(self.min_budget_var.get())
            max_budget = float(self.max_budget_var.get())
            threshold = self.threshold_var.get()
            
            seed_str = self.seed_var.get().strip()
            seed = int(seed_str) if seed_str and seed_str.isdigit() else None
            
            if min_budget >= max_budget:
                messagebox.showerror("Invalid Input", "Min budget must be less than max budget!")
                return
            
            # Update UI state
            self.simulation_running = True
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.update_status("Simulation running...", "🔄")
            
            # Clear previous output
            self.output_text.delete(1.0, tk.END)
            
            # Start simulation thread
            self.simulation_thread = threading.Thread(
                target=self._run_simulation,
                args=(num_customers, num_employees, max_steps, min_budget, max_budget, threshold, seed),
                daemon=True
            )
            self.simulation_thread.start()
            
        except ValueError as e:
            messagebox.showerror("Invalid Input", f"Please enter valid numbers:\n{str(e)}")
            self.simulation_running = False
    
    def _run_simulation(self, num_customers, num_employees, max_steps, min_budget, max_budget, threshold, seed):
        """Run simulation in separate thread"""
        try:
            self.log("=" * 80, 'header')
            self.log("🏪 BOOKSTORE MULTI-AGENT SYSTEM SIMULATION", 'header')
            self.log("=" * 80, 'header')
            self.log(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 'info')
            self.log("")
            
            # Create configuration
            config = SimulationConfig(
                num_customers=num_customers,
                num_employees=num_employees,
                max_steps=max_steps,
                restock_threshold=threshold,
                initial_customer_budget_min=min_budget,
                initial_customer_budget_max=max_budget,
                seed=seed
            )
            
            self.log("⚙️ Configuration:", 'header')
            self.log(f"   Customers: {num_customers}", 'info')
            self.log(f"   Employees: {num_employees}", 'info')
            self.log(f"   Max Steps: {max_steps}", 'info')
            self.log(f"   Budget Range: Rs. {min_budget:,.2f} - Rs. {max_budget:,.2f}", 'info')
            self.log(f"   Restock Threshold: {threshold}", 'info')
            self.log(f"   Random Seed: {seed if seed else 'Random'}", 'info')
            self.log("")
            
            # Initialize model
            self.log("🔧 Initializing simulation model...", 'info')
            self.current_model = BookstoreModel(config=config, use_ontology=True)
            
            self.log(f"✅ Model initialized successfully!", 'success')
            self.log(f"   📚 Books: {len(self.current_model.book_agents)}", 'success')
            self.log(f"   👥 Customers: {len(self.current_model.customer_agents)}", 'success')
            self.log(f"   👷 Employees: {len(self.current_model.employee_agents)}", 'success')
            self.log("")
            
            # Run simulation steps
            self.log("🎬 Starting simulation steps...", 'header')
            self.log("-" * 80, 'header')
            
            step = 0
            while self.simulation_running and self.current_model.running and step < max_steps:
                step += 1
                
                # Record pre-step metrics
                pre_purchases = len(self.current_model.purchases)
                pre_revenue = self.current_model.metrics.total_revenue
                
                # Execute step
                self.current_model.step()
                
                # Record post-step metrics
                new_purchases = len(self.current_model.purchases) - pre_purchases
                new_revenue = self.current_model.metrics.total_revenue - pre_revenue
                active_customers = sum(1 for c in self.current_model.customer_agents if c.is_active)
                
                # Log progress
                if new_purchases > 0 or step % 5 == 0:
                    emoji = "📈" if new_purchases > 0 else "📊"
                    tag = 'success' if new_purchases > 0 else 'info'
                    self.log(
                        f"{emoji} Step {step:3d}: {new_purchases} purchases (+Rs. {new_revenue:,.2f}), "
                        f"{active_customers} active customers",
                        tag
                    )
                
                # Update results panel periodically
                if step % 2 == 0:
                    self._update_results_display()
            
            # Simulation completed
            self.log("-" * 80, 'header')
            self.log("✅ Simulation completed successfully!", 'success')
            self.log("")
            
            # Display final results
            self._display_final_results()
            
            self.update_status("Simulation completed successfully", "✅")
            
        except Exception as e:
            self.log(f"❌ Error during simulation: {str(e)}", 'error')
            self.update_status("Simulation failed", "❌")
            messagebox.showerror("Simulation Error", f"An error occurred:\n{str(e)}")
        
        finally:
            self.simulation_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
    
    def _update_results_display(self):
        """Update the results summary panel"""
        if not self.current_model:
            return
        
        metrics = self.current_model.metrics
        
        self.revenue_label.config(text=f"Rs. {metrics.total_revenue:,.2f}")
        self.books_sold_label.config(text=f"{metrics.books_sold}")
        self.transactions_label.config(text=f"{metrics.total_purchases}")
        
        # Calculate satisfaction
        active_customers = sum(1 for c in self.current_model.customer_agents if c.is_active)
        total_customers = len(self.current_model.customer_agents)
        satisfaction = (active_customers / total_customers * 100) if total_customers > 0 else 0
        self.satisfaction_label.config(text=f"{satisfaction:.1f}%")
    
    def _display_final_results(self):
        """Display comprehensive final results"""
        if not self.current_model:
            return
        
        report = self.current_model.get_simulation_report()
        metrics = report['metrics']
        
        self.log("=" * 80, 'header')
        self.log("📊 COMPREHENSIVE SIMULATION RESULTS", 'header')
        self.log("=" * 80, 'header')
        self.log("")
        
        self.log("🎯 Executive Summary:", 'header')
        self.log(f"   Total Revenue: Rs. {metrics['total_revenue']:,.2f}", 'success')
        self.log(f"   Books Sold: {metrics['books_sold']} units", 'success')
        self.log(f"   Transactions: {metrics['total_purchases']}", 'success')
        self.log(f"   Restocks: {metrics['total_restocks']}", 'success')
        self.log(f"   Avg Transaction: Rs. {metrics['average_purchase_value']:,.2f}", 'info')
        self.log(f"   Customer Satisfaction: {metrics['customer_satisfaction']:.1f}%", 'info')
        self.log("")
        
        self.log("📚 Top Selling Books:", 'header')
        books = sorted(report['books_status'], key=lambda x: x['total_sold'], reverse=True)[:5]
        for i, book in enumerate(books, 1):
            self.log(
                f"   {i}. '{book['title']}' - {book['total_sold']} sold, "
                f"Rs. {book['revenue_generated']:,.2f} revenue",
                'success' if book['total_sold'] > 0 else 'info'
            )
        self.log("")
        
        self.log("👤 Customer Performance:", 'header')
        for customer in report['customer_status'][:5]:
            status = "Active" if customer['is_active'] else "Inactive"
            self.log(
                f"   {customer['name']} ({customer['behavior'].title()}): "
                f"{customer['purchases_made']} purchases, Rs. {customer['total_spent']:,.2f} spent [{status}]",
                'success' if customer['purchases_made'] > 0 else 'info'
            )
        
        self.log("")
        self.log(f"Session ended at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 'info')
        
        # Update final results display
        self._update_results_display()
    
    def stop_simulation(self):
        """Stop the running simulation"""
        if self.simulation_running:
            self.simulation_running = False
            self.log("\n⏹️ Stopping simulation...", 'warning')
            self.update_status("Simulation stopped by user", "⏹️")
    
    def clear_output(self):
        """Clear output console"""
        self.output_text.delete(1.0, tk.END)
        self.update_status("Output cleared", "🗑️")
    
    def export_results(self):
        """Export simulation results to JSON"""
        if not self.current_model:
            messagebox.showwarning("No Results", "No simulation results to export. Please run a simulation first.")
            return
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"simulation_results_{timestamp}.json"
            filepath = os.path.join(os.path.dirname(os.path.dirname(__file__)), filename)
            
            report = self.current_model.get_simulation_report()
            
            results_data = {
                'timestamp': datetime.now().isoformat(),
                'configuration': {
                    'num_customers': self.customers_var.get(),
                    'num_employees': self.employees_var.get(),
                    'max_steps': self.steps_var.get(),
                    'min_budget': float(self.min_budget_var.get()),
                    'max_budget': float(self.max_budget_var.get()),
                },
                'results': report
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(results_data, f, indent=2, default=str)
            
            self.log(f"\n💾 Results exported to: {filename}", 'success')
            self.update_status(f"Results exported to {filename}", "💾")
            messagebox.showinfo("Export Successful", f"Results saved to:\n{filename}")
            
        except Exception as e:
            messagebox.showerror("Export Failed", f"Failed to export results:\n{str(e)}")


def main():
    """Main entry point"""
    root = tk.Tk()
    app = BookstoreSimulationGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
