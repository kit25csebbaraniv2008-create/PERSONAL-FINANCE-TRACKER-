from flask import Flask, request, jsonify, render_template
import pandas as pd
from datetime import datetime
import uuid
import main as backend

app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    df = backend.load_data()
    # Check if 'date' column contains date objects and convert them to strings
    if 'date' in df.columns:
        df['date'] = df['date'].astype(str)
    return jsonify(df.to_dict(orient='records'))

@app.route('/api/transactions', methods=['POST'])
def add_transaction():
    data = request.json
    df = backend.load_data()
    
    new_tx = {
        'id': str(uuid.uuid4())[:8],
        'date': data.get('date', datetime.now().strftime("%Y-%m-%d")),
        'type': data.get('type', 'Expense').title(),
        'category': data.get('category', 'Unknown').title(),
        'amount': float(data.get('amount', 0)),
        'description': data.get('description', '')
    }
    
    # Use pandas concat
    df = pd.concat([df, pd.DataFrame([new_tx])], ignore_index=True)
    backend.save_data(df)
    return jsonify({'status': 'success', 'transaction': new_tx})

@app.route('/api/transactions/<string:tx_id>', methods=['DELETE'])
def delete_transaction(tx_id):
    df = backend.load_data()
    if tx_id in df['id'].values:
        df = df[df['id'] != tx_id]
        backend.save_data(df)
        return jsonify({'status': 'success'})
    return jsonify({'status': 'error', 'message': 'Not found'}), 404

@app.route('/api/analysis', methods=['GET'])
def get_analysis():
    df = backend.load_data()
    if df.empty:
         return jsonify({"empty": True})
         
    total_income = df[df['type'] == 'Income']['amount'].sum()
    total_expense = df[df['type'] == 'Expense']['amount'].sum()
    balance = float(total_income - total_expense)
    
    expenses = df[df['type'] == 'Expense']
    categories = []
    if not expenses.empty:
        cat_exp = expenses.groupby('category')['amount'].sum()
        for cat, amt in cat_exp.items():
            categories.append({"category": cat, "amount": float(amt)})
            
    df['month'] = pd.to_datetime(df['date']).dt.to_period('M')
    monthly_summary = df.groupby(['month', 'type'])['amount'].sum().unstack(fill_value=0)
    
    if 'Income' not in monthly_summary: monthly_summary['Income'] = 0.0
    if 'Expense' not in monthly_summary: monthly_summary['Expense'] = 0.0
    
    monthly_data = []
    for month, row in monthly_summary.iterrows():
        monthly_data.append({
            "month": str(month),
            "income": float(row['Income']),
            "expense": float(row['Expense'])
        })
        
    return jsonify({
         "empty": False,
         "total_income": float(total_income),
         "total_expense": float(total_expense),
         "balance": balance,
         "categories": categories,
         "monthly": monthly_data
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
