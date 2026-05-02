from decimal import Decimal, InvalidOperation
from datetime import datetime, date
from typing import Union
import re


def format_currency(value: Union[Decimal, float, int, str]) -> str:
    try:
        if value is None:
            return "¥0.00"
        if isinstance(value, str):
            value = Decimal(value)
        elif isinstance(value, (float, int)):
            value = Decimal(str(value))
        return f"¥{value:,.2f}"
    except (InvalidOperation, ValueError):
        return "¥0.00"


def format_datetime(dt: Union[datetime, str, None]) -> str:
    if dt is None:
        return ""
    if isinstance(dt, str):
        try:
            dt = datetime.strptime(dt, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return dt
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_date(d: Union[date, str, None]) -> str:
    if d is None:
        return ""
    if isinstance(d, str):
        try:
            d = datetime.strptime(d, "%Y-%m-%d").date()
        except ValueError:
            return d
    return d.strftime("%Y-%m-%d")


def generate_barcode(prefix: str = "69") -> str:
    import random
    random_part = ''.join([str(random.randint(0, 9)) for _ in range(10)])
    return prefix + random_part


def validate_phone(phone: str) -> bool:
    if not phone:
        return False
    pattern = r'^1[3-9]\d{9}$'
    return bool(re.match(pattern, phone))


def validate_email(email: str) -> bool:
    if not email:
        return False
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def safe_decimal(value: Union[Decimal, float, int, str, None], 
                 default: Decimal = Decimal('0.00')) -> Decimal:
    if value is None:
        return default
    try:
        if isinstance(value, Decimal):
            return value
        if isinstance(value, (float, int)):
            return Decimal(str(value))
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return default
            return Decimal(value)
        return default
    except (InvalidOperation, ValueError):
        return default
