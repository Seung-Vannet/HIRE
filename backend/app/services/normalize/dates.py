"""Date parsing, duration calculation, and overlapping interval merging."""

from datetime import datetime, timezone
import re
from typing import List, Optional, Tuple
from dateutil import parser as date_parser
from backend.app.core.logging import logger


def parse_date_to_year_month(
    date_str: Optional[str],
    is_end: bool = False,
) -> Optional[Tuple[int, int]]:
    """Parses various date string formats into (year, month).
    
    If 'present', 'current', or 'now', returns (current_year, current_month).
    """
    if not date_str:
        return None

    cleaned = date_str.strip().lower()
    now = datetime.now(timezone.utc)

    if cleaned in ["present", "current", "now", "today"]:
        return now.year, now.month

    # Check for simple YYYY
    m_year = re.match(r"^(\d{4})$", cleaned)
    if m_year:
        year = int(m_year.group(1))
        # If it's an end year without month, assume end of year (Dec); if start, assume Jan
        month = 12 if is_end else 1
        return year, month

    # Check for YYYY-MM or YYYY/MM
    m_ym = re.match(r"^(\d{4})[-\/\.](0?[1-9]|1[0-2])$", cleaned)
    if m_ym:
        return int(m_ym.group(1)), int(m_ym.group(2))

    # General dateutil parse
    try:
        dt = date_parser.parse(cleaned, fuzzy=True, default=datetime(now.year, 1, 1))
        return dt.year, dt.month
    except Exception:
        # Fallback regex search for 4-digit year
        found_years = re.findall(r"\b(19\d{2}|20\d{2})\b", cleaned)
        if found_years:
            year = int(found_years[0])
            month = 12 if is_end else 1
            return year, month

    return None


def calculate_months_between(
    start: Optional[Tuple[int, int]],
    end: Optional[Tuple[int, int]],
) -> int:
    """Calculates months between two (year, month) points inclusive."""
    if not start or not end:
        return 0
    start_y, start_m = start
    end_y, end_m = end

    if (end_y < start_y) or (end_y == start_y and end_m < start_m):
        return 0

    return (end_y - start_y) * 12 + (end_m - start_m) + 1


def merge_overlapping_intervals(
    intervals: List[Tuple[Tuple[int, int], Tuple[int, int]]],
) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    """Merges overlapping or contiguous (start, end) year-month intervals."""
    if not intervals:
        return []

    # Filter invalid and convert to month indices relative to year 0
    # month_index = year * 12 + month
    converted = []
    for (sy, sm), (ey, em) in intervals:
        s_idx = sy * 12 + sm
        e_idx = ey * 12 + em
        if e_idx >= s_idx:
            converted.append((s_idx, e_idx))

    if not converted:
        return []

    # Sort by start index
    converted.sort(key=lambda x: x[0])

    merged = [converted[0]]
    for current_start, current_end in converted[1:]:
        last_start, last_end = merged[-1]
        # Overlapping or contiguous (difference <= 1 month)
        if current_start <= last_end + 1:
            merged[-1] = (last_start, max(last_end, current_end))
        else:
            merged.append((current_start, current_end))

    # Convert back to (year, month) intervals
    result = []
    for s_idx, e_idx in merged:
        sy, sm = divmod(s_idx, 12)
        if sm == 0:
            sy -= 1
            sm = 12
        ey, em = divmod(e_idx, 12)
        if em == 0:
            ey -= 1
            em = 12
        result.append(((sy, sm), (ey, em)))

    return result


def compute_total_merged_months(
    intervals: List[Tuple[Tuple[int, int], Tuple[int, int]]],
) -> int:
    """Calculates non-overlapping total months from intervals."""
    merged = merge_overlapping_intervals(intervals)
    total = 0
    for start, end in merged:
        total += calculate_months_between(start, end)
    return total
