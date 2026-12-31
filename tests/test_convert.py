"""Tests for the conversions between parser results, suggestions and parcels."""

from __future__ import annotations

import dataclasses
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.parcels.const import (
    CONFIDENCE_APPLY,
    LeftAt,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.convert import (
    fill_contribution,
    fill_gaps,
    fill_origin_id,
    fill_suggestion,
    has_identifier,
    is_confident,
    result_contributions,
    results_agree,
    suggestion_from_result,
    suggestion_result,
)
from custom_components.parcels.dedup import Contribution, apply_contribution
from custom_components.parcels.models import (
    MAX_ITEMS,
    Parcel,
    ParcelEvent,
    ParcelsData,
    ParcelState,
    Source,
    Suggestion,
)
from custom_components.parcels.parsers.base import (
    Eta,
    Link,
    ParsedShipment,
    ParseResult,
)
from custom_components.parcels.parsers.zara import NOTE_ALL_READ

from .factories import T0, contribution

SENT = datetime(2026, 11, 16, 14, 0, tzinfo=UTC)
NUMBER = "RR123456785PT"
OTHER_NUMBER = "1Z999AA10123456784"
ETA = Eta(start=date(2026, 11, 18), end=date(2026, 11, 19))


def _result(
    kind: MailKind = MailKind.SHIPPED,
    *shipments: ParsedShipment,
    confidence: float = 0.9,
    **kwargs: Any,
) -> ParseResult:
    return ParseResult(
        parser="test",
        kind=kind,
        shipments=list(shipments),
        confidence=confidence,
        **kwargs,
    )


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        (_result(MailKind.ORDER, order_numbers=("1001",)), True),
        (_result(MailKind.SHIPPED, ParsedShipment(tracking_number=NUMBER)), True),
        (_result(MailKind.SHIPPED, ParsedShipment(amazon_shipment_id="Mx8Rb")), True),
        (_result(MailKind.ORDER, ParsedShipment(order_numbers=("1001",))), True),
        (_result(MailKind.DELIVERED, ParsedShipment(reference="Wx4Hn8Tz3")), True),
        (_result(MailKind.SHIPPED, ParsedShipment(carrier="ctt", eta=ETA)), False),
        (_result(MailKind.SHIPPED), False),
    ],
    ids=[
        "order",
        "number",
        "amazon_shipment",
        "shipment_order",
        "reference",
        "carrier",
        "none",
    ],
)
def test_has_identifier(result: ParseResult, expected: bool) -> None:
    """Order numbers, shipment IDs, tracking numbers and references identify."""
    assert has_identifier(result) is expected


@pytest.mark.parametrize(
    ("kind", "confidence", "shipment", "expected"),
    [
        (
            MailKind.SHIPPED,
            CONFIDENCE_APPLY,
            ParsedShipment(tracking_number=NUMBER),
            True,
        ),
        (MailKind.SHIPPED, 0.69, ParsedShipment(tracking_number=NUMBER), False),
        (MailKind.SHIPPED, 1.0, ParsedShipment(carrier="ctt"), False),
        (MailKind.UNKNOWN, 1.0, ParsedShipment(tracking_number=NUMBER), False),
        (MailKind.NOT_PARCEL, 1.0, ParsedShipment(tracking_number=NUMBER), False),
    ],
    ids=["threshold", "low_confidence", "no_identifier", "unknown", "not_parcel"],
)
def test_is_confident(
    kind: MailKind, confidence: float, shipment: ParsedShipment, expected: bool
) -> None:
    """A result applies on its own when it's a parcel, sure, and identified."""
    assert is_confident(_result(kind, shipment, confidence=confidence)) is expected


@pytest.mark.parametrize("kind", [MailKind.NOT_PARCEL, MailKind.UNKNOWN])
def test_contributions_need_a_parcel(kind: MailKind) -> None:
    """Results that aren't about a parcel add nothing."""
    result = _result(kind, ParsedShipment(tracking_number=NUMBER))
    assert (
        result_contributions(result, message_hash="h", time=SENT, source=Source.AI)
        == []
    )


def test_order_only_contribution() -> None:
    """An order e-mail without shipments gives one provisional order parcel."""
    result = _result(
        MailKind.ORDER, merchant="Loja Exemplo", order_numbers=("1001",), items=("Mug",)
    )

    [contribution] = result_contributions(
        result,
        message_hash="abc",
        time=SENT,
        source=Source.PARSER,
        label="example.com",
        owner="person.alex",
    )

    origin = contribution.origin
    assert origin.id == "msg:abc#0"
    assert origin.message == "abc"
    assert origin.tracking_number is None
    assert origin.order_numbers == ("1001",)
    assert origin.items == ("Mug",)
    assert origin.owners == ("person.alex",)
    assert origin.label == "example.com"
    assert contribution.order_placed == SENT
    [event] = contribution.events
    assert event.status is ParcelStatus.ORDERED
    assert event.time == SENT


@pytest.mark.parametrize(("confirmed", "attach_only"), [(False, True), (True, False)])
def test_code_mail_only_joins_its_parcel(confirmed: bool, attach_only: bool) -> None:
    """An e-mail with just a delivery code adds to a parcel, never makes one.

    Unless the user confirmed it in "Needs review".
    """
    result = _result(
        MailKind.CODE,
        ParsedShipment(tracking_number=NUMBER, kind=MailKind.CODE, pickup_code="4821"),
    )

    [contribution] = result_contributions(
        result, message_hash="h", time=SENT, source=Source.PARSER, confirmed=confirmed
    )

    assert contribution.attach_only is attach_only
    assert contribution.origin.pickup_code == "4821"
    assert contribution.events == []


@pytest.mark.parametrize(("confirmed", "attach_only"), [(False, True), (True, False)])
def test_survey_only_joins_its_parcel(confirmed: bool, attach_only: bool) -> None:
    """A shipment that can only confirm a known parcel never makes one.

    Unless the user confirmed it in "Needs review". Its seller is kept, and
    its delivery, which the e-mail doesn't date, had happened by then.
    """
    result = _result(
        MailKind.DELIVERED,
        ParsedShipment(
            reference="1234567890",
            seller="Loja Exemplo",
            attach_only=True,
            undated=True,
        ),
        merchant="Leroy Merlin",
    )

    [contribution] = result_contributions(
        result, message_hash="h", time=SENT, source=Source.PARSER, confirmed=confirmed
    )

    assert contribution.attach_only is attach_only
    assert contribution.origin.reference == "1234567890"
    assert contribution.origin.seller == "Loja Exemplo"
    [event] = contribution.events
    assert event.status is ParcelStatus.DELIVERED
    assert (event.undated, event.by, event.time) == (True, SENT, SENT)


def test_status_mail_with_a_code_makes_a_parcel() -> None:
    """A status e-mail that also gives a code is applied as usual."""
    result = _result(
        MailKind.OUT_FOR_DELIVERY,
        ParsedShipment(
            tracking_number=NUMBER,
            kind=MailKind.OUT_FOR_DELIVERY,
            pickup_code="4821",
        ),
    )

    [contribution] = result_contributions(
        result, message_hash="h", time=SENT, source=Source.PARSER
    )

    assert not contribution.attach_only
    assert contribution.origin.pickup_code == "4821"


def test_contribution_per_shipment() -> None:
    """Each shipment is a parcel; its own kind wins and items stay with it."""
    result = _result(
        MailKind.SHIPPED,
        ParsedShipment(
            tracking_number=NUMBER, kind=MailKind.DELIVERED, items=("Lamp",)
        ),
        ParsedShipment(tracking_number=OTHER_NUMBER, kind=MailKind.UNKNOWN),
        order_numbers=("1001",),
        items=("Lamp", "Mug"),
    )

    first, second = result_contributions(
        result, message_hash="abc", time=SENT, source=Source.PARSER
    )

    assert [first.origin.id, second.origin.id] == ["msg:abc#0", "msg:abc#1"]
    assert first.events[0].status is ParcelStatus.DELIVERED
    # An unreadable shipment kind falls back to the e-mail's kind.
    assert second.events[0].status is ParcelStatus.SHIPPED
    # With several parcels, the e-mail's item list can't be assigned.
    assert first.origin.items == ("Lamp",)
    assert second.origin.items == ()
    assert second.origin.order_numbers == ("1001",)
    assert first.order_placed is None
    assert first.origin.owners == ()


@pytest.mark.parametrize(
    ("event_time", "expected"),
    [
        (SENT + timedelta(hours=2), SENT),
        (SENT - timedelta(hours=2), SENT - timedelta(hours=2)),
        (datetime(2026, 11, 16, 9, 0), SENT),
    ],
    ids=["after_sending", "before_sending", "naive"],
)
def test_event_time_clamped(event_time: datetime, expected: datetime) -> None:
    """A parcel can't have moved after the e-mail about it was sent."""
    result = _result(
        MailKind.IN_TRANSIT,
        ParsedShipment(tracking_number=NUMBER, event_time=event_time),
    )

    [contribution] = result_contributions(
        result, message_hash="abc", time=SENT, source=Source.PARSER
    )

    assert contribution.events[0].time == expected
    assert contribution.origin.time == SENT


LISBON = ZoneInfo("Europe/Lisbon")
# The start of a day before SENT: the day a carrier says it delivered.
DAY = datetime(2026, 11, 4, tzinfo=LISBON)


def _delivered_on(day: datetime) -> list[Contribution]:
    """Convert a carrier's "delivered on <day>", which gives no time."""
    result = _result(
        MailKind.DELIVERED,
        ParsedShipment(tracking_number=NUMBER, event_time=day, timeless=True),
    )
    return result_contributions(
        result, message_hash="day", time=SENT, source=Source.PARSER
    )


@pytest.mark.parametrize(
    ("day", "by"),
    [
        (DAY, datetime(2026, 11, 4, 23, 59, 59, 999999, tzinfo=LISBON)),
        (datetime(2026, 11, 16, tzinfo=LISBON), SENT),
    ],
    ids=["earlier_day", "mails_day"],
)
def test_event_day_without_its_time(day: datetime, by: datetime) -> None:
    """News that gives only its day happened by that day's end, and no later
    than the e-mail."""
    [contribution] = _delivered_on(day)

    [event] = contribution.events
    assert event.status is ParcelStatus.DELIVERED
    assert (event.time, event.by) == (day, by)
    assert event.undated
    assert event.timeless
    assert not event.dayless


def test_event_day_after_the_mail_takes_its_time() -> None:
    """A day after the e-mail can't be the news's: its time is the e-mail's."""
    [contribution] = _delivered_on(datetime(2026, 11, 17, tzinfo=LISBON))

    [event] = contribution.events
    assert (event.time, event.by) == (SENT, None)
    assert not event.undated
    assert not event.timeless


def _carrier_mail(origin_id: str, kind: MailKind, when: datetime) -> Contribution:
    return contribution(origin_id, kind=kind, time=when, carrier="ctt", number=NUMBER)


def test_event_day_is_placed_after_that_days_news() -> None:
    """The delivery on the day the parcel was out comes after that.

    Until a carrier's e-mail tells when it was.
    """
    out_at = datetime(2026, 11, 4, 9, 0, tzinfo=UTC)
    state = _state(
        _carrier_mail("msg:out#0", MailKind.OUT_FOR_DELIVERY, out_at),
        *_delivered_on(DAY),
    )

    assert state.status is ParcelStatus.DELIVERED
    assert state.delivered_at == out_at + timedelta(microseconds=1)
    assert state.delivered_undated
    assert state.delivered_timeless

    delivered_at = datetime(2026, 11, 4, 15, 30, tzinfo=UTC)
    state = _state(
        _carrier_mail("msg:out#0", MailKind.OUT_FOR_DELIVERY, out_at),
        *_delivered_on(DAY),
        _carrier_mail("msg:dated#0", MailKind.DELIVERED, delivered_at),
    )
    assert state.delivered_at == delivered_at
    assert not state.delivered_undated
    assert not state.delivered_timeless


@pytest.mark.parametrize("shipped", [True, False])
def test_event_day_alone_starts_that_day(shipped: bool) -> None:
    """With no news that day, the delivery starts it: its day stays known.

    News from the days before doesn't move it.
    """
    before = datetime(2026, 11, 2, 10, 0, tzinfo=UTC)
    earlier = [_carrier_mail("msg:shipped#0", MailKind.SHIPPED, before)]
    state = _state(*(earlier if shipped else []), *_delivered_on(DAY))

    assert state.status is ParcelStatus.DELIVERED
    assert state.delivered_at == DAY
    assert state.delivered_timeless


def test_event_day_is_not_moved_towards_later_news() -> None:
    """News from the days after, read first, doesn't take the delivery to its
    day's end."""
    later = datetime(2026, 11, 6, 10, 0, tzinfo=UTC)
    parcel = _parcel(
        _carrier_mail("msg:later#0", MailKind.RETURN, later), *_delivered_on(DAY)
    )

    [event] = [event for event in parcel.events if event.timeless]
    assert event.time == DAY


def test_event_day_is_never_placed_after_the_mail() -> None:
    """On the e-mail's own day, the delivery goes no later than the e-mail,
    even after news from that very moment."""
    state = _state(
        _carrier_mail("msg:out#0", MailKind.OUT_FOR_DELIVERY, SENT),
        *_delivered_on(datetime(2026, 11, 16, tzinfo=LISBON)),
    )

    assert state.status is ParcelStatus.DELIVERED
    assert state.delivered_at == SENT


@pytest.mark.parametrize(
    ("source", "expected"),
    [(Source.PARSER, "https://track.example.com/a"), (Source.AI, None)],
)
def test_ai_links_are_dropped(source: Source, expected: str | None) -> None:
    """Tracking links read by the AI are never used."""
    result = _result(
        MailKind.SHIPPED,
        ParsedShipment(
            tracking_number=NUMBER, tracking_url="https://track.example.com/a"
        ),
    )

    [contribution] = result_contributions(
        result, message_hash="abc", time=SENT, source=source
    )

    assert contribution.origin.tracking_url == expected


@pytest.mark.parametrize(
    "result",
    [
        None,
        _result(MailKind.NOT_PARCEL, ParsedShipment(tracking_number=NUMBER)),
        _result(MailKind.UNKNOWN, ParsedShipment(carrier="ctt", eta=ETA)),
    ],
    ids=["none", "not_parcel", "unknown_without_identifier"],
)
def test_nothing_to_suggest(result: ParseResult | None) -> None:
    """Nothing parcel-like gives no suggestion."""
    assert suggestion_from_result(result) is None


def test_suggestion_collects_the_shipments() -> None:
    """A suggestion merges the shipments, normalised and without repeats."""
    result = _result(
        MailKind.UNKNOWN,
        ParsedShipment(carrier=None, order_numbers=("1001", "1002")),
        ParsedShipment(
            carrier="ctt",
            tracking_number="rr 123-456.785 pt",
            kind=MailKind.IN_TRANSIT,
            eta=ETA,
            pickup_point="Loja Centro",
            pickup_code="4321",
            amazon_shipment_id="Mx8Rb",
            items=("Lamp",),
        ),
        ParsedShipment(tracking_number=NUMBER, items=("Mug",)),
        merchant="Loja Exemplo",
        order_numbers=("1001",),
        items=tuple(f"Item {n}" for n in range(MAX_ITEMS)),
    )

    suggestion = suggestion_from_result(result)

    assert suggestion == Suggestion(
        # The kind of an unreadable e-mail comes from its shipments.
        kind=MailKind.IN_TRANSIT,
        merchant="Loja Exemplo",
        carrier="ctt",
        tracking_numbers=(NUMBER,),
        order_numbers=("1001", "1002"),
        eta_start=ETA.start,
        eta_end=ETA.end,
        pickup_point="Loja Centro",
        pickup_code="4321",
        items=tuple(f"Item {n}" for n in range(MAX_ITEMS)),
        amazon_shipment_id="Mx8Rb",
    )


def test_suggestion_round_trip() -> None:
    """An accepted suggestion reads back as the same suggestion."""
    suggestion = Suggestion(
        kind=MailKind.OUT_FOR_DELIVERY,
        merchant="Loja Exemplo",
        carrier="ctt",
        tracking_numbers=(NUMBER,),
        order_numbers=("1001",),
        eta_start=date(2026, 11, 18),
        eta_end=date(2026, 11, 18),
        window_start=time(9, 0),
        window_end=time(13, 0),
        pickup_point="Loja Centro",
        pickup_code="4321",
        items=("Lamp",),
        amazon_shipment_id="Mx8Rb",
    )

    result = suggestion_result(suggestion, Source.AI)

    assert result.confidence == 1.0
    assert result.source == "ai"
    assert is_confident(result)
    assert suggestion_from_result(result) == suggestion


def test_reference_suggestion_round_trip() -> None:
    """A suggestion with only a shipment reference applies, and reads back."""
    suggestion = Suggestion(
        kind=MailKind.DELIVERED,
        merchant="Amazon",
        carrier="paack",
        reference="Wx4Hn8Tz3",
    )

    result = suggestion_result(suggestion, Source.AI)

    assert is_confident(result)
    assert suggestion_from_result(result) == suggestion
    [contribution] = result_contributions(
        result, message_hash="h", time=SENT, source=Source.AI
    )
    assert contribution.origin.reference == "Wx4Hn8Tz3"
    assert contribution.origin.tracking_number is None
    unknown = Suggestion(kind=MailKind.UNKNOWN, reference="Wx4Hn8Tz3")
    assert suggestion_result(unknown, Source.MANUAL).kind is MailKind.SHIPPED
    assert suggestion_from_result(
        _result(MailKind.UNKNOWN, ParsedShipment(reference="Wx4Hn8Tz3"))
    ) == Suggestion(kind=MailKind.UNKNOWN, reference="Wx4Hn8Tz3")


COLLECT_BY = date(2026, 11, 23)
NEXT_ATTEMPT = date(2026, 11, 17)
AVAILABLE_FROM = date(2026, 11, 18)


def test_details_reach_the_parcel() -> None:
    """What an e-mail says besides the status reaches the parcel's events."""
    missed = _parsed(
        MailKind.ATTEMPTED,
        tracking_number=NUMBER,
        collect_by=COLLECT_BY,
        next_attempt=NEXT_ATTEMPT,
    )
    [item] = result_contributions(
        missed, message_hash="h1", time=SENT, source=Source.PARSER
    )
    [event] = item.events
    assert (event.collect_by, event.next_attempt, event.left_at) == (
        COLLECT_BY,
        NEXT_ATTEMPT,
        None,
    )
    state = _state(item)
    assert (state.status, state.collect_by, state.next_attempt) == (
        ParcelStatus.ATTEMPTED,
        COLLECT_BY,
        NEXT_ATTEMPT,
    )
    # The e-mail didn't say when the attempt was, so it has the e-mail's time.
    assert state.status_reported

    delivered = _parsed(
        MailKind.DELIVERED,
        tracking_number=NUMBER,
        left_at=LeftAt.NEIGHBOUR,
        event_time=SENT + timedelta(days=1, hours=-2),
    )
    later = result_contributions(
        delivered,
        message_hash="h2",
        time=SENT + timedelta(days=1),
        source=Source.PARSER,
    )
    state = _state(item, *later)
    assert (state.status, state.left_at) == (ParcelStatus.DELIVERED, LeftAt.NEIGHBOUR)
    assert (state.collect_by, state.next_attempt) == (None, None)
    assert not state.status_reported


def test_the_day_a_missed_delivery_can_be_collected_reaches_the_parcel() -> None:
    """ "A partir de amanhã": while the attempt is the parcel's status."""
    missed = _parsed(
        MailKind.ATTEMPTED, tracking_number=NUMBER, available_from=AVAILABLE_FROM
    )
    [item] = result_contributions(
        missed, message_hash="h1", time=SENT, source=Source.PARSER
    )
    [event] = item.events
    assert event.available_from == AVAILABLE_FROM
    assert ParcelEvent.from_dict(event.as_dict()).available_from == AVAILABLE_FROM
    assert _state(item).available_from == AVAILABLE_FROM

    ready = result_contributions(
        _parsed(MailKind.READY_FOR_PICKUP, tracking_number=NUMBER),
        message_hash="h2",
        time=SENT + timedelta(days=1),
        source=Source.PARSER,
    )
    assert _state(item, *ready).available_from is None


def test_a_suggestion_keeps_the_details() -> None:
    """A reading offered for review keeps the e-mail's details."""
    result = _result(
        MailKind.ATTEMPTED,
        ParsedShipment(tracking_number=NUMBER),
        ParsedShipment(
            tracking_number=OTHER_NUMBER,
            collect_by=COLLECT_BY,
            next_attempt=NEXT_ATTEMPT,
        ),
    )
    suggestion = suggestion_from_result(result)
    assert suggestion is not None
    assert (suggestion.collect_by, suggestion.next_attempt, suggestion.left_at) == (
        COLLECT_BY,
        NEXT_ATTEMPT,
        None,
    )
    # Accepted as read, the details reach every parcel of the e-mail.
    for shipment in suggestion_result(suggestion, Source.AI).shipments:
        assert (shipment.collect_by, shipment.next_attempt) == (
            COLLECT_BY,
            NEXT_ATTEMPT,
        )
    single = dataclasses.replace(suggestion, tracking_numbers=(NUMBER,))
    assert suggestion_from_result(suggestion_result(single, Source.AI)) == single

    place = Suggestion(
        kind=MailKind.DELIVERED, tracking_numbers=(NUMBER,), left_at=LeftAt.LOCKER
    )
    [shipment] = suggestion_result(place, Source.AI).shipments
    assert shipment.left_at is LeftAt.LOCKER
    assert suggestion_from_result(suggestion_result(place, Source.AI)) == place


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        (MailKind.ATTEMPTED, (COLLECT_BY, NEXT_ATTEMPT, None)),
        (MailKind.READY_FOR_PICKUP, (COLLECT_BY, None, None)),
        (MailKind.DELIVERED, (None, None, LeftAt.DOOR)),
        (MailKind.OUT_FOR_DELIVERY, (None, None, None)),
    ],
)
def test_details_follow_the_accepted_kind(
    kind: MailKind, expected: tuple[date | None, date | None, LeftAt | None]
) -> None:
    """A user who changes the kind keeps only the new kind's details."""
    suggestion = Suggestion(
        kind=kind,
        tracking_numbers=(NUMBER,),
        collect_by=COLLECT_BY,
        next_attempt=NEXT_ATTEMPT,
        left_at=LeftAt.DOOR,
    )
    [shipment] = suggestion_result(suggestion, Source.MANUAL).shipments
    assert (shipment.collect_by, shipment.next_attempt, shipment.left_at) == expected


# A survey read the next day: the delivery was yesterday evening.
YESTERDAY = datetime(2026, 11, 15, 18, 40, tzinfo=LISBON)


def _when(contribution: Contribution) -> tuple[Any, ...]:
    [event] = contribution.events
    return (event.time, event.status, event.undated, event.by, event.timeless)


@pytest.mark.parametrize(
    "shipment",
    [
        ParsedShipment(tracking_number=NUMBER, event_time=YESTERDAY),
        ParsedShipment(tracking_number=NUMBER, event_time=DAY, timeless=True),
    ],
    ids=["time", "day"],
)
def test_a_suggestion_keeps_when_it_happened(shipment: ParsedShipment) -> None:
    """A reading offered for review keeps when the e-mail says it happened.

    Accepted as read, the news is placed then, as when the reading is applied
    without review, not when the e-mail was sent.
    """
    result = _result(MailKind.DELIVERED, shipment)
    suggestion = suggestion_from_result(result)
    assert suggestion is not None
    assert (suggestion.event_time, suggestion.timeless) == (
        shipment.event_time,
        shipment.timeless,
    )
    assert Suggestion.from_dict(suggestion.as_dict()) == suggestion
    accepted = suggestion_result(suggestion, Source.PARSER)
    assert suggestion_from_result(accepted) == suggestion
    [direct] = result_contributions(
        result, message_hash="survey", time=SENT, source=Source.PARSER
    )
    [reviewed] = result_contributions(
        accepted, message_hash="survey", time=SENT, source=Source.PARSER, confirmed=True
    )
    assert _when(reviewed) == _when(direct)
    assert _when(reviewed)[0] < SENT
    # Every parcel the e-mail names.
    two = dataclasses.replace(suggestion, tracking_numbers=(NUMBER, OTHER_NUMBER))
    assert {
        (s.event_time, s.timeless)
        for s in suggestion_result(two, Source.PARSER).shipments
    } == {(shipment.event_time, shipment.timeless)}


@pytest.mark.parametrize(
    "result",
    [
        _result(
            MailKind.IN_TRANSIT,
            ParsedShipment(tracking_number=NUMBER),
            ParsedShipment(
                tracking_number=OTHER_NUMBER,
                kind=MailKind.DELIVERED,
                event_time=YESTERDAY,
            ),
        ),
        _result(
            MailKind.UNKNOWN,
            ParsedShipment(tracking_number=NUMBER, event_time=YESTERDAY),
        ),
    ],
    ids=["other_kind", "unknown"],
)
def test_a_suggestion_keeps_only_its_own_kinds_time(result: ParseResult) -> None:
    """A time the e-mail gives for another kind of news isn't the suggestion's:
    accepted, its news is placed when the e-mail was sent."""
    suggestion = suggestion_from_result(result)
    assert suggestion is not None
    assert (suggestion.event_time, suggestion.timeless) == (None, False)


def test_a_stored_suggestion_without_a_time() -> None:
    """A suggestion stored before it kept a time has none, and only a time can
    be without its hour."""
    assert Suggestion.from_dict(
        {"kind": "delivered", "tracking_numbers": [NUMBER], "timeless": True}
    ) == Suggestion(kind=MailKind.DELIVERED, tracking_numbers=(NUMBER,))


def test_suggestion_with_two_numbers() -> None:
    """Pickup details and the shipment ID can't be split over two parcels."""
    suggestion = Suggestion(
        kind=MailKind.SHIPPED,
        carrier="ups",
        tracking_numbers=(NUMBER, OTHER_NUMBER),
        pickup_point="Loja Centro",
        pickup_code="4321",
        amazon_shipment_id="Mx8Rb",
        eta_start=date(2026, 11, 19),
        eta_end=date(2026, 11, 18),
    )

    result = suggestion_result(suggestion, Source.PARSER)

    assert [s.tracking_number for s in result.shipments] == [NUMBER, OTHER_NUMBER]
    for shipment in result.shipments:
        assert shipment.carrier == "ups"
        assert shipment.pickup_point is None
        assert shipment.pickup_code is None
        assert shipment.amazon_shipment_id is None
        # An end before the start is read as a single day.
        assert shipment.eta == Eta(start=date(2026, 11, 19), end=date(2026, 11, 19))


@pytest.mark.parametrize(
    ("suggestion", "kind"),
    [
        (
            Suggestion(kind=MailKind.UNKNOWN, tracking_numbers=(NUMBER,)),
            MailKind.SHIPPED,
        ),
        (
            Suggestion(kind=MailKind.UNKNOWN, amazon_shipment_id="Mx8Rb"),
            MailKind.SHIPPED,
        ),
        (Suggestion(kind=MailKind.NOT_PARCEL, order_numbers=("1001",)), MailKind.ORDER),
        (Suggestion(kind=MailKind.DELAYED, order_numbers=("1001",)), MailKind.DELAYED),
    ],
    ids=["number", "amazon_shipment", "order", "kept"],
)
def test_suggestion_kind(suggestion: Suggestion, kind: MailKind) -> None:
    """Without a kind, a tracking number means shipped and an order ordered."""
    result = suggestion_result(suggestion, Source.MANUAL)

    assert result.kind is kind
    assert [s.kind for s in result.shipments] == [kind]
    assert result.is_parcel


def _shadow(kind: MailKind, number: str | None, eta: Eta | None) -> ParseResult:
    return _result(kind, ParsedShipment(tracking_number=number, kind=kind, eta=eta))


@pytest.mark.parametrize(
    ("ai", "expected"),
    [
        (_shadow(MailKind.SHIPPED, "rr123456785pt", ETA), True),
        (_shadow(MailKind.IN_TRANSIT, NUMBER, ETA), False),
        (_shadow(MailKind.SHIPPED, OTHER_NUMBER, ETA), False),
        (_shadow(MailKind.SHIPPED, NUMBER, Eta(ETA.start, date(2026, 11, 20))), False),
        (_shadow(MailKind.SHIPPED, NUMBER, None), False),
    ],
    ids=["same", "status", "number", "eta", "no_eta"],
)
def test_results_agree(ai: ParseResult, expected: bool) -> None:
    """The shadow check compares the status, the numbers and the first ETA."""
    parser = _shadow(MailKind.SHIPPED, NUMBER, ETA)
    assert results_agree(parser, ai) is expected


def test_results_agree_without_parser_eta() -> None:
    """An ETA the parser didn't find isn't held against the AI."""
    parser = _result(MailKind.DELAYED, ParsedShipment(tracking_number=NUMBER))
    ai = _shadow(MailKind.DELAYED, NUMBER, ETA)

    assert results_agree(parser, ai)
    # A delay keeps a parcel in transit, so both read the same status.
    assert results_agree(parser, _shadow(MailKind.IN_TRANSIT, NUMBER, None))


def _parcel(*contributions: Contribution) -> Parcel:
    data = ParcelsData()
    parcel_id = None
    for item in contributions:
        parcel_id = apply_contribution(data, item, T0).parcel_id
    assert parcel_id is not None
    return data.parcels[parcel_id]


def _state(*contributions: Contribution) -> ParcelState:
    return _parcel(*contributions).state


def _parsed(kind: MailKind, **shipment: Any) -> ParseResult:
    return _result(kind, ParsedShipment(kind=kind, **shipment))


SHIPPED_GAPS = {"eta", "items", "tracking_number", "carrier"}


@pytest.mark.parametrize(
    ("result", "carrier_mail", "expected"),
    [
        (
            _parsed(MailKind.SHIPPED, tracking_number=NUMBER, carrier="ctt"),
            False,
            {"eta", "items"},
        ),
        (
            _parsed(MailKind.IN_TRANSIT, tracking_number=NUMBER, carrier="ctt"),
            True,
            {"eta"},
        ),
        (_result(MailKind.ORDER, order_numbers=("1001",)), False, {"eta", "items"}),
        (_result(MailKind.SHIPPED, order_numbers=("1001",)), False, SHIPPED_GAPS),
        (
            _parsed(MailKind.SHIPPED, tracking_number=NUMBER, eta=ETA, items=("Lamp",)),
            False,
            {"carrier"},
        ),
        (_parsed(MailKind.DELIVERED, tracking_number=NUMBER), False, set()),
        (_parsed(MailKind.CODE, tracking_number=NUMBER), False, set()),
        # All its e-mail gives, as Zara's: the AI could only ask again (#56).
        (
            _result(MailKind.SHIPPED, order_numbers=("1001",), notes=(NOTE_ALL_READ,)),
            False,
            set(),
        ),
        (
            _result(
                MailKind.SHIPPED,
                ParsedShipment(tracking_number=NUMBER),
                ParsedShipment(tracking_number=OTHER_NUMBER),
            ),
            False,
            set(),
        ),
    ],
    ids=[
        "shop",
        "carrier",
        "order",
        "no_number",
        "carrier_gap",
        "delivered",
        "code",
        "all_read",
        "two",
    ],
)
def test_fill_gaps(result: ParseResult, carrier_mail: bool, expected: set[str]) -> None:
    """The AI may fill in only what neither the e-mail nor the parcel has."""
    state = _state(contribution("msg:other#0", orders=("1001",), merchant="Loja"))

    assert fill_gaps(result, state, carrier_mail=carrier_mail) == expected


def test_fill_gaps_from_the_parcel() -> None:
    """What the parcel already knows from other e-mails isn't a gap."""
    result = _result(MailKind.SHIPPED, order_numbers=("1001",))
    known = contribution(
        "msg:other#0", number=NUMBER, carrier="ctt", eta=ETA, items=("Lamp",)
    )

    assert fill_gaps(result, _state(known), carrier_mail=False) == set()
    delivered = contribution("msg:late#0", number=NUMBER, kind=MailKind.DELIVERED)
    shop = _parsed(MailKind.SHIPPED, tracking_number=NUMBER)
    assert fill_gaps(shop, _state(delivered), carrier_mail=False) == set()


def _ai(
    *shipments: ParsedShipment, kind: MailKind = MailKind.SHIPPED, **kwargs: Any
) -> ParseResult:
    return ParseResult(
        parser="ai", kind=kind, shipments=list(shipments), source="ai", **kwargs
    )


def test_fill_suggestion() -> None:
    """Only the gaps are taken, with the parser's kind."""
    parser = _parsed(MailKind.IN_TRANSIT, tracking_number=NUMBER, carrier="ctt")
    ai = _ai(
        ParsedShipment(tracking_number=NUMBER, carrier="dpd", eta=ETA),
        kind=MailKind.OUT_FOR_DELIVERY,
        merchant="Other",
        items=("Lamp", "Rug"),
    )

    assert fill_suggestion(ai, {"eta", "items"}, parser) == Suggestion(
        kind=MailKind.IN_TRANSIT,
        eta_start=ETA.start,
        eta_end=ETA.end,
        items=("Lamp", "Rug"),
    )
    assert fill_suggestion(ai, {"items"}, parser) == Suggestion(
        kind=MailKind.IN_TRANSIT, items=("Lamp", "Rug")
    )


def test_fill_suggestion_number() -> None:
    """A missing number and carrier are filled when the AI found one of each."""
    parser = _result(MailKind.SHIPPED, order_numbers=("1001",))
    ai = _ai(ParsedShipment(tracking_number=NUMBER.lower(), carrier="ctt"))

    assert fill_suggestion(ai, SHIPPED_GAPS, parser) == Suggestion(
        kind=MailKind.SHIPPED, carrier="ctt", tracking_numbers=(NUMBER,)
    )


@pytest.mark.parametrize(
    "ai",
    [
        None,
        _ai(kind=MailKind.NOT_PARCEL),
        _ai(ParsedShipment(tracking_number=OTHER_NUMBER, eta=ETA)),
        _ai(
            ParsedShipment(tracking_number=NUMBER, eta=ETA),
            ParsedShipment(tracking_number=OTHER_NUMBER, eta=ETA),
        ),
        _ai(ParsedShipment(tracking_number=NUMBER)),
        _ai(
            ParsedShipment(eta=ETA),
            ParsedShipment(eta=Eta(start=date(2026, 11, 20), end=date(2026, 11, 20))),
        ),
    ],
    ids=["failed", "not_parcel", "other_number", "two_numbers", "nothing", "two_dates"],
)
def test_no_fill_suggestion(ai: ParseResult | None) -> None:
    """Nothing is filled from an answer about another parcel or an unclear one."""
    parser = _parsed(MailKind.SHIPPED, tracking_number=NUMBER)

    assert fill_suggestion(ai, {"eta", "items"}, parser) is None


def test_fill_contribution() -> None:
    """A fill adds only its values, to the parcel of the e-mail's parser result."""
    suggestion = Suggestion(
        kind=MailKind.SHIPPED,
        eta_start=ETA.start,
        eta_end=ETA.end,
        items=("Lamp",),
        carrier="ctt",
        tracking_numbers=(NUMBER,),
    )

    fill = fill_contribution(
        suggestion, message_hash="abc", time=SENT, owner="person.one", label="Loja"
    )

    assert fill is not None
    assert fill.anchor == "msg:abc#0"
    origin = fill.origin
    assert origin.id == fill_origin_id("abc") == "msg:abc#ai"
    assert (origin.source, origin.message, origin.owners) == (
        Source.AI,
        "abc",
        ("person.one",),
    )
    assert (origin.carrier, origin.tracking_number, origin.items) == (
        "ctt",
        NUMBER,
        ("Lamp",),
    )
    assert origin.merchant is None
    assert not origin.confirmed
    [event] = fill.events
    assert (event.status, event.kind, event.eta, event.time) == (None, None, ETA, SENT)
    assert (
        fill_contribution(
            Suggestion(kind=MailKind.SHIPPED), message_hash="abc", time=SENT
        )
        is None
    )


ORDER_PAGE = "https://www.loja-exemplo.example/conta/pedido/PE000001"
ORDER_LINKS = (
    Link("https://www.loja-exemplo.example/", "Loja Exemplo"),
    Link(ORDER_PAGE, "Ver pedido"),
)


def _order_links(
    result: ParseResult,
    *,
    label: str = "loja-exemplo.example",
    source: Source = Source.PARSER,
    links: tuple[Link, ...] = ORDER_LINKS,
) -> list[str | None]:
    contributions = result_contributions(
        result,
        message_hash="abc",
        time=SENT,
        source=source,
        label=label,
        links=links,
    )
    return [contribution.origin.order_link for contribution in contributions]


@pytest.mark.parametrize("kind", [MailKind.SHIPPED, MailKind.IN_TRANSIT])
@pytest.mark.parametrize("source", [Source.PARSER, Source.AI])
def test_order_link_kept(kind: MailKind, source: Source) -> None:
    """A shop's package on its way without a number keeps its order page."""
    result = _result(kind, ParsedShipment(), order_numbers=("1001",))
    assert _order_links(result, source=source) == [ORDER_PAGE]


def test_order_link_for_each_package() -> None:
    """Each package of a shop's e-mail without numbers keeps the order page."""
    result = _result(
        MailKind.SHIPPED,
        ParsedShipment(items=("Mug",)),
        ParsedShipment(items=("Plate",), kind=MailKind.DELIVERED),
        ParsedShipment(items=("Bowl",)),
    )
    assert _order_links(result) == [ORDER_PAGE, None, ORDER_PAGE]


@pytest.mark.parametrize(
    ("result", "label", "source", "links"),
    [
        (
            _result(MailKind.SHIPPED, ParsedShipment(tracking_number=NUMBER)),
            None,
            None,
            None,
        ),
        (
            _result(
                MailKind.SHIPPED,
                ParsedShipment(items=("Mug",)),
                ParsedShipment(tracking_number=NUMBER, items=("Plate",)),
            ),
            None,
            None,
            None,
        ),
        (
            _result(MailKind.SHIPPED, ParsedShipment(amazon_shipment_id="Mx8Rb")),
            None,
            None,
            None,
        ),
        (_result(MailKind.ORDER, order_numbers=("1001",)), None, None, None),
        (_result(MailKind.DELIVERED, ParsedShipment()), None, None, None),
        (_result(MailKind.SHIPPED, ParsedShipment()), "ctt.pt", None, None),
        (_result(MailKind.SHIPPED, ParsedShipment()), "amazon.es", None, None),
        (_result(MailKind.SHIPPED, ParsedShipment()), "gmail.com", None, None),
        (_result(MailKind.SHIPPED, ParsedShipment()), "", None, None),
        (_result(MailKind.SHIPPED, ParsedShipment()), None, Source.MANUAL, None),
        (_result(MailKind.SHIPPED, ParsedShipment()), None, None, ()),
        (
            _result(MailKind.SHIPPED, ParsedShipment()),
            None,
            None,
            (Link(ORDER_PAGE, "Unsubscribe"),),
        ),
    ],
    ids=[
        "number",
        "number_in_another_package",
        "amazon_shipment",
        "order",
        "delivered",
        "carrier",
        "amazon",
        "free_mail",
        "no_sender",
        "manual",
        "no_links",
        "no_order_link",
    ],
)
def test_no_order_link(
    result: ParseResult,
    label: str | None,
    source: Source | None,
    links: tuple[Link, ...] | None,
) -> None:
    """Only a shop's news without any number keeps a link."""
    order_links = _order_links(
        result,
        label="loja-exemplo.example" if label is None else label,
        source=source or Source.PARSER,
        links=ORDER_LINKS if links is None else links,
    )
    assert order_links
    assert not any(order_links)
