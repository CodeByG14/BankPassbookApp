"""
queries.py - Database query functions for Bank Passbook Manager

All functions accept cursor or connection as parameter.
Connection ownership and transaction boundaries remain in main.py.
"""

from datetime import datetime


def get_next_account_number(cursor):
    """
    Generate the next account number with CHN prefix.
    Format: CHN0001, CHN0002, etc.
    
    Returns:
        str: Next account number
    """
    cursor.execute("""
        SELECT acc_no FROM accounts 
        ORDER BY CAST(SUBSTR(acc_no, 4) AS INTEGER) DESC 
        LIMIT 1
    """)
    result = cursor.fetchone()
    
    if result is None:
        return "CHN0001"
    
    # Extract numeric part and increment
    last_acc_no = result[0]
    numeric_part = int(last_acc_no[3:])  # Skip 'CHN' prefix
    next_number = numeric_part + 1
    
    return f"CHN{next_number:04d}"


def insert_account(cursor, customer_name, phone, acc_type, opening_balance):
    """
    Insert a new account into the database.
    
    Args:
        cursor: Database cursor
        customer_name: Customer's name
        phone: Phone number
        acc_type: 'Savings' or 'Current'
        opening_balance: Initial balance
    
    Returns:
        str: Generated account number
    """
    acc_no = get_next_account_number(cursor)
    opened_date = datetime.now().strftime('%Y-%m-%d')
    status = 'Active'
    
    cursor.execute("""
        INSERT INTO accounts (acc_no, customer_name, phone, acc_type, balance, status, opened_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (acc_no, customer_name, phone, acc_type, opening_balance, status, opened_date))
    
    return acc_no


def fetch_all_accounts(cursor):
    """
    Fetch all accounts from the database.
    
    Returns:
        list: List of account tuples
    """
    cursor.execute("""
        SELECT acc_no, customer_name, phone, acc_type, balance, status, opened_date
        FROM accounts
        ORDER BY acc_no
    """)
    return cursor.fetchall()


def search_accounts(cursor, search_term):
    """
    Search accounts by account number or customer name.
    
    Args:
        cursor: Database cursor
        search_term: Search string
    
    Returns:
        list: List of matching account tuples
    """
    cursor.execute("""
        SELECT acc_no, customer_name, phone, acc_type, balance, status, opened_date
        FROM accounts
        WHERE acc_no LIKE ? OR customer_name LIKE ?
        ORDER BY acc_no
    """, (f'%{search_term}%', f'%{search_term}%'))
    return cursor.fetchall()


def fetch_account_by_number(cursor, acc_no):
    """
    Fetch a single account by account number.
    
    Args:
        cursor: Database cursor
        acc_no: Account number
    
    Returns:
        tuple: Account data or None
    """
    cursor.execute("""
        SELECT acc_no, customer_name, phone, acc_type, balance, status, opened_date
        FROM accounts
        WHERE acc_no = ?
    """, (acc_no,))
    return cursor.fetchone()


def update_account_details(cursor, acc_no, customer_name, phone, acc_type, status):
    """
    Update account details (not balance).
    
    Args:
        cursor: Database cursor
        acc_no: Account number
        customer_name: Updated customer name
        phone: Updated phone
        acc_type: Updated account type
        status: Updated status
    
    Returns:
        int: Number of rows affected
    """
    cursor.execute("""
        UPDATE accounts
        SET customer_name = ?, phone = ?, acc_type = ?, status = ?
        WHERE acc_no = ?
    """, (customer_name, phone, acc_type, status, acc_no))
    return cursor.rowcount


def check_account_has_transactions(cursor, acc_no):
    """
    Check if an account has any transactions.
    
    Args:
        cursor: Database cursor
        acc_no: Account number
    
    Returns:
        bool: True if transactions exist, False otherwise
    """
    cursor.execute("""
        SELECT COUNT(*) FROM transactions WHERE acc_no = ?
    """, (acc_no,))
    count = cursor.fetchone()[0]
    return count > 0


def delete_account(cursor, acc_no):
    """
    Delete an account (only if it has no transactions).
    
    Args:
        cursor: Database cursor
        acc_no: Account number
    
    Returns:
        int: Number of rows deleted
    """
    cursor.execute("DELETE FROM accounts WHERE acc_no = ?", (acc_no,))
    return cursor.rowcount


def close_account(cursor, acc_no):
    """
    Close an account by setting status to 'Closed'.
    
    Args:
        cursor: Database cursor
        acc_no: Account number
    
    Returns:
        int: Number of rows affected
    """
    cursor.execute("""
        UPDATE accounts SET status = 'Closed' WHERE acc_no = ?
    """, (acc_no,))
    return cursor.rowcount


def insert_transaction(cursor, acc_no, txn_type, amount, balance_after, remarks=''):
    """
    Insert a new transaction record.
    
    Args:
        cursor: Database cursor
        acc_no: Account number
        txn_type: 'Deposit' or 'Withdraw'
        amount: Transaction amount
        balance_after: Balance after transaction
        remarks: Optional remarks
    
    Returns:
        int: Transaction ID of inserted record
    """
    txn_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    cursor.execute("""
        INSERT INTO transactions (acc_no, txn_type, amount, balance_after, txn_timestamp, remarks)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (acc_no, txn_type, amount, balance_after, txn_timestamp, remarks))
    
    return cursor.lastrowid


def update_account_balance(cursor, acc_no, new_balance):
    """
    Update account balance.
    
    Args:
        cursor: Database cursor
        acc_no: Account number
        new_balance: New balance amount
    
    Returns:
        int: Number of rows affected
    """
    cursor.execute("""
        UPDATE accounts SET balance = ? WHERE acc_no = ?
    """, (new_balance, acc_no))
    return cursor.rowcount


def fetch_passbook(cursor, acc_no):
    """
    Fetch all transactions for an account.
    
    Args:
        cursor: Database cursor
        acc_no: Account number
    
    Returns:
        list: List of transaction tuples (date, txn_id, type, amount, balance_after)
    """
    cursor.execute("""
        SELECT 
            DATE(txn_timestamp) as date,
            txn_id,
            txn_type,
            amount,
            balance_after
        FROM transactions
        WHERE acc_no = ?
        ORDER BY txn_timestamp, txn_id
    """, (acc_no,))
    return cursor.fetchall()


def fetch_passbook_filtered(cursor, acc_no, from_date, to_date):
    """
    Fetch transactions for an account within a date range.
    
    Args:
        cursor: Database cursor
        acc_no: Account number
        from_date: Start date (YYYY-MM-DD)
        to_date: End date (YYYY-MM-DD)
    
    Returns:
        list: List of transaction tuples
    """
    cursor.execute("""
        SELECT 
            DATE(txn_timestamp) as date,
            txn_id,
            txn_type,
            amount,
            balance_after
        FROM transactions
        WHERE acc_no = ?
        AND DATE(txn_timestamp) >= ?
        AND DATE(txn_timestamp) <= ?
        ORDER BY txn_timestamp, txn_id
    """, (acc_no, from_date, to_date))
    return cursor.fetchall()


def get_all_accounts_for_dropdown(cursor):
    """
    Fetch all accounts in format suitable for dropdown.
    
    Returns:
        list: List of tuples (acc_no, display_text)
    """
    cursor.execute("""
        SELECT acc_no, customer_name, status
        FROM accounts
        ORDER BY acc_no
    """)
    accounts = cursor.fetchall()
    
    # Format: "CHN0001 - John Doe (Active)"
    return [(acc[0], f"{acc[0]} - {acc[1]} ({acc[2]})") for acc in accounts]
