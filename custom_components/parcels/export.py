"""The parcels as rows, for the page's Export and the action ``parcels.export``.

One row per parcel the viewer may see, the same parcels the page's search
covers: every one Parcels keeps, archived ones and those marked Not mine
included, until they're purged. Never a PIN or pickup code, a link to an
e-mail, a payment link or the local AI's notes. A CSV for spreadsheets and
a JSON with the exact values (research-070-ai-stats-export.md, E).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import Any, Final

from .const import ParcelStatus
from .dedup import ordered_at, shipped_at
from .models import Parcel, local_date, plain_number, shown_items
from .summary import carrier_label
from .views import Viewer

# The columns, in order: the JSON's keys and the CSV's header.
FIELDS: Final = (
    "id",
    "shop",
    "carrier",
    "tracking_numbers",
    "order_numbers",
    "status",
    "ordered",
    "shipped",
    "expected_start",
    "expected_end",
    "delivered",
    "items",
    "private",
    "archived",
    "not_mine",
)
SEPARATORS: Final = (",", ";")
# How a CSV cell joins a list: numbers by spaces, items by a bar.
_JOINS: Final = {"tracking_numbers": " ", "order_numbers": " ", "items": " | "}
# What makes a spreadsheet read a cell as a formula, or hide what follows,
# with their full-width and small forms and the minus sign (OWASP, CSV
# Injection).
_FORMULA_STARTS: Final = frozenset("=+-@\t\r\n\uff1d\uff0b\uff0d\uff20\ufe66\u2212")
BOM: Final = "\ufeff"


@dataclass(frozen=True, slots=True)
class ExportFilter:
    """Which parcels an export holds.

    ``start`` and ``end`` bound the parcel's day (see :func:`parcel_day`);
    ``statuses`` are canonical statuses; without ``archived``, archived
    parcels are left out.
    """

    start: date | None = None
    end: date | None = None
    statuses: frozenset[ParcelStatus] = frozenset()
    archived: bool = True

    def matches(self, parcel: Parcel) -> bool:
        """Return True when the parcel belongs in the export."""
        if not self.archived and parcel.archived is not None:
            return False
        if self.statuses and parcel.state.status not in self.statuses:
            return False
        if self.start is None and self.end is None:
            return True
        day = parcel_day(parcel)
        return (self.start is None or day >= self.start) and (
            self.end is None or day <= self.end
        )


def parcel_day(parcel: Parcel) -> date:
    """Return the day a parcel counts for, as the week places it.

    Its delivery's day; else the first day it's expected; else the day of
    its latest news; else the day Parcels made it.
    """
    state = parcel.state
    if state.delivered_at is not None and not state.delivered_undated:
        return local_date(state.delivered_at)
    if state.eta is not None:
        return state.eta.start
    if state.status_time is not None and not state.status_undated:
        return local_date(state.status_time)
    return local_date(parcel.created)


def tracking_numbers(parcel: Parcel) -> list[str]:
    """Return a parcel's tracking numbers: its own first, then its e-mails'.

    A parcel merged from several packages has each one's.
    """
    numbers: list[str] = []
    seen: set[str] = set()
    first = parcel.state.tracking_number
    others = (origin.tracking_number for origin in parcel.origins.values())
    for number in (first, *others):
        if number and (key := plain_number(number)) not in seen:
            seen.add(key)
            numbers.append(number)
    return numbers


def _day(value: Any) -> str | None:
    return local_date(value).isoformat() if value is not None else None


def parcel_row(parcel: Parcel) -> dict[str, Any]:
    """Return a parcel as an export's row, with the exact values."""
    state = parcel.state
    eta = state.eta
    shop = " ".join((state.merchant or "").split()) or None
    return {
        "id": parcel.id,
        "shop": shop,
        "carrier": carrier_label(state),
        "tracking_numbers": tracking_numbers(parcel),
        "order_numbers": list(state.order_numbers),
        "status": state.status.value,
        "ordered": _day(ordered_at(parcel)),
        "shipped": _day(shipped_at(parcel)),
        "expected_start": eta.start.isoformat() if eta else None,
        "expected_end": eta.end.isoformat() if eta else None,
        "delivered": (
            _day(state.delivered_at) if not state.delivered_undated else None
        ),
        "items": shown_items(parcel),
        "private": parcel.private,
        "archived": parcel.archived is not None,
        "not_mine": parcel.not_mine,
    }


def export_rows(
    parcels: Iterable[Parcel], viewer: Viewer, chosen: ExportFilter
) -> list[dict[str, Any]]:
    """Return the rows of the parcels the viewer may see, newest day first.

    Someone else's private parcels are left out: they aren't counted, as
    the export has no row to count them in.
    """
    found = [
        parcel
        for parcel in parcels
        if viewer.can_see(parcel) and chosen.matches(parcel)
    ]
    found.sort(key=lambda parcel: (parcel_day(parcel), parcel.created, parcel.id))
    found.reverse()
    return [parcel_row(parcel) for parcel in found]


def _cell(value: Any, join: str = " ") -> str:
    """Return a value as a CSV cell's text, safe for spreadsheets."""
    if value is None:
        text = ""
    elif isinstance(value, bool):
        text = "true" if value else "false"
    elif isinstance(value, list):
        text = join.join(" ".join(str(item).split()) for item in value)
    else:
        text = str(value)
    if text and text[0] in _FORMULA_STARTS:
        text = "'" + text
    return '"' + text.replace('"', '""') + '"'


def to_csv(rows: Iterable[dict[str, Any]], separator: str, *, bom: bool) -> str:
    """Return rows as CSV (RFC 4180): every cell quoted, CRLF line ends.

    A cell that starts as a formula would, or with a tab or a line break,
    gets a leading apostrophe; ``bom`` puts the byte order mark that Excel
    needs to read UTF-8 first.
    """
    lines = [separator.join(_cell(name) for name in FIELDS)]
    lines.extend(
        separator.join(_cell(row[name], _JOINS.get(name, " ")) for name in FIELDS)
        for row in rows
    )
    return (BOM if bom else "") + "\r\n".join(lines) + "\r\n"
