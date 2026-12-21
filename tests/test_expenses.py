import pytest

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "DATABASE_PATH": str(tmp_path / "expenses.db")})
    with app.test_client() as test_client:
        yield test_client


def expense_payload(title="Lunch", amount=12.5, category="Food", date="2026-01-15"):
    return {
        "title": title,
        "amount": amount,
        "category": category,
        "date": date,
        "description": "Work meal",
    }


def test_create_and_retrieve_expense(client):
    response = client.post("/expenses", json=expense_payload())
    assert response.status_code == 201
    created = response.get_json()
    assert created["title"] == "Lunch"
    assert created["id"] == 1

    response = client.get("/expenses/1")
    assert response.status_code == 200
    assert response.get_json()["amount"] == 12.5


def test_update_and_delete_expense(client):
    client.post("/expenses", json=expense_payload())
    response = client.patch("/expenses/1", json={"amount": 15, "category": "Travel", "person": "Giri"})
    assert response.status_code == 200
    updated = response.get_json()
    assert updated["category"] == "Travel"
    assert updated["person"] == "Giri"

    assert client.delete("/expenses/1").status_code == 204
    assert client.get("/expenses/1").status_code == 404


def test_filters_and_summaries(client):
    client.post("/expenses", json=expense_payload())
    client.post("/expenses", json=expense_payload("Train", 20, "Travel", "2026-02-01"))
    assert len(client.get("/expenses?category=Food").get_json()) == 1
    assert len(client.get("/expenses?title=rain").get_json()) == 1
    assert len(client.get("/expenses?start_date=2026-02-01&end_date=2026-02-28").get_json()) == 1
    assert client.get("/expenses/summary/total").get_json() == {"total": 32.5}
    categories = client.get("/expenses/summary/categories").get_json()
    assert {item["category"] for item in categories} == {"Food", "Travel"}


def test_validation_and_missing_id(client):
    response = client.post("/expenses", json={"title": "Missing amount"})
    assert response.status_code == 400
    assert client.get("/expenses/not-an-id").status_code == 400
    assert client.get("/expenses/999").status_code == 404
    assert client.post("/expenses", json=expense_payload(amount=-1)).status_code == 400


def test_expense_routes_log_operations(client, caplog):
    with caplog.at_level("INFO", logger="app.routes.expense_routes"):
        response = client.post("/expenses", json=expense_payload())
        assert response.status_code == 201
        assert client.get("/expenses/1").status_code == 200

    messages = [record.getMessage() for record in caplog.records]
    assert "Created expense id=1" in messages
    assert "Retrieved expense id=1" in messages
