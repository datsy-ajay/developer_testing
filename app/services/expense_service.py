import logging
from typing import Any

from app.database.connection import get_connection
from app.models.expense import Expense, MOCK_CATEGORIES, MOCK_PEOPLE

logger = logging.getLogger(__name__)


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
    logger.info(f"Creating expense with title: {data['title']}, amount: {data['amount']}, category: {data['category']}")
    with get_connection(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO expenses (title, amount, category, date, description, person) "
            "VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
            (data["title"], data["amount"], data["category"], data["date"], data.get("description", ""), data.get("person", "")),
        )
        expense_id = cursor.fetchone()["id"]
        connection.commit()
        row = connection.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    expense = _expense_from_row(row)
    logger.info(f"Expense created successfully with ID: {expense_id}")
    return expense


def list_expenses(title=None, category=None, start_date=None, end_date=None, person=None, database_path=None) -> list[Expense]:
    logger.debug(f"Listing expenses with filters - title: {title}, category: {category}, person: {person}, start_date: {start_date}, end_date: {end_date}")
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
    expenses = [_expense_from_row(row) for row in rows]
    logger.debug(f"Retrieved {len(expenses)} expenses")
    return expenses


def get_expense(expense_id, database_path=None):
    logger.debug(f"Fetching expense with ID: {expense_id}")
    with get_connection(database_path) as connection:
        row = connection.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    expense = _expense_from_row(row) if row else None
    if expense:
        logger.debug(f"Expense found: {expense_id}")
    else:
        logger.warning(f"Expense not found with ID: {expense_id}")
    return expense


def update_expense(expense_id, data, database_path=None):
    logger.info(f"Updating expense ID: {expense_id} with data: {data}")
    fields = [field for field in ("title", "amount", "category", "date", "description", "person") if field in data]
    if not fields:
        logger.debug(f"No fields to update for expense ID: {expense_id}")
        return get_expense(expense_id, database_path)
    values = [data[field] for field in fields] + [expense_id]
    with get_connection(database_path) as connection:
        cursor = connection.execute(f"UPDATE expenses SET {', '.join(f'{field} = ?' for field in fields)} WHERE id = ?", values)
        connection.commit()
    if cursor.rowcount:
        logger.info(f"Expense ID: {expense_id} updated successfully")
        return get_expense(expense_id, database_path)
    else:
        logger.warning(f"Failed to update expense ID: {expense_id} - expense not found")
        return None


def delete_expense(expense_id, database_path=None):
    logger.info(f"Deleting expense ID: {expense_id}")
    with get_connection(database_path) as connection:
        cursor = connection.execute("DELETE FROM expenses WHERE id = ?", (expense_id,)); connection.commit()
    if cursor.rowcount > 0:
        logger.info(f"Expense ID: {expense_id} deleted successfully")
    else:
        logger.warning(f"Failed to delete expense ID: {expense_id} - expense not found")
    return cursor.rowcount > 0


def total_expenses(expenses=None, database_path=None):
    if expenses is not None:
        total = round(sum(item.amount for item in expenses), 2)
        logger.debug(f"Calculated total for {len(expenses)} expenses: {total}")
        return total
    with get_connection(database_path) as connection:
        total = round(float(connection.execute("SELECT COALESCE(SUM(amount), 0) FROM expenses").fetchone()[0]), 2)
    logger.debug(f"Database total expenses: {total}")
    return total


def _category_label(value: str) -> str:
    words = str(value or "").split()
    if not words:
        return "Uncategorized"
    return " ".join(word[:1].upper() + word[1:].lower() for word in words)


def category_summary(start_date=None, end_date=None, person=None, database_path=None):
    logger.debug(f"Generating category summary - person: {person}, start_date: {start_date}, end_date: {end_date}")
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
    result = [
        {"category": item["category"], "total": round(item["total"], 2), "count": item["count"]}
        for item in sorted(grouped.values(), key=lambda item: item["category"].lower())
    ]
    logger.debug(f"Category summary generated with {len(result)} categories")
    return result


def person_summary(start_date=None, end_date=None, database_path=None):
    logger.debug(f"Generating person summary - start_date: {start_date}, end_date: {end_date}")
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
    result = [{"person": row["person"], "total": float(row["total"]), "count": row["count"]} for row in rows]
    logger.debug(f"Person summary generated for {len(result)} people")
    return result

def seed_mock_expenses(database_path=None) -> list[Expense]:
    """Insert the sample expenses once and return the seeded records.

    Ajay and Giri are deliberately separate people; the seed data also covers
    every configured person and category.
    """
    logger.info("Seeding mock expenses into database")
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
                logger.debug(f"Inserted mock expense: {data['title']} (ID: {expense_id})")
            else:
                logger.debug(f"Mock expense already exists: {data['title']}")
            seeded.append(_expense_from_row(row))
        connection.commit()
    logger.info(f"Mock expenses seeding completed. Total seeded: {len(seeded)}")
    return seeded
