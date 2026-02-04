from fastapi import APIRouter
from app.database import get_connection

router = APIRouter()


from datetime import date, datetime


@router.post("/subscriptions/{subscription_id}/apply")
def apply_subscription(subscription_id: int, paid_by: int):
    conn = get_connection()
    cursor = conn.cursor()

    current_month = datetime.now().strftime("%Y-%m")

    # 1️⃣ Get subscription
    cursor.execute(
        "SELECT * FROM subscriptions WHERE id = ?",
        (subscription_id,)
    )
    subscription = cursor.fetchone()

    if not subscription:
        conn.close()
        return {"error": "Subscription not found"}

    # 2️⃣ Get this month's obligation
    cursor.execute(
        """
        SELECT * FROM subscription_occurrences
        WHERE subscription_id = ? AND month = ?
        """,
        (subscription_id, current_month)
    )
    occurrence = cursor.fetchone()

    if not occurrence:
        conn.close()
        return {"error": "No monthly obligation found. Generate month first."}

    if occurrence["status"] == "paid":
        conn.close()
        return {"error": "This subscription is already paid for this month"}

    # 3️⃣ Create expense
    cursor.execute(
        """
        INSERT INTO expenses (title, amount, paid_by, date)
        VALUES (?, ?, ?, ?)
        """,
        (
            subscription["title"],
            subscription["amount"],
            paid_by,
            date.today().isoformat()
        )
    )

    # 4️⃣ Mark obligation as paid
    cursor.execute(
        """
        UPDATE subscription_occurrences
        SET status = 'paid', paid_by = ?
        WHERE id = ?
        """,
        (paid_by, occurrence["id"])
    )

    conn.commit()
    conn.close()

    return {
        "message": "Subscription paid and recorded",
        "subscription": subscription["title"],
        "month": current_month,
        "paid_by": paid_by
    }


@router.get("/subscriptions")
def get_subscriptions():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM subscriptions")
    subscriptions = cursor.fetchall()

    conn.close()
    return [dict(sub) for sub in subscriptions]


@router.delete("/subscriptions/{subscription_id}")
def delete_subscription(subscription_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM subscriptions WHERE id = ?",
        (subscription_id,)
    )
    sub = cursor.fetchone()

    if not sub:
        conn.close()
        return {"error": "Subscription not found"}

    cursor.execute(
        "DELETE FROM subscriptions WHERE id = ?",
        (subscription_id,)
    )
    conn.commit()
    conn.close()

    return {"message": "Subscription deleted"}

from datetime import date


@router.post("/subscriptions/{subscription_id}/apply")
def apply_subscription(subscription_id: int, paid_by: int):
    conn = get_connection()
    cursor = conn.cursor()

    # Get subscription
    cursor.execute(
        "SELECT * FROM subscriptions WHERE id = ?",
        (subscription_id,)
    )
    subscription = cursor.fetchone()

    if not subscription:
        conn.close()
        return {"error": "Subscription not found"}

    # Create expense from subscription
    cursor.execute(
        """
        INSERT INTO expenses (title, amount, paid_by, date)
        VALUES (?, ?, ?, ?)
        """,
        (
            subscription["title"],
            subscription["amount"],
            paid_by,
            date.today().isoformat()
        )
    )

    conn.commit()
    conn.close()

    return {
        "message": "Subscription applied as expense",
        "title": subscription["title"],
        "amount": subscription["amount"]
    }


from datetime import datetime


@router.post("/subscriptions/generate-month")
def generate_monthly_obligations():
    conn = get_connection()
    cursor = conn.cursor()

    current_month = datetime.now().strftime("%Y-%m")

    # Get all subscriptions
    cursor.execute("SELECT id FROM subscriptions")
    subscriptions = cursor.fetchall()

    for sub in subscriptions:
        cursor.execute(
            """
            SELECT * FROM subscription_occurrences
            WHERE subscription_id = ? AND month = ?
            """,
            (sub["id"], current_month)
        )
        exists = cursor.fetchone()

        if not exists:
            cursor.execute(
                """
                INSERT INTO subscription_occurrences (subscription_id, month)
                VALUES (?, ?)
                """,
                (sub["id"], current_month)
            )

    conn.commit()
    conn.close()

    return {"message": f"Monthly obligations generated for {current_month}"}

from datetime import datetime, date, timedelta


@router.get("/reminders")
def get_due_soon_reminders(days_before: int = 3):
    conn = get_connection()
    cursor = conn.cursor()

    today = date.today()
    current_month = today.strftime("%Y-%m")

    # Get unpaid subscription occurrences for this month
    cursor.execute(
        """
        SELECT
            subscription_occurrences.id,
            subscriptions.title,
            subscriptions.amount,
            subscriptions.due_day
        FROM subscription_occurrences
        JOIN subscriptions
        ON subscriptions.id = subscription_occurrences.subscription_id
        WHERE subscription_occurrences.status = 'unpaid'
        AND subscription_occurrences.month = ?
        """,
        (current_month,)
    )

    reminders = []

    rows = cursor.fetchall()
    for row in rows:
        due_date = date(today.year, today.month, row["due_day"])
        days_left = (due_date - today).days

        if 0 <= days_left <= days_before:
            reminders.append({
                "subscription": row["title"],
                "amount": row["amount"],
                "due_in_days": days_left
            })

    conn.close()
    return reminders
