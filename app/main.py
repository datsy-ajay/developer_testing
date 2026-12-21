from pathlib import Path

from flask import Flask, jsonify, send_from_directory

from app.database.connection import initialize_database
from app.routes.expense_routes import expense_bp


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE_PATH=str(Path(__file__).resolve().parent.parent / "expenses.db"),
    )
    if test_config:
        app.config.update(test_config)

    initialize_database(app.config["DATABASE_PATH"])
    app.register_blueprint(expense_bp)

    frontend_dir = Path(__file__).resolve().parent.parent / "frontend"

    @app.get("/")
    def frontend_index():
        return send_from_directory(frontend_dir, "index.html")

    @app.get("/frontend/<path:filename>")
    def frontend_asset(filename: str):
        return send_from_directory(frontend_dir, filename)

    @app.get("/health")
    def health_check():
        return jsonify({"message": "Expense Tracker API is running"})

    return app


app = create_app()
