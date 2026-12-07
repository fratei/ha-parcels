"""Tests for parcels that a shop shipped without a tracking number."""

from __future__ import annotations

from typing import Any

import pytest

from custom_components.parcels.awaiting import (
    awaiting_number,
    clear_order_links,
    parcel_order_link,
    reminder_anchor,
)
from custom_components.parcels.const import MailKind
from custom_components.parcels.dedup import (
    Contribution,
    apply_contribution,
    archive_parcel,
    mark_delivered,
    update_parcel,
)
from custom_components.parcels.models import Origin, Parcel, ParcelsData, Source

from .factories import at, contribution

SHOP = "loja-exemplo.example"
ORDER = "PE000001"
ORDER_PAGE = "https://www.loja-exemplo.example/conta/pedido/PE000001"
NUMBER = "RR123456785PT"


def _shop(
    origin_id: str = "msg:s1#0", *, link: str | None = ORDER_PAGE, **kwargs: Any
) -> Contribution:
    """Build a shop's e-mail about a package on its way, without a number."""
    kwargs.setdefault("merchant", "Loja Exemplo")
    kwargs.setdefault("orders", [ORDER])
    kwargs.setdefault("label", SHOP)
    built = contribution(origin_id, **kwargs)
    built.origin.order_link = link
    return built


def _parcel(data: ParcelsData, *contributions: Contribution) -> Parcel:
    """Apply contributions in turn and return the last one's parcel."""
    parcel_id = None
    for item in contributions:
        parcel_id = apply_contribution(data, item, item.origin.time).parcel_id
    assert parcel_id is not None
    return data.parcels[parcel_id]


@pytest.mark.parametrize("kind", [MailKind.SHIPPED, MailKind.IN_TRANSIT])
def test_shop_parcel_awaits_number(kind: MailKind) -> None:
    """A shop's package on its way without a number awaits one."""
    parcel = _parcel(ParcelsData(), _shop(kind=kind, carrier="ctt"))
    assert awaiting_number(parcel)
    anchor = reminder_anchor(parcel)
    assert anchor is not None
    assert anchor.id == "msg:s1#0"
    assert parcel_order_link(parcel) == ORDER_PAGE


@pytest.mark.parametrize(
    "others",
    [
        [_shop(kind=MailKind.ORDER)],
        [_shop(), _shop("msg:s2#0", time=at(days=1), kind=MailKind.DELIVERED)],
        [_shop(number=NUMBER)],
        [_shop(shipment_id="Mx8Rb")],
        [_shop(orders=["405-1234567-1234567"])],
        [_shop(label="gmail.com")],
        [_shop(label="")],
        [_shop(source=Source.MANUAL)],
        [_shop(), _shop("msg:c1#0", time=at(days=1), label="ctt.pt", merchant=None)],
        [_shop(), _shop("msg:a1#0", time=at(days=1), label="amazon.es", merchant=None)],
        [
            _shop(),
            _shop("17t:x", time=at(days=1), source=Source.SEVENTEENTRACK, label=""),
        ],
        [_shop(), _shop("pa:x", time=at(days=1), source=Source.PARCELAPP, label="")],
    ],
    ids=[
        "order",
        "delivered",
        "number",
        "amazon_shipment",
        "amazon_order",
        "free_mail",
        "no_sender",
        "manual",
        "carrier_mail",
        "amazon_mail",
        "seventeentrack",
        "parcel_app",
    ],
)
def test_no_number_awaited(others: list[Contribution]) -> None:
    """Parcels followed some other way, or not on their way, await nothing."""
    parcel = _parcel(ParcelsData(), *others)
    assert set(parcel.origins) == {item.origin.id for item in others}
    assert not awaiting_number(parcel)


def test_archived_awaits_nothing() -> None:
    """A parcel put away awaits no number."""
    data = ParcelsData()
    parcel = _parcel(data, _shop())
    archive_parcel(data, parcel.id, at(days=1))
    assert not awaiting_number(parcel)


def test_anchor_is_the_first_shop_mail() -> None:
    """The reminder counts from the first shop's e-mail on the package's way."""
    data = ParcelsData()
    parcel = _parcel(
        data,
        _shop("msg:o1#0", kind=MailKind.ORDER, link=None),
        _shop("msg:s2#0", time=at(hours=5), kind=MailKind.IN_TRANSIT),
        _shop("msg:s1#0", time=at(hours=2), link=f"{ORDER_PAGE}?first"),
    )
    assert awaiting_number(parcel)
    anchor = reminder_anchor(parcel)
    assert anchor is not None
    assert anchor.id == "msg:s1#0"
    assert parcel_order_link(parcel) == ORDER_PAGE


def test_number_drops_link() -> None:
    """Once a number comes, the parcel's order link goes."""
    data = ParcelsData()
    parcel = _parcel(data, _shop())
    assert not clear_order_links(data)
    assert parcel_order_link(parcel) == ORDER_PAGE

    update_parcel(data, parcel.id, {"tracking_number": NUMBER}, at(days=1))
    assert not awaiting_number(parcel)
    assert clear_order_links(data)
    assert parcel_order_link(parcel) is None
    assert not clear_order_links(data)


def test_delivery_drops_link() -> None:
    """A delivered parcel's order link goes."""
    data = ParcelsData()
    parcel = _parcel(data, _shop())
    mark_delivered(data, parcel.id, at(days=2))
    assert clear_order_links(data)
    assert parcel_order_link(parcel) is None


@pytest.mark.parametrize(
    ("stored", "loaded"),
    [(ORDER_PAGE, ORDER_PAGE), (None, None), (7, None), ("", None)],
)
def test_stored_link(stored: object, loaded: str | None) -> None:
    """An origin's order link is stored; a damaged one loads as none."""
    origin = _shop().origin
    raw = origin.as_dict() | {"order_link": stored}
    assert Origin.from_dict(raw).order_link == loaded
