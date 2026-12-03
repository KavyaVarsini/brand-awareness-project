import re
from datetime import datetime, timezone

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def sanitize_text(value, max_length: int = 1000) -> str | None:
    """Trim whitespace and enforce max string length."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return text[:max_length]


def sanitize_csv_cell(value) -> str:
    """Neutralize spreadsheet formula injection characters (=, +, -, @, tab, CR)."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def validate_email(email: str) -> bool:
    if not email or not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def parse_iso_date(date_str: str | None, end_of_day: bool = False) -> datetime | None:
    """Parse YYYY-MM-DD or ISO datetime string to timezone-aware UTC datetime."""
    if not date_str:
        return None
    raw = date_str.strip()
    try:
        if len(raw) == 10:
            dt = datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            if end_of_day:
                dt = dt.replace(hour=23, minute=59, second=59, microsecond=999999)
            return dt
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None
