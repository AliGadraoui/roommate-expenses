from fastapi import FastAPI
from app.models import create_tables
from app.routes import users, expenses, bills
from fastapi.responses import HTMLResponse

app = FastAPI()


@app.on_event("startup")
def startup():
    create_tables()


app.include_router(users.router)
app.include_router(expenses.router)
app.include_router(bills.router)



@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    return """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Roommate Expenses</title>
    <style>
        .tab-btn {
            background: #e9eef6;
            color: #111;
        }

        .tab-active {
            background: #1f6feb !important;
            color: white !important;
        }

        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 16px;
            background: #f5f5f5;
        }
        h1 { margin-bottom: 16px; }
        h2 { margin: 0 0 10px 0; }
        .card {
            background: white;
            padding: 14px;
            margin-bottom: 12px;
            border-radius: 10px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        }
        .row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            padding: 6px 0;
            border-bottom: 1px solid #eee;
        }
        .row:last-child { border-bottom: none; }
        .positive { color: green; font-weight: bold; }
        .negative { color: red; font-weight: bold; }

        input, select {
            width: 100%;
            padding: 10px;
            margin: 6px 0;
            border: 1px solid #ddd;
            border-radius: 8px;
            box-sizing: border-box;
        }
        button {
            padding: 10px 12px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
        }
        button.primary { background: #1f6feb; color: white; }
        button.small { padding: 8px 10px; }
        .muted { color: #666; }
        .error { color: #b00020; }
    </style>
</head>
<body>

    <div id="toast" style="
        position: fixed;
        left: 16px;
        right: 16px;
        bottom: 16px;
        padding: 12px 14px;
        border-radius: 10px;
        background: #111;
        color: white;
        box-shadow: 0 6px 18px rgba(0,0,0,0.25);
        display: none;
        z-index: 9999;
    "></div>


    <h1>🏠 Roommate Dashboard</h1>
    <div class="card" style="position: sticky; top: 0; z-index: 1000;">
        <div style="display:flex; gap:10px;">
            <button id="btn-overview" class="small tab-btn tab-active" onclick="showTab('overview')">Overview</button>
            <button id="btn-expenses" class="small tab-btn" onclick="showTab('expenses')">Expenses</button>
            <button id="btn-subscriptions" class="small tab-btn" onclick="showTab('subscriptions')">Subscriptions</button>
            <button class="primary small" onclick="showTab('expenses')">Expenses</button>
            <button class="primary small" onclick="showTab('subscriptions')">Subscriptions</button>
        </div>
    </div>

    <div class="card">
    <div id="tab-overview">

        <h2>👤 Payer</h2>
        <select id="global-payer"></select>
        <div class="muted" style="margin-top:8px">
            This payer will be used when you click Pay on subscriptions.
        </div>
    </div>

    <div class="card">
    <div id="tab-subscriptions" style="display:none">

    <h2>📅 Monthly Bills</h2>
        <button class="primary" onclick="generateMonth()">Generate this month</button>
        <div id="month-status" class="muted" style="margin-top:8px"></div>
    </div>

    
    <div class="card">
        <h2>🔁 Subscriptions</h2>
        <div id="subscriptions" class="muted">Loading...</div>
    </div>

    <div class="card">
    <div id="tab-expenses" style="display:none">
    <h2>➕ Add Expense</h2>
        <input id="expense-title" placeholder="Title (e.g. Groceries)" />
        <input id="expense-amount" type="number" step="0.01" placeholder="Amount" />
        <select id="expense-user"></select>
        <button class="primary" onclick="addExpense()">Add</button>
        <div id="expense-status" class="muted" style="margin-top:8px"></div>
    </div>

    <div class="card">
        <h2>🧾 Recent Expenses</h2>
        <div id="expenses" class="muted">Loading...</div>
    </div>
    </div>

    <div class="card">
        <h2>⚖️ Balances</h2>
        <div id="balances" class="muted">Loading...</div>
    </div>

    <div class="card">
        <h2>⚠️ Due Soon</h2>
        <div id="reminders" class="muted">Loading...</div>
    </div>
    </div>

    <div class="card">
        <h2>🤝 Settlements</h2>
        <div id="settlements" class="muted">Loading...</div>
    </div>
    </div>

    <script>
        function showTab(tab) {
            // Show/hide sections
            document.getElementById('tab-overview').style.display = (tab === 'overview') ? 'block' : 'none';
            document.getElementById('tab-expenses').style.display = (tab === 'expenses') ? 'block' : 'none';
            document.getElementById('tab-subscriptions').style.display = (tab === 'subscriptions') ? 'block' : 'none';

            // Remove active from all buttons
            document.getElementById('btn-overview').classList.remove('tab-active');
            document.getElementById('btn-expenses').classList.remove('tab-active');
            document.getElementById('btn-subscriptions').classList.remove('tab-active');

            // Add active to selected
            document.getElementById(`btn-${tab}`).classList.add('tab-active');
        }

        
        
        let toastTimer = null;

        function showToast(message, type = "success") {
            const toast = document.getElementById("toast");
            if (!toast) return;

        // basic styling by type
            if (type === "error") toast.style.background = "#b00020";
            else if (type === "info") toast.style.background = "#1f6feb";
            else toast.style.background = "#111";

            toast.textContent = message;
            toast.style.display = "block";

            if (toastTimer) clearTimeout(toastTimer);
            toastTimer = setTimeout(() => {
                toast.style.display = "none";
            }, 2500);
        }

        let USERS = [];

        function setText(id, text, cls="muted") {
            const el = document.getElementById(id);
            el.className = cls;
            el.textContent = text;
        }

        function fillExpenseUsers() {
            const expenseSelect = document.getElementById('expense-user');
            if (expenseSelect) {
                expenseSelect.innerHTML = USERS
                    .map(u => `<option value="${u.id}">${u.name}</option>`)
                    .join('');
            }

            const payerSelect = document.getElementById('global-payer');
            if (payerSelect) {
                payerSelect.innerHTML = USERS
                    .map(u => `<option value="${u.id}">${u.name}</option>`)
                    .join('');
            }
        }

        async function loadUsers() {
            const res = await fetch('/users');
            USERS = await res.json();
            fillExpenseUsers();
        }

        
        async function generateMonth() {
            setText('month-status', 'Generating monthly obligations...');

            const res = await fetch('/subscriptions/generate-month', { method: 'POST' });
            const data = await res.json();

            if (!res.ok || data.error) {
                setText('month-status', data.error || 'Error generating month.', 'error');
                return;
            }

            setText('month-status', data.message || 'Generated ✔');

    // Refresh dashboard data after generating
            await loadReminders();
            await loadBalances();
            await loadSubscriptions();
            await loadSettlements();
        }

        async function loadExpenses() {
            const res = await fetch('/expenses');
            const data = await res.json();

            if (!Array.isArray(data) || data.length === 0) {
                setText('expenses', 'No expenses yet.');
                return;
            }

            // Show newest first (assuming higher id = newer)
            const sorted = data.slice().sort((a, b) => b.id - a.id);
            const recent = sorted.slice(0, 10);

            document.getElementById('expenses').innerHTML =
                recent.map(e => `
                    <div class="row">
                        <div>
                            <div><b>${e.title}</b> — ${Number(e.amount).toFixed(2)}€</div>
                            <div class="muted">Paid by: ${e.paid_by} • ${e.date}</div>
                        </div>
                        <button class="small" onclick="deleteExpense(${e.id})">Delete</button>
                    </div>
                `).join('');
        }

        async function deleteExpense(id) {
            const ok = confirm("Delete this expense?");
            if (!ok) return;

            const res = await fetch(`/expenses/${id}`, { method: 'DELETE' });
            const data = await res.json();

            if (!res.ok || data.error) {
                showToast(data.error || "Error deleting expense", "error");
                return;
            }

            showToast("Expense deleted ✔");


            // Refresh everything that depends on expenses
            await loadExpenses();
            await loadBalances();
            await loadReminders();
            await loadSettlements();
        }


        async function loadBalances() {
            const res = await fetch('/balances');
            const data = await res.json();

            if (!Array.isArray(data) || data.length === 0) {
                setText('balances', 'No users yet.');
                return;
            }

            document.getElementById('balances').innerHTML =
                data.map(u =>
                    `<div class="row">
                        <div>${u.name}</div>
                        <div class="${u.balance >= 0 ? 'positive' : 'negative'}">
                            ${Number(u.balance).toFixed(2)} €
                        </div>
                    </div>`
                ).join('');
        }

        async function loadSubscriptions() {
            const res = await fetch('/subscriptions');
            const subs = await res.json();

            if (!Array.isArray(subs) || subs.length === 0) {
                setText('subscriptions', 'No subscriptions yet.');
                return;
            }

            document.getElementById('subscriptions').innerHTML =
                subs.map(s =>
                    `<div class="row">
                        <div>${s.title} — ${Number(s.amount).toFixed(2)}€</div>
                        <button class="primary small" onclick="paySubscription(${s.id})">Pay</button>
                    </div>`
                ).join('');
        }

        async function paySubscription(id) {
            const payerSelect = document.getElementById('global-payer');
            const userId = payerSelect ? payerSelect.value : null;

            if (!userId) {
                showToast("Select a payer first", "error");
                return;
            }

            const res = await fetch(`/subscriptions/${id}/apply?paid_by=${encodeURIComponent(userId)}`, {
                method: 'POST'
            });

            const data = await res.json();
            if (!res.ok || data.error) {
                showToast(data.error || "Error paying subscription", "error");
                return;
            }

            showToast("Subscription paid ✔");
            await loadBalances();
            await loadReminders();
            await loadSubscriptions();
            await loadExpenses();
            await loadSettlements();
        }

        async function loadReminders() {
            const res = await fetch('/reminders');
            const data = await res.json();

            if (!Array.isArray(data) || data.length === 0) {
                setText('reminders', 'No urgent bills 🎉');
                return;
            }

            document.getElementById('reminders').innerHTML =
                data.map(r =>
                    `<div class="row">
                        <div>${r.subscription} — ${Number(r.amount).toFixed(2)}€</div>
                        <div>due in ${r.due_in_days} days</div>
                    </div>`
                ).join('');
        }

        async function loadSettlements() {
            const res = await fetch('/settlements');
            const data = await res.json();

            if (!Array.isArray(data) || data.length === 0) {
                setText('settlements', 'All settled 🎉');
            return;
            }

            document.getElementById('settlements').innerHTML =
                data.map(s =>
                    `<div class="row">
                        <div>${s.from} → ${s.to}</div>
                        <div><b>${Number(s.amount).toFixed(2)} €</b></div>
                    </div>`
                ).join('');
        }


        async function addExpense() {
            const title = document.getElementById('expense-title').value.trim();
            const amount = document.getElementById('expense-amount').value;
            const userId = document.getElementById('expense-user').value;

            if (!title || !amount || !userId) {
                setText('expense-status', 'Please fill all fields.', 'error');
                return;
            }

            setText('expense-status', 'Adding expense...');

            const url = `/expenses?title=${encodeURIComponent(title)}&amount=${encodeURIComponent(amount)}&paid_by=${encodeURIComponent(userId)}`;
            const res = await fetch(url, { method: 'POST' });
            const data = await res.json();

            if (!res.ok || data.error) {
                setText('expense-status', data.error || 'Error adding expense.', 'error');
                return;
            }

            document.getElementById('expense-title').value = '';
            document.getElementById('expense-amount').value = '';
            setText('expense-status', 'Expense added ✔');
            showToast("Expense added ✔");

            await loadBalances();
            await loadReminders();
        }

        async function init() {
            try {
                await loadUsers();
                await loadSubscriptions();
                await loadBalances();
                await loadExpenses();
                await loadReminders();
                await loadSettlements();
            } catch (e) {
                setText('subscriptions', 'Error loading data. Check server.', 'error');
                setText('expenses', 'Error loading data. Check server.', 'error');
                setText('balances', 'Error loading data. Check server.', 'error');
                setText('reminders', 'Error loading data. Check server.', 'error');
                setText('settlements', 'Error loading data. Check server.', 'error');

                console.error(e);
                showTab('overview');

            }
        }

        init();
    </script>

</body>
</html>
"""
