from datetime import date, timedelta
from typing import List, Tuple
from app.models import Contact

def next_birthday_date(bday: date, from_date: date) -> date:
    if bday is None:
        return None
    year = from_date.year
    try:
        candidate = date(year, bday.month, bday.day)
    except ValueError:
        candidate = date(year, 2, 28)
    if candidate < from_date:
        year += 1
        try:
            candidate = date(year, bday.month, bday.day)
        except ValueError:
            candidate = date(year, 2, 28)
    return candidate

def contacts_within_days(contacts: List[Contact], days: int, from_date: date = None) -> List[Tuple[Contact, date]]:
    if from_date is None:
        from_date = date.today()
    end_date = from_date + timedelta(days=days)
    results = []
    for c in contacts:
        if not c.birthday:
            continue
        nb = next_birthday_date(c.birthday, from_date)
        if nb and from_date <= nb <= end_date:
            results.append((c, nb))
    results.sort(key=lambda x: x[1])
    return results
