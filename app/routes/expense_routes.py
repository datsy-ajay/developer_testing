import logging
from flask import Blueprint, current_app, jsonify, request
from app.services import expense_service
from app.utils.validators import ValidationError, validate_date_range, validate_expense_payload

expense_bp = Blueprint("expenses", __name__, url_prefix="/expenses")
logger = logging.getLogger(__name__)

def _database_path(): return current_app.config.get("DATABASE_PATH")

@expense_bp.after_request
def print_response(response):
    body = "<streamed>" if response.direct_passthrough else response.get_data(as_text=True).strip()
    logger.info(
        "Response received: %s %s -> %s %s",
        request.method,
        request.path,
        response.status_code,
        body,
    )
    return response

@expense_bp.errorhandler(ValidationError)
def handle_validation_error(error):
    logger.warning("Expense request validation failed: %s", error)
    return jsonify({"error": str(error)}), 400

def _parse_id(value):
    try: result = int(value)
    except ValueError as exc: raise ValidationError("Expense ID must be an integer") from exc
    if result <= 0: raise ValidationError("Expense ID must be a positive integer")
    return result

@expense_bp.post("")
def add_expense():
    expense = expense_service.create_expense(validate_expense_payload(request.get_json(silent=True)), _database_path())
    logger.info("Created expense id=%s", expense.id)
    return jsonify(expense.to_dict()), 201

@expense_bp.get("")
def get_expenses():
    args = request.args
    validate_date_range(args.get("start_date"), args.get("end_date"))
    expenses = expense_service.list_expenses(args.get("title"), args.get("category"), args.get("start_date"), args.get("end_date"), args.get("person"), _database_path())
    logger.info("Listed expenses count=%s", len(expenses))
    return jsonify([expense.to_dict() for expense in expenses])

@expense_bp.get("/<expense_id>")
def get_expense(expense_id):
    parsed_id = _parse_id(expense_id)
    expense = expense_service.get_expense(parsed_id, _database_path())
    if expense is None:
        logger.warning("Expense not found id=%s", parsed_id)
        return jsonify({"error": "Expense not found"}), 404
    logger.info("Retrieved expense id=%s", parsed_id)
    return jsonify(expense.to_dict()), 200

@expense_bp.put("/<expense_id>")
@expense_bp.patch("/<expense_id>")
def update_expense(expense_id):
    parsed_id = _parse_id(expense_id)
    expense = expense_service.update_expense(parsed_id, validate_expense_payload(request.get_json(silent=True), partial=True), _database_path())
    if expense is None:
        logger.warning("Cannot update missing expense id=%s", parsed_id)
        return jsonify({"error": "Expense not found"}), 404
    logger.info("Updated expense id=%s", parsed_id)
    return jsonify(expense.to_dict()), 200

@expense_bp.delete("/<expense_id>")
def delete_expense(expense_id):
    parsed_id = _parse_id(expense_id)
    deleted = expense_service.delete_expense(parsed_id, _database_path())
    if not deleted:
        logger.warning("Cannot delete missing expense id=%s", parsed_id)
        return jsonify({"error": "Expense not found"}), 404
    logger.info("Deleted expense id=%s", parsed_id)
    return "", 204

@expense_bp.get("/summary/total")
def get_total():
    total = expense_service.total_expenses(database_path=_database_path())
    logger.info("Calculated expense total=%s", total)
    return jsonify({"total": total})

@expense_bp.get("/summary/persons")
def get_person_summary():
    args = request.args
    validate_date_range(args.get("start_date"), args.get("end_date"))
    summary = expense_service.person_summary(args.get("start_date"), args.get("end_date"), _database_path())
    logger.info("Calculated person summary groups=%s", len(summary))
    return jsonify(summary)

@expense_bp.get("/summary/categories")
def get_category_summary():
    args = request.args
    validate_date_range(args.get("start_date"), args.get("end_date"))
    summary = expense_service.category_summary(args.get("start_date"), args.get("end_date"), args.get("person"), _database_path())
    logger.info("Calculated category summary groups=%s", len(summary))
    return jsonify(summary)
