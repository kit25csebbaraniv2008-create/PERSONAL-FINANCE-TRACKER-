document.addEventListener('DOMContentLoaded', () => {
    fetchTransactions();
    fetchAnalysis();
});

// UI Tabs Logic
window.switchTab = function(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
    
    document.getElementById(`${tabId}-tab`).classList.add('active');
    
    // Find the button and activate it
    const tabs = Array.from(document.querySelectorAll('.tab-btn'));
    const activeBtn = tabs.find(t => t.getAttribute('onclick').includes(tabId));
    if (activeBtn) activeBtn.classList.add('active');
}

// Format Currency
function formatCurrency(amount) {
    return '$' + parseFloat(amount).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

// Fetch APIs
async function fetchTransactions() {
    try {
        const response = await fetch('/api/transactions');
        const data = await response.json();
        renderTransactions(data);
    } catch(err) {
        console.error('Error fetching transactions:', err);
    }
}

async function fetchAnalysis() {
    try {
        const response = await fetch('/api/analysis');
        const data = await response.json();
        
        if (data.empty) return;
        
        document.getElementById('total-income').textContent = formatCurrency(data.total_income);
        document.getElementById('total-expense').textContent = formatCurrency(data.total_expense);
        document.getElementById('current-balance').textContent = formatCurrency(data.balance);
        
        renderCharts(data);
    } catch(err) {
        console.error('Error fetching analysis:', err);
    }
}

// Form Submit
document.getElementById('tx-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const payload = {
        date: document.getElementById('tx-date').value,
        type: document.getElementById('tx-type').value,
        category: document.getElementById('tx-category').value,
        amount: document.getElementById('tx-amount').value,
        description: document.getElementById('tx-desc').value,
    };

    try {
        await fetch('/api/transactions', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });
        
        document.getElementById('tx-form').reset();
        fetchTransactions();
        fetchAnalysis();
    } catch(err) {
        console.error('Error saving transaction:', err);
    }
});

// Delete Transaction
window.deleteTransaction = async function(id) {
    if (!confirm('Are you sure you want to delete this transaction?')) return;
    
    try {
        await fetch(`/api/transactions/${id}`, { method: 'DELETE' });
        fetchTransactions();
        fetchAnalysis();
    } catch(err) {
        console.error('Error deleting transaction:', err);
    }
}

function renderTransactions(transactions) {
    const tbody = document.querySelector('#tx-table tbody');
    tbody.innerHTML = '';
    
    if (transactions.length === 0) {
        tbody.innerHTML = `<tr><td colspan="6" style="text-align: center">No transactions found</td></tr>`;
        return;
    }
    
    // Sort by latest datestring
    transactions.sort((a,b) => new Date(b.date) - new Date(a.date));

    transactions.forEach(tx => {
        const typeColor = tx.type === 'Income' ? 'var(--success)' : 'var(--danger)';
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${tx.date}</td>
            <td style="color:${typeColor}; font-weight: 500">${tx.type}</td>
            <td>${tx.category}</td>
            <td>${formatCurrency(tx.amount)}</td>
            <td style="color: var(--text-muted)">${tx.description || '-'}</td>
            <td><button class="delete-btn" onclick="deleteTransaction('${tx.id}')">Delete</button></td>
        `;
        tbody.appendChild(tr);
    });
}

// Charts Handling
let categoryChartInstance = null;
let monthlyChartInstance = null;

function renderCharts(data) {
    // Defaults
    Chart.defaults.color = 'rgba(255, 255, 255, 0.7)';
    Chart.defaults.font.family = "'Inter', sans-serif";
    
    // 1. Category Chart (Doughnut)
    const ctxCat = document.getElementById('categoryChart').getContext('2d');
    const catLabels = data.categories.map(c => c.category);
    const catData = data.categories.map(c => c.amount);
    
    if (categoryChartInstance) categoryChartInstance.destroy();
    
    categoryChartInstance = new Chart(ctxCat, {
        type: 'doughnut',
        data: {
            labels: catLabels,
            datasets: [{
                data: catData,
                backgroundColor: ['#60a5fa', '#34d399', '#fbbf24', '#f87171', '#a78bfa', '#fbcfe8'],
                borderWidth: 0,
                hoverOffset: 10
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'right' },
                title: { display: true, text: 'Expense by Category', color: '#fff', font: { size: 16 } }
            }
        }
    });

    // 2. Monthly Trend Chart (Bar)
    const ctxMon = document.getElementById('monthlyChart').getContext('2d');
    const monLabels = data.monthly.map(m => m.month);
    const incomeData = data.monthly.map(m => m.income);
    const expenseData = data.monthly.map(m => m.expense);
    
    if (monthlyChartInstance) monthlyChartInstance.destroy();
    
    monthlyChartInstance = new Chart(ctxMon, {
        type: 'bar',
        data: {
            labels: monLabels,
            datasets: [
                {
                    label: 'Income',
                    data: incomeData,
                    backgroundColor: 'rgba(52, 211, 153, 0.8)',
                    borderRadius: 4
                },
                {
                    label: 'Expenses',
                    data: expenseData,
                    backgroundColor: 'rgba(248, 113, 113, 0.8)',
                    borderRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'top' },
                title: { display: true, text: 'Monthly Trends', color: '#fff', font: { size: 16 } }
            },
            scales: {
                y: { grid: { color: 'rgba(255, 255, 255, 0.05)' } },
                x: { grid: { display: false } }
            }
        }
    });
}
