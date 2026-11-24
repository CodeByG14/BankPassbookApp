"""
main.py - Bank Mini-Account & Transaction Passbook Manager
Main application file with GUI and database management
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import re
import csv
from datetime import datetime
import queries


# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================

def init_database():
    """Initialize database connection and create tables"""
    conn = sqlite3.connect('bank.db')
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()
    
    # Create accounts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            acc_no TEXT PRIMARY KEY,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            acc_type TEXT NOT NULL,
            balance REAL NOT NULL,
            status TEXT NOT NULL,
            opened_date TEXT NOT NULL
        )
    """)
    
    # Create transactions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            txn_id INTEGER PRIMARY KEY AUTOINCREMENT,
            acc_no TEXT NOT NULL,
            txn_type TEXT NOT NULL,
            amount REAL NOT NULL,
            balance_after REAL NOT NULL,
            txn_timestamp TEXT NOT NULL,
            remarks TEXT,
            FOREIGN KEY (acc_no) REFERENCES accounts(acc_no)
        )
    """)
    
    conn.commit()
    return conn


# Global database connection
db_conn = None
db_cursor = None


# ============================================================================
# VALIDATION FUNCTIONS
# ============================================================================

def validate_customer_name(name):
    """Validate customer name - letters and spaces only"""
    if not name or not name.strip():
        return False, "Customer name is required"
    if not re.match(r'^[A-Za-z\s]+$', name.strip()):
        return False, "Customer name should contain only letters and spaces"
    return True, ""


def validate_phone(phone):
    """Validate 10-digit Indian mobile number"""
    if not re.match(r'^[6-9]\d{9}$', phone):
        return False, "Phone must be a valid 10-digit Indian mobile number starting with 6-9"
    return True, ""


def validate_amount(amount_str, allow_zero=False):
    """Validate amount - positive number with max 2 decimal places"""
    try:
        amount = float(amount_str)
        if not allow_zero and amount <= 0:
            return False, "Amount must be greater than zero"
        if allow_zero and amount < 0:
            return False, "Amount cannot be negative"
        # Check decimal places
        if '.' in amount_str and len(amount_str.split('.')[1]) > 2:
            return False, "Amount can have maximum 2 decimal places"
        return True, amount
    except ValueError:
        return False, "Amount must be a valid number"


def validate_date(date_str):
    """Validate date in YYYY-MM-DD format"""
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True, ""
    except ValueError:
        return False, "Invalid date format. Use YYYY-MM-DD"


# ============================================================================
# MAIN APPLICATION CLASS
# ============================================================================

class BankApp:
    def __init__(self, root, conn, cursor):
        self.root = root
        self.conn = conn
        self.cursor = cursor
        
        # Initialize account lookup dictionaries
        self.update_account_numbers = {}
        self.delete_account_numbers = {}
        self.passbook_account_numbers = {}
        
        self.root.title("Bank Passbook Manager")
        self.root.geometry("1200x700")
        self.root.configure(bg='#000000')
        
        # Set option database for better widget defaults
        self.root.option_add('*TCombobox*Listbox.background', '#2D1F0F')
        self.root.option_add('*TCombobox*Listbox.foreground', '#E1DCC9')
        self.root.option_add('*TCombobox*Listbox.selectBackground', '#5A3D1F')
        self.root.option_add('*TCombobox*Listbox.selectForeground', '#E1DCC9')
        self.root.option_add('*TCombobox*Listbox.font', ('Arial', 10))
        
        # Apply styling
        self.setup_styles()
        
        # Create main container
        self.main_container = tk.Frame(root, bg='#000000')
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create navigation
        self.create_navigation()
        
        # Create content area
        self.content_frame = tk.Frame(self.main_container, bg='#000000')
        self.content_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Initialize frames for different sections
        self.account_mgmt_frame = None
        self.passbook_frame = None
        
        # Build sections
        self.build_account_management()
        self.build_passbook()
        
        # Show Account Management by default
        self.show_account_management()
    
    def setup_styles(self):
        """Setup ttk styles for the application"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        style.configure('TFrame', background='#1F150C')
        style.configure('TLabel', background='#1F150C', foreground='#E1DCC9', 
                       font=('Arial', 10))
        style.configure('TButton', background='#412D15', foreground='#E1DCC9',
                       borderwidth=0, font=('Arial', 10))
        style.map('TButton', background=[('active', '#5A3D1F')])
        
        # Entry styling - dark background with light text
        style.configure('TEntry', 
                       fieldbackground='#2D1F0F',  # Dark brown background
                       foreground='#E1DCC9',        # Light cream text
                       borderwidth=1,
                       bordercolor='#412D15',
                       lightcolor='#5A3D1F',
                       darkcolor='#412D15',
                       insertcolor='#E1DCC9',       # Cursor color
                       selectbackground='#5A3D1F',  # Selection background
                       selectforeground='#E1DCC9')  # Selection text color
        
        style.map('TEntry',
                 fieldbackground=[('focus', '#3D2A15'), ('!focus', '#2D1F0F')],
                 bordercolor=[('focus', '#5A3D1F'), ('!focus', '#412D15')])
        
        # Combobox styling - dark background with light text
        style.configure('TCombobox', 
                       fieldbackground='#2D1F0F',   # Dark brown background
                       foreground='#E1DCC9',         # Light cream text
                       background='#412D15',         # Button background
                       borderwidth=1,
                       bordercolor='#412D15',
                       arrowcolor='#E1DCC9',         # Arrow color
                       selectbackground='#5A3D1F',   # Selection background
                       selectforeground='#E1DCC9',   # Selection text
                       insertcolor='#E1DCC9')        # Cursor color
        
        style.map('TCombobox',
                 fieldbackground=[('readonly', '#2D1F0F'), ('disabled', '#1F150C'), ('focus', '#3D2A15')],
                 foreground=[('readonly', '#E1DCC9'), ('disabled', '#8A7960')],
                 selectbackground=[('readonly', '#5A3D1F')],
                 selectforeground=[('readonly', '#E1DCC9')],
                 bordercolor=[('focus', '#5A3D1F'), ('!focus', '#412D15')])
        
        # Treeview styling
        style.configure('Treeview', 
                       background='#1F150C', 
                       foreground='#E1DCC9',
                       fieldbackground='#1F150C', 
                       borderwidth=0,
                       rowheight=25)
        style.configure('Treeview.Heading', 
                       background='#412D15', 
                       foreground='#E1DCC9',
                       borderwidth=1,
                       relief='flat',
                       font=('Arial', 10, 'bold'))
        style.map('Treeview', 
                 background=[('selected', '#5A3D1F')],
                 foreground=[('selected', '#E1DCC9')])
        style.map('Treeview.Heading',
                 background=[('active', '#5A3D1F')],
                 foreground=[('active', '#E1DCC9')])
    
    def create_navigation(self):
        """Create top navigation buttons"""
        nav_frame = tk.Frame(self.main_container, bg='#000000', height=50)
        nav_frame.pack(fill=tk.X, pady=(0, 10))
        nav_frame.pack_propagate(False)
        
        # Account Management button
        self.btn_account_mgmt = tk.Button(
            nav_frame, text="Account Management", bg='#412D15', fg='#E1DCC9',
            font=('Arial', 12, 'bold'), relief=tk.FLAT, cursor='hand2',
            command=self.show_account_management, padx=20, pady=10
        )
        self.btn_account_mgmt.pack(side=tk.LEFT, padx=(0, 10))
        
        # Passbook button
        self.btn_passbook = tk.Button(
            nav_frame, text="Passbook", bg='#412D15', fg='#E1DCC9',
            font=('Arial', 12, 'bold'), relief=tk.FLAT, cursor='hand2',
            command=self.show_passbook, padx=20, pady=10
        )
        self.btn_passbook.pack(side=tk.LEFT)
    
    def show_account_management(self):
        """Show Account Management section"""
        if hasattr(self, 'passbook_frame') and self.passbook_frame:
            self.passbook_frame.pack_forget()
        if self.account_mgmt_frame:
            self.account_mgmt_frame.pack(fill=tk.BOTH, expand=True)
        
        # Update button styles
        self.btn_account_mgmt.config(bg='#5A3D1F')
        self.btn_passbook.config(bg='#412D15')
    
    def show_passbook(self):
        """Show Passbook section"""
        if self.account_mgmt_frame:
            self.account_mgmt_frame.pack_forget()
        if hasattr(self, 'passbook_frame') and self.passbook_frame:
            self.passbook_frame.pack(fill=tk.BOTH, expand=True)
            # Refresh account dropdown
            self.refresh_passbook_accounts()
        
        # Update button styles
        self.btn_passbook.config(bg='#5A3D1F')
        self.btn_account_mgmt.config(bg='#412D15')


    def build_account_management(self):
        """Build Account Management section with sidebar"""
        self.account_mgmt_frame = tk.Frame(self.content_frame, bg='#000000')
        
        # Sidebar for navigation
        sidebar = tk.Frame(self.account_mgmt_frame, bg='#1F150C', width=200)
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        sidebar.pack_propagate(False)
        
        # Sidebar title
        tk.Label(sidebar, text="Account Options", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 12, 'bold')).pack(pady=20, padx=10)
        
        # Sidebar buttons
        btn_create = tk.Button(sidebar, text="Create Account", bg='#412D15', fg='#E1DCC9',
                              font=('Arial', 10), relief=tk.FLAT, cursor='hand2',
                              command=self.show_create_account, anchor='w', padx=15, pady=10)
        btn_create.pack(fill=tk.X, padx=10, pady=5)
        
        btn_view = tk.Button(sidebar, text="View Accounts", bg='#412D15', fg='#E1DCC9',
                            font=('Arial', 10), relief=tk.FLAT, cursor='hand2',
                            command=self.show_view_accounts, anchor='w', padx=15, pady=10)
        btn_view.pack(fill=tk.X, padx=10, pady=5)
        
        btn_update = tk.Button(sidebar, text="Update Account", bg='#412D15', fg='#E1DCC9',
                              font=('Arial', 10), relief=tk.FLAT, cursor='hand2',
                              command=self.show_update_account, anchor='w', padx=15, pady=10)
        btn_update.pack(fill=tk.X, padx=10, pady=5)
        
        btn_delete = tk.Button(sidebar, text="Delete / Close Account", bg='#412D15', fg='#E1DCC9',
                              font=('Arial', 10), relief=tk.FLAT, cursor='hand2',
                              command=self.show_delete_account, anchor='w', padx=15, pady=10)
        btn_delete.pack(fill=tk.X, padx=10, pady=5)
        
        # Store sidebar buttons for later styling updates
        self.sidebar_buttons = {
            'create': btn_create,
            'view': btn_view,
            'update': btn_update,
            'delete': btn_delete
        }
        
        # Content area for different screens
        self.acct_content_frame = tk.Frame(self.account_mgmt_frame, bg='#1F150C')
        self.acct_content_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Initialize screen frames
        self.create_account_frame = None
        self.view_accounts_frame = None
        self.update_account_frame = None
        self.delete_account_frame = None
        
        # Build all screens
        self.build_create_account_screen()
        self.build_view_accounts_screen()
        self.build_update_account_screen()
        self.build_delete_account_screen()
        
        # Show Create Account by default
        self.show_create_account()
    
    def show_create_account(self):
        """Show Create Account screen"""
        self.hide_all_account_screens()
        if self.create_account_frame:
            self.create_account_frame.pack(fill=tk.BOTH, expand=True)
        self.update_sidebar_selection('create')
    
    def show_view_accounts(self):
        """Show View Accounts screen"""
        self.hide_all_account_screens()
        if self.view_accounts_frame:
            self.view_accounts_frame.pack(fill=tk.BOTH, expand=True)
            self.refresh_accounts_view()  # Load all accounts when showing screen
        self.update_sidebar_selection('view')
    
    def show_update_account(self):
        """Show Update Account screen"""
        self.hide_all_account_screens()
        if self.update_account_frame:
            self.update_account_frame.pack(fill=tk.BOTH, expand=True)
            self.refresh_update_account_dropdown()
        self.update_sidebar_selection('update')
    
    def show_delete_account(self):
        """Show Delete Account screen"""
        self.hide_all_account_screens()
        if self.delete_account_frame:
            self.delete_account_frame.pack(fill=tk.BOTH, expand=True)
            self.refresh_delete_account_dropdown()
        self.update_sidebar_selection('delete')
    
    def hide_all_account_screens(self):
        """Hide all account management screens"""
        for frame in [self.create_account_frame, self.view_accounts_frame,
                     self.update_account_frame, self.delete_account_frame]:
            if frame:
                frame.pack_forget()
    
    def update_sidebar_selection(self, selected):
        """Update sidebar button styles to show selection"""
        for key, btn in self.sidebar_buttons.items():
            if key == selected:
                btn.config(bg='#5A3D1F')
            else:
                btn.config(bg='#412D15')
    
    def build_passbook(self):
        """Build Passbook section"""
        self.passbook_frame = tk.Frame(self.content_frame, bg='#1F150C')
        
        # Title
        tk.Label(self.passbook_frame, text="Transaction Passbook", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 16, 'bold')).pack(pady=20)
        
        # Account selector section
        account_section = tk.Frame(self.passbook_frame, bg='#1F150C')
        account_section.pack(pady=10, padx=20, fill=tk.X)
        
        tk.Label(account_section, text="Select Account:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).pack(side=tk.LEFT, padx=5)
        self.combo_passbook_account = ttk.Combobox(account_section, state='readonly',
                                                    width=50, font=('Arial', 10))
        self.combo_passbook_account.pack(side=tk.LEFT, padx=5)
        self.combo_passbook_account.bind('<<ComboboxSelected>>', self.load_account_info)
        
        # Account info display
        info_section = tk.Frame(self.passbook_frame, bg='#412D15')
        info_section.pack(pady=10, padx=20, fill=tk.X)
        
        self.lbl_account_info = tk.Label(info_section, text="Select an account to view details",
                                         bg='#412D15', fg='#E1DCC9', font=('Arial', 10),
                                         justify=tk.LEFT, anchor='w', padx=10, pady=10)
        self.lbl_account_info.pack(fill=tk.X)
        
        # Transaction form section
        txn_form = tk.Frame(self.passbook_frame, bg='#1F150C')
        txn_form.pack(pady=10, padx=20, fill=tk.X)
        
        tk.Label(txn_form, text="New Transaction", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 12, 'bold')).grid(row=0, column=0, columnspan=4, pady=10)
        
        # Transaction type radio buttons
        tk.Label(txn_form, text="Type:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=1, column=0, sticky='w', padx=10, pady=5)
        
        self.txn_type_var = tk.StringVar(value='Deposit')
        tk.Radiobutton(txn_form, text="Deposit", variable=self.txn_type_var, value='Deposit',
                      bg='#1F150C', fg='#E1DCC9', selectcolor='#412D15',
                      font=('Arial', 10)).grid(row=1, column=1, sticky='w', padx=5, pady=5)
        tk.Radiobutton(txn_form, text="Withdraw", variable=self.txn_type_var, value='Withdraw',
                      bg='#1F150C', fg='#E1DCC9', selectcolor='#412D15',
                      font=('Arial', 10)).grid(row=1, column=2, sticky='w', padx=5, pady=5)
        
        # Amount
        tk.Label(txn_form, text="Amount (₹):", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=2, column=0, sticky='w', padx=10, pady=5)
        self.entry_txn_amount = ttk.Entry(txn_form, width=20, font=('Arial', 10))
        self.entry_txn_amount.grid(row=2, column=1, columnspan=2, sticky='w', padx=5, pady=5)
        
        # Remarks
        tk.Label(txn_form, text="Remarks:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=3, column=0, sticky='w', padx=10, pady=5)
        self.entry_txn_remarks = ttk.Entry(txn_form, width=40, font=('Arial', 10))
        self.entry_txn_remarks.grid(row=3, column=1, columnspan=3, sticky='w', padx=5, pady=5)
        
        # Buttons
        tk.Button(txn_form, text="Submit Transaction", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 11, 'bold'), relief=tk.FLAT, cursor='hand2',
                 command=self.submit_transaction, padx=20, pady=8).grid(row=4, column=0, 
                                                                         columnspan=2, pady=15, padx=5)
        
        tk.Button(txn_form, text="Clear", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 11), relief=tk.FLAT, cursor='hand2',
                 command=self.clear_transaction_form, padx=20, pady=8).grid(row=4, column=2,
                                                                             columnspan=2, pady=15, padx=5)
        
        # Placeholder for passbook treeview (will be built in next step)
        self.build_passbook_treeview()
    
    def refresh_passbook_accounts(self):
        """Refresh passbook account dropdown"""
        accounts = queries.get_all_accounts_for_dropdown(self.cursor)
        self.combo_passbook_account['values'] = [acc[1] for acc in accounts]
        self.passbook_account_numbers = {acc[1]: acc[0] for acc in accounts}
    
    def load_account_info(self, event=None):
        """Load and display selected account information"""
        selected = self.combo_passbook_account.get()
        if not selected:
            return
        
        acc_no = self.passbook_account_numbers[selected]
        account = queries.fetch_account_by_number(self.cursor, acc_no)
        
        if account:
            info_text = (f"Account Number: {account[0]}\n"
                        f"Customer Name: {account[1]}\n"
                        f"Account Type: {account[3]}\n"
                        f"Status: {account[5]}\n"
                        f"Current Balance: ₹{account[4]:.2f}")
            self.lbl_account_info.config(text=info_text)
            
            # Refresh passbook display
            self.refresh_passbook_display()
    
    def submit_transaction(self):
        """Submit a deposit or withdrawal transaction"""
        selected = self.combo_passbook_account.get()
        if not selected:
            messagebox.showwarning("Transaction", "Please select an account")
            return
        
        acc_no = self.passbook_account_numbers[selected]
        
        # Get account details
        account = queries.fetch_account_by_number(self.cursor, acc_no)
        if not account:
            messagebox.showerror("Error", "Account not found")
            return
        
        # Check if account is active
        if account[5] != 'Active':
            messagebox.showwarning("Transaction", "Cannot transact on a closed account")
            return
        
        # Get transaction details
        txn_type = self.txn_type_var.get()
        amount_str = self.entry_txn_amount.get().strip()
        remarks = self.entry_txn_remarks.get().strip()
        
        # Validate amount
        valid, amount = validate_amount(amount_str, allow_zero=False)
        if not valid:
            messagebox.showwarning("Validation Error", amount)
            return
        
        current_balance = account[4]
        acc_type = account[3]
        
        # Calculate new balance
        if txn_type == 'Deposit':
            new_balance = current_balance + amount
        else:  # Withdraw
            new_balance = current_balance - amount
            
            # Check minimum balance
            min_balance = 5000 if acc_type == 'Savings' else 0
            if new_balance < min_balance:
                messagebox.showwarning("Insufficient Balance",
                                      f"Cannot withdraw. Minimum balance for {acc_type} account is ₹{min_balance}")
                return
        
        try:
            # Insert transaction
            queries.insert_transaction(self.cursor, acc_no, txn_type, amount, new_balance, remarks)
            
            # Update account balance
            queries.update_account_balance(self.cursor, acc_no, new_balance)
            
            # Commit both changes
            self.conn.commit()
            
            messagebox.showinfo("Success", f"{txn_type} of ₹{amount:.2f} successful!\n"
                                          f"New Balance: ₹{new_balance:.2f}")
            
            # Clear form and refresh
            self.clear_transaction_form()
            self.load_account_info()
            
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Error", f"Transaction failed: {str(e)}")
    
    def clear_transaction_form(self):
        """Clear transaction form fields"""
        self.txn_type_var.set('Deposit')
        self.entry_txn_amount.delete(0, tk.END)
        self.entry_txn_remarks.delete(0, tk.END)

    
    def build_passbook_treeview(self):
        """Build passbook treeview with date filtering"""
        # Date filter section
        filter_section = tk.Frame(self.passbook_frame, bg='#1F150C')
        filter_section.pack(pady=10, padx=20, fill=tk.X)
        
        tk.Label(filter_section, text="Date Filter:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11, 'bold')).pack(side=tk.LEFT, padx=5)
        
        tk.Label(filter_section, text="From (YYYY-MM-DD):", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 10)).pack(side=tk.LEFT, padx=5)
        self.entry_from_date = ttk.Entry(filter_section, width=12, font=('Arial', 10))
        self.entry_from_date.pack(side=tk.LEFT, padx=5)
        
        tk.Label(filter_section, text="To (YYYY-MM-DD):", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 10)).pack(side=tk.LEFT, padx=5)
        self.entry_to_date = ttk.Entry(filter_section, width=12, font=('Arial', 10))
        self.entry_to_date.pack(side=tk.LEFT, padx=5)
        
        tk.Button(filter_section, text="Apply Filter", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 10), relief=tk.FLAT, cursor='hand2',
                 command=self.apply_date_filter, padx=15, pady=5).pack(side=tk.LEFT, padx=5)
        
        tk.Button(filter_section, text="Clear Filter", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 10), relief=tk.FLAT, cursor='hand2',
                 command=self.clear_date_filter, padx=15, pady=5).pack(side=tk.LEFT, padx=5)
        
        # CSV export button
        tk.Button(filter_section, text="Export to CSV", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 10, 'bold'), relief=tk.FLAT, cursor='hand2',
                 command=self.export_passbook_csv, padx=15, pady=5).pack(side=tk.RIGHT, padx=5)
        
        # Treeview section
        tree_frame = tk.Frame(self.passbook_frame, bg='#1F150C')
        tree_frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)
        
        # Scrollbars
        tree_scroll_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        
        # Treeview
        self.passbook_tree = ttk.Treeview(
            tree_frame,
            columns=('date', 'txn_id', 'type', 'amount', 'balance'),
            show='headings',
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set,
            height=12
        )
        
        tree_scroll_y.config(command=self.passbook_tree.yview)
        tree_scroll_x.config(command=self.passbook_tree.xview)
        
        # Column headings
        self.passbook_tree.heading('date', text='Date')
        self.passbook_tree.heading('txn_id', text='Txn ID')
        self.passbook_tree.heading('type', text='Type')
        self.passbook_tree.heading('amount', text='Amount (₹)')
        self.passbook_tree.heading('balance', text='Balance (₹)')
        
        # Column widths
        self.passbook_tree.column('date', width=120)
        self.passbook_tree.column('txn_id', width=80)
        self.passbook_tree.column('type', width=100)
        self.passbook_tree.column('amount', width=120)
        self.passbook_tree.column('balance', width=120)
        
        # Pack treeview and scrollbars
        self.passbook_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Track if filter is active
        self.date_filter_active = False
    
    def refresh_passbook_display(self):
        """Refresh passbook treeview"""
        # Clear existing data
        for item in self.passbook_tree.get_children():
            self.passbook_tree.delete(item)
        
        selected = self.combo_passbook_account.get()
        if not selected:
            return
        
        acc_no = self.passbook_account_numbers[selected]
        
        # Fetch transactions
        if self.date_filter_active:
            from_date = self.entry_from_date.get().strip()
            to_date = self.entry_to_date.get().strip()
            transactions = queries.fetch_passbook_filtered(self.cursor, acc_no, from_date, to_date)
        else:
            transactions = queries.fetch_passbook(self.cursor, acc_no)
        
        # Populate treeview
        for txn in transactions:
            self.passbook_tree.insert('', tk.END, values=txn)
    
    def apply_date_filter(self):
        """Apply date range filter to passbook"""
        from_date = self.entry_from_date.get().strip()
        to_date = self.entry_to_date.get().strip()
        
        if not from_date or not to_date:
            messagebox.showwarning("Date Filter", "Please enter both From and To dates")
            return
        
        # Validate dates
        valid_from, msg_from = validate_date(from_date)
        if not valid_from:
            messagebox.showwarning("Date Filter", f"From Date: {msg_from}")
            return
        
        valid_to, msg_to = validate_date(to_date)
        if not valid_to:
            messagebox.showwarning("Date Filter", f"To Date: {msg_to}")
            return
        
        # Check date range
        if from_date > to_date:
            messagebox.showwarning("Date Filter", "From Date cannot be later than To Date")
            return
        
        self.date_filter_active = True
        self.refresh_passbook_display()
    
    def clear_date_filter(self):
        """Clear date filter and show all transactions"""
        self.entry_from_date.delete(0, tk.END)
        self.entry_to_date.delete(0, tk.END)
        self.date_filter_active = False
        self.refresh_passbook_display()
    
    def export_passbook_csv(self):
        """Export passbook to CSV file"""
        selected = self.combo_passbook_account.get()
        if not selected:
            messagebox.showwarning("Export CSV", "Please select an account")
            return
        
        acc_no = self.passbook_account_numbers[selected]
        
        # Get default filename
        default_filename = f"{acc_no}_passbook.csv"
        
        # Open save dialog
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile=default_filename
        )
        
        if not file_path:
            # User cancelled
            return
        
        try:
            # Fetch transactions (filtered or all)
            if self.date_filter_active:
                from_date = self.entry_from_date.get().strip()
                to_date = self.entry_to_date.get().strip()
                transactions = queries.fetch_passbook_filtered(self.cursor, acc_no, from_date, to_date)
            else:
                transactions = queries.fetch_passbook(self.cursor, acc_no)
            
            # Write to CSV
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                csv_writer = csv.writer(csvfile)
                
                # Write header
                csv_writer.writerow(['Date', 'Txn ID', 'Type', 'Amount', 'Balance'])
                
                # Write data
                for txn in transactions:
                    csv_writer.writerow(txn)
            
            messagebox.showinfo("Export Successful", 
                               f"Passbook exported successfully to:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("Export Failed", f"Failed to export passbook: {str(e)}")
    
    # Placeholder screen builders - will be implemented next
    def build_create_account_screen(self):
        """Build Create Account screen"""
        self.create_account_frame = tk.Frame(self.acct_content_frame, bg='#1F150C')
        
        # Title
        tk.Label(self.create_account_frame, text="Create New Account", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 16, 'bold')).pack(pady=20)
        
        # Form container
        form_frame = tk.Frame(self.create_account_frame, bg='#1F150C')
        form_frame.pack(pady=10, padx=50, fill=tk.BOTH, expand=True)
        
        # Customer Name
        tk.Label(form_frame, text="Customer Name:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=0, column=0, sticky='w', pady=10, padx=10)
        self.entry_cust_name = ttk.Entry(form_frame, width=40, font=('Arial', 10))
        self.entry_cust_name.grid(row=0, column=1, pady=10, padx=10, sticky='ew')
        
        # Phone Number
        tk.Label(form_frame, text="Phone Number:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=1, column=0, sticky='w', pady=10, padx=10)
        self.entry_phone = ttk.Entry(form_frame, width=40, font=('Arial', 10))
        self.entry_phone.grid(row=1, column=1, pady=10, padx=10, sticky='ew')
        
        # Account Type
        tk.Label(form_frame, text="Account Type:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=2, column=0, sticky='w', pady=10, padx=10)
        self.combo_acc_type = ttk.Combobox(form_frame, values=['Savings', 'Current'],
                                           state='readonly', width=38, font=('Arial', 10))
        self.combo_acc_type.grid(row=2, column=1, pady=10, padx=10, sticky='ew')
        self.combo_acc_type.current(0)  # Default to Savings
        
        # Opening Balance
        tk.Label(form_frame, text="Opening Balance (₹):", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=3, column=0, sticky='w', pady=10, padx=10)
        self.entry_opening_balance = ttk.Entry(form_frame, width=40, font=('Arial', 10))
        self.entry_opening_balance.grid(row=3, column=1, pady=10, padx=10, sticky='ew')
        
        form_frame.columnconfigure(1, weight=1)
        
        # Buttons
        btn_frame = tk.Frame(self.create_account_frame, bg='#1F150C')
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="Add Account", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 11, 'bold'), relief=tk.FLAT, cursor='hand2',
                 command=self.add_account, padx=20, pady=8).pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="Clear", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 11), relief=tk.FLAT, cursor='hand2',
                 command=self.clear_create_account_form, padx=20, pady=8).pack(side=tk.LEFT, padx=10)
    
    def add_account(self):
        """Add a new account to the database"""
        # Get form values
        cust_name = self.entry_cust_name.get().strip()
        phone = self.entry_phone.get().strip()
        acc_type = self.combo_acc_type.get()
        opening_balance_str = self.entry_opening_balance.get().strip()
        
        # Validate customer name
        valid, msg = validate_customer_name(cust_name)
        if not valid:
            messagebox.showwarning("Validation Error", msg)
            return
        
        # Validate phone
        valid, msg = validate_phone(phone)
        if not valid:
            messagebox.showwarning("Validation Error", msg)
            return
        
        # Validate opening balance
        valid, opening_balance = validate_amount(opening_balance_str, allow_zero=True)
        if not valid:
            messagebox.showwarning("Validation Error", opening_balance)
            return
        
        try:
            # Insert account
            acc_no = queries.insert_account(self.cursor, cust_name, phone, acc_type, opening_balance)
            self.conn.commit()
            
            messagebox.showinfo("Success", f"Account created successfully!\nAccount Number: {acc_no}")
            self.clear_create_account_form()
            
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Error", f"Failed to create account: {str(e)}")
    
    def clear_create_account_form(self):
        """Clear all fields in create account form"""
        self.entry_cust_name.delete(0, tk.END)
        self.entry_phone.delete(0, tk.END)
        self.combo_acc_type.current(0)
        self.entry_opening_balance.delete(0, tk.END)
    
    def build_view_accounts_screen(self):
        """Build View Accounts screen"""
        self.view_accounts_frame = tk.Frame(self.acct_content_frame, bg='#1F150C')
        
        # Title
        tk.Label(self.view_accounts_frame, text="View All Accounts", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 16, 'bold')).pack(pady=20)
        
        # Search section
        search_frame = tk.Frame(self.view_accounts_frame, bg='#1F150C')
        search_frame.pack(pady=10, padx=20, fill=tk.X)
        
        tk.Label(search_frame, text="Search:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).pack(side=tk.LEFT, padx=5)
        self.entry_search = ttk.Entry(search_frame, width=40, font=('Arial', 10))
        self.entry_search.pack(side=tk.LEFT, padx=5)
        
        tk.Button(search_frame, text="Search", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 10), relief=tk.FLAT, cursor='hand2',
                 command=self.search_accounts, padx=15, pady=5).pack(side=tk.LEFT, padx=5)
        
        tk.Button(search_frame, text="Clear Search", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 10), relief=tk.FLAT, cursor='hand2',
                 command=self.clear_search, padx=15, pady=5).pack(side=tk.LEFT, padx=5)
        
        # Treeview for accounts
        tree_frame = tk.Frame(self.view_accounts_frame, bg='#1F150C')
        tree_frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)
        
        # Scrollbars
        tree_scroll_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        
        # Treeview
        self.accounts_tree = ttk.Treeview(
            tree_frame,
            columns=('acc_no', 'name', 'phone', 'type', 'balance', 'status', 'opened'),
            show='headings',
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set,
            height=15
        )
        
        tree_scroll_y.config(command=self.accounts_tree.yview)
        tree_scroll_x.config(command=self.accounts_tree.xview)
        
        # Column headings
        self.accounts_tree.heading('acc_no', text='Account Number')
        self.accounts_tree.heading('name', text='Customer Name')
        self.accounts_tree.heading('phone', text='Phone')
        self.accounts_tree.heading('type', text='Account Type')
        self.accounts_tree.heading('balance', text='Balance (₹)')
        self.accounts_tree.heading('status', text='Status')
        self.accounts_tree.heading('opened', text='Opened Date')
        
        # Column widths
        self.accounts_tree.column('acc_no', width=120)
        self.accounts_tree.column('name', width=180)
        self.accounts_tree.column('phone', width=120)
        self.accounts_tree.column('type', width=100)
        self.accounts_tree.column('balance', width=100)
        self.accounts_tree.column('status', width=80)
        self.accounts_tree.column('opened', width=100)
        
        # Pack treeview and scrollbars
        self.accounts_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
    
    def refresh_accounts_view(self):
        """Refresh the accounts treeview with all accounts"""
        # Clear existing data
        for item in self.accounts_tree.get_children():
            self.accounts_tree.delete(item)
        
        # Fetch all accounts
        accounts = queries.fetch_all_accounts(self.cursor)
        
        # Populate treeview
        for acc in accounts:
            self.accounts_tree.insert('', tk.END, values=acc)
    
    def search_accounts(self):
        """Search accounts by account number or customer name"""
        search_term = self.entry_search.get().strip()
        
        if not search_term:
            messagebox.showwarning("Search", "Please enter a search term")
            return
        
        # Clear existing data
        for item in self.accounts_tree.get_children():
            self.accounts_tree.delete(item)
        
        # Search accounts
        accounts = queries.search_accounts(self.cursor, search_term)
        
        if not accounts:
            messagebox.showinfo("Search", "No accounts found matching your search")
            return
        
        # Populate treeview
        for acc in accounts:
            self.accounts_tree.insert('', tk.END, values=acc)
    
    def clear_search(self):
        """Clear search and show all accounts"""
        self.entry_search.delete(0, tk.END)
        self.refresh_accounts_view()
    
    def build_update_account_screen(self):
        """Build Update Account screen"""
        self.update_account_frame = tk.Frame(self.acct_content_frame, bg='#1F150C')
        
        # Title
        tk.Label(self.update_account_frame, text="Update Account Details", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 16, 'bold')).pack(pady=20)
        
        # Account selector
        selector_frame = tk.Frame(self.update_account_frame, bg='#1F150C')
        selector_frame.pack(pady=10, padx=50)
        
        tk.Label(selector_frame, text="Select Account:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).pack(side=tk.LEFT, padx=5)
        self.combo_update_account = ttk.Combobox(selector_frame, state='readonly',
                                                  width=40, font=('Arial', 10))
        self.combo_update_account.pack(side=tk.LEFT, padx=5)
        self.combo_update_account.bind('<<ComboboxSelected>>', self.load_account_for_update)
        
        # Form container
        form_frame = tk.Frame(self.update_account_frame, bg='#1F150C')
        form_frame.pack(pady=10, padx=50, fill=tk.BOTH, expand=True)
        
        # Customer Name
        tk.Label(form_frame, text="Customer Name:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=0, column=0, sticky='w', pady=10, padx=10)
        self.entry_upd_name = ttk.Entry(form_frame, width=40, font=('Arial', 10))
        self.entry_upd_name.grid(row=0, column=1, pady=10, padx=10, sticky='ew')
        
        # Phone Number
        tk.Label(form_frame, text="Phone Number:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=1, column=0, sticky='w', pady=10, padx=10)
        self.entry_upd_phone = ttk.Entry(form_frame, width=40, font=('Arial', 10))
        self.entry_upd_phone.grid(row=1, column=1, pady=10, padx=10, sticky='ew')
        
        # Account Type
        tk.Label(form_frame, text="Account Type:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=2, column=0, sticky='w', pady=10, padx=10)
        self.combo_upd_type = ttk.Combobox(form_frame, values=['Savings', 'Current'],
                                           state='readonly', width=38, font=('Arial', 10))
        self.combo_upd_type.grid(row=2, column=1, pady=10, padx=10, sticky='ew')
        
        # Status
        tk.Label(form_frame, text="Status:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).grid(row=3, column=0, sticky='w', pady=10, padx=10)
        self.combo_upd_status = ttk.Combobox(form_frame, values=['Active', 'Closed'],
                                             state='readonly', width=38, font=('Arial', 10))
        self.combo_upd_status.grid(row=3, column=1, pady=10, padx=10, sticky='ew')
        
        form_frame.columnconfigure(1, weight=1)
        
        # Buttons
        btn_frame = tk.Frame(self.update_account_frame, bg='#1F150C')
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="Update Account", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 11, 'bold'), relief=tk.FLAT, cursor='hand2',
                 command=self.update_account, padx=20, pady=8).pack(side=tk.LEFT, padx=10)
    
    def refresh_update_account_dropdown(self):
        """Refresh the account dropdown for update screen"""
        accounts = queries.get_all_accounts_for_dropdown(self.cursor)
        self.combo_update_account['values'] = [acc[1] for acc in accounts]
        self.update_account_numbers = {acc[1]: acc[0] for acc in accounts}
    
    def load_account_for_update(self, event=None):
        """Load selected account details into form"""
        selected = self.combo_update_account.get()
        if not selected:
            return
        
        acc_no = self.update_account_numbers[selected]
        account = queries.fetch_account_by_number(self.cursor, acc_no)
        
        if account:
            # Check if account is closed
            if account[5] == 'Closed':
                messagebox.showwarning("Update Account", 
                                      f"Cannot update account {acc_no}.\n"
                                      "This account is closed and cannot be modified.")
                self.combo_update_account.set('')
                return
            
            # Clear existing values
            self.entry_upd_name.delete(0, tk.END)
            self.entry_upd_phone.delete(0, tk.END)
            
            # Fill form
            self.entry_upd_name.insert(0, account[1])  # customer_name
            self.entry_upd_phone.insert(0, account[2])  # phone
            self.combo_upd_type.set(account[3])  # acc_type
            self.combo_upd_status.set(account[5])  # status
    
    def update_account(self):
        """Update account details in database"""
        selected = self.combo_update_account.get()
        if not selected:
            messagebox.showwarning("Update Account", "Please select an account to update")
            return
        
        acc_no = self.update_account_numbers[selected]
        
        # Get form values
        cust_name = self.entry_upd_name.get().strip()
        phone = self.entry_upd_phone.get().strip()
        acc_type = self.combo_upd_type.get()
        status = self.combo_upd_status.get()
        
        # Validate customer name
        valid, msg = validate_customer_name(cust_name)
        if not valid:
            messagebox.showwarning("Validation Error", msg)
            return
        
        # Validate phone
        valid, msg = validate_phone(phone)
        if not valid:
            messagebox.showwarning("Validation Error", msg)
            return
        
        try:
            # Update account
            queries.update_account_details(self.cursor, acc_no, cust_name, phone, acc_type, status)
            self.conn.commit()
            
            messagebox.showinfo("Success", f"Account {acc_no} updated successfully!")
            self.refresh_update_account_dropdown()
            
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Error", f"Failed to update account: {str(e)}")
    
    def build_delete_account_screen(self):
        """Build Delete/Close Account screen"""
        self.delete_account_frame = tk.Frame(self.acct_content_frame, bg='#1F150C')
        
        # Title
        tk.Label(self.delete_account_frame, text="Delete / Close Account", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 16, 'bold')).pack(pady=20)
        
        # Info message
        info_text = ("Delete: Accounts without transactions will be permanently deleted.\n"
                    "Close: Accounts with transactions will be marked as Closed.")
        tk.Label(self.delete_account_frame, text=info_text, bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 10), justify=tk.LEFT).pack(pady=10)
        
        # Account selector
        selector_frame = tk.Frame(self.delete_account_frame, bg='#1F150C')
        selector_frame.pack(pady=20, padx=50)
        
        tk.Label(selector_frame, text="Select Account:", bg='#1F150C', fg='#E1DCC9',
                font=('Arial', 11)).pack(side=tk.LEFT, padx=5)
        self.combo_delete_account = ttk.Combobox(selector_frame, state='readonly',
                                                  width=40, font=('Arial', 10))
        self.combo_delete_account.pack(side=tk.LEFT, padx=5)
        
        # Button
        tk.Button(self.delete_account_frame, text="Delete / Close Account", bg='#412D15', fg='#E1DCC9',
                 font=('Arial', 11, 'bold'), relief=tk.FLAT, cursor='hand2',
                 command=self.delete_or_close_account, padx=20, pady=8).pack(pady=20)
    
    def refresh_delete_account_dropdown(self):
        """Refresh the account dropdown for delete screen"""
        accounts = queries.get_all_accounts_for_dropdown(self.cursor)
        self.combo_delete_account['values'] = [acc[1] for acc in accounts]
        self.delete_account_numbers = {acc[1]: acc[0] for acc in accounts}
    
    def delete_or_close_account(self):
        """Delete account if no transactions, otherwise close it"""
        selected = self.combo_delete_account.get()
        if not selected:
            messagebox.showwarning("Delete/Close Account", "Please select an account")
            return
        
        acc_no = self.delete_account_numbers[selected]
        
        # First check if account is already closed
        account = queries.fetch_account_by_number(self.cursor, acc_no)
        if account and account[5] == 'Closed':
            messagebox.showwarning("Delete/Close Account", 
                                  f"Account {acc_no} is already closed.\n"
                                  "Closed accounts cannot be deleted or modified.")
            self.combo_delete_account.set('')
            return
        
        # Confirm action
        confirm = messagebox.askyesno("Confirm", 
                                      f"Are you sure you want to delete/close account {acc_no}?")
        if not confirm:
            return
        
        try:
            # Check if account has transactions
            has_transactions = queries.check_account_has_transactions(self.cursor, acc_no)
            
            if has_transactions:
                # Close account
                queries.close_account(self.cursor, acc_no)
                self.conn.commit()
                messagebox.showinfo("Account Closed", 
                                   f"Account {acc_no} has transaction history.\n"
                                   "It has been marked as Closed instead of deleted.")
            else:
                # Delete account
                queries.delete_account(self.cursor, acc_no)
                self.conn.commit()
                messagebox.showinfo("Account Deleted", 
                                   f"Account {acc_no} has been permanently deleted.")
            
            # Refresh dropdown
            self.refresh_delete_account_dropdown()
            self.combo_delete_account.set('')
            
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Error", f"Failed to delete/close account: {str(e)}")




# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    global db_conn, db_cursor
    
    # Initialize database
    db_conn = init_database()
    db_cursor = db_conn.cursor()
    
    # Create Tkinter root
    root = tk.Tk()
    
    # Create application
    app = BankApp(root, db_conn, db_cursor)
    
    # Handle window close
    def on_closing():
        if db_conn:
            db_conn.close()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    # Start application
    root.mainloop()


if __name__ == "__main__":
    main()
