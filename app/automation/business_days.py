"""Business-day and public-holiday logic for target countries.

Countries are keyed by the lowercase codes stored in leads.country.
UK = England & Wales bank holidays (Scotland/NI differ). One-off
holidays (e.g. royal events) are not included.
"""
from datetime import date, timedelta
from functools import lru_cache


def easter_sunday(year: int) -> date:
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def _first_weekday(year, month, weekday):
    d = date(year, month, 1)
    return d + timedelta(days=(weekday - d.weekday()) % 7)


def _last_weekday(year, month, weekday):
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    d = nxt - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


@lru_cache(maxsize=None)
def _slovenia(year: int) -> frozenset:
    easter = easter_sunday(year)
    return frozenset({
        date(year, 1, 1),    # New Year
        date(year, 1, 2),    # New Year (2nd day)
        date(year, 2, 8),    # Prešeren Day
        easter,
        easter + timedelta(days=1),    # Easter Monday
        date(year, 4, 27),   # Day of Uprising Against Occupation
        date(year, 5, 1),    # Labour Day
        date(year, 5, 2),
        easter + timedelta(days=49),   # Pentecost
        date(year, 6, 25),   # Statehood Day
        date(year, 8, 15),   # Assumption
        date(year, 10, 31),  # Reformation Day
        date(year, 11, 1),   # All Saints
        date(year, 12, 25),  # Christmas
        date(year, 12, 26),  # Independence and Unity Day
    })


@lru_cache(maxsize=None)
def _uk(year: int) -> frozenset:
    easter = easter_sunday(year)
    taken = set()

    # Fixed-date holidays substitute to the next free weekday.
    for d in (date(year, 1, 1), date(year, 12, 25), date(year, 12, 26)):
        while d.weekday() >= 5 or d in taken:
            d += timedelta(days=1)
        taken.add(d)

    taken |= {
        easter - timedelta(days=2),    # Good Friday
        easter + timedelta(days=1),    # Easter Monday
        _first_weekday(year, 5, 0),    # Early May bank holiday
        _last_weekday(year, 5, 0),     # Spring bank holiday
        _last_weekday(year, 8, 0),     # Summer bank holiday
    }
    return frozenset(taken)


HOLIDAY_PROVIDERS = {"slo": _slovenia, "uk": _uk}


def is_holiday(d: date, country: str | None) -> bool:
    provider = HOLIDAY_PROVIDERS.get((country or "").lower())
    return provider is not None and d in provider(d.year)


def is_business_day(d: date, country: str | None) -> bool:
    return d.weekday() < 5 and not is_holiday(d, country)


def next_business_day(d: date, country: str | None) -> date:
    """Return d if it's a business day, otherwise the next one.
    Unknown/missing country falls back to weekends-only."""
    while not is_business_day(d, country):
        d += timedelta(days=1)
    return d