import logging
from flask import Blueprint, current_app, jsonify, request
from app.services import expense_service
from app.utils.validators import ValidationError, validate_date_range, validate_expense_payload

expense_bp = Blueprint("expenses", __name__, url_prefix="/expenses")
logger = logging.getLogger(__name__)

def _database_path(): return current_app.config.get("DATABASE_PATH")

@expense_bp.errorhandler(ValidationError)
def handle_validation_error(error): return jsonify({"error": str(error)}), 400

def _parse_id(value):
    try: result = int(value)
    except ValueError as exc: raise ValidationError("Expense ID must be an integer") from exc
    if result <= 0: raise ValidationError("Expense ID must be a positive integer")
    return result

@expense_bp.post("")
def add_expense():
    expense = expense_service.create_expense(validate_expense_payload(request.get_json(silent=True)), _database_path())
    return jsonify(expense.to_dict()), 201

@expense_bp.get("")
def get_expenses():
    args = request.args
    validate_date_range(args.get("start_date"), args.get("end_date"))
    expenses = expense_service.list_expenses(args.get("title"), args.get("category"), args.get("start_date"), args.get("end_date"), args.get("person"), _database_path())
    return jsonify([expense.to_dict() for expense in expenses])

@expense_bp.get("/<expense_id>")
def get_expense(expense_id):
    expense = expense_service.get_expense(_parse_id(expense_id), _database_path())
    return (jsonify(expense.to_dict()), 200) if expense else (jsonify({"error": "Expense not found"}), 404)

@expense_bp.put("/<expense_id>")
@expense_bp.patch("/<expense_id>")
def update_expense(expense_id):
    expense = expense_service.update_expense(_parse_id(expense_id), validate_expense_payload(request.get_json(silent=True), partial=True), _database_path())
    return (jsonify(expense.to_dict()), 200) if expense else (jsonify({"error": "Expense not found"}), 404)

@expense_bp.delete("/<expense_id>")
def delete_expense(expense_id):
    return ("", 204) if expense_service.delete_expense(_parse_id(expense_id), _database_path()) else (jsonify({"error": "Expense not found"}), 404)

@expense_bp.get("/summary/total")
def get_total(): return jsonify({"total": expense_service.total_expenses(database_path=_database_path())})

@expense_bp.get("/summary/persons")
def get_person_summary():
    args = request.args
    validate_date_range(args.get("start_date"), args.get("end_date"))
    return jsonify(expense_service.person_summary(args.get("start_date"), args.get("end_date"), _database_path()))
@expense_bp.get("/summary/categories")
def get_category_summary():
    args = request.args
    validate_date_range(args.get("start_date"), args.get("end_date"))
    return jsonify(expense_service.category_summary(args.get("start_date"), args.get("end_date"), args.get("person"), _database_path()))
