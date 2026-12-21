from typing import Any

from app.database.connection import get_connection
from app.models.expense import Expense, MOCK_CATEGORIES, MOCK_PEOPLE


MOCK_EXPENSES = (
    {"title": "Notebook and pen", "amount": 8.50, "category": "Things", "date": "2026-12-01", "person": "Ajay"},
    {"title": "Breakfast dosa", "amount": 6.00, "category": "Breakfast", "date": "2026-12-02", "person": "Giri"},
    {"title": "Lunch thali", "amount": 12.50, "category": "Lunch", "date": "2026-12-03", "person": "Rohith"},
    {"title": "Dinner biryani", "amount": 15.00, "category": "Dinner", "date": "2026-12-04", "person": "Logesh"},
    {"title": "Cigarette pack", "amount": 10.00, "category": "Cigarette", "date": "2026-12-05", "person": "Akaash"},
    {"title": "Eggs", "amount": 5.50, "category": "Egg", "date": "2026-12-06", "person": "Ajay"},
    {"title": "Pups", "amount": 7.00, "category": "Pups", "date": "2026-12-07", "person": "Giri"},
    {"title": "Breakfast idli", "amount": 5.00, "category": "Breakfast", "date": "2026-12-08", "person": "Rohith"},
    {"title": "Lunch meals", "amount": 11.00, "category": "Lunch", "date": "2026-12-09", "person": "Logesh"},
    {"title": "Dinner noodles", "amount": 9.50, "category": "Dinner", "date": "2026-12-10", "person": "Akaash"},
)


def _expense_from_row(row: Any) -> Expense:
    return Expense(row["id"], row["title"], float(row["amount"]), row["category"], row["date"], row["description"], row["person"])


def create_expense(data: dict[str, Any], database_path: str | None = None) -> Expense:
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO expenses (title, amount, category, date, description, person) "
            "VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
            (data["title"], data["amount"], data["category"], data["date"], data.get("description", ""), data.get("person", "")),
        )
        expense_id = cursor.fetchone()["id"]
        connection.commit()
        row = connection.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    return _expense_from_row(row)


def list_expenses(title=None, category=None, start_date=None, end_date=None, person=None, database_path=None) -> list[Expense]:
    clauses, parameters = [], []
    for field, value in (("title", title), ("category", category), ("person", person)):
        if value:
            clauses.append(f"{field} LIKE ?" if field == "title" else f"{field} = ?")
            parameters.append(f"%{value}%" if field == "title" else value)
    if start_date:
        clauses.append("date >= ?"); parameters.append(start_date)
    if end_date:
        clauses.append("date <= ?"); parameters.append(end_date)
    query = "SELECT * FROM expenses" + ((" WHERE " + " AND ".join(clauses)) if clauses else "") + " ORDER BY date DESC, id DESC"
    with get_connection(database_path) as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [_expense_from_row(row) for row in rows]


def get_expense(expense_id, database_path=None):
    with get_connection(database_path) as connection:
        row = connection.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    return _expense_from_row(row) if row else None


def update_expense(expense_id, data, database_path=None):
    fields = [field for field in ("title", "amount", "category", "date", "description", "person") if field in data]
    if not fields:
        return get_expense(expense_id, database_path)
    values = [data[field] for field in fields] + [expense_id]
    with get_connection(database_path) as connection:
        cursor = connection.execute(f"UPDATE expenses SET {', '.join(f'{field} = ?' for field in fields)} WHERE id = ?", values)
        connection.commit()
    return get_expense(expense_id, database_path) if cursor.rowcount else None


def delete_expense(expense_id, database_path=None):
    with get_connection(database_path) as connection:
        cursor = connection.execute("DELETE FROM expenses WHERE id = ?", (expense_id,)); connection.commit()
    return cursor.rowcount > 0


def total_expenses(expenses=None, database_path=None):
    if expenses is not None:
        return round(sum(item.amount for item in expenses), 2)
    with get_connection(database_path) as connection:
        return round(float(connection.execute("SELECT COALESCE(SUM(amount), 0) FROM expenses").fetchone()[0]), 2)


def _category_label(value: str) -> str:
    words = str(value or "").split()
    if not words:
        return "Uncategorized"
    return " ".join(word[:1].upper() + word[1:].lower() for word in words)


def category_summary(start_date=None, end_date=None, person=None, database_path=None):
    clauses, parameters = [], []
    if start_date:
        clauses.append("date >= ?")
        parameters.append(start_date)
    if end_date:
        clauses.append("date <= ?")
        parameters.append(end_date)
    if person:
        clauses.append("person = ?")
        parameters.append(person)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    query = "SELECT category, amount FROM expenses" + where
    grouped: dict[str, dict[str, Any]] = {}
    with get_connection(database_path) as connection:
        rows = connection.execute(query, parameters).fetchall()
    for row in rows:
        label = _category_label(row["category"])
        bucket = grouped.setdefault(label, {"category": label, "total": 0.0, "count": 0})
        bucket["total"] += float(row["amount"])
        bucket["count"] += 1
    return [
        {"category": item["category"], "total": round(item["total"], 2), "count": item["count"]}
        for item in sorted(grouped.values(), key=lambda item: item["category"].lower())
    ]


def person_summary(start_date=None, end_date=None, database_path=None):
    clauses, parameters = [], []
    if start_date:
        clauses.append("date >= ?")
        parameters.append(start_date)
    if end_date:
        clauses.append("date <= ?")
        parameters.append(end_date)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    query = "SELECT person, ROUND(SUM(amount), 2) AS total, COUNT(*) AS count FROM expenses" + where + " GROUP BY person ORDER BY person"
    with get_connection(database_path) as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [{"person": row["person"], "total": float(row["total"]), "count": row["count"]} for row in rows]

def seed_mock_expenses(database_path=None) -> list[Expense]:
    """Insert the sample expenses once and return the seeded records.

    Ajay and Giri are deliberately separate people; the seed data also covers
    every configured person and category.
    """
    seeded = []
    with get_connection(database_path) as connection:
        for data in MOCK_EXPENSES:
            row = connection.execute(
                "SELECT * FROM expenses WHERE title = ? AND date = ? AND person = ? LIMIT 1",
                (data["title"], data["date"], data["person"]),
            ).fetchone()
            if row is None:
                cursor = connection.execute(
                    "INSERT INTO expenses (title, amount, category, date, description, person) "
                    "VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
                    (data["title"], data["amount"], data["category"], data["date"], "Sample expense", data["person"]),
                )
                expense_id = cursor.fetchone()["id"]
                row = connection.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
            seeded.append(_expense_from_row(row))
        connection.commit()
    return seeded
