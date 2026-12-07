"""Parcels that a shop shipped without a tracking number.

Some shops send no tracking number in their e-mails: it's only on their
order page, behind the user's sign-in. Such a parcel keeps the link to that
page from the shop's e-mail (``Origin.order_link``, see
``parsers/order_link.py``), and its owners are reminded once to add the
number (see ``reminders.py``). Parcels never opens the link.

A parcel awaits a number while all of these hold:

- it isn't put away, and a shop's e-mail said it shipped or is on its way,
  which it still is;
- it has no tracking number and no Amazon shipment, from any source;
- no carrier's e-mail, 17TRACK or the Parcel app follows it, nor an Amazon
  or Vinted e-mail;
- it isn't an Amazon order: the Parcel app's order tracking follows those.

Once it stops awaiting one, its link goes.
"""

from __future__ import annotations

from .const import MailKind, ParcelStatus
from .models import Origin, Parcel, ParcelsData, Source, Suggestion
from .parsers.amazon import ORDER_NUMBER_RE
from .parsers.order_link import is_https_link
from .parsers.senders import is_shop_domain, lookup

AWAITING_STATUSES = frozenset({ParcelStatus.SHIPPED, ParcelStatus.IN_TRANSIT})
# The readings of an e-mail under review that may keep its order page's link:
# those of a parcel on its way, and none yet (the local AI may read it).
_REVIEW_KINDS = frozenset(
    {MailKind.SHIPPED, MailKind.IN_TRANSIT, MailKind.DELAYED, MailKind.UNKNOWN}
)
_MAIL = frozenset({Source.PARSER, Source.AI})
_TRACKERS = frozenset({Source.SEVENTEENTRACK, Source.PARCELAPP})


def shop_mail(origin: Origin) -> bool:
    """Return True for an origin from a shop's e-mail."""
    return origin.source in _MAIL and is_shop_domain(origin.label)


def _tracked(origin: Origin) -> bool:
    """Return True for an origin that follows the parcel some other way.

    A tracker, any number (also one typed by hand), and the e-mails of
    carriers, Amazon and Vinted. A carrier's name in a shop's e-mail isn't.
    """
    if (
        origin.source in _TRACKERS
        or origin.tracking_number
        or origin.amazon_shipment_id
    ):
        return True
    if origin.source not in _MAIL:
        return False
    info = lookup(origin.label)
    return info is not None and (info.kind == "carrier" or info.carrier is not None)


def _amazon_order(parcel: Parcel) -> bool:
    """Return True for a parcel of an Amazon order."""
    return any(
        ORDER_NUMBER_RE.fullmatch(number.strip())
        for origin in parcel.origins.values()
        for number in origin.order_numbers
    )


def reminder_anchor(parcel: Parcel) -> Origin | None:
    """Return the first shop's e-mail that said the parcel is on its way.

    Its time is the e-mail's date, which the reminder counts from; its ID
    keeps the reminder once sent, also when the parcel joins another.
    """
    best: tuple[tuple[object, str], Origin] | None = None
    for event in parcel.events:
        if event.status not in AWAITING_STATUSES or not event.origin:
            continue
        origin = parcel.origins.get(event.origin)
        if origin is None or not shop_mail(origin):
            continue
        key = (event.time, origin.id)
        if best is None or key < best[0]:
            best = (key, origin)
    return best[1] if best is not None else None


def awaiting_number(parcel: Parcel) -> bool:
    """Return True for a parcel that a shop shipped without a tracking number."""
    if parcel.archived is not None:
        return False
    state = parcel.state
    if (
        state.status not in AWAITING_STATUSES
        or state.tracking_number
        or state.amazon_shipment_ids
    ):
        return False
    if _amazon_order(parcel) or any(map(_tracked, parcel.origins.values())):
        return False
    return reminder_anchor(parcel) is not None


def parcel_order_link(parcel: Parcel) -> str | None:
    """Return the link to the shop's order page, from its latest e-mail.

    Only a plain https link, also from stored data edited by hand.
    """
    linked = [
        origin
        for origin in parcel.origins.values()
        if origin.order_link and is_https_link(origin.order_link)
    ]
    if not linked:
        return None
    return max(linked, key=lambda origin: (origin.time, origin.id)).order_link


def review_keeps_link(suggestion: Suggestion | None) -> bool:
    """Return True when an e-mail under review may keep its order page's link.

    Only while its reading says, or may still say, that the order is on its
    way without a tracking number.
    """
    if suggestion is None:
        return True
    return (
        suggestion.kind in _REVIEW_KINDS
        and not suggestion.tracking_numbers
        and not suggestion.amazon_shipment_id
    )


def clear_order_links(data: ParcelsData) -> bool:
    """Drop the order links of parcels that no longer await a number.

    Returns True when one went.
    """
    changed = False
    for parcel in data.parcels.values():
        linked = [origin for origin in parcel.origins.values() if origin.order_link]
        if linked and not awaiting_number(parcel):
            for origin in linked:
                origin.order_link = None
            changed = True
    return changed
