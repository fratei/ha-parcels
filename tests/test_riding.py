"""Tests for the orders riding along with a package of the day (#46)."""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.const import ParcelStatus
from custom_components.parcels.models import (
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    Source,
    order_label,
)
from custom_components.parcels.parsers.base import Eta
from custom_components.parcels.riding import day_rides, on_day, shared, week_rides

S = ParcelStatus
# Tuesday 17 November 2026, when Lisbon time is UTC.
TODAY = date(2026, 11, 17)
CREATED = datetime(2026, 11, 14, 9, 0, tzinfo=UTC)
ALEX = "person.alex"


@pytest.fixture(autouse=True)
def lisbon() -> Generator[None]:
    """Use the Lisbon time zone for local dates."""
    previous = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(dt_util.get_time_zone("Europe/Lisbon"))
    yield
    dt_util.set_default_time_zone(previous)


def nov(day: int, hour: int = 9, minute: int = 0) -> datetime:
    """Return a time in November 2026."""
    return datetime(2026, 11, day, hour, minute, tzinfo=UTC)


def on(day: date) -> Eta:
    """Return a one-day estimate."""
    return Eta(day, day)


def _add(data: ParcelsData, parcel: Parcel) -> Parcel:
    data.parcels[parcel.id] = parcel
    return parcel


def box(
    data: ParcelsData,
    parcel_id: str,
    status: ParcelStatus = S.OUT_FOR_DELIVERY,
    *,
    when: datetime | None = None,
    eta: Eta | None = None,
    scans: tuple[datetime, ...] = (),
    **fields: Any,
) -> Parcel:
    """Add a carrier's package of the day, naming Amazon and no order, with
    its own ``scans`` on the way in the Parcel app."""
    number = f"323000{len(data.parcels):010d}"
    origin = Origin(
        id=f"{parcel_id}-mail",
        source=Source.PARSER,
        time=CREATED,
        carrier="correos_express",
        tracking_number=number,
        merchant="Amazon",
        owners=fields.pop("owners", ()),
    )
    parcel = Parcel(
        id=parcel_id,
        created=CREATED,
        updated=CREATED,
        origins={origin.id: origin},
        events=[
            ParcelEvent(
                time=when or nov(17, 7),
                source=Source.PARSER,
                origin=origin.id,
                status=status,
                eta=eta or on(TODAY),
            )
        ],
        **fields,
    )
    if scans:
        tracker = Origin(
            id=f"pa:{parcel_id}",
            source=Source.PARCELAPP,
            time=min(scans),
            carrier="correos_express",
            tracking_number=number,
        )
        parcel.origins[tracker.id] = tracker
        parcel.events.extend(on_the_way(tracker.id, scans))
    return _add(data, parcel)


def on_the_way(origin: str, times: tuple[datetime, ...]) -> list[ParcelEvent]:
    """Return scans on the way, in the Parcel app."""
    return [
        ParcelEvent(
            time=time,
            source=Source.PARCELAPP,
            origin=origin,
            status=S.IN_TRANSIT,
            label="Em trânsito",
        )
        for time in times
    ]


def order(
    data: ParcelsData,
    parcel_id: str,
    status: ParcelStatus = S.IN_TRANSIT,
    *,
    eta: Eta | None = None,
    when: datetime | None = None,
    came: datetime | None = None,
    items: tuple[str, ...] = (),
    name: str | None = None,
    owners: tuple[str, ...] | None = None,
    shipped: datetime | None = None,
    scans: tuple[datetime, ...] = (),
    **fields: Any,
) -> Parcel:
    """Add an Amazon order without a carrier's number, due today, with its
    status since ``when``; ``came`` is when Amazon's tracking, in the Parcel
    app, says it was delivered, and ``scans`` its scans on the way there.
    With ``shipped``, its status comes from Amazon's "Shipped" e-mail sent
    then. A private one is Alex's unless ``owners`` says otherwise."""
    if owners is None:
        owners = (ALEX,) if fields.get("private") else ()
    number = f"405-0000000-{len(data.parcels):07d}"
    mail = Origin(
        id=f"{parcel_id}-mail",
        source=Source.PARSER,
        time=shipped or CREATED,
        merchant="Amazon",
        order_numbers=(number,),
        items=items,
        owners=owners,
        message=f"{parcel_id}-message" if shipped else None,
    )
    if shipped is not None:
        when, status = shipped, S.SHIPPED
    parcel = Parcel(
        id=parcel_id,
        created=CREATED,
        updated=CREATED,
        origins={mail.id: mail},
        events=[
            ParcelEvent(
                time=when or nov(16),
                source=Source.PARSER,
                origin=mail.id,
                status=status if came is None else S.SHIPPED,
                eta=eta or on(TODAY),
            )
        ],
        **fields,
    )
    if came is not None or name is not None or scans:
        tracking = Origin(
            id=f"pa:{parcel_id}",
            source=Source.PARCELAPP,
            time=nov(16, 10),
            order_numbers=(number,),
            amazon_shipment_id=f"Sh{parcel_id}",
            name=name,
        )
        parcel.origins[tracking.id] = tracking
        parcel.events.extend(on_the_way(tracking.id, scans))
        if came is not None:
            parcel.events.append(
                ParcelEvent(
                    time=came,
                    source=Source.PARCELAPP,
                    origin=tracking.id,
                    status=S.DELIVERED,
                    label="Entregue",
                )
            )
    return _add(data, parcel)


def test_orders_ride_with_the_days_package() -> None:
    """The day's orders ride along with the package that may hold them; each
    keeps its own status."""
    data = ParcelsData()
    box(data, "box")
    order(data, "lamp")
    order(data, "scarf")

    rides = day_rides(data, data.parcels.values(), TODAY)

    assert rides.with_("lamp") == rides.with_("scarf") == ("box",)
    assert rides.holds("box") == ("lamp", "scarf")
    assert not rides.rides("box")
    assert data.parcels["lamp"].state.status is S.IN_TRANSIT


@pytest.mark.parametrize(("minutes", "rides"), [(5, True), (-9, True), (15, False)])
def test_an_order_amazon_says_came_rides_only_with_a_package_that_came_then(
    minutes: int, rides: bool
) -> None:
    """Amazon's tracking says the order came: only a package that came within
    10 minutes of it may hold it (#46)."""
    data = ParcelsData()
    box(data, "box", S.DELIVERED, when=nov(17, 12, 10))
    order(data, "lamp", came=nov(17, 12, 10) + timedelta(minutes=minutes))

    found = day_rides(data, data.parcels.values(), TODAY)

    assert found.rides("lamp") is rides
    assert found.holds("box") == (("lamp",) if rides else ())


def test_orders_shipped_after_a_package_was_on_its_way_ride_with_another() -> None:
    """A CTT Expresso package on its way for two days, another picked up
    tonight, and three Amazon orders shipped today, all due tomorrow: the
    orders weren't in the package on its way before they shipped, so they
    ride only with the other (#46 review). Each still could be in it."""
    data = ParcelsData()
    yesterday = TODAY - timedelta(days=1)
    away = box(data, "away", S.IN_TRANSIT, scans=(nov(14, 10), nov(15, 18)))
    tonight = box(data, "tonight", S.IN_TRANSIT, scans=(nov(16, 21, 30),))
    for hour, name in ((9, "lamp"), (13, "scarf"), (17, "socks")):
        order(data, name, shipped=datetime.combine(yesterday, time(hour), UTC))

    rides = day_rides(data, data.parcels.values(), TODAY)

    assert rides.holds(tonight.id) == ("lamp", "scarf", "socks")
    assert rides.holds(away.id) == ()
    # Shipped before the package's first scan, it may be in it.
    order(data, "vase", shipped=nov(14, 8))
    assert day_rides(data, data.parcels.values(), TODAY).with_("vase") == (
        "away",
        "tonight",
    )


@pytest.mark.parametrize(("hours", "rides"), [(5, True), (7, False)])
def test_an_order_shipped_hours_after_a_packages_first_scan_isnt_named(
    hours: int, rides: bool
) -> None:
    """For what a package may hold, an order shipped over six hours after
    its first real scan isn't in it (#46 review 3); pairing keeps a day."""
    data = ParcelsData()
    box(data, "box", S.IN_TRANSIT, scans=(nov(15, 6), nov(16, 6)))
    order(data, "lamp", shipped=nov(15, 6 + hours))

    assert day_rides(data, data.parcels.values(), TODAY).rides("lamp") is rides


@pytest.mark.parametrize(
    ("label", "rides"),
    [
        ("Hemos recibido la información de tu envío", True),
        ("THE SHIPMENT HAS BEEN REGISTERED", True),
        ("Shipper created a label", True),
        (
            "Die Auftragsdaten zu dieser Sendung wurden vom Absender elektronisch "
            "an DHL übermittelt.",
            True,
        ),
        ("Em trânsito", False),
    ],
)
def test_a_label_made_isnt_a_packages_first_scan(label: str, rides: bool) -> None:
    """What carriers write when the sender made the label isn't a scan of
    the package: its first real one is later (#46 review 3)."""
    data = ParcelsData()
    package = box(data, "box", S.IN_TRANSIT, scans=(nov(16, 20),))
    package.events.append(
        ParcelEvent(
            time=nov(13, 9),
            source=Source.PARCELAPP,
            origin="pa:box",
            status=S.IN_TRANSIT,
            label=label,
        )
    )
    package.touch(nov(16, 20))
    order(data, "lamp", shipped=nov(15, 12))

    assert day_rides(data, data.parcels.values(), TODAY).rides("lamp") is rides


@pytest.mark.parametrize("undated", [False, True])
def test_an_undated_shipped_tells_no_time(undated: bool) -> None:
    """Amazon's "Shipped" whose time isn't known doesn't keep its order out
    of a package scanned before the e-mail came (#46 review 3)."""
    data = ParcelsData()
    box(data, "box", S.IN_TRANSIT, scans=(nov(13, 9), nov(16, 6)))
    lamp = order(data, "lamp", shipped=nov(15, 12))
    lamp.events = [replace(event, undated=undated) for event in lamp.events]
    lamp.touch(nov(15, 12))

    assert day_rides(data, data.parcels.values(), TODAY).rides("lamp") is undated


@pytest.mark.parametrize(
    ("first", "rides"),
    [(time(23, 59), True), (time(23, 0), True), (time(23, 58), False)],
    ids=["ctt-23-59", "midnight-cet", "a-scan"],
)
def test_a_day_only_entry_isnt_a_packages_first_scan(first: time, rides: bool) -> None:
    """CTT's tracking dates an entry it gives no time for at 23:59, and most
    carriers at midnight in their zone, 23:00 in Lisbon (#46 review 5): its
    first real scan, two days later, is when the package was on its way."""
    data = ParcelsData()
    box(
        data,
        "box",
        S.IN_TRANSIT,
        scans=(datetime.combine(date(2026, 11, 13), first, UTC), nov(16, 6)),
    )
    order(data, "lamp", shipped=nov(15, 12))

    assert day_rides(data, data.parcels.values(), TODAY).rides("lamp") is rides


def carry(
    package: Parcel, parcel_id: str, entries: tuple[tuple[datetime, str], ...] = ()
) -> None:
    """Join an Amazon order to a package: its "Shipped" e-mail, unless it has
    tracking ``entries``, which Amazon's tracking in the Parcel app gives."""
    number = f"405-9999999-{len(package.origins):07d}"
    if not entries:
        mail = Origin(
            id=f"{parcel_id}-mail",
            source=Source.PARSER,
            time=nov(16, 12),
            merchant="Amazon",
            order_numbers=(number,),
            label="amazon.es",
            message=f"{parcel_id}-message",
        )
        package.origins[mail.id] = mail
        package.events.append(
            ParcelEvent(
                time=mail.time, source=Source.PARSER, origin=mail.id, status=S.SHIPPED
            )
        )
    else:
        tracking = Origin(
            id=f"pa:{parcel_id}",
            source=Source.PARCELAPP,
            time=entries[0][0],
            order_numbers=(number,),
            amazon_shipment_id=f"Sh{parcel_id}",
        )
        package.origins[tracking.id] = tracking
        package.events.extend(
            ParcelEvent(
                time=at, source=Source.PARCELAPP, origin=tracking.id, label=label
            )
            for at, label in entries
        )
    package.touch(nov(16, 21))


def from_amazon(parcel: Parcel) -> Parcel:
    """Make an order's e-mail Amazon's."""
    mail = parcel.origins[f"{parcel.id}-mail"]
    parcel.origins[mail.id] = replace(mail, label="amazon.es")
    parcel.touch(nov(16, 21))
    return parcel


@pytest.mark.parametrize(
    ("entry", "rides"),
    [
        ((nov(15, 9), "Saiu das instalações da Amazon, Madrid"), False),
        ((nov(13, 9), "Pedido"), True),
        ((datetime(2026, 11, 15, 0, 0, tzinfo=UTC), "Em trânsito, Madrid"), True),
    ],
    ids=["moved", "ordered", "day-only"],
)
def test_a_package_moved_when_an_order_it_carries_did(
    entry: tuple[datetime, str], rides: bool
) -> None:
    """Amazon's tracking of an order a package carries starts before the
    carrier's first scan: an order shipped over six hours after the package
    left Amazon isn't in it. That the order was placed, or an entry giving
    only its day, says nothing of the package (#46 review 4)."""
    data = ParcelsData()
    package = box(data, "box", S.IN_TRANSIT, scans=(nov(16, 20),))
    carry(package, "carried", (entry, (nov(16, 20, 5), "Em trânsito, Lisboa")))
    order(data, "lamp", shipped=nov(16, 18))

    assert day_rides(data, data.parcels.values(), TODAY).rides("lamp") is rides


@pytest.mark.parametrize(
    ("minutes", "amazon", "undated", "boxes"),
    [
        ((1, 2), True, False, ("tied",)),
        ((12, 12), True, False, ("other", "tied")),
        ((1, 2), False, False, ("other", "tied")),
        ((1, 2), True, True, ("other", "tied")),
    ],
    ids=["two-minutes", "twelve-minutes", "not-amazon", "undated"],
)
def test_orders_sent_together_go_with_the_package_one_of_them_is_in(
    minutes: tuple[int, int], amazon: bool, undated: bool, boxes: tuple[str, ...]
) -> None:
    """Amazon sends the "Shipped" of everything in one package within
    minutes: orders sent with one a package carries go only with it, not
    with another package of the shop that day. Only Amazon's e-mails with
    their time tell (#46 review 4)."""
    data = ParcelsData()
    tied = box(data, "tied", S.IN_TRANSIT, scans=(nov(16, 21),))
    box(data, "other", S.IN_TRANSIT, scans=(nov(16, 22),))
    carry(tied, "carried")
    for name, after in zip(("lamp", "scarf"), minutes, strict=True):
        parcel = order(data, name, shipped=nov(16, 12, after))
        if amazon:
            from_amazon(parcel)
        parcel.events = [replace(event, undated=undated) for event in parcel.events]

    rides = day_rides(data, data.parcels.values(), TODAY)

    assert [tuple(sorted(rides.with_(name))) for name in ("lamp", "scarf")] == [
        boxes,
        boxes,
    ]
    # For naming only: nothing joins, and each keeps its status.
    assert set(data.parcels) == {"tied", "other", "lamp", "scarf"}
    assert data.parcels["lamp"].state.status is S.SHIPPED


def test_amazons_tracking_comes_before_orders_sent_together() -> None:
    """Sent with an order a package carries, but Amazon's tracking says the
    order came when another package came, two hours before that one: it
    goes with the one that came with it (#46 review 4)."""
    data = ParcelsData()
    tied = box(data, "tied", S.DELIVERED, when=nov(17, 13))
    box(data, "other", S.DELIVERED, when=nov(17, 11))
    carry(tied, "carried")
    from_amazon(order(data, "lamp", shipped=nov(16, 12, 1), came=nov(17, 11, 5)))

    assert day_rides(data, data.parcels.values(), TODAY).with_("lamp") == ("other",)


@pytest.mark.parametrize(("shared", "rides"), [(False, False), (True, True)])
def test_an_order_with_a_scan_the_package_lacks_and_none_in_common(
    shared: bool, rides: bool
) -> None:
    """Amazon's tracking of the order has a scan, made while the package was
    being scanned, that the package lacks: with none in common, it wasn't in
    it (#46 review)."""
    data = ParcelsData()
    own = (nov(16, 9), nov(16, 11), *((nov(16, 10, 1),) if shared else ()))
    box(data, "box", S.IN_TRANSIT, scans=own)
    order(data, "lamp", scans=(nov(16, 10),))

    assert day_rides(data, data.parcels.values(), TODAY).rides("lamp") is rides


@pytest.mark.parametrize(
    ("joined", "rides"),
    [("order", True), ("amazon", True), ("shop", False)],
    ids=["an-order-joined", "amazon-names-its-number", "shop-names-its-number"],
)
def test_a_package_carrying_orders_may_hold_more(joined: str, rides: bool) -> None:
    """A package that orders joined, by a guess, a scan or by hand, may hold
    more of the day's, as may one whose number Amazon's e-mail gives (#38):
    only a shop's own e-mail naming its number with an order says what it
    holds (#46 review)."""
    data = ParcelsData()
    package = box(data, "box")
    number = package.state.tracking_number
    mail: dict[str, Any] = {
        "order": {},
        "amazon": {
            "tracking_number": number,
            "amazon_shipment_id": "Djoined1",
            "label": "amazon.es",
        },
        "shop": {"tracking_number": number, "label": "loja-exemplo.example"},
    }[joined]
    package.origins["joined"] = Origin(
        id="joined",
        source=Source.PARSER,
        time=CREATED,
        merchant="Amazon",
        order_numbers=("405-1111111-1111111",),
        message="joined",
        **mail,
    )
    package.touch(CREATED)
    order(data, "lamp")
    order(data, "scarf")

    found = day_rides(data, data.parcels.values(), TODAY)

    assert found.holds("box") == (("lamp", "scarf") if rides else ())


def test_only_the_days_orders_ride() -> None:
    """A late order without news today and tomorrow's order ride with
    nothing: each is on its own."""
    data = ParcelsData()
    box(data, "box")
    late = order(data, "late", eta=on(TODAY - timedelta(days=1)))
    tomorrow = order(data, "tomorrow", eta=on(TODAY + timedelta(days=1)))

    rides = day_rides(data, data.parcels.values(), TODAY)

    assert not on_day(late.state, TODAY)
    assert not on_day(tomorrow.state, TODAY)
    assert not rides.rides("late")
    assert not rides.rides("tomorrow")


def test_an_order_two_packages_may_hold_rides_with_each() -> None:
    """An order that two of the day's packages may hold rides with both."""
    data = ParcelsData()
    box(data, "first")
    box(data, "second")
    order(data, "lamp")

    rides = day_rides(data, data.parcels.values(), TODAY)

    assert rides.with_("lamp") == ("first", "second")
    assert rides.holds("first") == rides.holds("second") == ("lamp",)


def test_a_private_order_rides_only_for_its_owners() -> None:
    """Worked out on what someone may see: a private order rides with a
    shared package for its owners, and with nothing for everyone else."""
    data = ParcelsData()
    box(data, "box")
    order(data, "gift", private=True)

    mine = day_rides(data, data.parcels.values(), TODAY)
    everyone = day_rides(data, shared(data.parcels.values()), TODAY)

    assert mine.with_("gift") == ("box",)
    assert not everyone.rides("gift")
    assert everyone.holds("box") == ()


def test_put_away_parcels_are_no_days() -> None:
    """A package or an order put away rides with nothing."""
    data = ParcelsData()
    box(data, "box", archived=nov(17, 8))
    order(data, "lamp")

    assert not day_rides(data, data.parcels.values(), TODAY).rides("lamp")


def test_the_week_keeps_a_delivered_order_on_its_day() -> None:
    """On the page's week, an order delivered on an earlier day rides with a
    package that came then; one that didn't come doesn't, late today."""
    data = ParcelsData()
    yesterday = TODAY - timedelta(days=1)
    box(data, "box", S.DELIVERED, when=nov(16, 12, 10), eta=on(yesterday))
    order(data, "lamp", eta=on(yesterday), came=nov(16, 12, 11))
    order(data, "late", eta=on(yesterday))

    rides = week_rides(data, data.parcels.values(), TODAY)

    assert rides.with_("lamp") == ("box",)
    assert not rides.rides("late")
    assert not day_rides(data, data.parcels.values(), TODAY).rides("lamp")


def test_an_order_is_named_as_a_box_names_its_orders() -> None:
    """The Parcel app's description, unless it only names the shop, else the
    first item its e-mails list (#48)."""
    data = ParcelsData()
    named = order(data, "cable", items=("USB-C cable",), name="Cabo USB-C 2 m")
    shop = order(data, "case", items=("Phone case",), name="Encomenda da Amazon")
    blank = order(data, "blank")

    assert order_label(named) == "Cabo USB-C 2 m"
    assert order_label(shop) == "Phone case"
    assert order_label(blank) is None
