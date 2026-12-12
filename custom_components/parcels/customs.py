"""A parcel customs hold: what's due, by when, and where to pay.

The carrier's own notice gives what's due (see :mod:`.parsers.customs`).
Without a day to pay by, CTT's is typical: 20 days from its notice, as CTT
counts them from the parcel's arrival in Portugal and may send the notice
when it leaves its origin (CTT-C4
https://www.ctt.pt/ajuda/empresas/importacoes-e-desalfandegamento/prazo-de-desalfandegamento/prazo-para-desalfandegar-a-minha-encomenda,
read in December 2026). The other carriers document no time. CTT sends a
reminder 2 days before its deadline; Parcels does the same (see
:mod:`.deadlines`).

Since 1 July 2026 the EU levies a flat €3 duty per item on parcels up to
€150 from outside the EU, and since 1 November 2026 a €2 handling fee per
item (Council Regulation (EU) 2026/382; Regulation (EU) 2026/2108 and
Delegated Regulation (EU) 2026/2152): more parcels are held until paid.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Final

from .const import ParcelStatus
from .models import ParcelState, local_date

# CTT's days to clear a parcel (CTT-C4).
CTT_DAYS: Final = 20
_CTT: Final = frozenset({"ctt", "ctt_expresso"})


@dataclass(frozen=True, slots=True)
class PayBy:
    """The last day to pay; ``typical`` when the notice didn't give it."""

    day: date
    typical: bool = False


def asks_payment(state: ParcelState) -> bool:
    """Return True while customs hold a parcel until something is paid."""
    return (
        state.status is ParcelStatus.EXCEPTION
        and state.customs is not None
        and state.customs.payment
    )


def pay_by(state: ParcelState) -> PayBy | None:
    """Return the last day to pay customs, or None when not known."""
    if not asks_payment(state):
        return None
    assert state.customs is not None
    if state.customs.pay_by is not None:
        return PayBy(state.customs.pay_by)
    if state.carrier in _CTT and state.status_time is not None:
        return PayBy(
            local_date(state.status_time) + timedelta(days=CTT_DAYS), typical=True
        )
    return None
