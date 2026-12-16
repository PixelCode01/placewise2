"""Small helpers for checking request values. Each returns (value, error)."""
import math


def parse_number(value, field, kind=float, low=None, high=None):
    if value is None or value == '':
        return None, None
    if isinstance(value, bool):
        return None, f'{field} must be a number'
    try:
        number = kind(value)
    except (TypeError, ValueError):
        return None, f'{field} must be a {"whole number" if kind is int else "number"}'
    if not math.isfinite(number):  # float("nan") passes every range check
        return None, f'{field} must be a number'
    if kind is int and isinstance(value, float) and not value.is_integer():
        return None, f'{field} must be a whole number'
    if (low is not None and number < low) or (high is not None and number > high):
        return None, f'{field} must be between {low} and {high}'
    return (round(number, 2) if kind is float else number), None


def parse_text(value, field, max_length=500, required=False):
    if value is None:
        return (None, f'{field} is required') if required else (None, None)
    if not isinstance(value, str):
        return None, f'{field} must be text'
    value = value.strip()
    if required and not value:
        return None, f'{field} is required'
    if len(value) > max_length:
        return None, f'{field} is too long (max {max_length} characters)'
    return value or None, None
