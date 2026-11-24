# Bank Mini-Account & Transaction Passbook Manager

A desktop GUI application for managing bank accounts and transaction passbooks, built with Python, Tkinter, and SQLite.

## Project Overview

This is a college mini-project that simulates basic bank account management operations including:
- Account creation and management (CRUD operations)
- Deposit and withdrawal transactions
- Transaction passbook viewing with date filtering
- CSV export functionality
- Minimum balance enforcement

## Project Structure

```
BankPassbookManager/
├── main.py          # Main application with GUI and database management
├── queries.py       # SQL query functions
├── bank.db          # SQLite database (created automatically on first run)
└── README.md        # This file
```

## Features

### Account Management
- **Create Account**: Add new Savings or Current accounts with customer details
- **View Accounts**: Display all accounts in a table with search functionality
- **Update Account**: Modify customer details, account type, and status
- **Delete/Close Account**: Delete accounts without transactions or close accounts with transaction history

### Passbook & Transactions
- **Deposit & Withdraw**: Perform transactions with automatic balance updates
- **Transaction History**: View complete transaction passbook for any account
- **Date Filtering**: Filter transactions by date range
- **CSV Export**: Export passbook data to CSV file

### Business Rules
- **Account Numbers**: Auto-generated with CHN prefix (CHN0001, CHN0002, etc.)
- **Minimum Balance**: 
  - Savings: ₹5000
  - Current: ₹0
- **Transaction Safety**: Deposit and withdrawal atomically update both transactions and balance
- **Account Closure**: Accounts with transactions cannot be deleted, only closed

## Technical Details

### Database Schema

**accounts table:**
- `acc_no` (TEXT, PRIMARY KEY): Account number with CHN prefix
- `customer_name` (TEXT): Customer name
- `phone` (TEXT): 10-digit Indian mobile number
- `acc_type` (TEXT): 'Savings' or 'Current'
- `balance` (REAL): Current account balance
- `status` (TEXT): 'Active' or 'Closed'
- `opened_date` (TEXT): Account opening date (YYYY-MM-DD)

**transactions table:**
- `txn_id` (INTEGER, PRIMARY KEY): Auto-increment transaction ID
- `acc_no` (TEXT, FOREIGN KEY): References accounts.acc_no
- `txn_type` (TEXT): 'Deposit' or 'Withdraw'
- `amount` (REAL): Transaction amount
- `balance_after` (REAL): Balance after transaction
- `txn_timestamp` (TEXT): Transaction timestamp (YYYY-MM-DD HH:MM:SS)
- `remarks` (TEXT): Optional remarks

## How to Run

### Prerequisites
- Python 3.x (with Tkinter support)
- No external dependencies required (uses only Python standard library)

### Running the Application

```bash
python3 main.py
```

## Validation Rules

- **Customer Name**: Required, letters and spaces only
- **Phone**: Must match pattern `^[6-9]\d{9}$` (Indian mobile)
- **Amount**: Must be numeric, max 2 decimal places
- **Withdrawal**: Cannot go below minimum balance
- **Closed Accounts**: Cannot perform new transactions
- **Date Filter**: Must use YYYY-MM-DD format, From ≤ To

## Implementation Notes

### File Responsibilities

**main.py:**
- Database connection and initialization
- GUI construction and event handling
- Input validation
- Transaction commit/rollback
- Message boxes and user feedback
- CSV export handling

**queries.py:**
- Pure SQL query functions
- No database connection creation
- No GUI elements
- Accepts cursor/connection as parameter
- Returns data or status indicators
