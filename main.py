import os
import sys
import uuid
import warnings
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
from sklearn.linear_model import LinearRegression

# Suppress sklearn UserWarnings
warnings.filterwarnings("ignore", category=UserWarning)

# Try fetching tabulate for pretty printing in CLI
try:
    from tabulate import tabulate
    HAS_TABULATE = True
except ImportError:
    HAS_TABULATE = False

DATA_FILE = "transactions.csv"
COLUMNS = ['id', 'date', 'type', 'category', 'amount', 'description']

def display_table(df):
    """Utility to print dataframes beautifully"""
    if df.empty:
        print("No transactions found.")
        return
    if HAS_TABULATE:
        print(tabulate(df, headers='keys', tablefmt='grid', showindex=False))
    else:
        print(df.to_string(index=False))

def load_data():
    """Load data from CSV file."""
    if not os.path.exists(DATA_FILE):
        return pd.DataFrame(columns=COLUMNS)
    try:
        df = pd.read_csv(DATA_FILE)
        df['date'] = pd.to_datetime(df['date']).dt.date
        return df
    except Exception as e:
        print(f"Error loading data: {e}. Returning empty data.")
        return pd.DataFrame(columns=COLUMNS)

def save_data(df):
    """Save data to CSV file."""
    try:
        df.to_csv(DATA_FILE, index=False)
    except Exception as e:
        print(f"Error saving data: {e}")

def get_input_float(prompt):
    """Helper method to input positive float values safely."""
    while True:
        try:
            val = float(input(prompt))
            if val < 0:
                print("Value cannot be negative.")
                continue
            return val
        except ValueError:
            print("Invalid input. Please enter a numerical value.")

def get_input_date(prompt):
    """Helper method to input valid dates."""
    while True:
        date_str = input(prompt).strip()
        if not date_str:
            return datetime.now().date()
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            try:
                return datetime.strptime(date_str, "%d/%m/%Y").date()
            except ValueError:
                print("Invalid date format. Please use YYYY-MM-DD or DD/MM/YYYY.")

def add_transaction(df):
    """Add a new transaction."""
    print("\n--- Add Transaction ---")
    t_type = input("Type (Income/Expense) [Default: Expense]: ").strip().title()
    if t_type not in ["Income", "Expense"]:
        t_type = "Expense"
    
    category = input("Category (e.g., Food, Salary, Rent): ").strip().title()
    amount = get_input_float("Amount: ")
    date_val = get_input_date("Date (YYYY-MM-DD) [Press Enter for today]: ")
    description = input("Description (Optional): ").strip()

    new_tx = {
        'id': str(uuid.uuid4())[:8],
        'date': date_val,
        'type': t_type,
        'category': category,
        'amount': amount,
        'description': description
    }
    
    # Use pandas concat instead of append (deprecated)
    df = pd.concat([df, pd.DataFrame([new_tx])], ignore_index=True)
    save_data(df)
    print("Transaction added successfully!")
    return df

def view_transactions(df):
    """View all transactions."""
    print("\n--- View Transactions ---")
    display_table(df)

def edit_transaction(df):
    """Edit an existing transaction based on ID."""
    print("\n--- Edit Transaction ---")
    if df.empty:
        print("No transactions to edit.")
        return df
        
    display_table(df[['id', 'date', 'type', 'category', 'amount', 'description']])
    t_id = input("\nEnter the ID of the transaction to edit: ").strip()
    
    if t_id not in df['id'].values:
        print("Transaction ID not found.")
        return df
        
    idx = df[df['id'] == t_id].index[0]
    
    print("\nEnter new values (leave blank to keep current value):")
    t_type = input(f"Type ({df.at[idx, 'type']}): ").strip().title()
    if t_type in ['Income', 'Expense']:
        df.at[idx, 'type'] = t_type
        
    category = input(f"Category ({df.at[idx, 'category']}): ").strip().title()
    if category:
        df.at[idx, 'category'] = category
        
    amount_str = input(f"Amount ({df.at[idx, 'amount']}): ").strip()
    if amount_str:
        try:
            amt = float(amount_str)
            if amt >= 0:
                df.at[idx, 'amount'] = amt
        except ValueError:
            print("Invalid amount ignored.")

    date_str = input(f"Date ({df.at[idx, 'date']} - YYYY-MM-DD): ").strip()
    if date_str:
        try:
            df.at[idx, 'date'] = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            print("Invalid date format ignored.")
            
    desc = input(f"Description ({df.at[idx, 'description']}): ").strip()
    if desc:
        df.at[idx, 'description'] = desc

    save_data(df)
    print("Transaction updated successfully!")
    return df

def delete_transaction(df):
    """Delete a transaction based on ID."""
    print("\n--- Delete Transaction ---")
    if df.empty:
        print("No transactions to delete.")
        return df
        
    display_table(df[['id', 'date', 'type', 'amount', 'category']])
    t_id = input("\nEnter the ID of the transaction to delete: ").strip()
    
    if t_id not in df['id'].values:
        print("Transaction ID not found.")
        return df
        
    df = df[df['id'] != t_id]
    save_data(df)
    print("Transaction deleted successfully!")
    return df

def analyze_data(df):
    """Perform aggregations and summaries on transactions."""
    print("\n--- Financial Analysis ---")
    if df.empty:
        print("No data available for analysis.")
        return

    # Basic totals
    total_income = df[df['type'] == 'Income']['amount'].sum()
    total_expense = df[df['type'] == 'Expense']['amount'].sum()
    balance = total_income - total_expense
    
    print(f"Total Income:   ${total_income:,.2f}")
    print(f"Total Expenses: ${total_expense:,.2f}")
    print(f"Current Balance: ${balance:,.2f}\n")
    
    # Category Breakdown
    print("Category-wise Expenses:")
    expenses = df[df['type'] == 'Expense']
    if not expenses.empty:
        cat_exp = expenses.groupby('category')['amount'].sum().reset_index()
        display_table(cat_exp.sort_values(by='amount', ascending=False))
    else:
        print("No expenses recorded yet.\n")

    # Monthly Summary
    print("\nMonthly Summaries (Income vs Expenses):")
    # Convert 'date' to 'month' temporarily
    df['month'] = pd.to_datetime(df['date']).dt.to_period('M')
    monthly_summary = df.groupby(['month', 'type'])['amount'].sum().unstack(fill_value=0).reset_index()
    monthly_summary['month'] = monthly_summary['month'].astype(str)
    
    # Ensure columns exist even if data is missing
    if 'Income' not in monthly_summary: monthly_summary['Income'] = 0.0
    if 'Expense' not in monthly_summary: monthly_summary['Expense'] = 0.0
    
    monthly_summary['Balance'] = monthly_summary['Income'] - monthly_summary['Expense']
    display_table(monthly_summary)
    df.drop('month', axis=1, inplace=True) # clean up temporary column

def show_insights(df):
    """Show derived findings and ML predictions based on expenses."""
    print("\n--- Financial Insights ---")
    expenses = df[df['type'] == 'Expense'].copy()
    if expenses.empty:
        print("Not enough expense data to generate insights.")
        return

    # 1. Highest spending category
    cat_exp = expenses.groupby('category')['amount'].sum()
    highest_cat = cat_exp.idxmax()
    print(f"[*] Highest Spending Category: {highest_cat} (${cat_exp.max():,.2f})")

    # 2. Unusual Spending
    avg_expense = expenses['amount'].mean()
    unusual = expenses[expenses['amount'] > (avg_expense * 1.5)]
    if not unusual.empty:
        print(f"\n[*] Unusual Spending Detected (Items > ${avg_expense * 1.5:,.2f}):")
        display_table(unusual[['date', 'category', 'amount', 'description']])
    else:
        print(f"\n[*] No unusually high spending detected (Mean: ${avg_expense:,.2f}).")

    # 3. Monthly Comparison
    expenses['month'] = pd.to_datetime(expenses['date']).dt.to_period('M')
    monthly_exp = expenses.groupby('month')['amount'].sum()
    
    current_month = pd.Period(datetime.now(), freq='M')
    prev_month = current_month - 1
    curr_exp = monthly_exp.get(current_month, 0)
    prev_exp = monthly_exp.get(prev_month, 0)
    
    print(f"\n[*] Period-over-Period Expenses:")
    print(f"    Previous Month ({prev_month}): ${prev_exp:,.2f}")
    print(f"    Current Month ({current_month}): ${curr_exp:,.2f}")
    if prev_exp > 0:
        diff_pct = ((curr_exp - prev_exp) / prev_exp) * 100
        print(f"    Change: {diff_pct:+.2f}%")

    # 4. Predict Next Month uses scikit-learn Linear Regression
    print("\n[*] Predicting Next Month's Expenses (Linear Regression)...")
    if len(monthly_exp) >= 2:
        # Prepare historical monthly data 
        months_sorted = sorted(monthly_exp.index)
        base_month = months_sorted[0]
        
        # X: Number of months since the first month of data
        X = np.array([(m - base_month).n for m in months_sorted]).reshape(-1, 1)
        # y: Total expenses for that month
        y = monthly_exp.loc[months_sorted].values
        
        model = LinearRegression()
        model.fit(X, y)
        
        # Predict 1 month ahead beyond the last existing month
        next_month = current_month + 1
        X_next = np.array([[(next_month - base_month).n]])
        predicted_expense = model.predict(X_next)[0]
        
        print(f"    {next_month} Predicted Expense: ${max(0, predicted_expense):,.2f}")
    else:
        print("    Requires at least 2 distinct months of data to predict expenses.")

def visualize_data(df):
    """Plot visualizations using matplotlib."""
    print("\n--- Visualizing Data ---")
    expenses = df[df['type'] == 'Expense'].copy()
    if expenses.empty:
        print("No expenses to visualize.")
        return
        
    plt.style.use('default')
    # Using Subplots to display 3 charts at once
    fig = plt.figure(figsize=(15, 5))
    fig.canvas.manager.set_window_title('Finance Tracker Dashboard')

    # Chart 1: Bar Chart of Categories
    ax1 = fig.add_subplot(131)
    cat_sums = expenses.groupby('category')['amount'].sum()
    cat_sums.plot(kind='bar', ax=ax1, color='skyblue', edgecolor='black')
    ax1.set_title('Category-wise Expenses')
    ax1.set_xlabel('Category')
    ax1.set_ylabel('Amount ($)')
    ax1.tick_params(axis='x', rotation=45)

    # Chart 2: Pie Chart Expense Distribution
    ax2 = fig.add_subplot(132)
    # Filter out categories with 0 sum if any
    cat_sums = cat_sums[cat_sums > 0]
    colors = plt.cm.Set3(np.linspace(0, 1, len(cat_sums)))
    ax2.pie(cat_sums, labels=cat_sums.index, autopct='%1.1f%%', startangle=90, colors=colors)
    ax2.set_title('Expense Distribution')

    # Chart 3: Line Chart Monthly Spending
    ax3 = fig.add_subplot(133)
    expenses['month_str'] = pd.to_datetime(expenses['date']).dt.to_period('M').astype(str)
    monthly_trend = expenses.groupby('month_str')['amount'].sum()
    monthly_trend.plot(kind='line', marker='o', ax=ax3, color='coral', linewidth=2, markersize=8)
    ax3.set_title('Monthly Expense Trend')
    ax3.set_xlabel('Month')
    ax3.set_ylabel('Total Amount ($)')
    ax3.grid(axis='y', linestyle='--', alpha=0.7)
    ax3.tick_params(axis='x', rotation=45)

    plt.tight_layout()
    print("Dashboard opened. Close the plot window to return to the menu.")
    plt.show()

def main_menu():
    """Main Application Loop."""
    df = load_data()
    
    while True:
        print("\n" + "="*40)
        print("    PERSONAL FINANCE TRACKER ")
        print("="*40)
        print("  1. Add Transaction")
        print("  2. View Transactions")
        print("  3. Edit Transaction")
        print("  4. Delete Transaction")
        print("  5. Analyze Data")
        print("  6. Show Insights (ML)")
        print("  7. Visualize Data")
        print("  8. Exit")
        print("="*40)
        
        choice = input("Enter your choice (1-8): ").strip()
        
        if choice == '1':
            df = add_transaction(df)
        elif choice == '2':
            view_transactions(df)
        elif choice == '3':
            df = edit_transaction(df)
        elif choice == '4':
            df = delete_transaction(df)
        elif choice == '5':
            analyze_data(df)
        elif choice == '6':
            show_insights(df)
        elif choice == '7':
            visualize_data(df)
        elif choice == '8':
            print("Exiting Finance Tracker. Have a great day!")
            break
        else:
            print("Invalid choice. Please enter a number between 1 and 8.")

if __name__ == "__main__":
    main_menu()
