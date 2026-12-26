"""NYSE scheduled 13:00 early closes. After-hours bars fill the afternoon slots on these days, so a
count of bars does not detect them."""
import datetime as dt


def is_half_day(day: int) -> bool:
    """day: YYYYMMDD. Day after Thanksgiving; 24 December and 3 July when they fall Monday to Thursday."""
    d = dt.date(day // 10000, day // 100 % 100, day % 100)
    if (d.month, d.day) in ((12, 24), (7, 3)):
        return d.weekday() <= 3
    if d.month == 11 and d.weekday() == 4:
        return 23 <= d.day <= 29
    return False
