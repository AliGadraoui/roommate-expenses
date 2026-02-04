from fastapi import APIRouter
from datetime import date
from app.database import get_connection

router = APIRouter()


@router.post("/expenses")
def add_expense(title: str, amount: float, paid_by: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO expenses (title, amount, paid_by, date)
        VALUES (?, ?, ?, ?)
        """,
        (title, amount, paid_by, date.today().isoformat())
    )

    conn.commit()
    conn.close()

    return {"message": "Expense added successfully"}


@router.get("/expenses")
def get_expenses():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT expenses.id,
               expenses.title,
               expenses.amount,
               expenses.date,
               users.name AS paid_by
        FROM expenses
        JOIN users ON users.id = expenses.paid_by
    """)

    expenses = cursor.fetchall()
    conn.close()

    return [dict(expense) for expense in expenses]
@router.get("/balances")
def get_balances():
    conn = get_connection()
    cursor = conn.cursor()

    # Get all users
    cursor.execute("SELECT id, name FROM users")
    users = cursor.fetchall()
    num_users = len(users)

    if num_users == 0:
        return []

    # Initialize balances
    balances = {
        user["id"]: {
            "name": user["name"],
            "paid": 0,
            "owed": 0,
            "balance": 0
        }
        for user in users
    }

    # 1️⃣ EXPENSES: what people PAID
    cursor.execute("SELECT amount, paid_by FROM expenses")
    expenses = cursor.fetchall()

    for expense in expenses:
        share = expense["amount"] / num_users

        # Everyone owes their share
        for uid in balances:
            balances[uid]["owed"] += share

        # Payer paid full amount
        balances[expense["paid_by"]]["paid"] += expense["amount"]

    # 2️⃣ UNPAID SUBSCRIPTIONS: monthly obligations
    cursor.execute("""
        SELECT subscriptions.amount
        FROM subscription_occurrences
        JOIN subscriptions
        ON subscriptions.id = subscription_occurrences.subscription_id
        WHERE subscription_occurrences.status = 'unpaid'
    """)
    unpaid_subs = cursor.fetchall()

    for sub in unpaid_subs:
        share = sub["amount"] / num_users
        for uid in balances:
            balances[uid]["owed"] += share

    # 3️⃣ FINAL BALANCE
    for uid in balances:
        balances[uid]["balance"] = (
            balances[uid]["paid"] - balances[uid]["owed"]
        )

    conn.close()
    return list(balances.values())


@router.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    # Check if expense exists
    cursor.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,))
    expense = cursor.fetchone()

    if not expense:
        conn.close()
        return {"error": "Expense not found"}

    cursor.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()

    return {"message": f"Expense {expense_id} deleted successfully"}

@router.put("/expenses/{expense_id}")
def update_expense(
    expense_id: int,
    title: str,
    amount: float,
    paid_by: int
):
    conn = get_connection()
    cursor = conn.cursor()

    # Check if expense exists
    cursor.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,))
    expense = cursor.fetchone()

    if not expense:
        conn.close()
        return {"error": "Expense not found"}

    cursor.execute(
        """
        UPDATE expenses
        SET title = ?, amount = ?, paid_by = ?
        WHERE id = ?
        """,
        (title, amount, paid_by, expense_id)
    )

    conn.commit()
    conn.close()

    return {"message": f"Expense {expense_id} updated successfully"}
from datetime import datetime


@router.get("/monthly-summary/{month}")
def monthly_summary(month: str):
    """
    month format: YYYY-MM (example: 2026-03)
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Get users
    cursor.execute("SELECT id, name FROM users")
    users = cursor.fetchall()
    num_users = len(users)

    if num_users == 0:
        return []

    summary = {
        user["id"]: {
            "name": user["name"],
            "paid": 0,
            "owed": 0,
            "balance": 0
        }
        for user in users
    }

    # 1️⃣ Expenses for this month
    cursor.execute(
        """
        SELECT amount, paid_by
        FROM expenses
        WHERE substr(date, 1, 7) = ?
        """,
        (month,)
    )
    expenses = cursor.fetchall()

    for expense in expenses:
        share = expense["amount"] / num_users

        for uid in summary:
            summary[uid]["owed"] += share

        summary[expense["paid_by"]]["paid"] += expense["amount"]

    # 2️⃣ Unpaid subscriptions for this month
    cursor.execute(
        """
        SELECT subscriptions.amount
        FROM subscription_occurrences
        JOIN subscriptions
        ON subscriptions.id = subscription_occurrences.subscription_id
        WHERE subscription_occurrences.month = ?
        AND subscription_occurrences.status = 'unpaid'
        """,
        (month,)
    )
    unpaid_subs = cursor.fetchall()

    for sub in unpaid_subs:
        share = sub["amount"] / num_users
        for uid in summary:
            summary[uid]["owed"] += share

    # 3️⃣ Final balance
    for uid in summary:
        summary[uid]["balance"] = (
            summary[uid]["paid"] - summary[uid]["owed"]
        )

    conn.close()
    return list(summary.values())

@router.get("/settlements")
def get_settlements():
    conn = get_connection()
    cursor = conn.cursor()

    # Get balances using the same logic as /balances
    cursor.execute("SELECT id, name FROM users")
    users = cursor.fetchall()
    num_users = len(users)

    if num_users == 0:
        return []

    balances = {u["id"]: 0 for u in users}
    names = {u["id"]: u["name"] for u in users}

    # Expenses
    cursor.execute("SELECT amount, paid_by FROM expenses")
    for e in cursor.fetchall():
        share = e["amount"] / num_users
        for uid in balances:
            balances[uid] -= share
        balances[e["paid_by"]] += e["amount"]

    # Unpaid subscriptions
    cursor.execute("""
        SELECT subscriptions.amount
        FROM subscription_occurrences
        JOIN subscriptions
        ON subscriptions.id = subscription_occurrences.subscription_id
        WHERE subscription_occurrences.status = 'unpaid'
    """)
    for s in cursor.fetchall():
        share = s["amount"] / num_users
        for uid in balances:
            balances[uid] -= share

    conn.close()

    # Split creditors and debtors
    creditors = []
    debtors = []

    for uid, bal in balances.items():
        if bal > 0:
            creditors.append([uid, bal])
        elif bal < 0:
            debtors.append([uid, -bal])  # store positive debt

    settlements = []
    i = j = 0

    while i < len(debtors) and j < len(creditors):
        debtor_id, debt = debtors[i]
        creditor_id, credit = creditors[j]

        amount = min(debt, credit)

        settlements.append({
            "from": names[debtor_id],
            "to": names[creditor_id],
            "amount": round(amount, 2)
        })

        debtors[i][1] -= amount
        creditors[j][1] -= amount

        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1

    return settlements
