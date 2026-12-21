from datetime import date as date_type
from typing import Any


class ValidationError(ValueError):
    pass

_REQUIRED_FIELDS = ("title", "amount", "category", "date")
_ALLOWED_FIELDS = set(_REQUIRED_FIELDS) | {"description", "person"}


def _validate_date(value: Any, field_name: str = "date") -> None:
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a valid date in YYYY-MM-DD format")
    try:
        date_type.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a valid date in YYYY-MM-DD format") from exc


def validate_expense_payload(payload: Any, partial: bool = False) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object")
    if not partial:
        missing = [field for field in _REQUIRED_FIELDS if field not in payload]
        if missing:
            raise ValidationError(f"Missing required field(s): {', '.join(missing)}")
    elif not payload:
        raise ValidationError("At least one field is required")
    unknown = set(payload) - _ALLOWED_FIELDS
    if unknown:
        raise ValidationError(f"Unknown field(s): {', '.join(sorted(unknown))}")
    result = dict(payload)
    for field in ("title", "category", "person"):
        if field in result and not isinstance(result[field], str):
            raise ValidationError(f"{field} must be a string")
    if "amount" in result:
        try:
            result["amount"] = float(result["amount"])
        except (TypeError, ValueError) as exc:
            raise ValidationError("amount must be a positive number") from exc
        if result["amount"] <= 0:
            raise ValidationError("amount must be a positive number")
    if "date" in result:
        _validate_date(result["date"])
    if "description" in result and not isinstance(result["description"], str):
        raise ValidationError("description must be a string")
    return result


def validate_date_range(start_date: str | None, end_date: str | None) -> None:
    if start_date:
        _validate_date(start_date, "start_date")
    if end_date:
        _validate_date(end_date, "end_date")
    if start_date and end_date and start_date > end_date:
        raise ValidationError("start_date must be earlier than or equal to end_date")
