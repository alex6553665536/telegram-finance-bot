import re
from datetime import datetime, timedelta, date

def parse_date(d: str) -> date:
    parts = d.split(".")
    day = int(parts[0])
    month = int(parts[1])
    year = int(parts[2]) if len(parts) == 3 else datetime.now().year
    return date(year, month, day)


def parse_balance_period(text: str):
    text = text.lower()
    today = datetime.now().date()

    m = re.search(
        r"с\s*(\d{1,2}\.\d{1,2}(?:\.\d{4})?)\s*по\s*(\d{1,2}\.\d{1,2}(?:\.\d{4})?)",
        text
    )
    if m:
        return parse_date(m.group(1)), parse_date(m.group(2))

    if "сегодня" in text:
        return today, today

    if "вчера" in text:
        y = today - timedelta(days=1)
        return y, y

    m = re.search(r"(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?", text)
    if m:
        day, month, year = m.groups()
        year = int(year) if year else today.year
        d = date(year, int(month), int(day))
        return d, d

    return today, today
