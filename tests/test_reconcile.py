"""Tests for reconciling whole parcels, inferred deliveries and the repair.

Also how e-mails about one of an order's packages find that package.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Generator, Iterable
from dataclasses import replace
from datetime import UTC, date, datetime, time as dt_time, timedelta
from itertools import permutations
import json
from types import SimpleNamespace
from typing import Any

from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.const import (
    REASON_AI_FILL,
    REASON_AI_SUGGESTION,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.convert import fill_contribution
from custom_components.parcels.dedup import (
    AMAZON_CATCH_UP,
    AMAZON_LINKS_KEY,
    AMAZON_REPAIR_KEY,
    BOX_QUESTIONS_KEY,
    FRAGMENT_REPAIR_KEY,
    INFERRED_REPAIR_KEY,
    KEPT_APART,
    ORDER_NEWS_READ,
    ORDER_NEWS_REPAIR_KEY,
    ORDER_NEWS_WAITS,
    PLACEHOLDER_REPAIR_KEY,
    REASON_AMAZON_TRACKING,
    REASON_BOX_MORE,
    REASON_RELAY,
    REASON_SAME_MERCHANT,
    REASON_SAME_MERCHANT_DAY,
    REASON_SAME_MERCHANT_DOMAIN,
    REASON_SAME_MERCHANT_ETA,
    REASON_SAME_NUMBER,
    REASON_SAME_ORDER,
    REASON_SAME_REFERENCE,
    RELAY_LINKS_KEY,
    REPAIR_VERSION,
    SIZE_REPAIR_KEY,
    AmazonEvidence,
    Applied,
    Contribution,
    DedupError,
    MergeSuggestion,
    Reconciled,
    _may_hold,
    _pair_by_relay,
    _same_place,
    accept_suggestion,
    amazon_contradicts,
    amazon_disagree,
    amazon_evidence,
    apply_contribution,
    archive_parcel,
    boxes_of_day,
    dismiss_suggestion,
    fill_shop,
    hand_delivery_events,
    held_order_news,
    infer_deliveries,
    keep_apart,
    kept_apart_from,
    manual_origin_id,
    mark_delivered,
    mark_not_mine,
    merge_by_hand,
    merge_parcels,
    order_parcels,
    reconcile,
    relay_tie_count,
    remove_message,
    repair_store,
    split_parcel,
    told_with_their_box,
    unarchive_parcel,
    undo_auto_merge,
    undo_delivery,
    undo_hand_merge,
    update_parcel,
    waiting_order_news,
)
from custom_components.parcels.export import parcel_row
from custom_components.parcels.models import (
    AutoMerge,
    HandMerge,
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    ReviewItem,
    Source,
    Suggestion,
    dt_to_str,
    order_key,
)
from custom_components.parcels.parsers.base import Eta
from custom_components.parcels.parsers.tracking import tracking_url
from custom_components.parcels.quiet import infer_quiet_deliveries
from custom_components.parcels.siblings import infer_shipment_deliveries
from custom_components.parcels.views import (
    SYSTEM_VIEWER,
    Viewer,
    details,
    parcel_json,
    shipment_groups,
)

from .factories import contribution

ORDER_1 = "171-0000001-0000001"
ORDER_2 = "171-0000002-0000002"
ORDER_3 = "171-0000003-0000003"
ORDER_4 = "171-0000004-0000004"
CTT_1 = "EX123456789012"
CTT_2 = "EX123456789013"
SHOP = "bricolage-exemplo.example"
SHOP_NAME = "Bricolage Exemplo"
SHOP_ORDER = "5180001234"
SELLER_SHOP = "loja-exemplo.example"
AMAZON_LOGISTICS = "TBA123456789012"
GLS = ("61234567890123", "61234567890124", "61234567890125")
LM = "leroymerlin.pt"
LM_NAME = "Leroy Merlin"
LM_ORDER = "51800012"
ENVIO = "1234567890"
LM_SELLER = "Loja Exemplo (Exemplo Lda)"
CEX = "3230000000000001"
MUG = "Caneca Exemplo de cerâmica, 350 ml, pack de 2"
LAMP = "Candeeiro Exemplo de secretária, LED, 5 W"
POT = "Vaso Exemplo para plantas, 20 cm"
SHARED = "Pilhas Exemplo AA, pack de 8"
RECOMMENDED = (
    "Chávenas Exemplo para expresso...",
    "Toalhas de mesa Exemplo, 2 un...",
    "Sacos do lixo Exemplo, 30 l...",
)


@pytest.fixture(autouse=True)
def lisbon() -> Generator[None]:
    """Use the Lisbon time zone for local dates."""
    previous = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(dt_util.get_time_zone("Europe/Lisbon"))
    yield
    dt_util.set_default_time_zone(previous)


class _Weekdays:
    """Monday to Friday, for the details' estimates and attention."""

    def is_working_day(self, day: date) -> bool:
        """Return True on a weekday."""
        return day.weekday() < 5


WEEKDAYS = _Weekdays()


def _nov(day: int, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(2026, 11, day, hour, minute, tzinfo=UTC)


_DAYS_40 = timedelta(days=40)
_SECONDS_30 = timedelta(seconds=30)

# The first sync of a mailbox reads every e-mail at once.
SYNC = _nov(9, 13)


def _eta(start: int, end: int | None = None) -> Eta:
    return Eta(start=date(2026, 11, start), end=date(2026, 11, end or start))


def _apply(
    data: ParcelsData, contrib: Contribution, now: datetime | None = None
) -> str:
    applied = apply_contribution(data, contrib, now or contrib.origin.time)
    assert applied.parcel_id
    return applied.parcel_id


def _ctt(origin_id: str, number: str, kind: MailKind, when: datetime) -> Contribution:
    """A carrier's e-mail about a parcel from Amazon: no order number."""
    return contribution(
        origin_id,
        kind=kind,
        time=when,
        carrier="ctt_expresso",
        number=number,
        merchant="Amazon",
        label="cttexpresso.pt",
    )


def _amazon(
    origin_id: str, order: str, when: datetime, eta: Eta | None, **kwargs: Any
) -> Contribution:
    """Amazon's "shipped" e-mail: an order number and no carrier number."""
    return contribution(
        origin_id,
        time=when,
        merchant="Amazon.es",
        orders=[order],
        eta=eta,
        label="amazon.es",
        **kwargs,
    )


def _shop_order(
    origin_id: str, when: datetime, order: str = SHOP_ORDER
) -> Contribution:
    """A shop's "shipped" e-mail without a tracking number."""
    return contribution(
        origin_id,
        time=when,
        merchant=SHOP_NAME,
        orders=[order],
        eta=_eta(25),
        label=SHOP,
    )


def _shop_gls(
    origin_id: str, number: str, when: datetime, eta: Eta | None = None
) -> Contribution:
    """A carrier notice the shop sends from its domain under the carrier's name."""
    return contribution(
        origin_id,
        kind=MailKind.IN_TRANSIT,
        time=when,
        merchant="GLS PT Informa",
        number=number,
        eta=eta or _eta(23),
        label=SHOP,
    )


def _gls(origin_id: str, number: str, when: datetime, **kwargs: Any) -> Contribution:
    """GLS's own e-mail about a parcel."""
    return contribution(
        origin_id,
        kind=MailKind.IN_TRANSIT,
        time=when,
        carrier="gls",
        number=number,
        eta=_eta(23),
        label="gls-group.eu",
        **kwargs,
    )


def _lm(
    origin_id: str, when: datetime, kind: MailKind = MailKind.SHIPPED, **kwargs: Any
) -> Contribution:
    """Leroy Merlin's own e-mail about an order: no tracking number."""
    return contribution(
        origin_id,
        kind=kind,
        time=when,
        merchant=LM_NAME,
        orders=[LM_ORDER],
        label=LM,
        **kwargs,
    )


def _lm_gls(
    origin_id: str, number: str, when: datetime, eta: Eta | None = None
) -> Contribution:
    """A GLS notice Leroy Merlin sends from its own domain, which it names."""
    return contribution(
        origin_id,
        time=when,
        carrier="gls",
        number=number,
        merchant=LM_NAME,
        eta=eta or _eta(23),
        label=LM,
    )


def _lm_survey(
    origin_id: str, envio: str, when: datetime, *, confirmed: bool = False
) -> Contribution:
    """Leroy Merlin's survey about a delivered shipment: no day, no order."""
    return contribution(
        origin_id,
        kind=MailKind.DELIVERED,
        time=when,
        merchant=LM_NAME,
        reference=envio,
        seller=LM_SELLER,
        label=LM,
        attach_only=not confirmed,
        undated=True,
    )


def _error(func: Any, *args: Any) -> str:
    with pytest.raises(DedupError) as err:
        func(*args)
    return err.value.reason


def test_order_joins_carrier_delivery_of_its_day() -> None:
    """The shop's e-mail and the carrier's delivery that day are one parcel.

    Graph doesn't list e-mails in time order, so the carrier's parcel may
    already be delivered when the older shop e-mail is read.
    """
    data = ParcelsData()
    ctt = _apply(
        data, _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _nov(9, 9, 15)), SYNC
    )
    assert (
        _apply(data, _ctt("msg:c2#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)), SYNC)
        == ctt
    )
    amazon = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(9, 2, 5), _eta(9)), SYNC)
    assert amazon != ctt

    result = reconcile(data, SYNC)

    assert result.removed == {amazon}
    assert result.changed == {ctt}
    assert result.suggestions == []
    parcel = data.parcels[ctt]
    state = parcel.state
    assert state.status is ParcelStatus.DELIVERED
    assert state.merchant == "Amazon"
    assert state.carrier == "ctt_expresso"
    assert state.order_numbers == (ORDER_1,)
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT_DAY
    assert parcel.auto_merged.origin == "msg:a1#0"
    assert order_parcels(data, order_key("Amazon", ORDER_1)) == [parcel]

    split = undo_auto_merge(data, ctt, SYNC)
    assert split is not None
    assert set(split.origins) == {"msg:a1#0"}
    again = reconcile(data, SYNC)
    assert not again.removed
    assert again.suggestions == []
    assert len(data.parcels) == 2


def test_order_mail_after_the_delivery_stays_apart() -> None:
    """An order e-mail sent after the carrier delivered is another parcel."""
    data = ParcelsData()
    _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)), SYNC)
    _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(9, 12), _eta(9)), SYNC)

    result = reconcile(data, SYNC)

    assert not result.removed
    assert result.suggestions == []
    assert infer_deliveries(data, _nov(10, 8)) == set()


@pytest.mark.parametrize(
    ("delivered", "paired"), [(_nov(14, 11), False), (_nov(15, 16), True)]
)
def test_delivery_before_the_shipping_mail_stays_apart(
    delivered: datetime, paired: bool
) -> None:
    """A delivery made before the order shipped is another package.

    The order e-mail came days earlier, but the shipping e-mail tells when
    the package left: a delivery of an earlier day isn't even a suggestion.
    The day counts, not the hour, since e-mails come late.
    """
    data = ParcelsData()
    ctt = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, delivered))
    order = _amazon(
        "msg:a0#0", ORDER_1, _nov(12, 20), _eta(13, 17), kind=MailKind.ORDER
    )
    amazon = _apply(data, order)
    shipped = _amazon("msg:a1#0", ORDER_1, _nov(15, 8), _eta(15, 17))
    assert _apply(data, shipped) == amazon

    result = reconcile(data, _nov(15, 18))

    assert result.suggestions == []
    if paired:
        assert result.removed == {amazon}
        assert data.parcels[ctt].state.order_numbers == (ORDER_1,)
    else:
        assert not result.removed
        assert set(data.parcels) == {ctt, amazon}


def _paack_delivered(
    origin_id: str, number: str, merchant: str | None = None, **kwargs: Any
) -> Contribution:
    """Paack's e-mail about a parcel it delivered: the shop, if read, no order."""
    return contribution(
        origin_id,
        kind=MailKind.DELIVERED,
        time=_nov(25, 11),
        carrier="paack",
        number=number,
        merchant=merchant,
        label="paack.co",
        **kwargs,
    )


def test_fill_shop_names_the_shop_where_the_email_named_none() -> None:
    """Only the e-mail's own readings that name no shop, or the carrier, change."""
    data = ParcelsData()
    now = _nov(26, 9)
    unnamed = _apply(data, _paack_delivered("msg:p1#0", "Hx7Kp2Wd9_1"))
    assert _apply(
        data, _paack_delivered("msg:p1#ai", "Hx7Kp2Wd9_1", source=Source.AI)
    ) == (unnamed)
    carrier = _apply(data, _paack_delivered("msg:p1#1", "Hx7Kp2Wd9_2", "PAACK"))
    named = _apply(data, _paack_delivered("msg:p1#2", "Hx7Kp2Wd9_3", "Zara"))
    other = _apply(data, _paack_delivered("msg:p2#0", "Hx7Kp2Wd9_4"))

    assert fill_shop(data, "p1", SHOP_NAME, now) == {unnamed, carrier}

    merchants = {
        origin.id: origin.merchant
        for parcel in data.parcels.values()
        for origin in parcel.origins.values()
    }
    assert merchants == {
        "msg:p1#0": SHOP_NAME,
        "msg:p1#ai": None,
        "msg:p1#1": SHOP_NAME,
        "msg:p1#2": "Zara",
        "msg:p2#0": None,
    }
    assert [data.parcels[pid].state.merchant for pid in (unnamed, carrier)] == [
        SHOP_NAME,
        SHOP_NAME,
    ]
    assert data.parcels[unnamed].updated == now
    assert data.parcels[named].updated != now
    assert data.parcels[other].state.merchant is None
    assert fill_shop(data, "p1", SHOP_NAME, now) == set()


@pytest.mark.parametrize("apart", [False, True])
def test_shop_filled_in_pairs_the_box_unless_kept_apart(apart: bool) -> None:
    """Once Paack's box names the shop, it joins the shop's order of its day.

    Unless the user split them before: they stay apart.
    """
    data = ParcelsData()
    order = _apply(data, _shop_order("msg:o1#0", _nov(23, 20, 30)))
    box = _apply(data, _paack_delivered("msg:p1#0", "Hx7Kp2Wd9_1"))
    now = _nov(26, 9)
    assert not reconcile(data, now).removed
    if apart:
        keep_apart(data, data.parcels[order], data.parcels[box])

    assert fill_shop(data, "p1", SHOP_NAME, now) == {box}
    result = reconcile(data, now)

    assert data.parcels[box].state.merchant == SHOP_NAME
    if apart:
        assert not result.removed
        assert set(data.parcels) == {order, box}
    else:
        assert result.removed == {order}
        parcel = data.parcels[box]
        assert parcel.state.order_numbers == (SHOP_ORDER,)
        assert parcel.auto_merged is not None
        assert parcel.auto_merged.reason == REASON_SAME_MERCHANT_DAY


@pytest.mark.parametrize(
    "status", [ParcelStatus.DELIVERED, ParcelStatus.OUT_FOR_DELIVERY]
)
@pytest.mark.parametrize(
    ("seen", "paired"), [(_nov(9, 20), True), (_nov(12, 9), False)]
)
def test_news_of_an_unknown_day_pairs_nothing(
    status: ParcelStatus, seen: datetime, paired: bool
) -> None:
    """News without a date pairs by day, or infers a delivery, only on its day.

    It's placed on the day the parcel was expected. Seen that day, that's
    its day; seen days later, it may have happened on any day in between.
    """
    data = ParcelsData()
    ctt = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.IN_TRANSIT, _nov(8, 15)), SYNC)
    parcel = data.parcels[ctt]
    parcel.events.append(
        ParcelEvent(
            time=_nov(9) + timedelta(microseconds=10),
            source=Source.PARCELAPP,
            origin="pa:" + CTT_1,
            status=status,
            undated=True,
            by=seen,
        )
    )
    parcel.touch(seen)
    amazon = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(7, 2, 5), _eta(9)), seen)

    result = reconcile(data, seen)

    assert result.suggestions == []
    assert infer_deliveries(data, seen) == set()
    holder = next(p for p in data.parcels.values() if "msg:a1#0" in p.origins)
    assert ("msg:c1#0" in holder.origins) is paired
    if not paired:
        assert holder.id == amazon
        assert holder.state.status is ParcelStatus.SHIPPED


def test_same_day_groups_are_suggested() -> None:
    """Two orders and two deliveries on one day: the user picks the pairs."""
    data = ParcelsData()
    first = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 11)), SYNC)
    second = _apply(
        data, _ctt("msg:c2#0", CTT_2, MailKind.DELIVERED, _nov(9, 12)), SYNC
    )
    one = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(8, 1), _eta(9)), SYNC)
    two = _apply(data, _amazon("msg:a2#0", ORDER_2, _nov(8, 2), _eta(9)), SYNC)
    assert len(data.parcels) == 4

    result = reconcile(data, SYNC)

    assert not result.removed
    targets = sorted((first, second))
    assert [suggestion.parcel_id for suggestion in result.suggestions] == targets
    for suggestion in result.suggestions:
        assert suggestion.candidates == (one, two)
        assert suggestion.day == date(2026, 11, 9)
        assert suggestion.merchant == "Amazon"
        assert suggestion.reason == REASON_SAME_MERCHANT_DAY
    assert result.suggestions[0].id != result.suggestions[1].id

    dismiss_suggestion(data, targets[0], [one, two])
    result = reconcile(data, SYNC)
    assert [(s.parcel_id, s.candidates) for s in result.suggestions] == [
        (targets[1], (one, two))
    ]
    assert _error(dismiss_suggestion, data, "p_gone", []) == "unknown_parcel"


def _box_day(data: ParcelsData) -> tuple[str, dict[str, str]]:
    """A carrier's box out for delivery on 9 November, for Amazon, and the
    shop's orders: three shipped with it that day, one due the next day,
    two only placed, and one shipped with another carrier."""
    orders = [
        *(
            (f"today{n}", _eta(9), MailKind.SHIPPED, "correos_express")
            for n in (1, 2, 3)
        ),
        ("tomorrow", _eta(10), MailKind.SHIPPED, "correos_express"),
        ("placed", _eta(9), MailKind.ORDER, None),
        ("placed-later", _eta(11), MailKind.ORDER, None),
        ("other-carrier", _eta(9), MailKind.SHIPPED, "ctt"),
    ]
    names: dict[str, str] = {}
    for n, (name, eta, kind, carrier) in enumerate(orders, start=1):
        order = f"171-000000{n}-000000{n}"
        contrib = _amazon(
            f"msg:a{n}#0", order, _nov(7, n), eta, kind=kind, carrier=carrier
        )
        names[_apply(data, contrib)] = name
    box = _apply(
        data,
        contribution(
            "msg:b1#0",
            kind=MailKind.OUT_FOR_DELIVERY,
            time=_nov(9, 8),
            carrier="correos_express",
            number="3230007200000101",
            merchant="AMAZON EU SARL SUCURSAL EN ESPAÑA",
            label="correosexpress.com",
            eta=_eta(9),
        ),
    )
    names[box] = "box"
    return box, names


def test_a_box_question_lists_the_orders_that_may_be_in_it() -> None:
    """The question about a box lists only the shop's orders that have
    shipped and were expected on its day or before, with its carrier when
    they name one (#45)."""
    data = ParcelsData()
    box, names = _box_day(data)

    (question,) = reconcile(data, _nov(9, 9)).suggestions

    assert question.parcel_id == box
    assert question.reason == REASON_SAME_MERCHANT_DAY
    assert [names[pid] for pid in question.candidates] == ["today1", "today2", "today3"]


def test_a_box_question_stays_for_its_other_orders_until_done() -> None:
    """After one order is merged into a box, the question stays for its
    other orders, each can be merged too, and Done keeps the rest apart
    (#45)."""
    data = ParcelsData()
    box, names = _box_day(data)
    (question,) = reconcile(data, _nov(9, 9)).suggestions

    accept_suggestion(data, box, question.candidates[0], _nov(9, 10), question)
    (more,) = reconcile(data, _nov(9, 10)).suggestions
    assert (more.parcel_id, more.reason) == (box, REASON_BOX_MORE)
    assert [names[pid] for pid in more.candidates] == ["today2", "today3"]

    accept_suggestion(data, box, more.candidates[0], _nov(9, 11), more)
    (last,) = reconcile(data, _nov(9, 11)).suggestions
    assert [names[pid] for pid in last.candidates] == ["today3"]
    assert len(data.parcels[box].state.order_numbers) == 2

    dismiss_suggestion(data, box, last.candidates)
    assert reconcile(data, _nov(9, 12)).suggestions == []
    assert data.engine[BOX_QUESTIONS_KEY] == {}


def test_a_box_question_waits_while_the_box_is_put_away() -> None:
    """Archived, a box asks nothing; back, it asks again about the orders
    still open (#51)."""
    data = ParcelsData()
    box, names = _box_day(data)
    (question,) = reconcile(data, _nov(9, 9)).suggestions
    accept_suggestion(data, box, question.candidates[0], _nov(9, 10), question)

    archive_parcel(data, box, _nov(9, 11))
    assert reconcile(data, _nov(9, 11)).suggestions == []
    unarchive_parcel(data, box, _nov(9, 12))
    (again,) = reconcile(data, _nov(9, 12)).suggestions

    assert (again.parcel_id, again.reason) == (box, REASON_BOX_MORE)
    assert [names[pid] for pid in again.candidates] == ["today2", "today3"]


def test_undo_takes_back_the_orders_merged_into_a_box_by_hand() -> None:
    """The orders merged into a box from its question leave on Undo, each as
    a parcel of its own, kept apart from the box, which keeps its ID (#49).

    The question then asks only about the order nobody answered.
    """
    data = ParcelsData()
    box, names = _box_day(data)
    (question,) = reconcile(data, _nov(9, 9)).suggestions
    accept_suggestion(data, box, question.candidates[0], _nov(9, 10), question)
    (more,) = reconcile(data, _nov(9, 10)).suggestions
    accept_suggestion(data, box, more.candidates[0], _nov(9, 11), more)
    merged = data.parcels[box]
    assert merged.hand_merged is not None
    assert len(merged.hand_merged.groups) == 2

    first = undo_hand_merge(data, box, _nov(9, 12))

    assert first is not None
    assert merged.hand_merged is None
    assert merged.state.order_numbers == ()
    back = [
        parcel
        for parcel in data.parcels.values()
        if parcel.id not in names and parcel.id != box
    ]
    assert first in back
    assert sorted(len(parcel.state.order_numbers) for parcel in back) == [1, 1]
    assert all(kept_apart_from(data, parcel.origins, merged) for parcel in back)
    (last,) = reconcile(data, _nov(9, 13)).suggestions
    assert [names[pid] for pid in last.candidates] == ["today3"]


def _order_mail(origin: str, order: str, shop: str, **fields: Any) -> Contribution:
    """Return a shop's e-mail about an order without a tracking number."""
    return contribution(
        origin,
        orders=[order],
        merchant=shop,
        label=f"{shop.lower().replace(' ', '')}.pt",
        **fields,
    )


@pytest.mark.parametrize("one", [False, True], ids=["all", "one-order"])
def test_undo_of_a_merge_by_hand_sends_later_news_with_its_own_order(
    one: bool,
) -> None:
    """Order B merged by hand into order A; B's shop then says B came. Undo,
    of all or of B alone, takes that e-mail with B: A isn't delivered by
    another's news, and B keeps its delivery (#49 review 5)."""
    data = ParcelsData()
    a = _apply(data, _order_mail("msg:a#0", "#EX100", "Loja A", time=_nov(9, 8)))
    b = _apply(data, _order_mail("msg:b#0", "#EX200", "Loja B", time=_nov(9, 9)))
    extra = ()
    if one:
        extra = (_apply(data, _order_mail("msg:c#0", "#EX300", "Loja C")),)
    merge_by_hand(data, a, [b, *extra], _nov(9, 10))
    late = _order_mail(
        "msg:b2#0", "#EX200", "Loja B", kind=MailKind.DELIVERED, time=_nov(9, 11)
    )
    assert _apply(data, late, _nov(9, 11)) == a

    back = undo_hand_merge(data, a, _nov(9, 12), {"msg:b#0"} if one else None)
    reconcile(data, _nov(9, 13))

    assert back is not None
    assert sorted(back.origins) == ["msg:b#0", "msg:b2#0"]
    assert back.state.status is ParcelStatus.DELIVERED
    assert data.parcels[a].state.status is not ParcelStatus.DELIVERED
    assert "msg:b2#0" not in data.parcels[a].origins


def test_later_news_naming_the_parcel_that_stays_stays() -> None:
    """News after the merge naming the order that keeps the parcel stays with
    it, as does news naming no side's order (#49 review 5)."""
    data = ParcelsData()
    a = _apply(data, _order_mail("msg:a#0", "#EX100", "Loja A", time=_nov(9, 8)))
    b = _apply(data, _order_mail("msg:b#0", "#EX200", "Loja B", time=_nov(9, 9)))
    merge_by_hand(data, a, [b], _nov(9, 10))
    late = _order_mail(
        "msg:a2#0", "#EX100", "Loja A", kind=MailKind.DELIVERED, time=_nov(9, 11)
    )
    _apply(data, late, _nov(9, 11))

    back = undo_hand_merge(data, a, _nov(9, 12))

    assert back is not None
    assert sorted(back.origins) == ["msg:b#0"]
    assert sorted(data.parcels[a].origins) == ["msg:a#0", "msg:a2#0"]


ALEX_ID = "person.alex"
SAM_ID = "person.sam"


@pytest.mark.parametrize(
    ("target", "other", "after"),
    [
        # Sam's shared parcel merged into his private one.
        ((SAM_ID, True), (SAM_ID, False), None),
        # Alex's private parcel merged into Sam's shared one.
        ((SAM_ID, False), (ALEX_ID, True), None),
        # Alex's and Sam's private parcels.
        ((SAM_ID, True), (ALEX_ID, True), None),
        # The user made the merged parcel shared since: both are.
        ((SAM_ID, True), (ALEX_ID, True), False),
    ],
    ids=["shared-into-private", "private-into-shared", "two-private", "changed"],
)
def test_undo_of_a_merge_by_hand_gives_back_privacy_and_people(
    target: tuple[str, bool], other: tuple[str, bool], after: bool | None
) -> None:
    """Undo gives each side back whether it was private, its owners and who
    the user said it is for; a change the user made after the merge counts
    for both. The record survives storage (#49 review 5)."""
    data = ParcelsData()
    first = contribution(
        "msg:g#0",
        carrier="gls",
        number="12345678901",
        owner=target[0],
        private=target[1],
    )
    second = contribution(
        "msg:d#0",
        carrier="dpd",
        number="05342222222222",
        owner=other[0],
        private=other[1],
    )
    t = _apply(data, first, _nov(9, 8))
    o = _apply(data, second, _nov(9, 9))
    data.parcels[t].recipient_no = (ALEX_ID,)
    data.parcels[o].recipient_yes = SAM_ID
    merged = merge_by_hand(data, t, [o], _nov(9, 10))
    assert merged.hand_merged is not None
    assert HandMerge.from_dict(merged.hand_merged.as_dict()) == merged.hand_merged
    if after is not None:
        merged.private, merged.private_owners = after, None
        merged.touch(_nov(9, 11))

    back = undo_hand_merge(data, t, _nov(9, 12))

    assert back is not None
    stayed = data.parcels[t]
    for parcel, (owner, private) in ((stayed, target), (back, other)):
        if after is not None:
            private = after
        assert (parcel.private, parcel.private_owners) == (
            private,
            (owner,) if private else None,
        )
        assert owner in parcel.state.owners
    assert (stayed.recipient_yes, stayed.recipient_no) == (None, (ALEX_ID,))
    assert (back.recipient_yes, back.recipient_no) == (SAM_ID, ())


@pytest.mark.parametrize("target_private", [False, True], ids=["shared", "private"])
@pytest.mark.parametrize("other_private", [False, True], ids=["shared", "private"])
def test_a_merge_by_hand_survives_a_restart_with_every_side(
    target_private: bool, other_private: bool
) -> None:
    """The record keeps each side, the parcel's own and what came right
    after, also a shared one without people, through the store: an Undo
    after a restart gives each back (#49 review 5)."""
    data = ParcelsData()
    t = _apply(
        data,
        contribution(
            "msg:g#0",
            carrier="gls",
            number="12345678901",
            owner=SAM_ID,
            private=target_private,
        ),
        _nov(9, 8),
    )
    o = _apply(
        data,
        contribution(
            "msg:d#0",
            carrier="dpd",
            number="05342222222222",
            owner=ALEX_ID,
            private=other_private,
        ),
        _nov(9, 9),
    )
    record = merge_by_hand(data, t, [o], _nov(9, 10)).hand_merged
    assert record is not None
    assert record.base is not None
    assert record.after is not None
    assert all(side is not None for side in record.sides)

    data = ParcelsData.from_dict(json.loads(json.dumps(data.as_dict())))
    assert data.parcels[t].hand_merged == record
    back = undo_hand_merge(data, t, _nov(9, 12))

    assert back is not None
    for parcel, owner, private in (
        (data.parcels[t], SAM_ID, target_private),
        (back, ALEX_ID, other_private),
    ):
        assert (parcel.private, parcel.private_owners) == (
            private,
            (owner,) if private else None,
        )
        assert parcel.state.owners == (owner,)


@pytest.mark.parametrize("later", [False, True], ids=["brought", "with-later-news"])
def test_splitting_what_a_merge_by_hand_brought_is_its_undo(later: bool) -> None:
    """Split of exactly the e-mails one merge by hand brought, or the part
    its Undo takes, gives them back their privacy and people, and the
    parcel that stays its own, as that Undo does; they stay apart (#49
    review 5). A split of anything else stays a split."""
    data = ParcelsData()
    t = _apply(
        data,
        contribution("msg:g#0", carrier="gls", number="12345678901", owner=SAM_ID),
        _nov(9, 8),
    )
    o = _apply(
        data,
        contribution(
            "msg:d#0",
            carrier="dpd",
            number="05342222222222",
            owner=ALEX_ID,
            private=True,
        ),
        _nov(9, 9),
    )
    data.parcels[o].recipient_yes = ALEX_ID
    merge_by_hand(data, t, [o], _nov(9, 10))
    moving = ["msg:d#0"]
    if later:
        news = contribution(
            "msg:d2#0",
            kind=MailKind.OUT_FOR_DELIVERY,
            carrier="dpd",
            number="05342222222222",
            owner=ALEX_ID,
            time=_nov(9, 11),
        )
        assert _apply(data, news, _nov(9, 11)) == t
        moving.append("msg:d2#0")
    assert data.parcels[t].private

    new = split_parcel(data, t, moving, _nov(9, 12))
    reconcile(data, _nov(9, 13))

    stayed = data.parcels[t]
    assert sorted(new.origins) == sorted(moving)
    assert (stayed.private, stayed.private_owners) == (False, None)
    assert (new.private, new.private_owners, new.recipient_yes) == (
        True,
        (ALEX_ID,),
        ALEX_ID,
    )
    assert stayed.hand_merged is None
    assert set(data.parcels) == {t, new.id}

    data = ParcelsData()
    t = _apply(
        data,
        contribution("msg:g#0", carrier="gls", number="12345678901", owner=SAM_ID),
        _nov(9, 8),
    )
    o = _apply(
        data,
        contribution(
            "msg:d#0",
            carrier="dpd",
            number="05342222222222",
            owner=ALEX_ID,
            private=True,
        ),
        _nov(9, 9),
    )
    merge_by_hand(data, t, [o], _nov(9, 10))
    new = split_parcel(data, t, ["msg:g#0"], _nov(9, 12))
    assert (new.private, data.parcels[t].private) == (True, True)


def test_not_mine_said_after_a_merge_by_hand_counts_for_both_sides() -> None:
    """Not mine, said of the merged parcel, is said of each parcel its Undo
    takes out too, as a privacy choice made after the merge is; through the
    store as well (#53)."""
    data = ParcelsData()
    t = _apply(
        data,
        contribution("msg:g#0", carrier="gls", number="12345678901", owner=SAM_ID),
        _nov(9, 8),
    )
    o = _apply(
        data,
        contribution("msg:d#0", carrier="dpd", number="05342222222222", owner=ALEX_ID),
        _nov(9, 9),
    )
    merge_by_hand(data, t, [o], _nov(9, 10))
    mark_not_mine(data, t, _nov(9, 11))
    data = ParcelsData.from_dict(json.loads(json.dumps(data.as_dict())))

    back = undo_hand_merge(data, t, _nov(9, 12))

    assert back is not None
    for parcel in (data.parcels[t], back):
        assert parcel.not_mine
        assert parcel.archived is not None


@pytest.mark.parametrize("archived", [False, True], ids=["open", "archived"])
def test_not_mine_said_before_a_merge_by_hand_goes_back_with_its_parcel(
    archived: bool,
) -> None:
    """Alex's parcel, Not mine, merged into Sam's: Undo gives it back Not
    mine and archived, and Sam's parcel as it was, archived only when it was;
    through the store as well (#53)."""
    data = ParcelsData()
    t = _apply(
        data,
        contribution("msg:g#0", carrier="gls", number="12345678901", owner=SAM_ID),
        _nov(9, 8),
    )
    o = _apply(
        data,
        contribution("msg:d#0", carrier="dpd", number="05342222222222", owner=ALEX_ID),
        _nov(9, 9),
    )
    mark_not_mine(data, o, _nov(9, 10))
    if archived:
        archive_parcel(data, t, _nov(9, 10))
    merge_by_hand(data, t, [o], _nov(9, 11))
    assert data.parcels[t].not_mine
    data = ParcelsData.from_dict(json.loads(json.dumps(data.as_dict())))

    back = undo_hand_merge(data, t, _nov(9, 12))

    assert back is not None
    assert (back.not_mine, back.archived is not None) == (True, True)
    stayed = data.parcels[t]
    assert (stayed.not_mine, stayed.archived is not None) == (False, archived)


def test_undo_of_one_parcel_gives_back_its_privacy_and_keeps_the_rest() -> None:
    """Undo of Alex's private parcel alone: it's Alex's again, and Sam's
    parcel with the other one merged in stays shared (#49 review 5)."""
    data = ParcelsData()
    t = _apply(
        data,
        contribution("msg:g#0", carrier="gls", number="12345678901", owner=SAM_ID),
        _nov(9, 8),
    )
    p = _apply(
        data,
        contribution(
            "msg:d#0",
            carrier="dpd",
            number="05342222222222",
            owner=ALEX_ID,
            private=True,
        ),
        _nov(9, 9),
    )
    q = _apply(
        data,
        contribution("msg:c#0", carrier="ctt", number="RR123456785PT", owner=SAM_ID),
        _nov(9, 9),
    )
    merge_by_hand(data, t, [p, q], _nov(9, 10))
    assert data.parcels[t].private

    back = undo_hand_merge(data, t, _nov(9, 12), {"msg:d#0"})

    assert back is not None
    assert (back.private, back.private_owners) == (True, (ALEX_ID,))
    stayed = data.parcels[t]
    assert (stayed.private, stayed.private_owners) == (False, None)
    assert sorted(stayed.origins) == ["msg:c#0", "msg:g#0"]
    assert stayed.hand_merged is not None
    last = undo_hand_merge(data, t, _nov(9, 13))
    assert last is not None
    assert (last.private, data.parcels[t].private) == (False, False)


def test_accepting_a_suggestion_merges() -> None:
    """An accepted suggestion merges; two tracking numbers never do."""
    data = ParcelsData()
    first = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 11)), SYNC)
    second = _apply(
        data, _ctt("msg:c2#0", CTT_2, MailKind.DELIVERED, _nov(9, 12)), SYNC
    )
    order = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(8, 1), _eta(9)), SYNC)

    result = reconcile(data, SYNC)

    assert not result.removed
    assert sorted(s.parcel_id for s in result.suggestions) == sorted((first, second))
    assert all(s.candidates == (order,) for s in result.suggestions)

    assert _error(accept_suggestion, data, first, first, SYNC) == "merge_needs_two"
    assert _error(accept_suggestion, data, first, "p_gone", SYNC) == "unknown_parcel"
    assert _error(accept_suggestion, data, first, second, SYNC) == "cannot_merge"

    merged = accept_suggestion(data, first, order, SYNC)
    assert merged.id == first
    assert merged.auto_merged is None
    assert order not in data.parcels
    assert merged.state.order_numbers == (ORDER_1,)
    assert reconcile(data, SYNC).suggestions == []


def test_shop_shipments_absorb_the_order() -> None:
    """A shop's carrier notices name the carrier and absorb the order's parcel."""
    data = ParcelsData()
    order = _apply(data, _shop_order("msg:o1#0", _nov(20, 20, 30)))
    shipments = [
        _apply(data, _shop_gls(f"msg:g{index}#0", number, _nov(21, 17, 40 + index)))
        for index, number in enumerate(GLS)
    ]
    assert len({order, *shipments}) == 4
    for parcel_id, number in zip(shipments, GLS, strict=True):
        state = data.parcels[parcel_id].state
        assert state.carrier == "gls"
        assert state.tracking_url == tracking_url("gls", number)
        assert state.merchant == SHOP_NAME

    result = reconcile(data, _nov(21, 19))

    assert result.removed == {order}
    assert result.suggestions == []
    parcel = data.parcels[shipments[0]]
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT_DOMAIN
    assert parcel.auto_merged.origin == "msg:o1#0"
    assert parcel.state.order_numbers == (SHOP_ORDER,)
    assert parcel.state.carrier == "gls"
    assert parcel.state.merchant == SHOP_NAME
    assert parcel.state.eta == _eta(23)
    assert len(data.parcels) == 3


def test_shop_named_once_its_name_is_known() -> None:
    """A carrier brand never names the shop; its domain does until the name."""
    data = ParcelsData()
    shipment = _apply(data, _shop_gls("msg:g1#0", GLS[0], _nov(21, 17, 40)), SYNC)
    state = data.parcels[shipment].state
    assert state.carrier == "gls"
    assert state.merchant == SHOP
    order = _apply(data, _shop_order("msg:o1#0", _nov(20, 20, 30)), SYNC)
    assert order != shipment

    result = reconcile(data, _nov(21, 19))

    assert result.removed == {order}
    assert result.changed == {shipment}
    assert data.parcels[shipment].state.merchant == SHOP_NAME
    assert data.parcels[shipment].state.order_numbers == (SHOP_ORDER,)


def test_shop_with_two_open_orders_gets_a_suggestion() -> None:
    """With two orders that could be the shipment, the user decides."""
    data = ParcelsData()
    first = _apply(data, _shop_order("msg:o1#0", _nov(20, 20, 30)))
    second = _apply(data, _shop_order("msg:o2#0", _nov(20, 22), order="5180005678"))
    shipment = _apply(data, _shop_gls("msg:g1#0", GLS[0], _nov(21, 17, 40)))

    result = reconcile(data, _nov(21, 19))

    assert not result.removed
    assert [
        (s.parcel_id, s.candidates, s.day, s.reason) for s in result.suggestions
    ] == [(shipment, (first, second), None, REASON_SAME_MERCHANT_DOMAIN)]


def test_shop_packages_are_one_shipment() -> None:
    """A shop's packages sent together are one shipment; each stays a parcel.

    Eight GLS packages of one order, in e-mails the shop sends under GLS's
    name, one of them about two packages. Half come a day later.
    """
    data = ParcelsData()
    order = _apply(data, _shop_order("msg:o1#0", _nov(20, 20, 30)))
    packages = {
        _apply(data, _shop_gls(origin_id, number, when, _eta(day))): day
        for origin_id, number, when, day in (
            ("msg:g1#0", "61000012310052", _nov(21, 17, 40), 23),
            ("msg:g1#1", "61000012310056", _nov(21, 17, 40), 23),
            ("msg:g2#0", "61000012310071", _nov(21, 17, 41), 23),
            ("msg:g3#0", "61000012310089", _nov(21, 17, 42), 23),
            ("msg:g4#0", "61000012310093", _nov(22, 2, 35), 22),
            ("msg:g5#0", "61000012310108", _nov(22, 2, 43), 22),
            ("msg:g6#0", "61000012310117", _nov(22, 2, 52), 22),
            ("msg:g7#0", "61000012310125", _nov(22, 3, 5), 22),
        )
    }
    assert len(packages) == 8

    result = reconcile(data, _nov(22, 5))

    assert result.removed == {order}
    assert set(data.parcels) == set(packages)
    for parcel_id, day in packages.items():
        state = data.parcels[parcel_id].state
        assert (state.carrier, state.merchant, state.eta) == (
            "gls",
            SHOP_NAME,
            _eta(day),
        )
    (absorbed,) = (
        parcel for parcel in data.parcels.values() if parcel.state.order_numbers
    )
    assert absorbed.state.order_numbers == (SHOP_ORDER,)
    assert absorbed.auto_merged is not None
    assert absorbed.auto_merged.reason == REASON_SAME_MERCHANT_DOMAIN
    assert shipment_groups(data.parcels.values()) == dict.fromkeys(
        packages, min(packages)
    )


@pytest.mark.parametrize(
    ("first", "second", "together"),
    [
        pytest.param(
            _shop_gls("msg:g1#0", "61000012310052", _nov(21, 17, 40)),
            _shop_gls("msg:g2#0", "61000012310552", _nov(23, 17, 40)),
            True,
            id="same-shop",
        ),
        pytest.param(
            _shop_gls("msg:g1#0", "61000012310052", _nov(21, 17, 40)),
            _shop_gls("msg:g2#0", "61000012310562", _nov(21, 17, 40)),
            False,
            id="numbers-far-apart",
        ),
        pytest.param(
            _shop_gls("msg:g1#0", "61000012310052", _nov(21, 17, 40)),
            _shop_gls("msg:g2#0", "61000012310061", _nov(23, 17, 41)),
            False,
            id="days-apart",
        ),
        pytest.param(
            _shop_gls("msg:g1#0", "61000012310052", _nov(21, 17, 40)),
            contribution(
                "msg:d1#0",
                kind=MailKind.IN_TRANSIT,
                time=_nov(21, 17, 40),
                carrier="dpd",
                number="61000012310061",
                label=SHOP,
            ),
            False,
            id="another-carrier",
        ),
        pytest.param(
            _shop_gls("msg:g1#0", "61000012310052", _nov(21, 17, 40)),
            contribution(
                "msg:x1#0",
                kind=MailKind.IN_TRANSIT,
                time=_nov(21, 17, 40),
                merchant="GLS PT Informa",
                number="61000012310061",
                label="outra-loja.example",
            ),
            False,
            id="another-shop",
        ),
        pytest.param(
            _gls("msg:g1#0", "61000012310052", _nov(21, 17, 40), orders=[SHOP_ORDER]),
            _gls("msg:g2#0", "61000012310061", _nov(21, 17, 40), orders=[SHOP_ORDER]),
            True,
            id="same-order",
        ),
        pytest.param(
            _gls("msg:g1#0", "61000012310052", _nov(21, 17, 40), merchant="Amazon"),
            _gls("msg:g2#0", "61000012310061", _nov(21, 17, 40), merchant="Amazon.es"),
            True,
            id="same-merchant",
        ),
        pytest.param(
            _gls("msg:g1#0", "61000012310052", _nov(21, 17, 40)),
            _gls("msg:g2#0", "61000012310061", _nov(21, 17, 40)),
            False,
            id="nothing-shared",
        ),
    ],
)
def test_one_shipment(
    first: Contribution, second: Contribution, together: bool
) -> None:
    """One carrier, close numbers and e-mails, and a shared order, shop or name."""
    data = ParcelsData()
    parcels = {_apply(data, first), _apply(data, second)}
    assert len(parcels) == 2

    groups = shipment_groups(data.parcels.values())

    assert groups == (dict.fromkeys(parcels, min(parcels)) if together else {})


@pytest.mark.parametrize("notice", [_shop_gls, _lm_gls], ids=["shop", "leroy-merlin"])
def test_renamed_package_stays_in_its_shipment(
    notice: Callable[[str, str, datetime], Contribution],
) -> None:
    """The shop that sent the packages decides, whatever the user names them."""
    data = ParcelsData()
    parcels = {
        _apply(data, notice("msg:g1#0", "61000012310052", _nov(21, 17, 40))),
        _apply(data, notice("msg:g2#0", "61000012310061", _nov(21, 17, 41))),
    }
    update_parcel(data, max(parcels), {"merchant": "Presente de anos"}, _nov(21, 19))

    groups = shipment_groups(data.parcels.values())

    assert groups == dict.fromkeys(parcels, min(parcels))


def test_packages_read_in_any_order_are_one_shipment() -> None:
    """A shop's packages read between others' are still found together."""
    data = ParcelsData()
    first = _apply(data, _shop_gls("msg:g1#0", "61000012310052", _nov(21, 17, 40)))
    far = _apply(data, _shop_gls("msg:g2#0", "61000012319052", _nov(21, 17, 41)))
    second = _apply(data, _shop_gls("msg:g3#0", "61000012310157", _nov(21, 17, 42)))
    assert len({first, far, second}) == 3

    groups = shipment_groups(data.parcels.values())

    assert groups == dict.fromkeys((first, second), min(first, second))


def test_leroy_merlin_notices_absorb_the_order() -> None:
    """Leroy Merlin forwards GLS's notices; they absorb its order's parcel."""
    data = ParcelsData()
    order = _apply(data, _lm("msg:o1#0", _nov(20, 20, 30)))
    shipments = [
        _apply(data, _lm_gls(f"msg:g{index}#0", number, _nov(21, 17, 40 + index)))
        for index, number in enumerate(GLS)
    ]
    assert len({order, *shipments}) == 4

    result = reconcile(data, _nov(21, 19))

    assert result.removed == {order}
    assert result.suggestions == []
    parcel = data.parcels[shipments[0]]
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT_DOMAIN
    assert parcel.state.order_numbers == (LM_ORDER,)
    assert (parcel.state.carrier, parcel.state.merchant) == ("gls", LM_NAME)
    assert shipment_groups(data.parcels.values()) == dict.fromkeys(
        shipments, min(shipments)
    )


def test_survey_confirms_the_delivery_of_its_shipment() -> None:
    """A survey days later closes its shipment, on the day it was out.

    The e-mail doesn't say when the delivery was. The order's other
    shipment stays apart, and the "delivered" e-mail, read later, dates it.
    """
    data = ParcelsData()
    first = _apply(
        data,
        _lm(
            "msg:l1#0",
            _nov(17, 8, 30),
            MailKind.OUT_FOR_DELIVERY,
            carrier="gls",
            eta=_eta(17),
            reference=ENVIO,
            seller=LM_SELLER,
        ),
    )
    second = _apply(
        data,
        _lm(
            "msg:l2#0",
            _nov(17, 8, 40),
            MailKind.OUT_FOR_DELIVERY,
            carrier="gls",
            eta=_eta(17),
            reference="1234567891",
        ),
    )
    assert first != second

    assert _apply(data, _lm_survey("msg:s1#0", ENVIO, _nov(19, 10))) == first

    state = data.parcels[first].state
    assert state.status is ParcelStatus.DELIVERED
    assert state.delivered_undated
    assert state.delivered_at is not None
    assert _nov(17, 8, 30) < state.delivered_at < _nov(18)
    assert state.seller == LM_SELLER
    assert data.parcels[second].state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert not reconcile(data, _nov(19, 11)).removed

    delivered = _lm("msg:l3#0", _nov(17, 15), MailKind.DELIVERED, reference=ENVIO)
    assert _apply(data, delivered, _nov(19, 12)) == first
    state = data.parcels[first].state
    assert (state.delivered_at, state.delivered_undated) == (_nov(17, 15), False)


def test_survey_without_its_shipment() -> None:
    """A survey alone makes no parcel; confirmed, it makes one of no known day."""
    data = ParcelsData()
    survey = _lm_survey("msg:s1#0", ENVIO, _nov(19, 10))

    assert apply_contribution(data, survey, _nov(19, 10)).parcel_id is None
    assert not data.parcels

    parcel_id = _apply(
        data, _lm_survey("msg:s1#0", ENVIO, _nov(19, 10), confirmed=True)
    )
    state = data.parcels[parcel_id].state
    assert state.status is ParcelStatus.DELIVERED
    assert (state.delivered_at, state.delivered_undated) == (None, True)


def test_marketplace_seller_pairs_with_its_carrier() -> None:
    """The carrier names Leroy Merlin's marketplace seller, not Leroy Merlin."""
    data = ParcelsData()
    shop = _apply(
        data,
        _lm(
            "msg:l1#0",
            _nov(21, 9),
            eta=_eta(23),
            reference=ENVIO,
            seller=LM_SELLER,
        ),
    )
    carrier = _apply(
        data,
        contribution(
            "msg:g1#0",
            kind=MailKind.DELIVERED,
            time=_nov(23, 15),
            carrier="gls",
            number=GLS[0],
            merchant="Loja Exemplo",
            label="gls-group.eu",
        ),
    )

    result = reconcile(data, _nov(23, 16))

    assert result.removed == {shop}
    parcel = data.parcels[carrier]
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT_DAY
    state = parcel.state
    assert (state.merchant, state.seller) == (LM_NAME, LM_SELLER)
    assert state.order_numbers == (LM_ORDER,)


def test_inferred_delivery() -> None:
    """Orders packed into one carrier parcel close with its delivery."""
    data = ParcelsData()
    orders = [
        _apply(data, _amazon(f"msg:a{day}#0", order, _nov(day, 8), _eta(9)))
        for day, order in enumerate((ORDER_1, ORDER_2, ORDER_3), start=6)
    ]
    ctt = _apply(
        data, _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _nov(9, 9, 15))
    )
    _apply(data, _ctt("msg:c2#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))
    assert len(data.parcels) == 4

    # Not before the day after the expected day has ended: an order a day
    # late is still on its way (#52).
    assert infer_deliveries(data, _nov(9, 23)) == set()
    assert infer_deliveries(data, _nov(10, 23, 59)) == set()
    assert infer_deliveries(data, _nov(11, 0, 1)) == set(orders)
    for parcel_id in orders:
        parcel = data.parcels[parcel_id]
        assert parcel.state.status is ParcelStatus.DELIVERED
        assert parcel.state.inferred
        assert parcel.state.delivered_at == _nov(9, 10, 40)
        assert [entry.inferred for entry in parcel.state.timeline] == [False, True]
    assert not data.parcels[ctt].state.inferred
    assert len(data.parcels) == 4
    assert infer_deliveries(data, _nov(10, 9)) == set()

    # News about the order replaces the guess.
    _apply(
        data,
        _amazon("msg:a9#0", ORDER_1, _nov(10, 10), None, kind=MailKind.IN_TRANSIT),
    )
    state = data.parcels[orders[0]].state
    assert state.status is ParcelStatus.IN_TRANSIT
    assert not state.inferred
    assert infer_deliveries(data, _nov(11, 8)) == set()


@pytest.mark.parametrize(
    ("eta_day", "inferred"), [(7, False), (8, True), (10, True), (11, False)]
)
def test_inferred_delivery_margin(eta_day: int, inferred: bool) -> None:
    """A delivery within a day of the expected days counts."""
    data = ParcelsData()
    order = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(6, 8), _eta(eta_day)))
    _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))
    assert infer_deliveries(data, _nov(15, 8)) == ({order} if inferred else set())


def _in_transit(data: ParcelsData, now: datetime) -> object:
    return apply_contribution(
        data, _ctt("msg:c3#0", CTT_2, MailKind.IN_TRANSIT, now), now
    )


@pytest.mark.parametrize(
    "run",
    [
        reconcile,
        infer_shipment_deliveries,
        infer_deliveries,
        infer_quiet_deliveries,
        _in_transit,
    ],
)
def test_a_pass_reads_the_clock_once(
    run: Callable[[ParcelsData, datetime], object], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A pass reads the clock once, not on each parcel's state it reads.

    Each read checked the day: with thousands of parcels that took longer
    than the pass itself.
    """
    data = ParcelsData()
    for day, order in enumerate((ORDER_1, ORDER_2, ORDER_3), start=6):
        _apply(data, _amazon(f"msg:a{day}#0", order, _nov(day, 8), _eta(9)))
        _apply(data, _shop_order(f"msg:s{day}#0", _nov(day, 9), f"518000{day}"))
    _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _nov(9, 9)))
    _apply(data, _ctt("msg:c2#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))
    calls = 0
    utcnow = dt_util.utcnow

    def counted() -> datetime:
        nonlocal calls
        calls += 1
        return utcnow()

    monkeypatch.setattr(dt_util, "utcnow", counted)
    run(data, _nov(10, 8))
    assert calls <= 1


def test_tracked_parcels_arent_inferred() -> None:
    """A parcel with a carrier number waits for its carrier."""
    data = ParcelsData()
    _apply(
        data,
        _amazon(
            "msg:a1#0",
            ORDER_1,
            _nov(6, 8),
            _eta(9),
            carrier="amazon",
            number="TBA123456789012",
        ),
    )
    _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))
    assert len(data.parcels) == 2
    assert infer_deliveries(data, _nov(15, 8)) == set()


def test_undo_and_confirm_inferred_delivery() -> None:
    """The user can take an inferred delivery back, or keep it.

    Undoing a kept delivery brings the inference back, until it's undone.
    """
    data = ParcelsData()
    undone = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(6, 8), _eta(8)))
    kept = _apply(data, _amazon("msg:a2#0", ORDER_2, _nov(6, 9), _eta(8)))
    _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))
    assert infer_deliveries(data, _nov(10, 8)) == {undone, kept}

    parcel = undo_delivery(data, undone, _nov(10, 9))
    assert parcel.delivery_rejected
    assert parcel.state.status is ParcelStatus.SHIPPED
    assert not parcel.state.inferred
    assert infer_deliveries(data, _nov(11, 8)) == set()
    assert _error(undo_delivery, data, undone, _nov(11, 9)) == "no_delivery_to_undo"

    parcel = update_parcel(data, kept, {"confirm_delivery": True}, _nov(10, 9))
    state = parcel.state
    assert state.status is ParcelStatus.DELIVERED
    assert not state.inferred
    assert state.delivered_at == _nov(9, 10, 40)
    assert [event.source for event in parcel.events if event.kind] == [
        Source.PARSER,
        Source.MANUAL,
    ]

    parcel = undo_delivery(data, kept, _nov(10, 10))
    assert parcel.state.status is ParcelStatus.SHIPPED
    assert not parcel.delivery_rejected
    assert infer_deliveries(data, _nov(10, 10)) == {kept}
    assert parcel.state.inferred
    parcel = undo_delivery(data, kept, _nov(10, 11))
    assert parcel.delivery_rejected
    assert parcel.state.status is ParcelStatus.SHIPPED


def test_undo_a_mark_on_an_inferred_delivery() -> None:
    """Marking it delivered keeps it; Undo goes back to the inferred one."""
    data = ParcelsData()
    order = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(6, 8), _eta(8)))
    _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))
    assert infer_deliveries(data, _nov(10, 8)) == {order}

    parcel = mark_delivered(data, order, _nov(10, 9))
    assert not parcel.state.inferred
    assert hand_delivery_events(parcel)

    parcel = undo_delivery(data, order, _nov(10, 10))
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.state.inferred
    assert not hand_delivery_events(parcel)
    assert not parcel.delivery_rejected
    parcel = undo_delivery(data, order, _nov(10, 11))
    assert parcel.state.status is ParcelStatus.SHIPPED
    assert parcel.delivery_rejected


def test_repair_store() -> None:
    """The one-time repair fixes what 0.1.0 stored."""
    data = ParcelsData()
    untracked = _apply(
        data, _amazon("msg:a1#0", ORDER_1, _nov(6, 8), _eta(9), carrier="amazon")
    )
    by_ai = _apply(
        data,
        _amazon(
            "msg:a2#0",
            ORDER_2,
            _nov(6, 9),
            _eta(10),
            carrier="amazon",
            source=Source.AI,
        ),
    )
    logistics = _apply(
        data,
        _amazon(
            "msg:a3#0",
            ORDER_3,
            _nov(6, 10),
            _eta(11),
            carrier="amazon",
            number="TBA123456789012",
        ),
    )
    edited = _apply(
        data,
        _amazon(
            "msg:a4#0", "171-0000004-0000004", _nov(6, 11), _eta(12), carrier="amazon"
        ),
    )
    update_parcel(data, edited, {"carrier": "amazon"}, _nov(6, 12))
    order = _apply(data, _shop_order("msg:o1#0", _nov(20, 20, 30)))
    shipment = _apply(data, _shop_gls("msg:g1#0", GLS[0], _nov(21, 17, 40)))
    # What 0.1.0 stored for the shop's carrier notice.
    parcel = data.parcels[shipment]
    stored = parcel.origins["msg:g1#0"]
    stored.carrier = None
    stored.merchant = "GLS PT Informa"
    stored.tracking_url = tracking_url(None, GLS[0])
    parcel.touch(_nov(21, 17, 40))
    assert parcel.state.carrier is None
    data.orders.clear()

    changed = repair_store(data, _nov(22, 8))

    assert changed == {untracked, by_ai, edited, shipment}
    assert data.parcels[untracked].state.carrier is None
    assert data.parcels[by_ai].state.carrier is None
    assert data.parcels[logistics].state.carrier == "amazon"
    assert data.parcels[edited].state.carrier == "amazon"
    state = data.parcels[shipment].state
    assert state.carrier == "gls"
    assert state.tracking_url == tracking_url("gls", GLS[0])
    assert state.merchant == SHOP_NAME
    assert data.parcels[order].state.merchant == SHOP_NAME
    assert {order_key("Amazon", ORDER_1), order_key(SHOP_NAME, SHOP_ORDER)} <= set(
        data.orders
    )
    assert repair_store(data, _nov(22, 9)) == set()


def test_repair_forgets_a_carrier_learned_for_amazon() -> None:
    """Amazon's e-mails no longer suggest the carrier of an accepted one."""
    data = ParcelsData()
    data.sender("amazon.es").carrier = "amazon"
    data.sender(SHOP).carrier = "gls"

    repair_store(data, _nov(22, 8))

    assert data.senders["amazon.es"].carrier is None
    assert data.senders[SHOP].carrier == "gls"


def test_repair_forgets_an_unproven_amazon_carrier() -> None:
    """Amazon is a parcel's carrier only when one of its numbers proves it.

    The local AI and the Parcel app gave Amazon as the carrier of Amazon's
    orders that other carriers delivered, after 0.1.3's repair. What a
    parser read in Amazon's e-mail ("Amazon Logistics") and the user's own
    edits stay.
    """
    data = ParcelsData()
    by_ai = _apply(
        data,
        _amazon(
            "msg:a1#0",
            ORDER_1,
            _nov(16, 8),
            _eta(19),
            carrier="amazon",
            source=Source.AI,
        ),
    )
    parcel_app = _apply(
        data,
        contribution(
            f"pa:{ORDER_2}",
            time=_nov(16, 9),
            carrier="amazon",
            merchant="Amazon",
            orders=[ORDER_2],
            eta=_eta(20),
            source=Source.PARCELAPP,
            label="Parcel app",
        ),
    )
    proven = _apply(
        data,
        _amazon(
            "msg:a3#0",
            ORDER_3,
            _nov(16, 10),
            _eta(21),
            carrier="amazon",
            number=AMAZON_LOGISTICS,
            source=Source.AI,
        ),
    )
    named = _apply(
        data,
        _amazon(
            "msg:a4#0", "171-0000004-0000004", _nov(16, 11), _eta(22), carrier="amazon"
        ),
    )
    edited = _apply(
        data, _amazon("msg:a5#0", "171-0000005-0000005", _nov(16, 12), _eta(23))
    )
    update_parcel(data, edited, {"carrier": "amazon"}, _nov(16, 13))

    changed = repair_store(data, _nov(22, 8), since=3)

    assert changed == {by_ai, parcel_app}
    carriers = {
        parcel_id: data.parcels[parcel_id].state.carrier
        for parcel_id in (by_ai, parcel_app, proven, named, edited)
    }
    assert carriers == {
        by_ai: None,
        parcel_app: None,
        proven: "amazon",
        named: "amazon",
        edited: "amazon",
    }
    counts = {"origins": 2, "senders": 0, "answers": 0}
    assert data.engine[AMAZON_REPAIR_KEY] == counts
    assert repair_store(data, _nov(22, 9), since=REPAIR_VERSION) == set()
    assert data.engine[AMAZON_REPAIR_KEY] == counts


def _answer(
    item_id: str,
    suggestion: Suggestion,
    *,
    fill: bool = False,
    source: Source = Source.AI,
    reason: str = REASON_AI_SUGGESTION,
) -> ReviewItem:
    """An e-mail waiting under "Needs review"."""
    return ReviewItem(
        id=item_id,
        created=_nov(20, 8),
        message=f"m-{item_id}",
        received=_nov(20, 8),
        sender=f"Loja Exemplo <envios@{SELLER_SHOP}>",
        sender_domain=SELLER_SHOP,
        subject="A sua encomenda foi enviada",
        mailbox="entry",
        owner="person.one",
        reason=REASON_AI_FILL if fill else reason,
        authenticated=True,
        source=source,
        suggestion=suggestion,
        fill=fill,
    )


def test_repair_forgets_an_unproven_amazon_carrier_under_review() -> None:
    """Answers under review and learned carriers lose an unproven Amazon.

    The rest of an answer stands, as for a new answer, with the same note for
    admins. A fill that offered only the carrier is dropped.
    """
    data = ParcelsData()
    data.sender(SELLER_SHOP).carrier = "amazon"
    data.sender(SHOP).carrier = "gls"
    amazon = Suggestion(
        kind=MailKind.SHIPPED,
        merchant="Amazon",
        carrier="amazon",
        order_numbers=(ORDER_1,),
    )
    proven = replace(amazon, tracking_numbers=(AMAZON_LOGISTICS,))
    dated = Suggestion(
        kind=MailKind.SHIPPED,
        carrier="amazon",
        eta_start=date(2026, 11, 21),
        eta_end=date(2026, 11, 21),
    )
    data.review = {
        "r1": _answer("r1", amazon),
        "r2": _answer("r2", proven),
        "r3": _answer(
            "r3", Suggestion(kind=MailKind.SHIPPED, carrier="amazon"), fill=True
        ),
        "r4": replace(_answer("r4", dated, fill=True), notes=("eta_from_text",)),
        "r5": _answer("r5", amazon, source=Source.PARSER, reason="low_confidence"),
    }

    repair_store(data, _nov(22, 8), since=3)

    assert data.senders[SELLER_SHOP].carrier is None
    assert data.senders[SHOP].carrier == "gls"
    assert set(data.review) == {"r1", "r2", "r4", "r5"}
    answer = data.review["r1"]
    assert answer.suggestion == replace(amazon, carrier=None)
    assert (answer.reason, answer.errors) == (REASON_AI_SUGGESTION, ())
    assert answer.notes == ("carrier_unproven",)
    assert data.review["r2"].suggestion == proven
    assert (data.review["r2"].errors, data.review["r2"].notes) == ((), ())
    assert data.review["r4"].suggestion == replace(dated, carrier=None)
    assert data.review["r4"].errors == ()
    assert data.review["r4"].notes == ("eta_from_text", "carrier_unproven")
    assert data.review["r5"].suggestion == amazon
    assert data.review["r5"].notes == ()
    assert data.engine[AMAZON_REPAIR_KEY] == {
        "origins": 0,
        "senders": 1,
        "answers": 3,
    }


def test_order_pairs_with_its_delivery_once_amazon_is_not_its_carrier() -> None:
    """An order that lost its unproven carrier pairs with the day's delivery."""
    data = _separate(
        _amazon(
            "msg:a1#0",
            ORDER_1,
            _nov(16, 9),
            _eta(18),
            items=[MUG],
            carrier="amazon",
            source=Source.AI,
        ),
        _ctt("msg:t1#0", CTT_1, MailKind.DELIVERED, _nov(18, 11, 12)),
    )

    repair_store(data, _nov(18, 14), since=3)

    (parcel,) = data.parcels.values()
    assert parcel.state.carrier == "ctt_expresso"
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.state.items == (MUG,)
    assert parcel.auto_merged is not None


@pytest.mark.parametrize(("delivered_day", "merged"), [(15, True), (12, False)])
def test_delivery_read_first_joins_its_order(delivered_day: int, merged: bool) -> None:
    """An order's "delivered" e-mail read before its "shipped" e-mail is one parcel.

    A delivery before the order shipped is another package.
    """
    data = ParcelsData()
    delivered = _apply(
        data,
        _amazon(
            "msg:d1#0", ORDER_1, _nov(delivered_day, 15), None, kind=MailKind.DELIVERED
        ),
        _nov(15, 16),
    )
    shipped = _apply(
        data,
        _amazon(
            "msg:s1#0",
            ORDER_1,
            _nov(13, 9),
            _eta(15),
            shipment_id="DkSHIP0001",
            items=[POT],
        ),
        _nov(15, 16),
    )
    assert shipped != delivered

    result = reconcile(data, _nov(15, 16))

    if not merged:
        assert not result.removed
        assert len(data.parcels) == 2
        return
    assert result.removed == {delivered}
    parcel = data.parcels[shipped]
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.state.items == (POT,)
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_ORDER
    split = undo_auto_merge(data, shipped, _nov(15, 17))
    assert split is not None
    assert set(split.origins) == {"msg:d1#0"}
    assert not reconcile(data, _nov(15, 18)).removed


@pytest.mark.parametrize("other_shipment", [False, True])
def test_return_read_first_joins_its_shipment(other_shipment: bool) -> None:
    """A "returned" e-mail with the order's item updates the shipped parcel.

    Not when it names another shipment of the order.
    """
    data = ParcelsData()
    returned = _apply(
        data,
        _amazon(
            "msg:r1#0",
            ORDER_2,
            _nov(15, 14),
            None,
            kind=MailKind.RETURN,
            items=[LAMP],
            shipment_id="DkSHIP0002" if other_shipment else None,
        ),
        _nov(15, 16),
    )
    shipped = _apply(
        data,
        _amazon(
            "msg:s1#0",
            ORDER_2,
            _nov(14, 8),
            _eta(15),
            shipment_id="DkSHIP0001",
            items=[LAMP],
        ),
        _nov(15, 16),
    )
    assert shipped != returned

    result = reconcile(data, _nov(15, 16))

    if other_shipment:
        assert not result.removed
        return
    assert result.removed == {returned}
    state = data.parcels[shipped].state
    assert state.status is ParcelStatus.RETURNED
    assert state.amazon_shipment_ids == ("DkSHIP0001",)


def test_order_mail_finds_its_package_by_items() -> None:
    """An order's e-mails about one package don't join its other package."""
    data = ParcelsData()
    lamp = _apply(
        data, _amazon("msg:c1#0", ORDER_3, _nov(20, 9), _eta(23), items=[LAMP])
    )
    # Read before the mug's "shipped" e-mail, which is older.
    mug = _apply(
        data,
        _amazon("msg:s2#0", ORDER_3, _nov(22, 10, 25), _eta(22), items=[MUG]),
        _nov(22, 12),
    )
    assert mug != lamp

    applied = apply_contribution(
        data,
        _amazon(
            "msg:s1#0",
            ORDER_3,
            _nov(22, 0, 40),
            _eta(26),
            shipment_id="DkSHIP0003",
            items=[MUG],
        ),
        _nov(22, 12),
    )

    assert applied.parcel_id == mug
    assert applied.auto_merged == REASON_SAME_ORDER
    state = data.parcels[mug].state
    assert state.eta == _eta(22)
    assert state.items == (MUG,)
    assert data.parcels[lamp].state.items == (LAMP,)


def test_order_merges_stack_on_a_carrier_pairing() -> None:
    """A package's other e-mail joins it after it paired with the carrier's.

    One undo takes every guessed e-mail back together.
    """
    data = ParcelsData()
    lamp = _apply(
        data, _amazon("msg:c1#0", ORDER_3, _nov(20, 9), _eta(30), items=[LAMP])
    )
    # The first sync reads the carrier's delivery before Amazon's e-mail.
    ctt = _apply(
        data,
        _ctt("msg:t1#0", CTT_1, MailKind.DELIVERED, _nov(22, 13, 20)),
        _nov(22, 14),
    )
    _apply(
        data,
        _amazon("msg:s2#0", ORDER_3, _nov(22, 10, 25), _eta(22), items=[MUG]),
        _nov(22, 14),
    )
    assert len(data.parcels) == 3
    reconcile(data, _nov(22, 14))
    assert set(data.parcels) == {lamp, ctt}
    shipped = _apply(
        data,
        _amazon(
            "msg:s1#0",
            ORDER_3,
            _nov(22, 0, 40),
            _eta(26),
            shipment_id="DkSHIP0003",
            items=[MUG],
        ),
        _nov(22, 14),
    )
    assert shipped not in (lamp, ctt)

    result = reconcile(data, _nov(22, 15))

    assert result.removed == {shipped}
    parcel = data.parcels[ctt]
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.state.items == (MUG,)
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT_DAY
    assert parcel.auto_merged.all_origins == {"msg:s1#0", "msg:s2#0"}
    split = undo_auto_merge(data, ctt, _nov(22, 16))
    assert split is not None
    assert set(split.origins) == {"msg:s1#0", "msg:s2#0"}
    assert set(data.parcels[ctt].origins) == {"msg:t1#0"}
    assert not reconcile(data, _nov(22, 17)).removed


def _separate(*contributions: Contribution) -> ParcelsData:
    """Return data with a parcel per e-mail, as earlier versions could store."""
    data = ParcelsData()
    for contrib in contributions:
        alone = ParcelsData()
        _apply(alone, contrib, _nov(22, 14))
        data.parcels.update(alone.parcels)
        data.orders.update(alone.orders)
    return data


def test_repaired_order_pairs_with_the_carrier() -> None:
    """A package that the repair put back together pairs with the carrier's.

    The guesses stay one: a single undo takes them back together.
    """
    data = _separate(
        _amazon("msg:c1#0", ORDER_3, _nov(20, 9), _eta(30), items=[LAMP]),
        _amazon(
            "msg:s1#0",
            ORDER_3,
            _nov(22, 0, 40),
            _eta(26),
            shipment_id="DkSHIP0003",
            items=[MUG],
        ),
        _amazon("msg:s2#0", ORDER_3, _nov(22, 10, 25), _eta(22), items=[MUG]),
        _ctt("msg:t1#0", CTT_1, MailKind.DELIVERED, _nov(22, 13, 20)),
    )
    assert len(data.parcels) == 4
    repair_store(data, _nov(23, 2))

    result = reconcile(data, _nov(23, 2))

    assert not result.suggestions
    assert len(data.parcels) == 2
    ctt = next(p for p in data.parcels.values() if p.state.tracking_number == CTT_1)
    assert ctt.state.items == (MUG,)
    assert ctt.auto_merged is not None
    assert ctt.auto_merged.reason == REASON_SAME_MERCHANT_DAY
    assert ctt.auto_merged.all_origins == {"msg:s1#0", "msg:s2#0"}


def test_guesses_on_one_parcel_undo_together() -> None:
    """A guess on a parcel that another guess made grows its flag."""
    data = ParcelsData()
    _apply(data, _amazon("msg:c1#0", ORDER_3, _nov(20, 9), _eta(30), items=[LAMP]))
    mug = _apply(
        data, _amazon("msg:s2#0", ORDER_3, _nov(21, 20), _eta(22), items=[MUG])
    )
    shipped = apply_contribution(
        data,
        _amazon(
            "msg:s1#0",
            ORDER_3,
            _nov(22, 0, 40),
            _eta(22),
            shipment_id="DkSHIP0003",
            items=[MUG],
        ),
        _nov(22, 2),
    )
    assert shipped.parcel_id == mug
    assert shipped.auto_merged == REASON_SAME_ORDER

    delivered = apply_contribution(
        data,
        _ctt("msg:t1#0", CTT_1, MailKind.DELIVERED, _nov(22, 13, 20)),
        _nov(22, 14),
    )

    assert delivered.parcel_id == mug
    assert delivered.auto_merged == REASON_SAME_MERCHANT_ETA
    flag = data.parcels[mug].auto_merged
    assert flag is not None
    assert flag.all_origins == {"msg:s1#0", "msg:t1#0"}
    split = undo_auto_merge(data, mug, _nov(22, 15))
    assert split is not None
    assert set(split.origins) == {"msg:s1#0", "msg:t1#0"}


@pytest.mark.parametrize(("elsewhere", "merged"), [(False, True), (True, False)])
def test_items_of_unrelated_orders_link_nothing(elsewhere: bool, merged: bool) -> None:
    """A title that unrelated orders share, e.g. a recommendation, links nothing.

    The order has two packages, so only the return's items could say which.
    """
    data = ParcelsData()
    if elsewhere:
        _apply(
            data,
            _amazon("msg:x1#0", ORDER_1, _nov(10, 9), _eta(12), items=[POT, SHARED]),
        )
    returned = _apply(
        data,
        _amazon(
            "msg:r1#0",
            ORDER_2,
            _nov(15, 14),
            None,
            kind=MailKind.RETURN,
            items=[SHARED],
        ),
        _nov(15, 16),
    )
    for origin_id, hour, shipment, items in (
        ("msg:s1#0", 8, "DkSHIP0001", [LAMP, SHARED]),
        ("msg:s2#0", 9, "DkSHIP0002", [MUG]),
    ):
        _apply(
            data,
            _amazon(
                origin_id,
                ORDER_2,
                _nov(14, hour),
                _eta(15),
                shipment_id=shipment,
                items=items,
            ),
            _nov(15, 16),
        )

    result = reconcile(data, _nov(15, 16))

    assert (result.removed == {returned}) is merged


def test_attach_only_never_makes_a_parcel() -> None:
    """An e-mail with only a delivery code joins its parcel or nothing."""
    data = ParcelsData()
    tracked = _apply(data, _ctt("msg:t1#0", CTT_1, MailKind.IN_TRANSIT, _nov(21, 9)))
    ordered = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(21, 8), _eta(23)))

    def code(origin_id: str, **kwargs: Any) -> Applied:
        contrib = contribution(
            origin_id, kind=MailKind.CODE, time=_nov(22, 7), **kwargs
        )
        contrib.attach_only = True
        return apply_contribution(data, contrib, _nov(22, 7))

    ctt = {"carrier": "ctt_expresso", "label": "cttexpresso.pt"}
    amazon = {"merchant": "Amazon.es", "label": "amazon.es"}
    assert code("msg:k1#0", number=CTT_1, **ctt).parcel_id == tracked
    assert code("msg:k2#0", orders=[ORDER_1], **amazon).parcel_id == ordered
    # The same merchant and day isn't enough, and nothing new is made.
    assert code("msg:k3#0", eta=_eta(23), **amazon) == Applied(parcel_id=None)
    assert code("msg:k4#0", number=CTT_2, **ctt) == Applied(parcel_id=None)
    assert set(data.parcels) == {tracked, ordered}


def test_carrier_mail_naming_the_order_joins_its_parcel() -> None:
    """A carrier's e-mail with the shop's order number is that order's parcel.

    Even when it comes earlier than the shop said.
    """
    data = ParcelsData()
    ordered = _apply(
        data,
        _amazon(
            "msg:a1#0",
            ORDER_1,
            _nov(21, 8),
            _eta(25),
            shipment_id="DkSHIP0001",
            items=[POT],
        ),
    )

    applied = apply_contribution(
        data,
        contribution(
            "msg:e1#0",
            kind=MailKind.OUT_FOR_DELIVERY,
            time=_nov(23, 8),
            carrier="correos_express",
            number=CEX,
            merchant="AMAZON EU SARL SUCURSAL EN",
            orders=[ORDER_1],
            label="correosexpress.com",
        ),
        _nov(23, 8),
    )

    assert applied.parcel_id == ordered
    assert applied.auto_merged == REASON_SAME_ORDER
    state = data.parcels[ordered].state
    assert state.carrier == "correos_express"
    assert state.tracking_number == CEX
    assert state.merchant == "Amazon"
    assert state.items == (POT,)


def test_repair_cleans_items_and_merges_orders() -> None:
    """The repair drops recommendations read as items and merges duplicates.

    Unlike reconciling, it looks at old parcels too.
    """
    data = ParcelsData()
    first = _apply(
        data,
        _amazon("msg:a1#0", ORDER_1, _nov(6, 8), _eta(9), items=[MUG, *RECOMMENDED]),
    )
    second = _apply(
        data,
        _amazon("msg:a2#0", ORDER_2, _nov(7, 8), _eta(10), items=[POT, *RECOMMENDED]),
    )
    # Two shared titles could be bought again: they stay.
    third = _apply(
        data,
        _amazon(
            "msg:a3#0", ORDER_3, _nov(8, 8), _eta(11), items=[LAMP, *RECOMMENDED[:2]]
        ),
    )
    old_order = "171-0000004-0000004"
    delivered = _apply(
        data,
        _amazon(
            "msg:d1#0",
            old_order,
            _nov(13, 15) - _DAYS_40,
            None,
            kind=MailKind.DELIVERED,
        ),
    )
    shipped = _apply(
        data,
        _amazon(
            "msg:s1#0",
            old_order,
            _nov(11, 9) - _DAYS_40,
            None,
            shipment_id="DkSHIP0004",
            items=[SHARED],
        ),
        _nov(13, 16) - _DAYS_40,
    )
    assert not reconcile(data, _nov(22, 8)).removed

    changed = repair_store(data, _nov(22, 8))

    assert changed == {first, second, shipped}
    assert data.parcels[first].state.items == (MUG,)
    assert data.parcels[second].state.items == (POT,)
    assert data.parcels[third].state.items == (LAMP, *RECOMMENDED[:2])
    assert delivered not in data.parcels
    parcel = data.parcels[shipped]
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_ORDER
    assert repair_store(data, _nov(22, 9)) == set()


def _put(data: ParcelsData, contrib: Contribution) -> None:
    """Apply an e-mail and reconcile, as the engine does after a mail check."""
    when = contrib.origin.time
    apply_contribution(data, contrib, when)
    reconcile(data, when + timedelta(minutes=1))


LOJA = "loja-exemplo.example"
LOJA_NAME = "Loja Exemplo"
LOJA_ORDER = "#7701"
S10_1 = "RR123456785PT"
S10_2 = "RR987654324PT"
VELA_AZUL = "Vela Exemplo Azul"
VELA_VERMELHA = "Vela Exemplo Vermelha"
PERFUME = "Eau de Parfum Exemplo Rosa"


def _loja(
    origin_id: str, kind: MailKind, when: datetime, **kwargs: Any
) -> Contribution:
    """An e-mail of the shop about order #7701."""
    kwargs.setdefault("label", LOJA)
    return contribution(
        origin_id,
        kind=kind,
        time=when,
        merchant=LOJA_NAME,
        orders=(LOJA_ORDER,),
        **kwargs,
    )


def _ctt_delivered(origin_id: str, number: str, when: datetime) -> Contribution:
    """CTT's e-mail that it delivered a package."""
    return contribution(
        origin_id,
        kind=MailKind.DELIVERED,
        time=when,
        label="ctt.pt",
        carrier="ctt",
        number=number,
    )


def _ctt_contents(
    origin_id: str, number: str, items: tuple[str, ...], when: datetime
) -> Contribution:
    """CTT's e-mail about a package of order #7701, listing what it holds."""
    return contribution(
        origin_id,
        kind=MailKind.OUT_FOR_DELIVERY,
        time=when,
        label="ctt.pt",
        carrier="ctt",
        number=number,
        merchant=LOJA_NAME,
        orders=(LOJA_ORDER,),
        items=items,
    )


def test_each_package_shows_what_its_carrier_lists() -> None:
    """A package shows its carrier's contents, not the whole order's items.

    The shop's order e-mail lists both items and has no tracking number;
    CTT's e-mails list each package's. The shop's delivery naming the second
    item, read once CTT delivered it, joins the second package (#39).
    """
    data = ParcelsData()
    _put(
        data,
        _loja(
            "msg:o1#0", MailKind.ORDER, _nov(10, 8), items=(VELA_AZUL, VELA_VERMELHA)
        ),
    )
    _put(data, _ctt_contents("msg:c1#0", S10_1, (VELA_AZUL,), _nov(10, 10)))
    _put(data, _ctt_contents("msg:c2#0", S10_2, (VELA_VERMELHA,), _nov(10, 10, 5)))
    assert _holder(data, "msg:c1#0").state.items == (VELA_AZUL,)
    assert _holder(data, "msg:c2#0").state.items == (VELA_VERMELHA,)

    _put(data, _ctt_delivered("msg:c3#0", S10_2, _nov(10, 12)))
    _put(
        data,
        _loja(
            "msg:d1#0",
            MailKind.DELIVERED,
            _nov(10, 13),
            label="shop.app",
            items=(VELA_VERMELHA,),
        ),
    )

    assert _holder(data, "msg:d1#0") is _holder(data, "msg:c2#0")
    assert _holder(data, "msg:c2#0").state.status is ParcelStatus.DELIVERED
    assert _holder(data, "msg:c1#0").state.status is ParcelStatus.OUT_FOR_DELIVERY


def test_carrier_contents_beat_items_the_ai_misread() -> None:
    """A parser's reading of a carrier's contents beats the AI's order items.

    Only the AI's reading of a carrier's own e-mail gives way to other items:
    the shop's delivery naming them joins that package once CTT delivered it.
    """
    data = ParcelsData()
    _put(
        data,
        _loja(
            "msg:o1#0",
            MailKind.ORDER,
            _nov(10, 8),
            source=Source.AI,
            items=("Amostra Exemplo de verão", "Cartão Exemplo de oferta"),
        ),
    )
    _put(data, _ctt_contents("msg:c1#0", S10_1, (PERFUME,), _nov(10, 10)))
    assert _holder(data, "msg:c1#0").state.items == (PERFUME,)

    _put(data, _ctt_delivered("msg:c2#0", S10_1, _nov(10, 12)))
    _put(data, _loja("msg:d1#0", MailKind.DELIVERED, _nov(10, 13), items=(PERFUME,)))

    parcel = _holder(data, "msg:d1#0")
    assert parcel is _holder(data, "msg:c1#0")
    assert parcel.state.status is ParcelStatus.DELIVERED


@pytest.mark.parametrize(
    ("number", "label", "carrier"),
    [("12345678", "paack.co", "paack"), ("AB1234567", LOJA, "other")],
    ids=["carrier_tracks_by_order", "own_courier"],
)
def test_order_number_that_is_the_tracking_number_still_joins(
    number: str, label: str, carrier: str
) -> None:
    """A parcel whose only order number is its tracking number keeps that key.

    The update's repairs leave it, so the shop's later delivery, which names
    only the order, joins the package.
    """
    data = ParcelsData()
    _put(
        data,
        contribution(
            "msg:o1#0",
            kind=MailKind.ORDER,
            time=_nov(10, 8),
            label=LOJA,
            merchant=LOJA_NAME,
            orders=(number,),
        ),
    )
    _put(
        data,
        contribution(
            "msg:c1#0",
            kind=MailKind.IN_TRANSIT,
            time=_nov(10, 10),
            label=label,
            carrier=carrier,
            number=number,
            merchant=LOJA_NAME,
            orders=(number,),
        ),
    )

    assert repair_store(data, _nov(10, 11), since=6) == set()
    _put(
        data,
        contribution(
            "msg:d1#0",
            kind=MailKind.DELIVERED,
            time=_nov(10, 15),
            label=LOJA,
            merchant=LOJA_NAME,
            orders=(number,),
        ),
    )

    parcel = _holder(data, "msg:d1#0")
    assert parcel is _holder(data, "msg:c1#0")
    assert parcel.state.status is ParcelStatus.DELIVERED


@pytest.mark.parametrize(
    ("rival_eta", "asked"), [(_eta(7), True), (_eta(11), False)], ids=["late", "early"]
)
def test_delivery_another_order_could_be_is_suggested(
    rival_eta: Eta, asked: bool
) -> None:
    """A delivery joins the order due that day only when no other order could be it.

    The shop's late parcel, or one due in the next days, may be the package
    delivered, so the user picks. The question lists only the orders due
    on the delivery's day or before (#45).
    """
    data = ParcelsData()
    due = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(5, 8), _eta(9), items=[MUG]))
    rival = _apply(
        data, _amazon("msg:a2#0", ORDER_2, _nov(4, 8), rival_eta, items=[LAMP])
    )
    applied = apply_contribution(
        data,
        _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _nov(9, 9, 15)),
        _nov(9, 9, 15),
    )
    assert applied.created
    assert applied.auto_merged is None

    result = reconcile(data, _nov(9, 9, 20))

    assert not result.removed
    [suggestion] = result.suggestions
    assert suggestion.parcel_id == applied.parcel_id
    assert set(suggestion.candidates) == ({due, rival} if asked else {due})


def test_late_order_alone_is_only_suggested() -> None:
    """A late order is a possible match for a delivery, never a sure one."""
    data = ParcelsData()
    late = _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(4, 8), _eta(7)))
    ctt = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))

    result = reconcile(data, _nov(9, 11))

    assert not result.removed
    assert [(s.parcel_id, s.candidates) for s in result.suggestions] == [(ctt, (late,))]


def test_delivery_by_another_carrier_isnt_the_order() -> None:
    """When the shop names the carrier, only that carrier's delivery pairs."""
    data = ParcelsData()
    _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(5, 8), _eta(9), carrier="gls"))
    applied = apply_contribution(
        data,
        _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)),
        _nov(9, 10, 40),
    )
    assert applied.created

    result = reconcile(data, _nov(9, 11))

    assert not result.removed
    assert result.suggestions == []
    assert infer_deliveries(data, _nov(10, 8)) == set()


def test_inference_skips_a_delivery_another_order_could_be() -> None:
    """A delivery that may be a late order's package infers nothing."""
    data = ParcelsData()
    # Read first, so nothing joins it when the orders are read.
    _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))
    _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(5, 8), _eta(9)), SYNC)
    _apply(data, _amazon("msg:a2#0", ORDER_2, _nov(4, 8), _eta(7)), SYNC)
    assert len(data.parcels) == 3

    assert infer_deliveries(data, _nov(10, 8)) == set()


def test_inference_skips_another_orders_delivery() -> None:
    """A delivery already linked to another order doesn't close this one."""
    data = ParcelsData()
    _apply(data, _amazon("msg:a1#0", ORDER_1, _nov(5, 8), _eta(9)))
    other = _apply(data, _amazon("msg:a2#0", ORDER_2, _nov(5, 9), _eta(9)))
    ctt = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))
    assert len(data.parcels) == 3
    merge_parcels(data, ctt, (other,), _nov(9, 11))

    assert infer_deliveries(data, _nov(10, 8)) == set()


def _two_boxes(
    data: ParcelsData,
    order: str = ORDER_1,
    shipments: tuple[str, str] = ("Kq3Fw9Na2", "Mv8Hc4Tn6"),
    name: str = "s",
) -> tuple[str, str]:
    """One Amazon order in two boxes, each its own shipment; the first came."""
    first = _apply(
        data,
        _amazon(f"msg:{name}1#0", order, _nov(6, 8), _eta(9), shipment_id=shipments[0]),
    )
    second = _apply(
        data,
        _amazon(f"msg:{name}2#0", order, _nov(6, 9), _eta(9), shipment_id=shipments[1]),
    )
    _apply(
        data,
        _amazon(
            f"msg:{name}3#0",
            order,
            _nov(9, 11),
            None,
            kind=MailKind.DELIVERED,
            shipment_id=shipments[0],
        ),
    )
    assert first != second
    return first, second


def test_a_box_never_holds_its_order_s_other_shipment() -> None:
    """One box of an order came: its other box, another shipment, isn't
    taken for delivered with it, late or not (#44)."""
    data = ParcelsData()
    _first, second = _two_boxes(data)

    assert infer_deliveries(data, _nov(10, 8)) == set()
    assert infer_deliveries(data, _nov(14, 8)) == set()
    assert data.parcels[second].state.status is not ParcelStatus.DELIVERED


def _packed_box(data: ParcelsData) -> list[str]:
    """Two Amazon orders, each its own shipment, packed into one carrier box
    that names neither; the box came."""
    orders = [
        _apply(
            data,
            _amazon(f"msg:p{n}#0", order, _nov(6, 8), _eta(9), shipment_id=shipment),
        )
        for n, (order, shipment) in enumerate(
            ((ORDER_2, "Pq5Lr2Xs8"), (ORDER_3, "Wd7Gb3Yt1"))
        )
    ]
    _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40)))
    assert len({*orders}) == 2
    return orders


def test_a_box_naming_no_shipment_may_still_hold_orders() -> None:
    """A carrier's box that names no Amazon shipment may hold them (#44)."""
    data = ParcelsData()
    orders = _packed_box(data)

    assert infer_deliveries(data, _nov(11, 8)) == set(orders)


def _inferred(parcel_id: str, data: ParcelsData, when: datetime) -> None:
    """Store a delivery Parcels inferred, as earlier releases did."""
    data.parcels[parcel_id].events.append(
        ParcelEvent(
            time=when,
            source=Source.PARSER,
            status=ParcelStatus.DELIVERED,
            kind=MailKind.DELIVERED,
            inferred=True,
        )
    )
    data.parcels[parcel_id].touch(when)


def test_the_repair_takes_back_a_delivery_the_rule_wouldnt_infer() -> None:
    """Repair 10 takes back an inferred delivery of an order's other box,
    stored by an earlier release (#44)."""
    data = ParcelsData()
    _first, second = _two_boxes(data)
    _inferred(second, data, _nov(9, 11))

    repair_store(data, _nov(20, 8), since=9)

    assert data.parcels[second].state.status is not ParcelStatus.DELIVERED
    assert data.engine[INFERRED_REPAIR_KEY] == {"parcels": 1}
    assert infer_deliveries(data, _nov(21, 8)) == set()


def _closed_by_order_news(data: ParcelsData, *, others: int = 0) -> str:
    """A shop's package, and its news that the order came, naming only the
    order, as 0.7.1 left them: on the package (#39)."""
    for index, number in enumerate(GLS[: others + 1]):
        shipped = apply_contribution(
            data,
            contribution(
                f"msg:s{index}#0",
                time=_nov(9, 10 + index),
                carrier="gls",
                number=number,
                merchant=SHOP_NAME,
                orders=[SHOP_ORDER],
            ),
            _nov(9, 10 + index),
        ).parcel_id
        assert shipped is not None
        if index == 0:
            package = shipped
    parcel = data.parcels[package]
    news = Origin(
        id="msg:d#0",
        source=Source.PARSER,
        time=_nov(11, 18),
        message="d",
        merchant=SHOP_NAME,
        order_numbers=(SHOP_ORDER,),
    )
    parcel.origins[news.id] = news
    parcel.events.append(
        ParcelEvent(
            time=_nov(11, 18),
            source=Source.PARSER,
            origin=news.id,
            status=ParcelStatus.DELIVERED,
        )
    )
    parcel.touch(_nov(11, 18))
    assert len(data.parcels) == others + 1
    assert parcel.state.status is ParcelStatus.SHIPPED
    return package


@pytest.mark.parametrize("case", ["alone", "archived"])
def test_the_repair_keeps_what_a_shop_s_order_news_closed(case: str) -> None:
    """A package 0.7.1 showed delivered by the shop's news naming only its
    order stays delivered when it's the order's only package with a number,
    or put away (#39): the news names it now, as when the user accepts it."""
    data = ParcelsData()
    package = _closed_by_order_news(data, others=1 if case == "archived" else 0)
    if case == "archived":
        data.parcels[package].archived = _nov(19, 8)

    repair_store(data, _nov(20, 8), since=9)

    parcel = data.parcels[package]
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.origins["msg:d#0"].tracking_number == GLS[0]
    assert data.engine[ORDER_NEWS_REPAIR_KEY] == {"kept": 1, "reopened": 0}


def test_the_repair_reopens_a_package_its_order_s_news_may_not_be_about() -> None:
    """With another package of the order known, the shop's news may be about
    that one: the package reopens until its carrier tells (#39)."""
    data = ParcelsData()
    package = _closed_by_order_news(data, others=1)

    repair_store(data, _nov(20, 8), since=9)

    parcel = data.parcels[package]
    assert parcel.state.status is ParcelStatus.SHIPPED
    assert parcel.origins["msg:d#0"].tracking_number is None
    assert data.engine[ORDER_NEWS_REPAIR_KEY] == {"kept": 0, "reopened": 1}


def test_the_repair_s_counts_survive_a_rollback() -> None:
    """0.7.1 writes its repair version back: going forward again runs step 10
    again, which finds nothing left, and the first run's counts stay."""
    data = ParcelsData()
    _first, second = _two_boxes(data)
    _inferred(second, data, _nov(9, 11))
    repair_store(data, _nov(20, 8), since=9)

    repair_store(data, _nov(21, 8), since=9)

    assert data.engine[INFERRED_REPAIR_KEY] == {"parcels": 1}


@pytest.mark.parametrize("case", ["packed", "kept", "archived"])
def test_the_repair_keeps_the_deliveries_it_would_infer_or_was_told(
    case: str,
) -> None:
    """A box naming no shipment still holds its orders; a delivery the user
    kept, or of a parcel put away, stays (#44)."""
    data = ParcelsData()
    if case == "packed":
        parcels = _packed_box(data)
        assert infer_deliveries(data, _nov(11, 8)) == set(parcels)
    else:
        _first, second = _two_boxes(data)
        _inferred(second, data, _nov(9, 11))
        parcels = [second]
        if case == "kept":
            mark_delivered(data, second, _nov(10, 9))
        else:
            data.parcels[second].archived = _nov(19, 8)

    repair_store(data, _nov(20, 8), since=9)

    for parcel_id in parcels:
        assert data.parcels[parcel_id].state.status is ParcelStatus.DELIVERED
    assert data.engine[INFERRED_REPAIR_KEY] == {"parcels": 0}


def test_probably_delivered_order_may_still_be_the_package() -> None:
    """An order only guessed delivered may be what a later delivery held.

    The guess came from another delivery of the shop, so it isn't proof: the
    later delivery is suggested with both orders, never merged with one.
    """
    data = ParcelsData()
    # Read first, so nothing joins them when the orders are read.
    first = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(8, 10, 40)))
    second = _apply(data, _ctt("msg:c2#0", CTT_2, MailKind.DELIVERED, _nov(9, 10, 40)))
    late = _apply(
        data, _amazon("msg:a2#0", ORDER_2, _nov(3, 8), _eta(7), items=[LAMP]), SYNC
    )
    due = _apply(
        data, _amazon("msg:a1#0", ORDER_1, _nov(8, 12), _eta(9), items=[MUG]), SYNC
    )
    assert infer_deliveries(data, _nov(9, 8)) == {late}
    assert data.parcels[late].state.inferred

    result = reconcile(data, _nov(9, 13))

    assert not result.removed
    suggested = {s.parcel_id: set(s.candidates) for s in result.suggestions}
    assert suggested == {first: {late}, second: {due, late}}


def test_repair_pairs_old_deliveries_with_their_orders() -> None:
    """Stored deliveries older than a sync looks at join their only order."""
    data = ParcelsData()
    day = date(2026, 9, 30)
    ctt = _apply(
        data,
        _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(9, 10, 40) - _DAYS_40),
    )
    order = _apply(
        data,
        _amazon(
            "msg:a1#0",
            ORDER_1,
            _nov(5, 8) - _DAYS_40,
            Eta(start=day, end=day),
            items=[MUG],
        ),
        SYNC - _DAYS_40,
    )
    assert infer_deliveries(data, _nov(11, 8) - _DAYS_40) == {order}
    assert not reconcile(data, _nov(22, 8)).removed

    changed = repair_store(data, _nov(22, 8))

    assert order not in data.parcels
    assert ctt in changed
    parcel = data.parcels[ctt]
    assert parcel.state.items == (MUG,)
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert not parcel.state.inferred
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT_DAY
    assert repair_store(data, _nov(22, 9)) == set()


# Made up: a fashion shop's order, the sub-orders of its packages, and the
# sub-orders its "shipped" e-mail named; the third package goes out first.
FASHION = "Moda Exemplo"
FASHION_DOMAIN = "moda-exemplo.example"
FASHION_ORDER = "EXO0000000001"
FASHION_SUBS = ("EXS000000001A", "EXS000000002B", "EXS000000003C", "EXS000000004D")
FASHION_SHIPPED = (*(f"EXS{n:09d}X" for n in range(5, 13)), FASHION_SUBS[2])
SWEATER = "Camisola Exemplo de malha, cinzenta"
TROUSERS = "Calças Exemplo de perna larga"
SCARF = "Cachecol Exemplo de lã"
PLACEHOLDERS = ("item 1", "item 2")


def _fashion(
    origin_id: str,
    kind: MailKind,
    when: datetime,
    *,
    orders: tuple[str, ...] = (FASHION_SUBS[2],),
    carrier: str | None = "ctt",
    items: tuple[str, ...] = (),
) -> Contribution:
    """The fashion shop's e-mail about its third package, as the local AI read it."""
    return contribution(
        origin_id,
        kind=kind,
        time=when,
        merchant=FASHION,
        carrier=carrier,
        orders=orders,
        items=items,
        source=Source.AI,
        label=FASHION_DOMAIN,
    )


def _fashion_order(
    data: ParcelsData, *, out: bool = True, items: tuple[str, ...] = ()
) -> str:
    """The order's e-mail, then "shipped" and "out for delivery": one parcel.

    ``items`` are what the local AI read in the last two.
    """
    order = _apply(
        data,
        contribution(
            "msg:o1#0",
            kind=MailKind.ORDER,
            time=_nov(10, 9),
            merchant=FASHION,
            orders=(FASHION_ORDER, *FASHION_SUBS),
            items=(SWEATER, TROUSERS),
            label=FASHION_DOMAIN,
        ),
    )
    shipped = _fashion(
        "msg:s1#0", MailKind.SHIPPED, _nov(12, 9), orders=FASHION_SHIPPED, items=items
    )
    assert _apply(data, shipped) == order
    if out:
        ofd = _fashion(
            "msg:f1#0", MailKind.OUT_FOR_DELIVERY, _nov(14, 9, 10), items=items
        )
        assert _apply(data, ofd) == order
    return order


@pytest.mark.parametrize("everywhere", [False, True], ids=["delivered", "every"])
def test_placeholder_items_never_split_an_order(everywhere: bool) -> None:
    """Generic titles such as "item 1" aren't items, so they split nothing.

    The local AI can give them for an e-mail that lists no items: the
    delivery then seemed another package of the order, which stayed out for
    delivery.
    """
    data = ParcelsData()
    pid = _fashion_order(data, items=PLACEHOLDERS if everywhere else ())

    delivered = _apply(
        data,
        _fashion("msg:d1#0", MailKind.DELIVERED, _nov(14, 13, 40), items=PLACEHOLDERS),
    )

    assert delivered == pid
    assert list(data.parcels) == [pid]
    parcel = data.parcels[pid]
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.state.items == (SWEATER, TROUSERS)
    assert parcel.auto_merged is None


def test_delivery_of_the_package_out_for_delivery_joins_it() -> None:
    """The shop's "delivered" for the sub-order out for delivery is that package.

    It joins even when the local AI read other items, flagged so the user can
    undo it.
    """
    data = ParcelsData()
    pid = _fashion_order(data)

    applied = apply_contribution(
        data,
        _fashion("msg:d1#0", MailKind.DELIVERED, _nov(14, 13, 40), items=(SCARF,)),
        _nov(14, 13, 40),
    )

    assert applied.parcel_id == pid
    assert applied.auto_merged == REASON_SAME_ORDER
    parcel = data.parcels[pid]
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_ORDER
    split = undo_auto_merge(data, pid, _nov(14, 14))
    assert split is not None
    assert set(split.origins) == {"msg:d1#0"}
    assert data.parcels[pid].state.status is ParcelStatus.OUT_FOR_DELIVERY


def test_details_say_when_a_guess_lists_other_items() -> None:
    """The details say when the e-mails a guess joined list other items.

    Not when one side lists none, nor once the user kept the merge.
    """
    data = ParcelsData()
    engine: Any = SimpleNamespace(data=data, workdays=WEEKDAYS, translator=None)
    pid = _fashion_order(data)

    def differ(parcel_id: str) -> bool:
        return details(engine, data.parcels[parcel_id], SYSTEM_VIEWER)[
            "merged_items_differ"
        ]

    assert differ(pid) is False
    apply_contribution(
        data,
        _fashion("msg:d1#0", MailKind.DELIVERED, _nov(14, 13, 40), items=(SCARF,)),
        _nov(14, 13, 40),
    )
    assert data.parcels[pid].auto_merged is not None
    assert differ(pid) is True
    update_parcel(data, pid, {"confirm_merge": True}, _nov(14, 14))
    assert data.parcels[pid].auto_merged is None
    assert differ(pid) is False

    data = ParcelsData()
    engine.data = data
    _apply(
        data,
        _amazon("msg:d1#0", ORDER_1, _nov(15, 15), None, kind=MailKind.DELIVERED),
        _nov(15, 16),
    )
    shipped = _apply(
        data,
        _amazon(
            "msg:s1#0",
            ORDER_1,
            _nov(13, 9),
            _eta(15),
            shipment_id="DkSHIP0001",
            items=[POT],
        ),
        _nov(15, 16),
    )
    reconcile(data, _nov(15, 16))
    assert data.parcels[shipped].auto_merged is not None
    assert differ(shipped) is False


def test_a_guess_doesnt_say_other_items_for_what_the_user_merged_in() -> None:
    """The items of a parcel merged in by hand aren't the guess's: its notice
    compares only what the guess joined (#49 review 5). A guess that came in
    by hand is compared with its own parcel."""
    data = ParcelsData()
    engine: Any = SimpleNamespace(data=data, workdays=WEEKDAYS, translator=None)

    def differ(parcel_id: str) -> bool:
        return details(engine, data.parcels[parcel_id], SYSTEM_VIEWER)[
            "merged_items_differ"
        ]

    def backpack(origin_id: str, order: str) -> str:
        return _apply(
            data,
            contribution(
                origin_id,
                time=_nov(15, 10),
                merchant="Loja Exemplo",
                orders=(order,),
                items=("Mochila Exemplo, 20 l",),
                label="loja-exemplo.pt",
            ),
        )

    _apply(
        data,
        _amazon(
            "msg:d1#0",
            ORDER_1,
            _nov(15, 15),
            None,
            kind=MailKind.DELIVERED,
            items=[POT],
        ),
        _nov(15, 16),
    )
    shipped = _apply(
        data,
        _amazon("msg:s1#0", ORDER_1, _nov(13, 9), _eta(15), shipment_id="DkSHIP0001"),
        _nov(15, 16),
    )
    reconcile(data, _nov(15, 16))
    flag = data.parcels[shipped].auto_merged
    assert flag is not None
    assert flag.all_origins == {"msg:d1#0"}
    assert differ(shipped) is False
    merge_by_hand(data, shipped, [backpack("msg:m1#0", "LE-1001")], _nov(15, 17))
    assert data.parcels[shipped].auto_merged is not None
    assert differ(shipped) is False

    target = backpack("msg:m2#0", "LE-1002")
    merge_by_hand(data, target, [shipped], _nov(15, 18))
    assert data.parcels[target].auto_merged is not None
    assert differ(target) is False


@pytest.mark.parametrize(
    ("out", "carrier", "sub_order"),
    [
        (False, "ctt", FASHION_SUBS[2]),
        (True, "gls", FASHION_SUBS[2]),
        (True, "ctt", FASHION_SUBS[0]),
    ],
    ids=["not-out", "other-carrier", "other-sub-order"],
)
def test_delivery_that_may_be_the_orders_package_is_suggested(
    out: bool, carrier: str, sub_order: str
) -> None:
    """A delivery with other items that may be the order's package is suggested.

    It joins by itself only when its sub-order's package is out for delivery
    with the same carrier.
    """
    data = ParcelsData()
    pid = _fashion_order(data, out=out)

    delivered = _apply(
        data,
        _fashion(
            "msg:d1#0",
            MailKind.DELIVERED,
            _nov(14, 13, 40),
            orders=(sub_order,),
            carrier=carrier,
            items=(SCARF,),
        ),
    )

    assert delivered != pid
    result = reconcile(data, _nov(14, 14))
    assert not result.removed
    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (pid, (delivered,), REASON_SAME_ORDER)
    ]


def test_repair_drops_placeholder_items_and_joins_the_delivery() -> None:
    """Placeholders earlier versions kept go, so the delivery joins its order.

    Answers under review lose them too; a fill that offered only them goes.
    """
    data = ParcelsData()
    pid = _fashion_order(data)
    alone = ParcelsData()
    lone = _apply(alone, _fashion("msg:d1#0", MailKind.DELIVERED, _nov(14, 13, 40)))
    data.parcels.update(alone.parcels)
    data.parcels[lone].origins["msg:d1#0"].items = PLACEHOLDERS
    data.parcels[lone].touch(_nov(14, 13, 40))
    answer = Suggestion(
        kind=MailKind.SHIPPED,
        merchant=FASHION,
        order_numbers=(FASHION_ORDER,),
        items=("Item 1", SWEATER),
    )
    only_placeholders = Suggestion(kind=MailKind.SHIPPED, items=PLACEHOLDERS)
    data.review = {
        "r1": _answer("r1", answer),
        "r2": _answer("r2", only_placeholders, fill=True),
        "r3": _answer("r3", replace(only_placeholders, carrier="ctt"), fill=True),
    }
    assert not reconcile(data, _nov(14, 14)).removed

    changed = repair_store(data, _nov(15, 8), since=4)

    assert lone not in data.parcels
    assert pid in changed
    parcel = data.parcels[pid]
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.state.items == (SWEATER, TROUSERS)
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_ORDER
    assert set(data.review) == {"r1", "r3"}
    assert data.review["r1"].suggestion == replace(answer, items=(SWEATER,))
    assert data.review["r1"].notes == ("item_placeholder",)
    assert data.review["r3"].suggestion == Suggestion(
        kind=MailKind.SHIPPED, carrier="ctt"
    )
    assert data.engine[PLACEHOLDER_REPAIR_KEY] == {"parcels": 1, "answers": 3}
    assert repair_store(data, _nov(15, 9), since=REPAIR_VERSION) == set()


PERFUMERY = "Perfumaria Exemplo"
PERFUMERY_DOMAIN = "perfumaria-exemplo.example"
PERFUMERY_ORDER = "PX0000000001"
PERFUME = "Eau de Parfum Exemplo Rosa, 100 ml"
CREAM = "Creme de mãos Exemplo, 50 ml"
# Items the local AI may misread, which name none of the order's.
MISREAD = ("Amostra Exemplo de verão", "Cartão Exemplo de oferta")
FRAGMENTS = ("Testador", "virtual", "Recomende", "e ganhe", "Presentes", "para compra")


def _perfumery(
    origin_id: str,
    kind: MailKind,
    when: datetime,
    *,
    items: tuple[str, ...] = (),
    number: str | None = None,
    source: Source = Source.AI,
) -> Contribution:
    """The perfumery's e-mail about its order, as the local AI read it."""
    return contribution(
        origin_id,
        kind=kind,
        time=when,
        merchant=PERFUMERY,
        carrier="ctt" if number else None,
        number=number,
        orders=(PERFUMERY_ORDER,),
        items=items,
        source=source,
        label=PERFUMERY_DOMAIN,
    )


def _perfume_order(data: ParcelsData, source: Source = Source.PARSER) -> str:
    return _apply(
        data,
        _perfumery(
            "msg:o1#0",
            MailKind.ORDER,
            _nov(10, 9),
            items=(PERFUME, CREAM),
            source=source,
        ),
    )


@pytest.mark.parametrize("number", [None, CTT_1], ids=["no-number", "number"])
@pytest.mark.parametrize("ai", ["shipped", "order"])
def test_ai_items_dont_keep_a_shipment_from_the_orders_only_parcel(
    number: str | None, ai: str
) -> None:
    """Items only the local AI read don't split an order's only package.

    It may take a shop's promotions or footer for items. The shipment joins
    the order's only parcel as a guess the user can undo.
    """
    data = ParcelsData()
    order = _perfume_order(data, Source.AI if ai == "order" else Source.PARSER)

    applied = apply_contribution(
        data,
        _perfumery(
            "msg:s1#0",
            MailKind.SHIPPED,
            _nov(11, 9),
            items=MISREAD,
            number=number,
            source=Source.AI if ai == "shipped" else Source.PARSER,
        ),
        _nov(11, 9),
    )

    assert applied.parcel_id == order
    assert applied.auto_merged == REASON_SAME_ORDER
    assert list(data.parcels) == [order]
    assert data.parcels[order].state.status is ParcelStatus.SHIPPED
    split = undo_auto_merge(data, order, _nov(11, 10))
    assert split is not None
    assert set(split.origins) == {"msg:s1#0"}
    assert data.parcels[order].state.status is ParcelStatus.ORDERED


@pytest.mark.parametrize("number", [None, CTT_1], ids=["no-number", "number"])
def test_order_read_after_an_ai_shipment_joins_it(number: str | None) -> None:
    """The order's e-mail read after the shipment's joins it, undoably.

    While the shipment has no number it joins on reading. With a number
    the AI's other items keep it apart on reading, and the merchant's
    rule joins it, as before 0.1.31.
    """
    data = ParcelsData()
    shipped = _apply(
        data,
        _perfumery(
            "msg:s1#0", MailKind.SHIPPED, _nov(11, 9), items=MISREAD, number=number
        ),
    )

    applied = apply_contribution(
        data,
        _perfumery(
            "msg:o1#0",
            MailKind.ORDER,
            _nov(10, 9),
            items=(PERFUME, CREAM),
            source=Source.PARSER,
        ),
        _nov(11, 10),
    )

    if number:
        assert applied.parcel_id != shipped
        assert applied.auto_merged is None
        reconcile(data, _nov(11, 11))
        [parcel] = data.parcels.values()
        assert parcel.auto_merged is not None
        assert parcel.auto_merged.reason == REASON_SAME_MERCHANT_DOMAIN
        return
    assert applied.parcel_id == shipped
    assert applied.auto_merged == REASON_SAME_ORDER
    assert list(data.parcels) == [shipped]


def test_ai_items_still_count_with_several_parcels_or_a_delivery() -> None:
    """Only the order's only parcel takes a shipment with other AI items.

    With two parcels the shipment stays apart; a delivery naming other items
    is still only suggested.
    """
    data = ParcelsData()
    order = _perfume_order(data)
    delivered = _apply(
        data,
        _perfumery("msg:d1#0", MailKind.DELIVERED, _nov(12, 9), items=MISREAD),
    )
    assert delivered != order
    result = reconcile(data, _nov(12, 10))
    assert not result.removed
    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (order, (delivered,), REASON_SAME_ORDER)
    ]

    data = ParcelsData()
    order = _perfume_order(data)
    first = _perfumery(
        "msg:s1#0",
        MailKind.SHIPPED,
        _nov(11, 9),
        items=(PERFUME,),
        number=CTT_1,
        source=Source.PARSER,
    )
    assert _apply(data, first) == order
    second = _apply(
        data,
        _perfumery(
            "msg:s2#0",
            MailKind.SHIPPED,
            _nov(11, 10),
            items=(CREAM,),
            number=CTT_2,
            source=Source.PARSER,
        ),
    )
    third = _apply(
        data, _perfumery("msg:s3#0", MailKind.SHIPPED, _nov(11, 11), items=MISREAD)
    )
    assert third not in (order, second)
    assert not reconcile(data, _nov(11, 12)).removed
    assert len(data.parcels) == 3


def test_parser_items_still_keep_a_shipment_apart() -> None:
    """Other items that a parser read keep the shipment from the order."""
    data = ParcelsData()
    order = _perfume_order(data)
    shipped = _apply(
        data,
        _perfumery(
            "msg:s1#0",
            MailKind.SHIPPED,
            _nov(11, 9),
            items=MISREAD,
            source=Source.PARSER,
        ),
    )
    assert shipped != order
    assert not reconcile(data, _nov(11, 10)).removed


@pytest.mark.parametrize(
    ("source", "item"),
    [(Source.AI, PERFUME), (Source.PARSER, CREAM)],
    ids=["ai-order", "parser-order"],
)
def test_ai_items_dont_join_news_without_a_number_to_a_tracked_parcel(
    source: Source, item: str
) -> None:
    """A second shipment without a number may be another package.

    Once a shipment gave the order's parcel a number, the local AI's
    reading of another one with other items stays apart: that number's
    delivery would show it delivered too. A delivery naming either one's
    items goes to that one; it closes the untracked one, and is a note on the
    tracked package, whose carrier tells (#39).
    """
    data = ParcelsData()
    order = _perfume_order(data, source)
    mails = [
        _perfumery(
            "msg:s1#0",
            MailKind.SHIPPED,
            _nov(11, 9),
            items=(PERFUME,),
            number=CTT_1,
            source=source,
        ),
        _perfumery("msg:s2#0", MailKind.SHIPPED, _nov(11, 10), items=(CREAM,)),
        _perfumery("msg:d1#0", MailKind.DELIVERED, _nov(12, 9), items=(item,)),
    ]
    placed = []
    for mail in mails:
        applied = apply_contribution(data, mail, mail.origin.time)
        assert applied.auto_merged is None
        placed.append(applied.parcel_id)
        assert not reconcile(data, mail.origin.time + timedelta(minutes=5)).removed
    result = reconcile(data, _nov(13, 12))

    first, second, delivered = placed
    assert first == order
    assert second != order
    assert delivered == (order if item == PERFUME else second)
    assert not result.removed
    assert not result.suggestions
    assert {pid: parcel.state.status for pid, parcel in data.parcels.items()} == {
        order: ParcelStatus.SHIPPED,
        second: ParcelStatus.SHIPPED if item == PERFUME else ParcelStatus.DELIVERED,
    }


@pytest.mark.parametrize(
    ("items", "joins"), [(FRAGMENTS, True), (MISREAD, False)], ids=["pieces", "other"]
)
@pytest.mark.parametrize("source", [Source.PARSER, Source.AI])
def test_repair_joins_a_stored_ai_shipment_to_the_orders_only_parcel(
    source: Source, items: tuple[str, ...], joins: bool
) -> None:
    """A shipment that earlier versions kept apart by AI fragments joins.

    Other items only the local AI read still keep a tracked shipment apart
    from the order's parcel, as before 0.1.31.
    """
    data = ParcelsData()
    order = _perfume_order(data, source)
    alone = ParcelsData()
    shipped = _apply(
        alone,
        _perfumery(
            "msg:s1#0", MailKind.SHIPPED, _nov(11, 9), items=items, number=CTT_1
        ),
    )
    data.parcels.update(alone.parcels)

    changed = repair_store(data, _nov(12, 8), since=5)

    if not joins:
        assert set(data.parcels) == {order, shipped}
        return
    assert list(data.parcels) == [shipped]
    assert shipped in changed
    parcel = data.parcels[shipped]
    assert set(parcel.origins) == {"msg:o1#0", "msg:s1#0"}
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_ORDER
    assert order not in data.parcels


def test_repair_drops_fragment_items() -> None:
    """Pieces of promotions that the local AI gave as items go.

    Only the local AI's items change. Answers under review lose them too;
    a fill that offered only them goes.
    """
    data = ParcelsData()
    order = _perfume_order(data, Source.AI)
    other = ParcelsData()
    shipped = _apply(
        other,
        _perfumery(
            "msg:s1#0",
            MailKind.SHIPPED,
            _nov(11, 9),
            items=(PERFUME, "Recomende"),
            source=Source.PARSER,
        ),
    )
    data.parcels.update(other.parcels)
    merge_by_hand(data, order, [shipped], _nov(11, 10))
    (pid,) = data.parcels
    data.parcels[pid].origins["msg:o1#0"].items = (PERFUME, CREAM, *FRAGMENTS)
    data.parcels[pid].touch(_nov(11, 10))
    answer = Suggestion(
        kind=MailKind.SHIPPED,
        merchant=PERFUMERY,
        order_numbers=(PERFUMERY_ORDER,),
        items=(PERFUME, "Recomende", "e ganhe"),
    )
    only_fragments = Suggestion(kind=MailKind.SHIPPED, items=FRAGMENTS)
    data.review = {
        "r1": _answer("r1", answer),
        "r2": _answer("r2", only_fragments, fill=True),
        "r3": _answer("r3", replace(only_fragments, carrier="ctt"), fill=True),
        "r4": _answer("r4", answer, source=Source.PARSER),
    }

    changed = repair_store(data, _nov(12, 8), since=5)

    assert pid in changed
    parcel = data.parcels[pid]
    assert parcel.origins["msg:o1#0"].items == (PERFUME, CREAM)
    assert parcel.origins["msg:s1#0"].items == (PERFUME, "Recomende")
    assert set(data.review) == {"r1", "r3", "r4"}
    assert data.review["r1"].suggestion == replace(answer, items=(PERFUME,))
    assert data.review["r1"].notes == ("item_fragment",)
    assert data.review["r3"].suggestion == Suggestion(
        kind=MailKind.SHIPPED, carrier="ctt"
    )
    assert data.review["r4"].suggestion == answer
    assert data.engine[FRAGMENT_REPAIR_KEY] == {"parcels": 1, "answers": 3}
    assert repair_store(data, _nov(12, 9), since=REPAIR_VERSION) == set()


def test_repair_drops_sizes_and_labels_the_ai_gave_as_items() -> None:
    """Repair 10 drops the sizes and item-table labels the local AI gave as
    items; a parser's items and answers of a parser stay (#41)."""
    data = ParcelsData()
    order = _perfume_order(data, Source.AI)
    data.parcels[order].origins["msg:o1#0"].items = (
        PERFUME,
        "S",
        "TAMANHO: Azul-M",
        "QUANTIDADE: 2",
    )
    data.parcels[order].touch(_nov(11, 10))
    answer = Suggestion(
        kind=MailKind.SHIPPED,
        merchant=PERFUMERY,
        order_numbers=(PERFUMERY_ORDER,),
        items=(PERFUME, "38"),
    )
    data.review = {
        "r1": _answer("r1", answer),
        "r2": _answer("r2", answer, source=Source.PARSER),
    }

    changed = repair_store(data, _nov(12, 8), since=9)

    assert order in changed
    assert data.parcels[order].origins["msg:o1#0"].items == (PERFUME,)
    assert data.review["r1"].suggestion == replace(answer, items=(PERFUME,))
    assert data.review["r1"].notes == ("item_size_or_label",)
    assert data.review["r2"].suggestion == answer
    assert data.engine[SIZE_REPAIR_KEY] == {"parcels": 1, "answers": 1}


def test_repair_joins_the_delivery_to_the_package_open_then() -> None:
    """A package already delivered doesn't keep the delivery apart.

    The first package's delivery closed the order's parcel and the second
    package got its own; the second's delivery joins the parcel still open
    when it was sent.
    """
    data = ParcelsData()
    pid = _fashion_order(data, out=False)
    first = _fashion(
        "msg:d1#0",
        MailKind.DELIVERED,
        _nov(12, 13),
        orders=(FASHION_SUBS[2],),
        items=(SWEATER,),
    )
    assert _apply(data, first) == pid
    second = _apply(
        data,
        _fashion(
            "msg:s2#0",
            MailKind.SHIPPED,
            _nov(13, 9),
            orders=(FASHION_SUBS[0],),
            items=(SCARF,),
        ),
    )
    assert second != pid
    alone = ParcelsData()
    lone = _apply(
        alone,
        _fashion(
            "msg:d2#0", MailKind.DELIVERED, _nov(14, 13), orders=(FASHION_SUBS[0],)
        ),
    )
    data.parcels.update(alone.parcels)
    data.parcels[lone].origins["msg:d2#0"].items = PLACEHOLDERS
    data.parcels[lone].touch(_nov(14, 13))
    assert data.parcels[pid].state.status is ParcelStatus.DELIVERED
    assert not reconcile(data, _nov(14, 14)).removed

    repair_store(data, _nov(15, 8), since=4)

    assert lone not in data.parcels
    parcel = data.parcels[second]
    assert set(parcel.origins) == {"msg:s2#0", "msg:d2#0"}
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_ORDER
    assert data.parcels[pid].state.status is ParcelStatus.DELIVERED


# Made up: the part of Paack's order IDs before "_", shared by the packages.
PAACK_STEM = "Rb5Lq2Vm7"


def _paack(
    origin_id: str,
    when: datetime,
    *,
    number: str | None = None,
    reference: str | None = None,
    kind: MailKind = MailKind.IN_TRANSIT,
) -> Contribution:
    """Paack's e-mail about a parcel from Amazon."""
    return contribution(
        origin_id,
        kind=kind,
        time=when,
        carrier="paack",
        number=number,
        reference=reference,
        merchant="Amazon",
        label="paack.co",
    )


def test_paack_stem_is_suggested_for_each_package() -> None:
    """A stem two packages share is suggested for both; one left takes it."""
    data = ParcelsData()
    one = _apply(data, _paack("msg:p1#0", _nov(9, 8), number=f"{PAACK_STEM}_1"))
    two = _apply(data, _paack("msg:p2#0", _nov(9, 9), number=f"{PAACK_STEM}_2"))
    stem = _apply(
        data,
        _paack(
            "msg:p3#0",
            _nov(9, 10),
            reference=PAACK_STEM,
            kind=MailKind.OUT_FOR_DELIVERY,
        ),
    )
    assert len({one, two, stem}) == 3

    result = reconcile(data, _nov(9, 12))

    assert not result.removed
    assert sorted(
        (s.parcel_id, s.candidates, s.reason) for s in result.suggestions
    ) == sorted(
        [
            (one, (stem,), REASON_SAME_REFERENCE),
            (two, (stem,), REASON_SAME_REFERENCE),
        ]
    )

    remove_message(data, "p2", _nov(9, 13))
    result = reconcile(data, _nov(9, 13))

    assert result.removed == {stem}
    assert result.suggestions == []
    parcel = data.parcels[one]
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_REFERENCE
    assert parcel.state.status is ParcelStatus.OUT_FOR_DELIVERY


def test_a_reference_of_another_order_s_package_leaves_the_order_join() -> None:
    """Paack's e-mail joins its order's parcel when the stem's package is
    another order's: that package can't be the one, so nothing is unclear."""
    data = ParcelsData()
    order = _apply(
        data,
        contribution(
            "msg:o1#0",
            time=_nov(9, 8),
            merchant="Outra Loja",
            orders=["5180002002"],
            label="outra-loja.example",
        ),
    )
    other = _apply(
        data,
        contribution(
            "msg:o2#0",
            kind=MailKind.IN_TRANSIT,
            time=_nov(9, 9),
            carrier="paack",
            number=f"{PAACK_STEM}_1",
            merchant="Outra Loja",
            orders=["5180002001"],
            label="paack.co",
        ),
    )
    stem = _apply(
        data,
        contribution(
            "msg:o3#0",
            kind=MailKind.OUT_FOR_DELIVERY,
            time=_nov(10, 8),
            carrier="paack",
            reference=PAACK_STEM,
            merchant="Outra Loja",
            orders=["5180002002"],
            label="paack.co",
        ),
    )

    assert stem == order != other
    assert data.parcels[order].state.status is ParcelStatus.OUT_FOR_DELIVERY


def test_one_reconcile_joins_an_order_s_e_mail_after_pairing_by_day() -> None:
    """Pairing two of an order's parcels by day leaves one for its e-mail
    known only from the order to join in the same reconcile, as when the
    e-mails are read in time order; a second reconcile has nothing to do."""
    data = ParcelsData()
    first = _apply(
        data,
        contribution(
            "msg:j1#0",
            kind=MailKind.IN_TRANSIT,
            time=_nov(9, 4),
            orders=[ORDER_1],
            items=(LAMP,),
            reference="ENV0001",
            label="amazon.es",
        ),
        _nov(14, 9, 1),
    )
    late = _apply(
        data,
        contribution(
            "msg:j3#0",
            kind=MailKind.DELAYED,
            time=_nov(11, 20),
            merchant="Outra Loja",
            orders=[ORDER_1],
            items=(POT,),
            eta=_eta(14),
            label="dpd.pt",
        ),
        _nov(14, 9, 2),
    )
    box = _apply(
        data,
        contribution(
            "msg:j2#0",
            kind=MailKind.OUT_FOR_DELIVERY,
            time=_nov(10, 4),
            carrier="paack",
            number=f"{PAACK_STEM}_1",
            merchant="Outra Loja",
            orders=[ORDER_1],
            items=(LAMP, POT),
            reference="ENV0001",
            eta=_eta(13),
            owner="person.two",
            label="dpd.pt",
        ),
        _nov(14, 9, 3),
    )
    assert len({first, late, box}) == 3
    mark_delivered(data, box, _nov(14, 9, 4))

    reconcile(data, _nov(15, 9))

    assert list(data.parcels) == [box]
    assert not reconcile(data, _nov(15, 9)).removed


def test_one_reconcile_places_an_order_s_e_mail_again_after_a_merge() -> None:
    """An e-mail naming two orders goes to the order's parcel without a
    number; when that parcel then joins its order's parcel with one, the
    e-mail is placed again in the same reconcile, so a second has nothing
    to do."""
    data = ParcelsData()
    sent = _nov(9, 4)
    mails = [
        (
            "msg:o0#0",
            {"number": f"{PAACK_STEM}_1", "merchant": "Amazon", "orders": ["#1002"]},
        ),
        ("msg:o1#0", {"number": f"{PAACK_STEM}_2", "items": (LAMP,)}),
        ("msg:o2#0", {"orders": ["#1001"], "reference": PAACK_STEM, "items": (LAMP,)}),
        ("msg:o3#0", {"orders": ["#1001"]}),
        ("msg:o4#0", {"orders": ["#1001", "#1002"]}),
    ]
    for minute, (origin_id, fields) in enumerate(mails, 1):
        carrier = "paack" if "number" in fields or "reference" in fields else None
        _apply(
            data,
            contribution(
                origin_id,
                kind=MailKind.ORDER,
                time=sent,
                carrier=carrier,
                label="loja-exemplo.example",
                **fields,
            ),
            _nov(14, 9, minute),
        )

    reconcile(data, _nov(15, 9))
    parcels = {frozenset(p.origins): p.auto_merged for p in data.parcels.values()}

    assert not reconcile(data, _nov(15, 9)).removed
    assert {frozenset(p.origins): p.auto_merged for p in data.parcels.values()} == (
        parcels
    )


def test_one_reconcile_weighs_a_stem_again_after_the_order_s_e_mails_move() -> None:
    """An e-mail placed by the shipment's stem is weighed again once the
    order's e-mails have moved, in the same reconcile, so a second has
    nothing to do."""
    data = ParcelsData()
    mails = [
        (
            "msg:s0#0",
            MailKind.ORDER,
            _nov(10, 11),
            {"number": f"{PAACK_STEM}_1", "orders": ["#1002"]},
        ),
        (
            "msg:s1#0",
            MailKind.ORDER,
            _nov(10, 16),
            {"number": f"{PAACK_STEM}_2", "orders": ["#1001"]},
        ),
        (
            "msg:s2#0",
            MailKind.ORDER,
            _nov(12, 22),
            {"merchant": "Loja Exemplo", "orders": ["#1001", "#1002"]},
        ),
        (
            "msg:s3#0",
            MailKind.ORDER,
            _nov(10, 1),
            {"reference": PAACK_STEM, "orders": ["#1001"]},
        ),
        ("msg:s4#0", MailKind.DELIVERED, _nov(10, 21), {"number": f"{PAACK_STEM}_2"}),
    ]
    for minute, (origin_id, kind, sent, fields) in enumerate(mails, 1):
        carrier = "paack" if "number" in fields or "reference" in fields else None
        _apply(
            data,
            contribution(
                origin_id,
                kind=kind,
                time=sent,
                carrier=carrier,
                label=SELLER_SHOP,
                **fields,
            ),
            _nov(14, 9, minute),
        )

    reconcile(data, _nov(17, 9))
    parcels = {
        frozenset(p.origins): (p.state.status, p.auto_merged)
        for p in data.parcels.values()
    }

    assert not reconcile(data, _nov(17, 9)).removed
    assert {
        frozenset(p.origins): (p.state.status, p.auto_merged)
        for p in data.parcels.values()
    } == parcels


# Two packages of a Paack shipment, and e-mails with only its stem, by hour.
PAACK_MAILS = {
    "one": ("msg:q1#0", 8, {"number": f"{PAACK_STEM}_1"}),
    "stem": ("msg:q2#0", 9, {"reference": PAACK_STEM}),
    "two": ("msg:q3#0", 10, {"number": f"{PAACK_STEM}_2"}),
    "stem2": ("msg:q4#0", 11, {"reference": PAACK_STEM}),
}


def _read_paack(
    order: Iterable[str], delivered: Collection[str] = ()
) -> tuple[ParcelsData, Reconciled]:
    """Read the e-mails in this order, a minute apart, then reconcile.

    The store is saved and loaded in between, as after a restart.
    """
    data = ParcelsData()
    for step, name in enumerate(order):
        origin_id, hour, fields = PAACK_MAILS[name]
        kind = MailKind.DELIVERED if name in delivered else MailKind.IN_TRANSIT
        _apply(
            data,
            _paack(origin_id, _nov(10, hour), kind=kind, **fields),
            _nov(10, 12, step),
        )
    data = ParcelsData.from_dict(data.as_dict())
    return data, reconcile(data, _nov(10, 13))


def _partition(data: ParcelsData) -> set[frozenset[str]]:
    return {frozenset(parcel.origins) for parcel in data.parcels.values()}


def _holder(data: ParcelsData, origin_id: str) -> Parcel:
    return next(p for p in data.parcels.values() if origin_id in p.origins)


def _same_reference_suggestions(
    result: Reconciled,
) -> list[tuple[str, tuple[str, ...]]]:
    assert {s.reason for s in result.suggestions} <= {REASON_SAME_REFERENCE}
    return sorted((s.parcel_id, s.candidates) for s in result.suggestions)


@pytest.mark.parametrize("order", list(permutations(("one", "stem", "two"))))
def test_paack_stem_ends_the_same_in_any_reading_order(order: tuple[str, ...]) -> None:
    """Which package a stem's e-mail joins doesn't depend on the reading order.

    Both packages were on their way when it was sent: each gets a suggestion.
    """
    data, result = _read_paack(order)

    assert _partition(data) == {
        frozenset({"msg:q1#0"}),
        frozenset({"msg:q2#0"}),
        frozenset({"msg:q3#0"}),
    }
    one, stem, two = (_holder(data, f"msg:q{n}#0").id for n in (1, 2, 3))
    expected = sorted([(one, (stem,)), (two, (stem,))])
    assert _same_reference_suggestions(result) == expected
    assert all(parcel.auto_merged is None for parcel in data.parcels.values())

    again = reconcile(data, _nov(10, 14))
    assert not again.removed
    assert len(data.parcels) == 3
    assert _same_reference_suggestions(again) == expected


@pytest.mark.parametrize("order", list(permutations(("one", "stem", "two"))))
def test_paack_stem_joins_the_package_open_when_sent(order: tuple[str, ...]) -> None:
    """Package one was delivered before the stem's e-mail: it's about two.

    In any reading order, as a guess the user can undo.
    """
    data, _ = _read_paack(order, delivered={"one"})

    assert _partition(data) == {
        frozenset({"msg:q1#0"}),
        frozenset({"msg:q2#0", "msg:q3#0"}),
    }
    two = _holder(data, "msg:q3#0")
    assert two.auto_merged is not None
    assert two.auto_merged.reason == REASON_SAME_REFERENCE
    assert two.auto_merged.all_origins == {"msg:q2#0"}
    assert not reconcile(data, _nov(10, 14)).removed
    assert two.auto_merged.all_origins == {"msg:q2#0"}

    undo_auto_merge(data, two.id, _nov(10, 15))
    result = reconcile(data, _nov(10, 16))

    # Not this one: the stem doesn't fall to the package delivered before.
    assert len(data.parcels) == 3
    one, stem = _holder(data, "msg:q1#0").id, _holder(data, "msg:q2#0").id
    assert _same_reference_suggestions(result) == [(one, (stem,))]


@pytest.mark.parametrize("order", list(permutations(PAACK_MAILS)))
def test_paack_stems_stay_together_in_any_reading_order(
    order: tuple[str, ...],
) -> None:
    """E-mails with only the stem stay together, whichever was read first."""
    data, _ = _read_paack(order)

    assert _partition(data) == {
        frozenset({"msg:q1#0"}),
        frozenset({"msg:q3#0"}),
        frozenset({"msg:q2#0", "msg:q4#0"}),
    }


@pytest.mark.parametrize("order", [("one", "stem", "two"), ("stem", "one", "two")])
def test_paack_stem_merged_by_the_user_stays(order: tuple[str, ...]) -> None:
    """A suggestion the user accepted isn't taken back when reconciling."""
    data, _ = _read_paack(order)
    one, stem = _holder(data, "msg:q1#0").id, _holder(data, "msg:q2#0").id

    accept_suggestion(data, one, stem, _nov(10, 14))
    result = reconcile(data, _nov(10, 15))

    assert not result.removed
    assert result.suggestions == []
    assert _holder(data, "msg:q2#0").id == one
    assert data.parcels[one].auto_merged is None


def test_paack_stem_stays_in_a_package_the_user_merged_into() -> None:
    """Accepting a merge into a package keeps the stem's e-mail it holds.

    Even once a second package with the stem shows up.
    """
    data = ParcelsData()
    one = _apply(
        data, _paack("msg:q1#0", _nov(10, 8), number=f"{PAACK_STEM}_1"), _nov(10, 12)
    )
    stem = _paack("msg:q2#0", _nov(10, 9), reference=PAACK_STEM)
    assert _apply(data, stem, _nov(10, 12, 1)) == one
    order = _apply(
        data,
        contribution(
            "msg:o1#0",
            kind=MailKind.ORDER,
            time=_nov(10, 7),
            merchant="Amazon",
            orders=(ORDER_1,),
            label="amazon.es",
        ),
        _nov(10, 12, 2),
    )

    accept_suggestion(data, one, order, _nov(10, 12, 3))
    _apply(
        data,
        _paack("msg:q3#0", _nov(10, 10), number=f"{PAACK_STEM}_2"),
        _nov(10, 12, 4),
    )
    result = reconcile(data, _nov(10, 13))

    assert _holder(data, "msg:q2#0").id == one
    assert result.suggestions == []


@pytest.mark.parametrize("order", [("one", "stem", "two"), ("stem", "one", "two")])
def test_paack_stem_guess_the_user_kept_stays(order: tuple[str, ...]) -> None:
    """Once the user keeps the guess, reconciling doesn't flag it again."""
    data, _ = _read_paack(order, delivered={"one"})
    two = _holder(data, "msg:q3#0")

    update_parcel(data, two.id, {"confirm_merge": True}, _nov(10, 14))
    reconcile(data, _nov(10, 15))

    assert two.auto_merged is None
    assert _holder(data, "msg:q2#0") is two


def test_paack_stem_parcel_the_user_merged_stays() -> None:
    """Parcels the user merged stay merged, the stem's e-mails included."""
    data, _ = _read_paack(("one", "stem", "two"), delivered={"one"})
    two = _holder(data, "msg:q3#0")
    other = _apply(
        data,
        _ctt("msg:c1#0", CTT_1, MailKind.DELIVERED, _nov(10, 8, 30)),
        _nov(10, 14),
    )

    merge_by_hand(data, other, [two.id], _nov(10, 14))
    reconcile(data, _nov(10, 15))

    assert _partition(data) == {
        frozenset({"msg:q1#0"}),
        frozenset({"msg:c1#0", "msg:q2#0", "msg:q3#0"}),
    }


@pytest.mark.parametrize("accept", [False, True], ids=["by-hand", "suggestion"])
def test_merging_parcels_kept_apart_forgets_the_pair(accept: bool) -> None:
    """The user's merge undoes their "keep apart", once and for all.

    Even when an e-mail of one side has since gone to a parcel of its own.
    """
    data = ParcelsData()
    box = _apply(data, _ctt("msg:a1#0", CTT_1, MailKind.SHIPPED, _nov(10, 9)))
    other = _apply(data, _ctt("msg:a2#0", CTT_2, MailKind.SHIPPED, _nov(10, 10)))
    order = _apply(data, _amazon("msg:b1#0", ORDER_1, _nov(10, 8), None))
    data.engine[KEPT_APART] = [[["msg:a1#0", "msg:a2#0"], ["msg:b1#0"]]]

    if accept:
        accept_suggestion(data, box, order, _nov(10, 12))
    else:
        merge_by_hand(data, box, [order], _nov(10, 12))
    reconcile(data, _nov(10, 13))

    assert _partition(data) == {
        frozenset({"msg:a1#0", "msg:b1#0"}),
        frozenset({"msg:a2#0"}),
    }
    assert other in data.parcels
    assert KEPT_APART not in data.engine


@pytest.mark.parametrize("order", list(permutations(range(3))))
def test_paack_stem_from_a_shop_ends_the_same_in_any_reading_order(
    order: tuple[int, ...],
) -> None:
    """A shop that relays Paack's notices: its rule holds in any order.

    The shop's e-mail with only the stem came before both packages' notices,
    so its parcel joins the first shipment that followed, as a guess.
    """
    mails = [
        contribution(
            "msg:s1#0",
            kind=MailKind.ORDER,
            time=_nov(10, 8),
            carrier="paack",
            number=f"{PAACK_STEM}_1",
            label=SHOP,
        ),
        contribution(
            "msg:s2#0",
            kind=MailKind.ORDER,
            time=_nov(9, 18),
            carrier="paack",
            reference=PAACK_STEM,
            label=SHOP,
        ),
        contribution(
            "msg:s3#0",
            kind=MailKind.ORDER,
            time=_nov(13, 2),
            carrier="paack",
            number=f"{PAACK_STEM}_2",
            label=SHOP,
        ),
    ]
    data = ParcelsData()
    for step, index in enumerate(order):
        _apply(data, mails[index], _nov(13, 9, step))

    reconcile(data, _nov(13, 10))

    assert _partition(data) == {
        frozenset({"msg:s1#0", "msg:s2#0"}),
        frozenset({"msg:s3#0"}),
    }
    first = _holder(data, "msg:s1#0")
    assert first.auto_merged is not None
    assert first.auto_merged.reason == REASON_SAME_MERCHANT_DOMAIN
    assert first.auto_merged.all_origins == {"msg:s2#0"}


S10 = "RR482915732PT"
S10_OTHER = "RR123456785PT"
DPD = "05212345678901"
SELLER_NAME = "Loja Exemplo"

# A shop's e-mails about one order: (kind, hours since 10 November began,
# details).
Mail = tuple[MailKind, int, dict[str, Any]]


def _in_any_order(mails: list[Mail]) -> list[tuple[int, ...]]:
    return list(permutations(range(len(mails))))


def _read_into(
    mails: list[Mail], order: tuple[int, ...], *, live: bool = False
) -> ParcelsData:
    """Read the e-mails in ``order``, then look at the parcels again. With
    ``live``, look after each e-mail too, as mail checks reading them one
    at a time do."""
    data = ParcelsData()
    for step, index in enumerate(order):
        kind, hour, details = mails[index]
        apply_contribution(
            data,
            contribution(
                f"msg:t{index}#0",
                kind=kind,
                time=_nov(10) + timedelta(hours=hour),
                **{"label": SELLER_SHOP, **details},
            ),
            _nov(13, 9, step),
        )
        if live:
            reconcile(data, _nov(13, 9, step))
    reconcile(data, _nov(13, 10))
    return data


# Read in one mail check, or in one check each.
CHECKS = pytest.mark.parametrize("live", [False, True], ids=["one-check", "checks"])


def _outcome(data: ParcelsData) -> dict[frozenset[int], str]:
    """Return each parcel's e-mails and status."""
    return {
        frozenset(int(oid.removeprefix("msg:t")[:-2]) for oid in parcel.origins): (
            parcel.state.status
        )
        for parcel in data.parcels.values()
    }


def _read(mails: list[Mail], order: tuple[int, ...]) -> dict[frozenset[int], str]:
    """Read the e-mails in ``order``; return each parcel's e-mails and status."""
    return _outcome(_read_into(mails, order))


CANCELLED_ORDER: list[Mail] = [
    (MailKind.ORDER, 8, {"orders": (ORDER_1,)}),
    (MailKind.CANCELLED, 13, {"orders": (ORDER_1,)}),
]
CANCELLED_ITEM: list[Mail] = [
    (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (LAMP,)}),
    (MailKind.ORDER, 9, {"orders": (ORDER_1,), "items": (POT,)}),
    (MailKind.CANCELLED, 13, {"orders": (ORDER_1,), "items": (POT,)}),
]
BOTTLE = "Garrafa Exemplo térmica em aço inoxidável, 750 ml, parede dupla"
LID = "Tampa Exemplo com palhinha de silicone, pack de 2"
CHAIR = "Cadeira Exemplo de escritório com apoio lombar, preta"
# Order and cancellation e-mails cut long titles at different points.
CANCELLED_CUT_TITLES: list[Mail] = [
    (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (BOTTLE, LID)}),
    (
        MailKind.CANCELLED,
        13,
        {
            "orders": (ORDER_1,),
            "items": ("Garrafa Exemplo térmica em aço…", "1 x Tampa Exemplo com palh"),
        },
    ),
]
CANCELLED_FULL_TITLES: list[Mail] = [
    (
        MailKind.ORDER,
        8,
        {
            "orders": (ORDER_1,),
            "items": (
                "Garrafa Exemplo térmica em aço inoxidável, 750...",
                "Tampa Exemplo com palhinha de silicone, pack",
            ),
        },
    ),
    (MailKind.CANCELLED, 13, {"orders": (ORDER_1,), "items": (BOTTLE, LID)}),
]
# A cancellation of the same order that lists another item.
CANCELLED_OTHER_ITEMS: list[Mail] = [
    (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (BOTTLE, LID)}),
    (MailKind.CANCELLED, 13, {"orders": (ORDER_1,), "items": (CHAIR,)}),
]
CANCELLED_SHIPMENT: list[Mail] = [
    (MailKind.CANCELLED, 8, {"carrier": "paack", "reference": PAACK_STEM}),
    (MailKind.ORDER, 10, {"carrier": "paack", "number": f"{PAACK_STEM}_1"}),
]
CANCELLED_SHIPMENT_LATER: list[Mail] = [
    (MailKind.ORDER, 8, {"carrier": "paack", "number": f"{PAACK_STEM}_1"}),
    (MailKind.CANCELLED, 10, {"carrier": "paack", "reference": PAACK_STEM}),
]


@pytest.mark.parametrize(
    ("mails", "expected"),
    [
        (CANCELLED_ORDER, {frozenset({0, 1}): ParcelStatus.CANCELLED}),
        (
            CANCELLED_ITEM,
            {
                frozenset({0}): ParcelStatus.ORDERED,
                frozenset({1, 2}): ParcelStatus.CANCELLED,
            },
        ),
        (CANCELLED_CUT_TITLES, {frozenset({0, 1}): ParcelStatus.CANCELLED}),
        (CANCELLED_FULL_TITLES, {frozenset({0, 1}): ParcelStatus.CANCELLED}),
        (
            CANCELLED_OTHER_ITEMS,
            {
                frozenset({0}): ParcelStatus.ORDERED,
                frozenset({1}): ParcelStatus.CANCELLED,
            },
        ),
        (CANCELLED_SHIPMENT, {frozenset({0, 1}): ParcelStatus.CANCELLED}),
        (CANCELLED_SHIPMENT_LATER, {frozenset({0, 1}): ParcelStatus.CANCELLED}),
    ],
    ids=[
        "order",
        "item",
        "cut-titles",
        "full-titles",
        "other-items",
        "shipment",
        "shipment-later",
    ],
)
def test_a_cancellation_cancels_its_order_in_any_reading_order(
    mails: list[Mail], expected: dict[frozenset[int], str]
) -> None:
    """A cancellation read before its order isn't lost: the order joins it."""
    for order in _in_any_order(mails):
        assert _read(mails, order) == expected, order


def test_a_cancellation_of_other_items_suggests_no_merge() -> None:
    """A cancellation that lists other items is another package of the order:
    it stays a parcel of its own, and no suggestion offers to merge them."""
    for order in _in_any_order(CANCELLED_OTHER_ITEMS):
        data = ParcelsData()
        for step, index in enumerate(order):
            kind, hour, details = CANCELLED_OTHER_ITEMS[index]
            apply_contribution(
                data,
                contribution(
                    f"msg:t{index}#0",
                    kind=kind,
                    time=_nov(10, hour),
                    label=SELLER_SHOP,
                    **details,
                ),
                _nov(13, 9, step),
            )
        assert reconcile(data, _nov(13, 10)).suggestions == [], order
        assert len(data.parcels) == 2, order


DELIVERED_FIRST: list[Mail] = [
    (MailKind.DELIVERED, 8, {"orders": (ORDER_1,)}),
    (MailKind.ORDER, 11, {"carrier": "ctt", "number": S10, "orders": (ORDER_1,)}),
]
DELIVERED_ITEM: list[Mail] = [
    (MailKind.ORDER, 8, {"carrier": "ctt", "number": S10, "orders": (ORDER_1,)}),
    (MailKind.DELIVERED, 11, {"orders": (ORDER_1,), "items": (LAMP,)}),
]
DELIVERED_TWICE: list[Mail] = [
    (MailKind.DELIVERED, 8, {"carrier": "ctt", "number": S10, "orders": (ORDER_1,)}),
    (MailKind.DELIVERED, 9, {"orders": (ORDER_1,)}),
]


@pytest.mark.parametrize(
    ("mails", "expected"),
    [
        (
            DELIVERED_FIRST,
            {
                frozenset({0}): ParcelStatus.DELIVERED,
                frozenset({1}): ParcelStatus.ORDERED,
            },
        ),
        (DELIVERED_TWICE, {frozenset({0, 1}): ParcelStatus.DELIVERED}),
    ],
    ids=["before-its-package", "twice"],
)
def test_a_delivery_without_a_number_ends_the_same_in_any_reading_order(
    mails: list[Mail], expected: dict[frozenset[int], str]
) -> None:
    """A shop's "delivered" e-mail joins the order's only package once its
    carrier delivered it, but never a package first heard of after it."""
    for order in _in_any_order(mails):
        assert _read(mails, order) == expected, order


def test_a_delivery_without_a_number_never_closes_a_tracked_package() -> None:
    """A shop's "delivered" e-mail naming only the order and an item leaves
    the order's package with a tracking number open, in any reading order:
    its carrier tells (#39). It's a note on the package that closes nothing,
    while the user says (see the engine)."""
    for order in _in_any_order(DELIVERED_ITEM):
        assert _read(DELIVERED_ITEM, order) == {
            frozenset({0, 1}): ParcelStatus.ORDERED
        }, order


@pytest.mark.parametrize(
    "key",
    [{"orders": ("#1002",)}, {"reference": "ENV0001"}],
    ids=["order-number", "shipment-reference"],
)
def test_a_shop_named_in_a_later_email_ends_the_same_in_any_reading_order(
    key: dict[str, Any],
) -> None:
    """A short number is the shop's: its e-mails join once one names it."""
    mails: list[Mail] = [
        (MailKind.ORDER, 8, {"merchant": SELLER_NAME, **key}),
        (MailKind.ORDER, 9, key),
    ]
    for order in _in_any_order(mails):
        assert _read(mails, order) == {frozenset({0, 1}): ParcelStatus.ORDERED}, order


ORDER_THEN_PACKAGES: list[Mail] = [
    (MailKind.ORDER, 8, {"orders": (ORDER_1,)}),
    (
        MailKind.ORDER,
        9,
        {"carrier": "ctt", "number": S10, "orders": (ORDER_1,), "items": (LAMP,)},
    ),
    (
        MailKind.ORDER,
        10,
        {"carrier": "dpd", "number": DPD, "orders": (ORDER_1,), "items": (POT,)},
    ),
]
ORDER_BETWEEN_ITEMS: list[Mail] = [
    (MailKind.ORDER, 9, {"orders": (ORDER_1,), "items": (LAMP,)}),
    (MailKind.ORDER, 10, {"orders": (ORDER_1,)}),
    (MailKind.ORDER, 11, {"orders": (ORDER_1,), "items": (POT,)}),
]
ORDER_BETWEEN_PACKAGES: list[Mail] = [
    (MailKind.ORDER, 8, {"carrier": "dpd", "number": DPD, "orders": (ORDER_1,)}),
    (MailKind.ORDER, 9, {"orders": (ORDER_1,)}),
    (MailKind.ORDER, 10, {"carrier": "ctt", "number": S10, "orders": (ORDER_1,)}),
]


@pytest.mark.parametrize(
    "mails",
    [ORDER_THEN_PACKAGES, ORDER_BETWEEN_ITEMS, ORDER_BETWEEN_PACKAGES],
    ids=["then-packages", "between-items", "between-packages"],
)
def test_an_order_email_joins_the_same_package_in_any_reading_order(
    mails: list[Mail],
) -> None:
    """An order's e-mail that fits several of its packages joins the one last
    heard of before it was sent, or the first heard of after it."""
    expected = {
        frozenset({0, 1}): ParcelStatus.ORDERED,
        frozenset({2}): ParcelStatus.ORDERED,
    }
    for order in _in_any_order(mails):
        assert _read(mails, order) == expected, order


def test_an_order_email_takes_the_local_ai_s_fill_along() -> None:
    """The date the local AI filled in for an order's e-mail goes with it."""
    fill = fill_contribution(
        Suggestion(kind=MailKind.ORDER, eta_start=date(2026, 11, 12)),
        message_hash="t0",
        time=_nov(10, 8),
        label=SELLER_SHOP,
    )
    assert fill is not None
    mails = ORDER_THEN_PACKAGES
    for order in _in_any_order(mails):
        data = ParcelsData()
        for step, index in enumerate(order):
            kind, hour, details = mails[index]
            mail = contribution(
                f"msg:t{index}#0",
                kind=kind,
                time=_nov(10, hour),
                label=SELLER_SHOP,
                **details,
            )
            apply_contribution(data, mail, _nov(13, 9, step))
            if index == 0:
                apply_contribution(data, fill, _nov(13, 9, step) + _SECONDS_30)
        reconcile(data, _nov(13, 10))

        assert _partition(data) == {
            frozenset({"msg:t0#0", "msg:t0#ai", "msg:t1#0"}),
            frozenset({"msg:t2#0"}),
        }, order


def test_a_shipment_reference_joins_its_order_in_any_reading_order() -> None:
    """An e-mail with an order and Paack's shipment joins them both."""
    mails: list[Mail] = [
        (MailKind.ORDER, 8, {"orders": (ORDER_1,)}),
        (MailKind.ORDER, 8, {"carrier": "paack", "number": f"{PAACK_STEM}_1"}),
        (
            MailKind.ORDER,
            8,
            {"carrier": "paack", "reference": PAACK_STEM, "orders": (ORDER_1,)},
        ),
    ]
    for order in _in_any_order(mails):
        assert _read(mails, order) == {frozenset({0, 1, 2}): ParcelStatus.ORDERED}, (
            order
        )


def _two_packages(out_hour: int, delivered_hour: int) -> list[Mail]:
    """Return an order's e-mails: its lamp's package is delivered and its
    pot's is out for delivery when the shop says the order was delivered."""
    return [
        (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (LAMP, POT)}),
        (
            MailKind.SHIPPED,
            9,
            {"carrier": "ctt", "number": S10, "orders": (ORDER_1,), "items": (LAMP,)},
        ),
        (
            MailKind.SHIPPED,
            10,
            {
                "carrier": "ctt",
                "number": S10_OTHER,
                "orders": (ORDER_1,),
                "items": (POT,),
            },
        ),
        (
            MailKind.OUT_FOR_DELIVERY,
            out_hour,
            {"carrier": "ctt", "number": S10_OTHER, "orders": (ORDER_1,)},
        ),
        (MailKind.DELIVERED, delivered_hour, {"carrier": "ctt", "number": S10}),
        (
            MailKind.DELIVERED,
            13,
            {"orders": (ORDER_1,), "carrier": "ctt", "source": Source.AI},
        ),
    ]


@CHECKS
@pytest.mark.parametrize(
    ("out_hour", "delivered_hour"),
    [(11, 12), (12, 11)],
    ids=["out-first", "delivered-first"],
)
def test_a_delivery_without_a_number_closes_no_open_package_in_any_reading_order(
    out_hour: int, delivered_hour: int, live: bool
) -> None:
    """A shop's "delivered" e-mail naming only the order never closes the
    package still on its way when it was sent (#39): it's a note on the one
    its carrier delivered. Looking again doesn't move it."""
    mails = _two_packages(out_hour, delivered_hour)
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        outcome = _outcome(data)
        assert outcome == {
            **{
                origins: ParcelStatus.DELIVERED
                for origins in outcome
                if {1, 4} <= origins
            },
            **{
                origins: ParcelStatus.OUT_FOR_DELIVERY
                for origins in outcome
                if {2, 3} <= origins
            },
        }, order
        assert len(outcome) == 2, order
        assert [origins for origins in outcome if 5 in origins] == [
            next(origins for origins in outcome if {1, 4} <= origins)
        ], order
        assert not reconcile(data, _nov(13, 11)).changed, order


SHOP_DELIVERED: Mail = (MailKind.DELIVERED, 13, {"orders": (ORDER_1,)})


@CHECKS
@pytest.mark.parametrize(
    "delivered",
    [_two_packages(11, 12)[5], SHOP_DELIVERED],
    ids=["ai-with-carrier", "shop"],
)
def test_a_delivery_without_a_number_closes_neither_of_two_open_packages(
    delivered: Mail, live: bool
) -> None:
    """With both packages on their way when it was sent, the shop's
    "delivered" e-mail naming only the order closes neither, in any reading
    order (#39): it's a note on one that closes nothing, never a parcel of
    its own, while the user says. Looking again doesn't move it."""
    mails = [*_two_packages(11, 12)[:3], delivered]
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        packages = [_holder(data, f"msg:t{index}#0") for index in (1, 2)]
        assert not again.changed, order
        assert not again.suggestions, order
        assert packages[0] is not packages[1], order
        assert len(data.parcels) == 2, order
        assert {package.state.status for package in packages} == {
            ParcelStatus.SHIPPED
        }, order
        assert sum("msg:t3#0" in package.origins for package in packages) == 1


def test_a_delivery_naming_only_the_order_ends_the_same_in_any_reading_order() -> None:
    """Two packages on their way and the shop's "delivered" e-mail naming
    only the order end as the two packages on their way, whatever order
    they're read in (#39)."""
    packages = _two_packages(11, 12)
    mails = [packages[1], packages[2], SHOP_DELIVERED]
    for order in _in_any_order(mails):
        data = _read_into(mails, order)
        again = reconcile(data, _nov(13, 11))
        outcome = _outcome(data)
        assert set(outcome.values()) == {ParcelStatus.SHIPPED}, order
        assert {origins - {2} for origins in outcome} == {
            frozenset({0}),
            frozenset({1}),
        }, order
        assert not again.changed, order
        assert not again.suggestions, order


def test_a_delivery_the_user_put_with_one_of_two_packages_stays_there() -> None:
    """The shop's "delivered" e-mail naming only the order waits for the
    user (#39); accepting it with one package's number closes that one for
    good."""
    mails = [*_two_packages(11, 12)[:3], SHOP_DELIVERED]
    data = _read_into(mails, (0, 1, 2))
    shop = contribution(
        "msg:t3#0",
        kind=MailKind.DELIVERED,
        time=_nov(10, 13),
        label=SELLER_SHOP,
        orders=(ORDER_1,),
    )
    assert held_order_news(data, shop)
    package = _holder(data, "msg:t2#0")
    accepted = contribution(
        "msg:t3#0",
        kind=MailKind.DELIVERED,
        time=_nov(10, 13),
        label=SELLER_SHOP,
        orders=(ORDER_1,),
        carrier="ctt",
        number=S10_OTHER,
    )
    accepted.origin.confirmed = True
    assert apply_contribution(data, accepted, _nov(13, 11)).parcel_id == package.id
    again = reconcile(data, _nov(13, 12))
    assert _holder(data, "msg:t3#0") is package
    assert package.state.status is ParcelStatus.DELIVERED
    assert _holder(data, "msg:t1#0").state.status is ParcelStatus.SHIPPED
    assert not again.changed
    assert not again.suggestions


@pytest.mark.parametrize(
    ("came", "closes"),
    [((), "msg:t1#0"), (("msg:t1#0",), None)],
    ids=["one-on-its-way", "one-came"],
)
def test_an_accepted_delivery_without_a_number_closes_only_the_order_s_one(
    came: tuple[str, ...], closes: str | None
) -> None:
    """The user's acceptance of the shop's "delivered" naming only the order,
    applied by any path, closes the order's one package on its way; with one
    already come, it's a note there and closes nothing (#39 round 1)."""
    mails = _two_packages(11, 12)[:2] if not came else _two_packages(11, 12)[:3]
    data = _read_into(mails, tuple(range(len(mails))))
    for origin_id in came:
        mark_delivered(data, _holder(data, origin_id).id, _nov(10, 12))
    open_before = {
        parcel.id
        for parcel in data.parcels.values()
        if parcel.state.status is not ParcelStatus.DELIVERED
    }
    accepted = contribution(
        "msg:t9#0",
        kind=MailKind.DELIVERED,
        time=_nov(10, 13),
        label=SELLER_SHOP,
        orders=(ORDER_1,),
    )
    accepted.origin.confirmed = True

    apply_contribution(data, accepted, _nov(13, 11))
    reconcile(data, _nov(13, 12))

    closed = {
        parcel.id
        for parcel in data.parcels.values()
        if parcel.id in open_before and parcel.state.status is ParcelStatus.DELIVERED
    }
    assert closed == ({_holder(data, closes).id} if closes else set())


def test_a_delivery_without_a_number_skips_a_package_heard_of_after_it() -> None:
    """A shop's "delivered" e-mail naming only the order is about the package
    on its way when it was sent, also when the order's next package, first
    heard of after it, was read before either: it's no candidate. It closes
    neither (#39): it's a note on the first while the user says."""
    mails: list[Mail] = [
        (
            MailKind.SHIPPED,
            8,
            {"carrier": "ctt", "number": S10, "orders": (ORDER_1,), "items": (LAMP,)},
        ),
        (MailKind.DELIVERED, 9, {"orders": (ORDER_1,)}),
        (
            MailKind.SHIPPED,
            10,
            {
                "carrier": "ctt",
                "number": S10_OTHER,
                "orders": (ORDER_1,),
                "items": (POT,),
            },
        ),
    ]
    for order in _in_any_order(mails):
        data = _read_into(mails, order)
        again = reconcile(data, _nov(13, 11))
        assert _outcome(data) == {
            frozenset({0, 1}): ParcelStatus.SHIPPED,
            frozenset({2}): ParcelStatus.SHIPPED,
        }, order
        assert not again.changed, order
        assert not again.suggestions, order


@CHECKS
def test_a_delivery_after_its_package_came_is_a_note_on_it(live: bool) -> None:
    """A shop's "delivered" e-mail naming only the order, sent once its
    carrier delivered one package, is a note on that one, no guess, in any
    reading order, read before or after it: the package still on its way
    stays open (#39)."""
    mails: list[Mail] = [
        *_two_packages(11, 12)[:3],
        (MailKind.DELIVERED, 11, {"carrier": "ctt", "number": S10}),
        SHOP_DELIVERED,
    ]
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        package = _holder(data, "msg:t2#0")
        lamp = _holder(data, "msg:t1#0")
        assert package.state.status is ParcelStatus.SHIPPED, order
        assert lamp.state.status is ParcelStatus.DELIVERED, order
        assert "msg:t4#0" not in package.origins, order
        assert not any(
            "msg:t4#0" in parcel.auto_merged.all_origins
            for parcel in data.parcels.values()
            if parcel.auto_merged is not None
        ), order
        assert "msg:t4#0" in lamp.origins, order


# The carrier's news of the lamp's package, naming no order, that afternoon.
LAMP_OUT: Mail = (MailKind.OUT_FOR_DELIVERY, 14, {"carrier": "ctt", "number": S10})


def _of_the_shop(mails: list[Mail]) -> list[Mail]:
    """Return the e-mails naming the shop, as its own and its carrier's do."""
    return [
        (kind, hour, {**details, "merchant": SELLER_NAME})
        for kind, hour, details in mails
    ]


def _order_suggestions(
    result: Reconciled, delivery: Parcel, packages: list[Parcel]
) -> None:
    assert {
        (suggestion.parcel_id, suggestion.candidates, suggestion.reason)
        for suggestion in result.suggestions
    } == {(package.id, (delivery.id,), REASON_SAME_ORDER) for package in packages}


@CHECKS
def test_a_delivery_left_apart_stays_apart_when_a_package_is_out_that_day(
    live: bool,
) -> None:
    """A shop's "delivered" e-mail naming only the order, read while both
    packages were on their way, isn't put on the one its carrier says is out
    for delivery that day: no guess by the day picks one of an order's
    packages, in any reading order or on looking again, and it closes
    neither (#39)."""
    mails = _of_the_shop([*_two_packages(11, 12)[:3], SHOP_DELIVERED, LAMP_OUT])
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        lamp, pot = (_holder(data, f"msg:t{index}#0") for index in (1, 2))
        assert not again.changed, order
        assert not again.suggestions, order
        assert len(data.parcels) == 2, order
        assert lamp.origins.keys() >= {"msg:t1#0", "msg:t4#0"}, order
        assert not any(
            "msg:t3#0" in parcel.auto_merged.all_origins
            for parcel in data.parcels.values()
            if parcel.auto_merged is not None
        ), order
        assert lamp.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert pot.state.status is ParcelStatus.SHIPPED, order


def test_a_delivery_placed_by_an_earlier_release_stays_apart() -> None:
    """A delivery an earlier release put on one of two packages on their
    way no longer closes it (#39), and looking again, as the first start
    after an update does, doesn't put it on the other package out for
    delivery that day."""
    mails = _of_the_shop([*_two_packages(11, 12)[:3], SHOP_DELIVERED, LAMP_OUT])
    data = _read_into(mails, (0, 1, 2, 4))
    alone = ParcelsData()
    kind, hour, details = mails[3]
    apply_contribution(
        alone,
        contribution(
            "msg:t3#0",
            kind=kind,
            time=_nov(10) + timedelta(hours=hour),
            **{"label": SELLER_SHOP, **details},
        ),
        _nov(13, 9, 3),
    )
    [delivery] = alone.parcels.values()
    data.parcels[delivery.id] = delivery
    pot = _holder(data, "msg:t2#0")
    merge_parcels(data, pot.id, (delivery.id,), _nov(13, 11))
    assert pot.origins["msg:t3#0"].by_order

    reconcile(data, _nov(13, 12))
    again = reconcile(data, _nov(13, 13))

    lamp = _holder(data, "msg:t1#0")
    assert _holder(data, "msg:t3#0") is pot
    assert len(data.parcels) == 2
    assert lamp.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert pot.state.status is ParcelStatus.SHIPPED
    assert not again.changed
    assert not again.suggestions


def test_a_delivery_kept_apart_skips_a_package_heard_of_after_it() -> None:
    """A delivery read before its packages stays, without closing it, on the
    package on its way when it was sent (#39); the order's next package,
    first heard of after it, doesn't get it when its carrier says it's out
    for delivery that day."""
    mails = _of_the_shop(
        [
            (
                MailKind.SHIPPED,
                8,
                {"carrier": "ctt", "number": S10, "orders": (ORDER_1,)},
            ),
            (MailKind.DELIVERED, 9, {"orders": (ORDER_1,)}),
            (
                MailKind.SHIPPED,
                10,
                {"carrier": "ctt", "number": S10_OTHER, "orders": (ORDER_1,)},
            ),
            (MailKind.OUT_FOR_DELIVERY, 14, {"carrier": "ctt", "number": S10_OTHER}),
        ]
    )
    data = _read_into(mails[:3], (2, 1, 0))
    package = _holder(data, "msg:t1#0")
    assert package is _holder(data, "msg:t0#0")
    assert package.auto_merged is None
    assert package.state.status is ParcelStatus.SHIPPED

    kind, hour, details = mails[3]
    apply_contribution(
        data,
        contribution(
            "msg:t3#0", kind=kind, time=_nov(10, hour), label=SELLER_SHOP, **details
        ),
        _nov(13, 12),
    )
    again = reconcile(data, _nov(13, 12, 1))

    later = _holder(data, "msg:t2#0")
    assert _holder(data, "msg:t1#0") is package
    assert later is not package
    assert later.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert package.state.status is ParcelStatus.SHIPPED
    assert package.auto_merged is None
    assert not again.suggestions


def test_an_orders_package_out_that_day_keeps_another_from_being_guessed() -> None:
    """An order's package its carrier says is out for delivery on the day the
    shop said the order was delivered could be the one, so the delivery
    isn't guessed onto another parcel of the shop delivered that day: it
    waits for the user, closing nothing (#39)."""
    mails = _of_the_shop(
        [
            *_two_packages(11, 12)[:3],
            SHOP_DELIVERED,
            LAMP_OUT,
            (MailKind.DELIVERED, 15, {"carrier": "ctt", "number": CTT_1}),
        ]
    )
    data = _read_into(mails, (0, 1, 2, 3, 4, 5))
    again = reconcile(data, _nov(13, 11))
    other = _holder(data, "msg:t5#0")
    lamp, pot = (_holder(data, f"msg:t{index}#0") for index in (1, 2))
    assert len({other.id, lamp.id, pot.id}) == len(data.parcels) == 3
    assert "msg:t3#0" not in other.origins
    assert lamp.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert pot.state.status is ParcelStatus.SHIPPED
    assert not again.suggestions


def test_a_shops_delivery_still_joins_its_only_parcel_of_the_day() -> None:
    """With no package of the order that could be it, the shop's delivery
    still joins the carrier's only delivery of the shop that day."""
    mails = _of_the_shop(
        [
            (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (LAMP,)}),
            (MailKind.DELIVERED, 12, {"carrier": "ctt", "number": CTT_1}),
            (MailKind.DELIVERED, 13, {"orders": (ORDER_1,)}),
        ]
    )
    for order in _in_any_order(mails):
        data = _read_into(mails, order)
        carrier = _holder(data, "msg:t1#0")
        assert carrier.origins.keys() == {"msg:t0#0", "msg:t1#0", "msg:t2#0"}, order
        assert carrier.auto_merged is not None, order
        assert carrier.auto_merged.reason == REASON_SAME_MERCHANT_DAY, order


# The shop's delivery may name the lamp by its title, a title cut short, or
# other words, as the local AI does.
LAMP_WORDINGS = pytest.mark.parametrize(
    "wording",
    [LAMP, "Candeeiro", "Candeeiro LED"],
    ids=["title", "short", "other-words"],
)


def _naming(mails: list[Mail], index: int, *items: str) -> list[Mail]:
    """Return ``mails`` with the one at ``index`` naming ``items``."""
    kind, hour, details = mails[index]
    named = (kind, hour, {**details, "items": items})
    return [*mails[:index], named, *mails[index + 1 :]]


def _packages_of(first: str, second: str) -> list[Mail]:
    """Return an order's e-mails: its two packages, holding ``first`` and
    ``second``, are both out for delivery when the shop says the lamp was
    delivered, naming only the order and the item."""
    return [
        (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (LAMP, POT)}),
        (
            MailKind.SHIPPED,
            9,
            {"carrier": "ctt", "number": S10, "orders": (ORDER_1,), "items": (first,)},
        ),
        (
            MailKind.SHIPPED,
            10,
            {
                "carrier": "ctt",
                "number": S10_OTHER,
                "orders": (ORDER_1,),
                "items": (second,),
            },
        ),
        (MailKind.OUT_FOR_DELIVERY, 11, {"carrier": "ctt", "number": S10}),
        (MailKind.OUT_FOR_DELIVERY, 12, {"carrier": "ctt", "number": S10_OTHER}),
        (MailKind.DELIVERED, 13, {"orders": (ORDER_1,), "items": (LAMP,)}),
    ]


@CHECKS
@pytest.mark.parametrize("named", [False, True], ids=["plain", "shop-named"])
def test_a_delivery_naming_an_item_two_packages_hold_closes_neither(
    named: bool, live: bool
) -> None:
    """A shop's "delivered" e-mail naming the order and an item that both
    packages on their way hold closes neither, in any reading order, as one
    naming no item (#39): it's a note on one while the user says, and no
    guess by the day picks one when the e-mails name the shop."""
    mails = _packages_of(LAMP, LAMP)
    if named:
        mails = _of_the_shop(mails)
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        delivery = _holder(data, "msg:t5#0")
        packages = [_holder(data, f"msg:t{index}#0") for index in (1, 2)]
        assert not again.changed, order
        assert not again.suggestions, order
        assert len(data.parcels) == 2, order
        assert delivery in packages, order
        assert not any(
            "msg:t5#0" in package.auto_merged.all_origins
            for package in packages
            if package.auto_merged is not None
        ), order
        assert {package.state.status for package in packages} == {
            ParcelStatus.OUT_FOR_DELIVERY
        }, order


@CHECKS
@LAMP_WORDINGS
def test_a_delivery_naming_an_item_one_package_holds_joins_it(
    live: bool, wording: str
) -> None:
    """A shop's "delivered" e-mail naming the order and an item that only one
    of the packages on their way holds goes to that one, in any reading
    order, also when it names the item in other words, but closes neither:
    it's a note on it while the user says (#39). Read before that package's
    e-mail, it may join it as a guess the user can undo. The order's e-mail
    may be guessed onto either package's carrier e-mail by the shop's name,
    as before; it ends with one of the packages: read in one check with the
    delivery naming the lamp's title, with the lamp's."""
    mails = _naming(_packages_of(LAMP, POT), 5, wording)
    titled = wording == LAMP
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        delivery = _holder(data, "msg:t5#0")
        lamp, pot = (_holder(data, f"msg:t{index}#0") for index in (1, 2))
        assert not again.changed, order
        assert len(data.parcels) == 2, order
        assert pot.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        early = max(order.index(0), order.index(5)) < min(
            order.index(1), order.index(2)
        )
        if early and not live and titled:
            assert _holder(data, "msg:t0#0") is lamp, order
        assert not again.suggestions, order
        assert delivery is lamp, order
        assert lamp.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        flag = lamp.auto_merged
        if flag is not None and "msg:t5#0" in flag.all_origins:
            assert flag.reason == REASON_SAME_ORDER, order
        elif flag is not None:
            assert flag.reason in (REASON_SAME_MERCHANT_DOMAIN, REASON_SAME_ORDER)
            assert flag.all_origins == {"msg:t0#0"}, order


# The shop names itself in its e-mails, and the pot's carrier names the shop,
# though not the order, when it says the pot is out for delivery; the lamp's
# carrier, naming neither, says the lamp is delivered an hour before the shop.
LAMP_CLOSED_FIRST: list[Mail] = [
    *_of_the_shop(
        [
            (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (LAMP, POT)}),
            (
                MailKind.SHIPPED,
                9,
                {
                    "carrier": "ctt",
                    "number": S10,
                    "orders": (ORDER_1,),
                    "items": (LAMP,),
                },
            ),
            (
                MailKind.SHIPPED,
                10,
                {
                    "carrier": "ctt",
                    "number": S10_OTHER,
                    "orders": (ORDER_1,),
                    "items": (POT,),
                },
            ),
            (
                MailKind.OUT_FOR_DELIVERY,
                11,
                {"carrier": "ctt", "number": S10_OTHER, "label": "ctt.pt"},
            ),
        ]
    ),
    (MailKind.DELIVERED, 12, {"carrier": "ctt", "number": S10, "label": "ctt.pt"}),
    *_of_the_shop(
        [
            (
                MailKind.DELIVERED,
                13,
                {"orders": (ORDER_1,), "items": (LAMP,), "label": "shop.app"},
            )
        ]
    ),
]


@CHECKS
@LAMP_WORDINGS
def test_a_shops_delivery_never_closes_a_package_holding_other_items(
    live: bool, wording: str
) -> None:
    """The shop's "delivered" e-mail naming the order and the lamp ends on
    the lamp's package in any reading order, also when it's read before the
    pot's package's shipping e-mail while the pot's carrier, naming the
    shop, says it's out for delivery that day: the pot's package is never
    left delivered, and looking again moves nothing. That's so also when
    the e-mail names the lamp in other words."""
    mails = _naming(LAMP_CLOSED_FIRST, 5, wording)
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        lamp, pot = (_holder(data, f"msg:t{index}#0") for index in (1, 2))
        assert _holder(data, "msg:t5#0") is lamp, order
        assert _holder(data, "msg:t3#0") is pot, order
        assert lamp.state.status is ParcelStatus.DELIVERED, order
        assert pot.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert not again.changed, order
        assert not again.suggestions, order


# Only the pot's package of the order is in Parcels, out for delivery, when
# the shop says the lamp is delivered.
POT_ONLY: list[Mail] = [
    (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (LAMP, POT)}),
    (
        MailKind.SHIPPED,
        10,
        {"carrier": "ctt", "number": S10_OTHER, "orders": (ORDER_1,), "items": (POT,)},
    ),
    (MailKind.OUT_FOR_DELIVERY, 12, {"carrier": "ctt", "number": S10_OTHER}),
    (MailKind.DELIVERED, 13, {"orders": (ORDER_1,), "items": (LAMP,)}),
]


@CHECKS
@LAMP_WORDINGS
@pytest.mark.parametrize("named", [False, True], ids=["plain", "named"])
def test_a_shops_delivery_of_an_item_no_known_package_holds_closes_none(
    live: bool, named: bool, wording: str
) -> None:
    """The shop's delivery of the lamp never ends on the pot's package, the
    order's only known one, in any reading order: also when the order's
    e-mail was guessed onto that package first, and when the delivery names
    the lamp in other words. The pot stays out for delivery, it isn't
    suggested with the delivery, and looking again moves nothing."""
    mails = _naming(_of_the_shop(POT_ONLY) if named else POT_ONLY, 3, wording)
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        pot = _holder(data, "msg:t1#0")
        delivery = _holder(data, "msg:t3#0")
        assert delivery is not pot, order
        assert pot.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert delivery.state.status is ParcelStatus.DELIVERED, order
        assert not again.changed, order
        assert not again.suggestions, order


def _one_package(listed: str, named: str, **fields: Any) -> list[Mail]:
    """Return a shop's order of one package, holding ``listed``, out for
    delivery when the shop's app says the order was delivered, naming the
    item as ``named``."""
    return _of_the_shop(
        [
            (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (listed,)}),
            (
                MailKind.SHIPPED,
                9,
                {
                    "carrier": "ctt",
                    "number": S10,
                    "orders": (ORDER_1,),
                    "items": (listed,),
                },
            ),
            (
                MailKind.OUT_FOR_DELIVERY,
                11,
                {"carrier": "ctt", "number": S10, "label": "ctt.pt"},
            ),
            (
                MailKind.DELIVERED,
                13,
                {
                    "orders": (ORDER_1,),
                    "items": (named,),
                    "label": "shop.app",
                    **fields,
                },
            ),
        ]
    )


@CHECKS
@pytest.mark.parametrize(
    ("listed", "named", "fields"),
    [
        ("Vela - Azul", "Vela", {}),
        ("Vela perfumada (Exemplo)", "Vela Perfumada Exemplo, 200 g", {}),
        ("Vela Exemplo Azul Grande", "Vela azul", {"source": Source.AI}),
    ],
    ids=["short", "other-words", "ai-words"],
)
def test_a_one_package_orders_delivery_joins_it_however_it_names_the_item(
    live: bool, listed: str, named: str, fields: dict[str, Any]
) -> None:
    """A shop's "delivered" e-mail naming the order and its item in other
    words joins the order's only package, out for delivery, in any reading
    order: a title cut short, other words, or the local AI's, as long as
    its words may be the package's item. Its carrier tells when it's
    delivered: the shop's e-mail is a note on it while the user says (#39).
    0.1.29 could leave it apart."""
    mails = _one_package(listed, named, **fields)
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        package = _holder(data, "msg:t1#0")
        assert list(data.parcels) == [package.id], order
        assert _holder(data, "msg:t3#0") is package, order
        assert package.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert not again.changed, order
        assert not again.suggestions, order


@CHECKS
@pytest.mark.parametrize("listed", [(), ("Vela Exemplo Azul Grande",)])
def test_a_delivery_naming_items_no_e_mail_lists_is_suggested_with_the_package(
    live: bool, listed: tuple[str, ...]
) -> None:
    """A shop's "delivered" e-mail naming the order and its item in the
    local AI's words, sharing none with the title of the order's only
    package, stays apart, also when the order's e-mail lists the package's
    item: the order may have a package Parcels doesn't know of. It's
    suggested with the package in any reading order, also when it's read
    before the package's shipping e-mail, which until 0.1.30 gave no
    suggestion."""
    mails = _naming(
        _one_package("Vela Exemplo Azul Grande", "Blue candle", source=Source.AI),
        0,
        *listed,
    )
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        package = _holder(data, "msg:t1#0")
        delivery = _holder(data, "msg:t3#0")
        assert delivery is not package, order
        assert package.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert delivery.state.status is ParcelStatus.DELIVERED, order
        assert not again.changed, order
        _order_suggestions(again, delivery, [package])


def _another_out(
    listed: str,
    named: str,
    *,
    other: tuple[MailKind, int] = (MailKind.OUT_FOR_DELIVERY, 11),
    sent: int = 13,
    **fields: Any,
) -> list[Mail]:
    """Return a shop's order whose e-mail lists only ``listed``, held by its
    package out for delivery, while the carrier, naming the shop but not
    the order, has another package, by default out for delivery that day;
    then the shop's app says the order was delivered, naming the item as
    ``named``, by default that day."""
    other_kind, other_hour = other
    return _of_the_shop(
        [
            (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (listed,)}),
            (
                MailKind.SHIPPED,
                9,
                {
                    "carrier": "ctt",
                    "number": S10,
                    "orders": (ORDER_1,),
                    "items": (listed,),
                },
            ),
            (
                MailKind.OUT_FOR_DELIVERY,
                11,
                {"carrier": "ctt", "number": S10, "label": "ctt.pt"},
            ),
            (
                other_kind,
                other_hour,
                {"carrier": "ctt", "number": S10_OTHER, "label": "ctt.pt"},
            ),
            (
                MailKind.DELIVERED,
                sent,
                {
                    "orders": (ORDER_1,),
                    "items": (named,),
                    "label": "shop.app",
                    **fields,
                },
            ),
        ]
    )


@CHECKS
@pytest.mark.parametrize(
    ("listed", "named", "fields"),
    [
        ("Vela Azul", "Vela Vermelha", {}),
        ("Vela Azul", "Vela vermelha", {"source": Source.AI}),
        ("Vela Exemplo Azul Grande", "Vela", {}),
    ],
    ids=["other-item", "ai-words", "short"],
)
def test_a_delivery_closes_no_package_while_another_of_the_shop_is_out(
    live: bool, listed: str, named: str, fields: dict[str, Any]
) -> None:
    """An order's e-mail may list only some of its items. The shop's
    "delivered" e-mail closes neither the order's package nor the shop's
    other package out for delivery that day, in any reading order: not when
    it names an item no e-mail lists, nor in the local AI's words, nor when
    its item may be the order's package's, since the other package may hold
    it too. It stays apart, suggested with both. In one check each, it may
    close the order's package while no other package is known; the other's
    news takes it out again, with the order's e-mail when a guess by the
    shop and the day had joined them."""
    mails = _another_out(listed, named, **fields)
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        delivery = _holder(data, "msg:t4#0")
        ordered, other = (_holder(data, f"msg:t{index}#0") for index in (1, 3))
        assert len({delivery.id, ordered.id, other.id}) == 3, order
        assert ordered.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert other.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert delivery.state.status is ParcelStatus.DELIVERED, order
        assert not again.changed, order
        assert {
            (suggestion.parcel_id, suggestion.candidates, suggestion.reason)
            for suggestion in again.suggestions
        } == {
            (ordered.id, (delivery.id,), REASON_SAME_ORDER),
            (other.id, (delivery.id,), REASON_SAME_MERCHANT_DAY),
        }, order


# 09:00 on 11 November, the morning after the packages' day.
NEXT_MORNING = 24 + 9


@CHECKS
@pytest.mark.parametrize(
    ("other", "status"),
    [
        ((MailKind.OUT_FOR_DELIVERY, 11), ParcelStatus.OUT_FOR_DELIVERY),
        ((MailKind.DELIVERED, 18), ParcelStatus.DELIVERED),
    ],
    ids=["still-out", "delivered-the-evening-before"],
)
def test_a_next_morning_delivery_closes_no_package_while_another_may_be_it(
    live: bool, other: tuple[MailKind, int], status: ParcelStatus
) -> None:
    """Shops often say "delivered" the next morning. The shop's e-mail,
    sent at 09:00 the day after its carrier had both packages out for
    delivery, closes neither while the shop's other package is still out
    for delivery, or was delivered by its carrier the evening before: the
    shop may mean either. It stays apart, suggested with the order's
    package, in any reading order."""
    mails = _another_out(
        "Vela Exemplo Azul Grande", "Vela", other=other, sent=NEXT_MORNING
    )
    for order in _in_any_order(mails):
        data = _read_into(mails, order, live=live)
        again = reconcile(data, _nov(13, 11))
        delivery = _holder(data, "msg:t4#0")
        ordered, rival = (_holder(data, f"msg:t{index}#0") for index in (1, 3))
        assert len({delivery.id, ordered.id, rival.id}) == 3, order
        assert ordered.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert rival.state.status is status, order
        assert delivery.state.status is ParcelStatus.DELIVERED, order
        assert not again.changed, order
        _order_suggestions(again, delivery, [ordered])


def test_a_delivery_naming_only_its_order_isnt_guessed_onto_a_package_still_out() -> (
    None
):
    """Read before either package's shipping e-mail, the shop's delivery,
    which names only its order, isn't guessed by the day onto the pot's
    package, whose carrier names the shop and says it's out for delivery
    that day: news that an order came waits for the carrier's (#51). Before
    0.7.3 it was, and the pot's shipping e-mail took the guess back at the
    next check. That e-mail joins the pot's package; the delivery stays a
    package of its own."""
    data = _read_into(LAMP_CLOSED_FIRST, (0, 3, 5), live=True)
    pot = _holder(data, "msg:t3#0")
    assert _holder(data, "msg:t5#0").id != pot.id
    assert pot.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert pot.auto_merged is None

    apply_contribution(
        data,
        contribution(
            "msg:t2#0",
            kind=MailKind.SHIPPED,
            time=_nov(10, 10),
            **{"label": SELLER_SHOP, **LAMP_CLOSED_FIRST[2][2]},
        ),
        _nov(13, 11),
    )
    reconcile(data, _nov(13, 11))

    pot = _holder(data, "msg:t3#0")
    delivery = _holder(data, "msg:t5#0")
    assert _holder(data, "msg:t2#0").id == pot.id
    assert delivery.id != pot.id
    assert pot.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert delivery.state.status is ParcelStatus.DELIVERED


# A package its carrier says is out for delivery that day, naming the shop but
# no order; the shipping e-mail of the order's one known package, sent before;
# the shop's app saying the order was delivered, naming only the order.
UNNAMED_OUT: list[Mail] = _of_the_shop(
    [
        (
            MailKind.OUT_FOR_DELIVERY,
            8,
            {"carrier": "ctt", "number": S10, "label": "ctt.pt", "eta": _eta(10)},
        ),
        (
            MailKind.SHIPPED,
            7,
            {"carrier": "ctt", "number": S10_OTHER, "orders": (ORDER_1,)},
        ),
        (MailKind.DELIVERED, 13, {"orders": (ORDER_1,), "label": "shop.app"}),
    ]
)


@CHECKS
def test_a_delivery_guessed_onto_a_package_naming_no_order_goes_to_the_orders(
    live: bool,
) -> None:
    """The shop's delivery, read before the order's package's shipping
    e-mail, is guessed onto the package out for delivery whose carrier names
    the shop. That e-mail, sent before the delivery, shows the order had a
    package on its way: the guess is taken back, whether or not the guessed
    package's e-mails name the order, and the delivery ends on the order's
    package, as in time order, without closing it (#39). Until 0.1.30 the
    guess stayed."""
    for order in _in_any_order(UNNAMED_OUT):
        data = _read_into(UNNAMED_OUT, order, live=live)
        again = reconcile(data, _nov(13, 11))
        out, package = (_holder(data, f"msg:t{index}#0") for index in (0, 1))
        assert _holder(data, "msg:t2#0") is package, order
        assert out is not package, order
        assert out.auto_merged is None, order
        assert out.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert package.state.status is ParcelStatus.SHIPPED, order
        assert not again.changed, order
        assert not again.suggestions, order


@pytest.mark.parametrize("hour", [14, 18])
@pytest.mark.parametrize("first", [True, False], ids=["marked-first", "marked-last"])
def test_a_delivery_isnt_guessed_onto_a_package_of_the_shop_marked_that_day(
    first: bool, hour: int
) -> None:
    """The shop's delivery naming only the order, whose two packages are on
    their way with no day known, isn't guessed onto a package of the shop
    naming no order that the user marks delivered later that day: either
    package of the order could be the one. It's a note on one of them that
    closes neither (#39)."""
    order = _of_the_shop([*_two_packages(11, 12)[:3], SHOP_DELIVERED])
    marked: Mail = (
        MailKind.IN_TRANSIT,
        7,
        {"carrier": "ctt", "number": "RR111111115PT", "label": "ctt.pt"},
    )
    mails = [*order, *_of_the_shop([marked])]
    data = ParcelsData()
    for step, index in enumerate((4, 0, 1, 2, 3) if first else (0, 1, 2, 3, 4)):
        kind, sent, details = mails[index]
        now = _nov(10, 19, step)
        apply_contribution(
            data,
            contribution(
                f"msg:t{index}#0",
                kind=kind,
                time=_nov(10, sent),
                **{"label": SELLER_SHOP, **details},
            ),
            now,
        )
        if index == 4:
            mark_delivered(data, _holder(data, "msg:t4#0").id, _nov(10, hour))
        reconcile(data, now)

    result = reconcile(data, _nov(10, 20))
    again = reconcile(data, _nov(10, 21))

    delivery, lamp, pot, other = (
        _holder(data, f"msg:t{index}#0") for index in (3, 1, 2, 4)
    )
    assert len({lamp.id, pot.id, other.id}) == len(data.parcels) == 3
    assert delivery in (lamp, pot)
    assert other.auto_merged is None
    assert delivery.auto_merged is None
    assert other.state.status is ParcelStatus.DELIVERED
    assert {lamp.state.status, pot.state.status} == {ParcelStatus.SHIPPED}
    assert not again.changed
    assert not result.suggestions


def test_a_delivery_two_packages_may_hold_split_from_one_stays_apart() -> None:
    """A delivery naming an item both packages on their way hold is a note
    on one that closes neither (#39). Split out of it by the user, it stays
    a parcel of its own, put on neither package, which stay out for
    delivery."""
    mails = _packages_of(LAMP, LAMP)
    for order in _in_any_order(mails):
        data = _read_into(mails, order)
        reconcile(data, _nov(13, 11))
        package = _holder(data, "msg:t5#0")
        assert package in [_holder(data, f"msg:t{one}#0") for one in (1, 2)]
        split_parcel(data, package.id, ["msg:t5#0"], _nov(13, 12))
        reconcile(data, _nov(13, 12))
        again = reconcile(data, _nov(13, 13))
        packages = [_holder(data, f"msg:t{one}#0") for one in (1, 2)]
        assert _holder(data, "msg:t5#0") not in packages, order
        assert {package.state.status for package in packages} == {
            ParcelStatus.OUT_FOR_DELIVERY
        }, order
        assert not again.changed, order


def _guess(data: ParcelsData, target: Parcel, other: Parcel, reason: str) -> None:
    """Put ``other`` on ``target`` as an earlier release's guess did."""
    moving = sorted(other.origins)
    merge_parcels(data, target.id, (other.id,), _nov(13, 11))
    target.auto_merged = AutoMerge(
        origin=moving[0], at=_nov(13, 11), reason=reason, origins=tuple(moving[1:])
    )


@pytest.mark.parametrize(
    "reason", [REASON_SAME_MERCHANT_DAY, REASON_SAME_MERCHANT_ETA], ids=["day", "eta"]
)
@pytest.mark.parametrize("onto", ["package", "delivery"])
def test_the_first_start_takes_back_a_guess_of_an_orders_delivery(
    onto: str, reason: str
) -> None:
    """0.1.28 could guess a shop's "delivered" e-mail naming only the order,
    in a parcel of its own, onto the package its carrier said was out for
    delivery that day, though another package of the order was on its way.
    The first start after the update takes the guess back, whichever side it
    put on the other: the package keeps its parcel, and the delivery is a
    note on one of the order's packages that closes neither (#39)."""
    mails = _of_the_shop([*_two_packages(11, 12)[:3], SHOP_DELIVERED, LAMP_OUT])
    kind, hour, details = mails[3]
    for order in permutations((0, 1, 2, 4)):
        data = _read_into(mails, order)
        alone = ParcelsData()
        apply_contribution(
            alone,
            contribution(
                "msg:t3#0",
                kind=kind,
                time=_nov(10) + timedelta(hours=hour),
                **{"label": SELLER_SHOP, **details},
            ),
            _nov(13, 9, 5),
        )
        [delivery] = alone.parcels.values()
        data.parcels[delivery.id] = delivery
        lamp = _holder(data, "msg:t1#0")
        target, other = (lamp, delivery) if onto == "package" else (delivery, lamp)
        _guess(data, target, other, reason)

        result = reconcile(data, _nov(13, 12))
        again = reconcile(data, _nov(13, 13))

        pot = _holder(data, "msg:t2#0")
        assert _holder(data, "msg:t1#0") is target, order
        assert _holder(data, "msg:t4#0") is target, order
        assert target is not pot, order
        assert len(data.parcels) == 2, order
        assert _holder(data, "msg:t3#0") in (target, pot), order
        assert target.auto_merged is None, order
        assert target.state.status is ParcelStatus.OUT_FOR_DELIVERY, order
        assert pot.state.status is ParcelStatus.SHIPPED, order
        assert not again.changed, order
        assert not result.suggestions, order


def test_the_first_start_leaves_an_archived_guess_alone() -> None:
    """The first start doesn't take back a guess on an archived parcel:
    its package would come back to the page as old news."""
    mails = _of_the_shop([*_two_packages(11, 12)[:3], SHOP_DELIVERED, LAMP_OUT])
    data = _read_into(mails, tuple(range(len(mails))))
    lamp, delivery = _holder(data, "msg:t1#0"), _holder(data, "msg:t3#0")
    _guess(data, lamp, delivery, REASON_SAME_MERCHANT_DAY)
    lamp.archived = _nov(13, 11)
    before = _partition(data)

    reconcile(data, _nov(13, 12))

    assert _partition(data) == before
    assert _holder(data, "msg:t3#0") is lamp
    assert lamp.auto_merged is not None


ONLY_PACKAGE: list[Mail] = _of_the_shop(
    [
        (MailKind.ORDER, 8, {"orders": (ORDER_1,), "items": (LAMP,)}),
        (
            MailKind.SHIPPED,
            9,
            {"carrier": "ctt", "number": S10, "orders": (ORDER_1,), "items": (LAMP,)},
        ),
        SHOP_DELIVERED,
    ]
)
LATER_PACKAGE: list[Mail] = _of_the_shop(
    [
        (MailKind.SHIPPED, 8, {"carrier": "ctt", "number": S10, "orders": (ORDER_1,)}),
        (MailKind.DELIVERED, 9, {"orders": (ORDER_1,)}),
        (
            MailKind.SHIPPED,
            10,
            {"carrier": "ctt", "number": S10_OTHER, "orders": (ORDER_1,)},
        ),
        (MailKind.OUT_FOR_DELIVERY, 14, {"carrier": "ctt", "number": S10_OTHER}),
    ]
)


@pytest.mark.parametrize(
    ("mails", "news", "package"),
    [
        (
            _of_the_shop([*_two_packages(11, 12)[:3], SHOP_DELIVERED, LAMP_OUT]),
            "msg:t0#0",
            "msg:t1#0",
        ),
        (ONLY_PACKAGE, "msg:t2#0", "msg:t1#0"),
        (LATER_PACKAGE, "msg:t1#0", "msg:t0#0"),
        (_of_the_shop(_packages_of(LAMP, POT)), "msg:t5#0", "msg:t1#0"),
    ],
    ids=["order-e-mail", "only-package", "later-package", "its-item"],
)
def test_the_first_start_keeps_an_earlier_guess_these_rules_make_too(
    mails: list[Mail], news: str, package: str
) -> None:
    """The first start after an update keeps an earlier release's guess by
    the shop and the day that tells nothing wrong, or that this release's
    rules make too: the order's e-mail on a package, or the shop's delivery
    on the order's only package, on the only one heard of before it, or on
    the only one holding the item it names."""
    checked = 0
    for order in _in_any_order(mails):
        data = _read_into(mails, order)
        holder = _holder(data, news)
        if package not in holder.origins:
            continue
        holder.auto_merged = AutoMerge(
            origin=news, at=_nov(13, 11), reason=REASON_SAME_MERCHANT_DAY
        )
        before = _partition(data)

        reconcile(data, _nov(13, 12))

        assert _partition(data) == before, order
        assert _holder(data, news) is holder, order
        assert holder.auto_merged is not None, order
        assert holder.auto_merged.reason == REASON_SAME_MERCHANT_DAY, order
        checked += 1
    assert checked


DAY_20 = date(2026, 11, 20)


def _day_parcel(
    pid: str,
    status: ParcelStatus = ParcelStatus.IN_TRANSIT,
    when: datetime | None = None,
    *,
    carrier: str | None = None,
    tracked: bool | None = None,
    merchant: str | None = "Amazon",
    orders: tuple[str, ...] = (),
    eta: Eta | None = None,
    private: bool = False,
    first: datetime | None = None,
    undated: bool = False,
) -> Parcel:
    """A parcel of one e-mail, due on the 20th; a carrier brings its number."""
    moment = when or _nov(20, 7)
    origin = Origin(
        id=f"origin-{pid}",
        source=Source.PARSER,
        time=first or _nov(20, 7),
        carrier=carrier,
        tracking_number=f"TEST{pid.upper()}"
        if (carrier if tracked is None else tracked)
        else None,
        merchant=merchant,
        order_numbers=orders,
    )
    event = ParcelEvent(
        time=moment,
        source=Source.PARSER,
        origin=origin.id,
        status=status,
        eta=eta or _eta(20),
        force=True,
        undated=undated,
        by=moment if undated else None,
    )
    return Parcel(
        id=pid,
        created=origin.time,
        updated=moment,
        origins={origin.id: origin},
        events=[event],
        private=private,
    )


def _boxes(
    *parcels: Parcel, apart: tuple[Parcel, Parcel] | None = None
) -> dict[str, tuple[str, ...]]:
    data = ParcelsData()
    for parcel in parcels:
        data.parcels[parcel.id] = parcel
    if apart is not None:
        keep_apart(data, *apart)
    return boxes_of_day(data, parcels, DAY_20)


def test_boxes_of_day() -> None:
    """Which of the day's packages may hold an order without a carrier number."""
    delivered = ParcelStatus.DELIVERED
    order = _day_parcel("order")
    box = _day_parcel("box", carrier="ctt_expresso")
    # The shop's package, or one whose shop isn't known; the shop's first.
    assert _boxes(order, box) == {"order": ("box",)}
    paack = _day_parcel("paack", carrier="paack", merchant=None)
    assert _boxes(order, paack) == {"order": ("paack",)}
    assert _boxes(paack, order, box) == {"order": ("box",)}
    # As likely: both.
    gls = _day_parcel("gls", carrier="gls")
    assert _boxes(order, box, gls) == {"order": ("box", "gls")}
    # The carrier the shop named, when known, first.
    ctt_order = _day_parcel("order", carrier="ctt", tracked=False)
    assert _boxes(ctt_order, gls, box) == {"order": ("box",)}
    assert _boxes(_day_parcel("order", carrier="dpd", tracked=False), box) == {}

    # Never another shop's package, a private package for a public order, a
    # package of another day, a pickup, or one that names an order.
    assert (
        _boxes(order, _day_parcel("zalando", carrier="gls", merchant="Zalando")) == {}
    )
    assert _boxes(order, _day_parcel("box", carrier="ctt", private=True)) == {}
    assert _boxes(_day_parcel("order", private=True), box) == {"order": ("box",)}
    assert _boxes(order, _day_parcel("box", carrier="ctt", eta=_eta(21))) == {}
    ready = ParcelStatus.READY_FOR_PICKUP
    assert _boxes(order, _day_parcel("box", ready, carrier="ctt")) == {}
    assert _boxes(order, _day_parcel("box", carrier="ctt", orders=(ORDER_1,))) == {}
    assert _boxes(order, box, apart=(order, box)) == {}
    # An order with a problem, one without a shop, or one due later stands alone.
    attempted = ParcelStatus.ATTEMPTED
    assert _boxes(_day_parcel("order", attempted), box) == {}
    assert _boxes(_day_parcel("order", merchant=None), box) == {}
    assert _boxes(_day_parcel("order", eta=_eta(22)), box) == {}
    assert _boxes(_day_parcel("order", eta=_eta(18)), box) == {"order": ("box",)}

    # Delivered: the package must be too, within three hours when both
    # times are known.
    came = _day_parcel("box", delivered, _nov(20, 10), carrier="ctt")
    assert _boxes(_day_parcel("order", delivered, _nov(20, 12, 30)), came) == {
        "order": ("box",)
    }
    assert _boxes(_day_parcel("order", delivered, _nov(20, 13, 30)), came) == {}
    undated = _day_parcel("order", delivered, _nov(20, 18), undated=True)
    assert _boxes(undated, came) == {"order": ("box",)}
    assert _boxes(undated, box) == {}
    assert _boxes(_day_parcel("order", delivered, _nov(19, 12)), came) == {}
    # Not when its news came after the delivery, or a dated status did.
    later = _nov(20, 11)
    assert (
        _boxes(_day_parcel("order", first=later, when=later, undated=True), came) == {}
    )
    out = ParcelStatus.OUT_FOR_DELIVERY
    assert _boxes(_day_parcel("order", out, _nov(20, 12)), came) == {}
    assert _boxes(_day_parcel("order", out, _nov(20, 9)), came) == {"order": ("box",)}


# Amazon's tracking of its shipments, which the Parcel app follows, against the
# carriers' packages. All made up, in June, when Lisbon is on UTC+1.
SHIPMENT_1 = "Kd3Fw9Qa2"
SHIPMENT_2 = "Mv8Hc4Tn6"
SHIPMENT_3 = "Wp5Gx2Rk8"
SHIPMENT_4 = "Zc7Jt3Hn4"
SHIPMENT_5 = "Yb2Ms6Lq9"
SHIPMENT_6 = "Fq9Lr3Td7"
PAACK_1 = "Gt5Rm8Vb3_1"
PAACK_2 = "Jy6Ns1Qe9_1"
ARRIVED = "o pedido chegou a uma instalação da transportadora, Cidade Exemplo, ES"
VAN_OUT = "Entrega em curso, Vila Exemplo, PT"
HANDED = "Entregue, Vila Exemplo, PT"
CENTER = "(CO) C.O. Centro Exemplo"
CTT_ARRIVED = f"Chegou ao centro operacional, 4321 - {CENTER}"
AMAZON_AT_CENTER = f"o pedido chegou a uma instalação da transportadora, {CENTER}, PT"
JUNE_10 = date(2026, 6, 10)
NO_LINKS = {"made": 0, "ambiguous": 0, "contradicted": 0, "undone": 0}


def _jun(day: int, hour: int = 0, minute: int = 0, second: int = 0) -> datetime:
    return datetime(2026, 6, day, hour, minute, second, tzinfo=UTC)


def _scan(
    time: datetime,
    status: ParcelStatus | None = None,
    label: str | None = None,
    *,
    eta: Eta | None = None,
    undated: bool = False,
    timeless: bool = False,
    dayless: bool = False,
) -> ParcelEvent:
    """An event of a delivery in the Parcel app."""
    return ParcelEvent(
        time=time,
        source=Source.PARCELAPP,
        status=status,
        label=label,
        eta=eta,
        undated=undated,
        timeless=timeless,
        dayless=dayless,
        by=time if undated else None,
    )


def _parcel_app(
    key: str, anchor: str, events: tuple[ParcelEvent, ...], **fields: Any
) -> Contribution:
    """A delivery in the Parcel app, joining the parcel its sync chose."""
    return Contribution(
        origin=Origin(
            id=f"pa:{key}",
            source=Source.PARCELAPP,
            time=min(event.time for event in events),
            label="Parcel app",
            **fields,
        ),
        events=list(events),
        anchor=anchor,
    )


def _shipment(
    data: ParcelsData,
    key: int,
    order: str,
    shipment: str,
    sent: datetime,
    *events: ParcelEvent,
    carrier: str | None = None,
    eta: Eta | None = None,
) -> str:
    """Amazon's e-mail about a shipment due on 10 June, and its tracking."""
    mail = f"msg:a{key}#0"
    eta = eta or Eta(start=JUNE_10, end=JUNE_10)
    parcel = _apply(
        data, _amazon(mail, order, sent, eta, shipment_id=shipment, carrier=carrier)
    )
    if events:
        tracking = _parcel_app(
            f"t{key}", mail, events, order_numbers=(order,), amazon_shipment_id=shipment
        )
        assert _apply(data, tracking) == parcel
    return parcel


def _came(
    arrived: datetime | None = None, delivered: str = "Entregue"
) -> tuple[ParcelEvent, ...]:
    """Amazon's tracking: at the carrier on 9 June, delivered on the 10th."""
    return (
        _scan(arrived or _jun(9, 15, 2), ParcelStatus.IN_TRANSIT, ARRIVED),
        _scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, delivered),
    )


def _fifth(data: ParcelsData, *events: ParcelEvent) -> str:
    return _shipment(data, 5, ORDER_1, SHIPMENT_5, _jun(8, 9), *(events or _came()))


def _at_center(arrived: datetime | None = None) -> tuple[ParcelEvent, ...]:
    """Amazon's tracking of a shipment in CTT's package of 10 June."""
    return (
        _scan(arrived or _jun(10, 1, 41), ParcelStatus.IN_TRANSIT, AMAZON_AT_CENTER),
        _scan(_jun(10, 7, 12), ParcelStatus.OUT_FOR_DELIVERY, "Entrega em curso"),
        _scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, "Entregue"),
    )


def _own_scans(data: ParcelsData, box: str, *events: ParcelEvent) -> None:
    """CTT's own tracking of its package in the Parcel app."""
    tracking = _parcel_app(
        "c1", "msg:c1#0", events, carrier="ctt_expresso", tracking_number=CTT_1
    )
    assert _apply(data, tracking) == box


def _ctt_box(data: ParcelsData, *, delivered: bool = True) -> str:
    """CTT's package of 10 June: its e-mail, and its own tracking."""
    box = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.SHIPPED, _jun(9, 15)))
    scans = (
        _scan(_jun(10, 1, 41), ParcelStatus.IN_TRANSIT, CTT_ARRIVED),
        _scan(_jun(10, 7, 12), ParcelStatus.OUT_FOR_DELIVERY, "Em entrega"),
        _scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, "Entregue"),
    )
    _own_scans(data, box, *(scans if delivered else scans[:2]))
    return box


def _ctt_with_two(data: ParcelsData, *, delivered: bool = True) -> tuple[str, str, str]:
    """Shipments of two orders, then CTT's package that carried both."""
    end = None if delivered else 2
    third = _shipment(data, 3, ORDER_1, SHIPMENT_3, _jun(8, 9), *_at_center()[:end])
    fourth = _shipment(data, 4, ORDER_2, SHIPMENT_4, _jun(8, 10), *_at_center()[:end])
    return _ctt_box(data, delivered=delivered), third, fourth


def _mail_box(
    data: ParcelsData, number: str, *mails: tuple[str, MailKind, datetime]
) -> str:
    """CTT's e-mails about one package."""
    [box] = {
        _apply(data, _ctt(origin_id, number, kind, when))
        for origin_id, kind, when in mails
    }
    return box


def _paack_box(
    origin_id: str, number: str, kind: MailKind, when: datetime
) -> Contribution:
    """Paack's e-mail about a package, naming no shop."""
    return contribution(
        origin_id,
        kind=kind,
        time=when,
        carrier="paack",
        number=number,
        label="paack.co",
    )


def _two_paack_boxes(
    data: ParcelsData, *, delivered: bool = True
) -> tuple[str, str, str, str]:
    """Two shipments, each in its own Paack package, delivered the same minute."""
    shipments = []
    for key, order, shipment, sent, arrived in (
        (1, ORDER_1, SHIPMENT_1, _jun(8, 9), _jun(9, 12, 36)),
        (2, ORDER_2, SHIPMENT_2, _jun(8, 10), _jun(9, 17, 18)),
    ):
        news = (
            _scan(arrived, ParcelStatus.IN_TRANSIT, ARRIVED),
            _scan(_jun(10, 6, 41), ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT),
            _scan(_jun(10, 10, 14), ParcelStatus.DELIVERED, HANDED),
        )
        shipments.append(
            _shipment(
                data, key, order, shipment, sent, *(news if delivered else news[:2])
            )
        )
    first, second = shipments
    one = _apply(
        data,
        _paack_box("msg:p1#0", PAACK_1, MailKind.IN_TRANSIT, _jun(9, 12, 36, 16)),
    )
    two = _apply(
        data,
        _paack_box("msg:p2#0", PAACK_2, MailKind.IN_TRANSIT, _jun(9, 17, 18, 47)),
    )
    mails = (
        ("msg:p3#0", PAACK_1, MailKind.OUT_FOR_DELIVERY, _jun(10, 6, 52), one),
        ("msg:p4#0", PAACK_2, MailKind.OUT_FOR_DELIVERY, _jun(10, 6, 59), two),
        ("msg:p5#0", PAACK_1, MailKind.DELIVERED, _jun(10, 10, 14, 22), one),
        ("msg:p6#0", PAACK_2, MailKind.DELIVERED, _jun(10, 10, 14, 48), two),
    )
    for origin_id, number, kind, when, box in mails if delivered else mails[:2]:
        assert _apply(data, _paack_box(origin_id, number, kind, when)) == box
    assert len({one, two, first, second}) == 4
    return one, two, first, second


def _linked(parcel: Parcel) -> bool:
    flag = parcel.auto_merged
    return flag is not None and flag.reason == REASON_AMAZON_TRACKING


def test_amazon_tracking_links_each_shipment_to_its_package() -> None:
    """A shipment joins the package whose times agree with Amazon's tracking.

    It was delivered that minute and reached the carrier when the shipment
    did; the van leaving with both doesn't tell them apart.
    """
    data = ParcelsData()
    one, two, first, second = _two_paack_boxes(data)

    result = reconcile(data, _jun(10, 22))

    assert result.removed == {first, second}
    assert result.suggestions == []
    for box, mail, tracking, shipment in (
        (one, "msg:a1#0", "pa:t1", SHIPMENT_1),
        (two, "msg:a2#0", "pa:t2", SHIPMENT_2),
    ):
        parcel = data.parcels[box]
        flag = parcel.auto_merged
        assert flag is not None
        assert flag.reason == REASON_AMAZON_TRACKING
        assert flag.origin == mail
        assert flag.all_origins == {mail, tracking}
        assert flag.groups == ()
        assert parcel.state.amazon_shipment_ids == (shipment,)
    links = {"made": 2, "ambiguous": 0, "contradicted": 0, "undone": 0}
    assert data.engine[AMAZON_LINKS_KEY] == links

    again = reconcile(data, _jun(10, 22, 30))

    assert not again.removed
    assert again.suggestions == []
    assert data.engine[AMAZON_LINKS_KEY] == links


def test_amazon_tracking_links_shipments_sharing_a_package() -> None:
    """Shipments of two orders in one package both join it.

    On undo, each leaves as it came, and the next sync doesn't link it again.
    """
    data = ParcelsData()
    box, third, fourth = _ctt_with_two(data)

    result = reconcile(data, _jun(10, 22))

    assert result.removed == {third, fourth}
    parcel = data.parcels[box]
    flag = parcel.auto_merged
    assert flag is not None
    assert flag.reason == REASON_AMAZON_TRACKING
    assert flag.origin == "msg:a3#0"
    assert flag.groups == (("msg:a3#0", "pa:t3"), ("msg:a4#0", "pa:t4"))
    assert set(parcel.state.amazon_shipment_ids) == {SHIPMENT_3, SHIPMENT_4}
    links = {"made": 2, "ambiguous": 0, "contradicted": 0, "undone": 0}
    assert data.engine[AMAZON_LINKS_KEY] == links

    undo_auto_merge(data, box, _jun(10, 22, 30))

    assert {frozenset(parcel.origins) for parcel in data.parcels.values()} == {
        frozenset({"msg:c1#0", "pa:c1"}),
        frozenset({"msg:a3#0", "pa:t3"}),
        frozenset({"msg:a4#0", "pa:t4"}),
    }
    again = reconcile(data, _jun(10, 22, 45))
    assert not again.removed
    assert again.suggestions == []
    assert len(data.parcels) == 3
    assert not any(_linked(parcel) for parcel in data.parcels.values())
    assert data.engine[AMAZON_LINKS_KEY] == links


def test_orders_an_undo_took_out_of_a_box_ride_with_no_other_box() -> None:
    """Undo takes all the orders that joined a box by themselves out of it,
    so they may still be in it: another package of the day doesn't hold them
    without Amazon's tracking (#48)."""
    data = ParcelsData()
    box, third, fourth = _ctt_with_two(data, delivered=False)
    other = _mail_box(
        data,
        CTT_2,
        ("msg:c3#0", MailKind.SHIPPED, _jun(9, 15, 3)),
        ("msg:c4#0", MailKind.OUT_FOR_DELIVERY, _jun(10, 7, 30)),
    )
    reconcile(data, _jun(10, 8))
    assert boxes_of_day(data, data.parcels.values(), JUNE_10) == {}

    assert undo_auto_merge(data, box, _jun(10, 8, 30)) is not None
    reconcile(data, _jun(10, 8, 45))

    assert {third, fourth}.isdisjoint(data.parcels)
    assert len(data.parcels) == 4
    assert boxes_of_day(data, data.parcels.values(), JUNE_10) == {}
    assert data.parcels[other].auto_merged is None


def test_orders_an_undo_took_out_were_told_that_day_until_their_news() -> None:
    """An order an Undo took out of a box was told as part of it that day,
    until it has news of its own; the next day starts afresh (#38 round 2)."""
    data = ParcelsData()
    box, _third, _fourth = _ctt_with_two(data, delivered=False)
    reconcile(data, _jun(10, 8))
    undo_auto_merge(data, box, _jun(10, 8, 30))
    orders = {pid for pid in data.parcels if pid != box}
    assert len(orders) == 2

    assert told_with_their_box(data, JUNE_10) == orders
    assert told_with_their_box(data, date(2026, 6, 11)) == frozenset()
    [news, quiet] = sorted(orders)
    _apply(
        data,
        _parcel_app(
            "t9",
            next(iter(data.parcels[news].origins)),
            (_scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, "Entregue"),),
            order_numbers=(ORDER_1,),
        ),
    )
    assert told_with_their_box(data, JUNE_10) == {quiet}


def test_an_undone_order_needs_a_scan_of_the_way_to_ride_along() -> None:
    """For an order an Undo took out of a box, another package delivered the
    same minute is no evidence, as everything on a van comes then: it takes
    a scan of the way (#38 round 2)."""
    data = ParcelsData()
    box, third, fourth = _ctt_with_two(data)
    reconcile(data, _jun(10, 22))
    assert undo_auto_merge(data, box, _jun(10, 22, 30)) is not None
    other = _mail_box(data, CTT_2, ("msg:c3#0", MailKind.SHIPPED, _jun(9, 15, 3)))
    elsewhere = _scan(_jun(10, 3, 5), ParcelStatus.IN_TRANSIT, CTT_ARRIVED)
    van = _scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, "Entregue")
    tracking = _parcel_app(
        "c3",
        "msg:c3#0",
        (elsewhere, van),
        carrier="ctt_expresso",
        tracking_number=CTT_2,
    )
    assert _apply(data, tracking) == other

    reconcile(data, _jun(10, 22, 45))

    assert {third, fourth}.isdisjoint(data.parcels)
    assert boxes_of_day(data, data.parcels.values(), JUNE_10) == {}


def test_removed_mail_leaves_its_shipment_group() -> None:
    """A removed e-mail leaves the group of the shipment it was about."""
    data = ParcelsData()
    box, _third, _fourth = _ctt_with_two(data)
    reconcile(data, _jun(10, 22))

    remove_message(data, "a4", _jun(10, 22, 30))

    flag = data.parcels[box].auto_merged
    assert flag is not None
    assert flag.groups == (("msg:a3#0", "pa:t3"), ("pa:t4",))


def test_amazon_tracking_suggests_packages_agreeing_equally() -> None:
    """When two packages agree as well, none is chosen.

    Each is suggested and the shipment may ride along in either, until one
    is turned down.
    """
    data = ParcelsData()
    fifth = _fifth(data)
    first = _mail_box(
        data,
        CTT_1,
        ("msg:c1#0", MailKind.SHIPPED, _jun(9, 15, 2)),
        ("msg:c2#0", MailKind.DELIVERED, _jun(10, 9, 27, 30)),
    )
    second = _mail_box(
        data,
        CTT_2,
        ("msg:c3#0", MailKind.SHIPPED, _jun(9, 15, 3)),
        ("msg:c4#0", MailKind.DELIVERED, _jun(10, 9, 28)),
    )

    result = reconcile(data, _jun(10, 22))

    assert not result.removed
    assert len(result.suggestions) == 2
    assert {
        (suggestion.parcel_id, suggestion.candidates, suggestion.reason)
        for suggestion in result.suggestions
    } == {
        (first, (fifth,), REASON_AMAZON_TRACKING),
        (second, (fifth,), REASON_AMAZON_TRACKING),
    }
    assert {suggestion.day for suggestion in result.suggestions} == {JUNE_10}
    assert data.engine[AMAZON_LINKS_KEY] == {
        "made": 0,
        "ambiguous": 1,
        "contradicted": 0,
        "undone": 0,
    }
    riding = boxes_of_day(data, data.parcels.values(), JUNE_10)
    assert set(riding[fifth]) == {first, second}

    dismiss_suggestion(data, second, [fifth])
    result = reconcile(data, _jun(10, 22, 30))

    assert result.removed == {fifth}
    assert _linked(data.parcels[first])
    assert data.engine[AMAZON_LINKS_KEY] == {
        "made": 1,
        "ambiguous": 0,
        "contradicted": 0,
        "undone": 0,
    }


@pytest.mark.parametrize(
    ("arrived", "mails"),
    [
        # Its first e-mail came hours before the shipment reached the carrier.
        (
            _jun(9, 15, 2),
            (
                ("msg:c1#0", MailKind.SHIPPED, _jun(9, 12)),
                ("msg:c2#0", MailKind.DELIVERED, _jun(10, 9, 27, 30)),
            ),
        ),
        # Only the van leaving agrees: a van takes many packages.
        (
            _jun(10, 7, 12),
            (
                ("msg:c1#0", MailKind.OUT_FOR_DELIVERY, _jun(10, 7, 12, 30)),
                ("msg:c2#0", MailKind.DELIVERED, _jun(10, 9, 27, 30)),
            ),
        ),
        # Delivered three minutes later.
        (
            _jun(9, 15, 2),
            (
                ("msg:c1#0", MailKind.SHIPPED, _jun(9, 15, 2)),
                ("msg:c2#0", MailKind.DELIVERED, _jun(10, 9, 30, 30)),
            ),
        ),
    ],
)
def test_amazon_tracking_needs_two_agreeing_times(
    arrived: datetime, mails: tuple[tuple[str, MailKind, datetime], ...]
) -> None:
    """A package takes a shipment only when two of its times agree.

    It was delivered that minute, and one more of its news agrees too.
    """
    data = ParcelsData()
    _fifth(data, *_came(arrived))
    box = _mail_box(data, CTT_1, *mails)

    result = reconcile(data, _jun(10, 22))

    assert data.engine[AMAZON_LINKS_KEY] == NO_LINKS
    assert all(s.reason != REASON_AMAZON_TRACKING for s in result.suggestions)
    assert not _linked(data.parcels[box])


def test_amazon_tracking_rules_out_a_package_delivered_hours_apart() -> None:
    """A package delivered hours from Amazon's time didn't carry the shipment.

    The shipment neither rides along in it nor is suggested for it.
    """
    data = ParcelsData()
    fifth = _fifth(data)
    box = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.SHIPPED, _jun(9, 15)))
    _own_scans(data, box, _scan(_jun(10, 11, 58), ParcelStatus.DELIVERED, "Entregue"))

    result = reconcile(data, _jun(10, 22))

    assert not result.removed
    assert result.suggestions == []
    assert data.engine[AMAZON_LINKS_KEY] == {
        "made": 0,
        "ambiguous": 0,
        "contradicted": 1,
        "undone": 0,
    }
    shipment, package = data.parcels[fifth], data.parcels[box]
    assert amazon_contradicts(shipment, package)
    assert amazon_disagree(shipment, package)
    assert amazon_disagree(package, shipment)
    assert boxes_of_day(data, data.parcels.values(), JUNE_10) == {}


@pytest.mark.parametrize(
    ("source", "when", "contradicts"),
    [
        # A delivered e-mail or a mark by hand says it came by then.
        ("mail", _jun(10, 13, 27), False),
        ("mail", _jun(10, 6, 57), True),
        ("hand", _jun(10, 14, 27), False),
        ("hand", _jun(10, 6, 57), True),
        # A scan says when: more than two hours apart rules it out.
        ("scan", _jun(10, 11, 26), False),
        ("scan", _jun(10, 11, 28), True),
    ],
)
def test_amazon_tracking_contradiction_bounds(
    source: str, when: datetime, contradicts: bool
) -> None:
    """Amazon delivered at 09:27 UTC: which deliveries of a package rule it out."""
    data = ParcelsData()
    fifth = _fifth(data)
    box = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.SHIPPED, _jun(9, 15)))
    if source == "mail":
        assert _apply(data, _ctt("msg:c2#0", CTT_1, MailKind.DELIVERED, when)) == box
    elif source == "hand":
        mark_delivered(data, box, when)
    else:
        _own_scans(data, box, _scan(when, ParcelStatus.DELIVERED, "Entregue"))

    assert amazon_contradicts(data.parcels[fifth], data.parcels[box]) is contradicts


def test_amazon_tracking_never_links_a_pair_kept_apart() -> None:
    """A pair kept apart ("Not this one") never links, though the times agree."""
    data = ParcelsData()
    one, _two, first, second = _two_paack_boxes(data)
    keep_apart(data, data.parcels[one], data.parcels[first])

    result = reconcile(data, _jun(10, 22))

    assert result.removed == {second}
    assert first in data.parcels
    assert data.parcels[one].auto_merged is None
    assert data.engine[AMAZON_LINKS_KEY] == {
        "made": 1,
        "ambiguous": 0,
        "contradicted": 0,
        "undone": 0,
    }


@pytest.mark.parametrize(("place", "made"), [("Vila Exemplo", 1), ("Aldeia Modelo", 0)])
def test_amazon_tracking_places_must_match(place: str, made: int) -> None:
    """Delivered the same minute in another town isn't the same package."""
    data = ParcelsData()
    _fifth(data, *_came(delivered=f"Entregue, {place}, PT"))
    box = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.SHIPPED, _jun(9, 15, 2)))
    _own_scans(data, box, _scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, HANDED))

    reconcile(data, _jun(10, 22))

    assert data.engine[AMAZON_LINKS_KEY] == {
        "made": made,
        "ambiguous": 0,
        "contradicted": 0,
        "undone": 0,
    }
    assert _linked(data.parcels[box]) is bool(made)


def test_a_shipment_merges_by_hand_into_a_package_carrying_another() -> None:
    """A package carrying one shipment may take another order's by hand.

    Two shipments still can't merge.
    """
    data = ParcelsData()
    third = _shipment(data, 3, ORDER_1, SHIPMENT_3, _jun(8, 9), *_at_center())
    fourth = _shipment(
        data, 4, ORDER_2, SHIPMENT_4, _jun(8, 10), *_at_center(_jun(9, 20))
    )
    box = _ctt_box(data)

    result = reconcile(data, _jun(10, 22))

    assert result.removed == {third}
    assert result.suggestions == []
    assert data.engine[AMAZON_LINKS_KEY] == {
        "made": 1,
        "ambiguous": 0,
        "contradicted": 0,
        "undone": 0,
    }

    accept_suggestion(data, box, fourth, _jun(10, 22, 30))

    assert fourth not in data.parcels
    shipments = set(data.parcels[box].state.amazon_shipment_ids)
    assert shipments == {SHIPMENT_3, SHIPMENT_4}

    eta = Eta(start=JUNE_10, end=JUNE_10)
    fifth = _apply(
        data, _amazon("msg:a5#0", ORDER_1, _jun(8, 9), eta, shipment_id=SHIPMENT_5)
    )
    sixth = _apply(
        data, _amazon("msg:a6#0", ORDER_3, _jun(8, 10), eta, shipment_id=SHIPMENT_6)
    )
    assert fifth != sixth
    assert _error(accept_suggestion, data, fifth, sixth, _jun(10, 22, 45)) == (
        "cannot_merge"
    )


def test_an_order_rides_along_in_a_package_carrying_shipments() -> None:
    """An order may ride along in a package carrying another order's shipments."""
    data = ParcelsData()
    box, _third, _fourth = _ctt_with_two(data)
    reconcile(data, _jun(10, 22))
    eta = Eta(start=JUNE_10, end=JUNE_10)

    seventh = _apply(data, _amazon("msg:a7#0", ORDER_3, _jun(8, 11), eta))

    assert boxes_of_day(data, data.parcels.values(), JUNE_10) == {seventh: (box,)}


@pytest.mark.parametrize(
    ("marked", "rides"), [(_jun(10, 21, 40), True), (_jun(10, 5), False)]
)
def test_marked_delivered_means_delivered_by_then(
    marked: datetime, rides: bool
) -> None:
    """Marking an order delivered by hand says it came by then, not then.

    It rides along in a package delivered earlier that day, not in a later one.
    """
    data = ParcelsData()
    eta = Eta(start=JUNE_10, end=JUNE_10)
    eighth = _apply(data, _amazon("msg:a8#0", ORDER_2, _jun(8, 9), eta))
    box = _mail_box(
        data,
        CTT_1,
        ("msg:c1#0", MailKind.SHIPPED, _jun(9, 15)),
        ("msg:c2#0", MailKind.DELIVERED, _jun(10, 9, 27)),
    )
    assert box != eighth

    mark_delivered(data, eighth, marked)

    expected = {eighth: (box,)} if rides else {}
    assert boxes_of_day(data, data.parcels.values(), JUNE_10) == expected


@pytest.mark.parametrize(
    ("ctt", "paack"), [(False, False), (True, False), (True, True)]
)
def test_amazon_tracking_narrows_the_packages_a_shipment_rides_in(
    ctt: bool, paack: bool
) -> None:
    """A shipment rides along only in the packages repeating most of its times.

    CTT's package names Amazon and Paack's name no shop, so the shop alone
    would put all four shipments in CTT's: before anything came, once CTT's
    came, and once both of Paack's came the same minute. Each shipment
    reached the carrier when its own package did; the van tells nothing.
    """
    data = ParcelsData()
    one, two, first, second = _two_paack_boxes(data, delivered=paack)
    box, third, fourth = _ctt_with_two(data, delivered=ctt)
    assert len({one, two, first, second, box, third, fourth}) == 7

    assert boxes_of_day(data, data.parcels.values(), JUNE_10) == {
        first: (one,),
        second: (two,),
        third: (box,),
        fourth: (box,),
    }


def _sixth(data: ParcelsData, *, van: bool = True) -> str:
    """A shipment on its way whose tracking repeats no package's times: out
    for delivery, or without its van still in transit."""
    news = (
        _scan(_jun(9, 11, 11), ParcelStatus.IN_TRANSIT, ARRIVED),
        _scan(_jun(10, 6, 41), ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT),
    )
    return _shipment(
        data, 6, ORDER_3, SHIPMENT_6, _jun(8, 11), *news[: 2 if van else 1]
    )


def _one_paack_box(data: ParcelsData, *, van: bool = True) -> tuple[str, str]:
    """A shipment in its own Paack package, out for delivery on 10 June or not."""
    news = (
        _scan(_jun(9, 12, 36), ParcelStatus.IN_TRANSIT, ARRIVED),
        _scan(_jun(10, 6, 41), ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT),
    )
    first = _shipment(
        data, 1, ORDER_1, SHIPMENT_1, _jun(8, 9), *(news if van else news[:1])
    )
    one = _apply(
        data,
        _paack_box("msg:p1#0", PAACK_1, MailKind.IN_TRANSIT, _jun(9, 12, 36, 16)),
    )
    if van:
        out = _paack_box(
            "msg:p3#0", PAACK_1, MailKind.OUT_FOR_DELIVERY, _jun(10, 6, 52)
        )
        assert _apply(data, out) == one
    return one, first


def test_amazon_tracking_narrows_the_packages_suggested_for_a_shipment() -> None:
    """A shipment goes only into, or is suggested only for, the packages
    repeating its times.

    The morning the vans left, CTT's package names Amazon and Paack's name
    no shop, so the shop alone suggested all five shipments for CTT's. Two
    reached the carrier when a Paack package did: they're left out. Two
    repeat CTT's scan at its centre: they're in it (#38). One repeats no
    package's times and left in another van: it's offered for none.
    """
    data = ParcelsData()
    _one, _two, _first, _second = _two_paack_boxes(data, delivered=False)
    _sixth(data)
    box, third, fourth = _ctt_with_two(data, delivered=False)

    result = reconcile(data, _jun(10, 8))

    assert result.removed == {third, fourth}
    assert result.suggestions == []
    assert _linked(data.parcels[box])
    assert set(data.parcels[box].state.amazon_shipment_ids) == {
        SHIPMENT_3,
        SHIPMENT_4,
    }


@pytest.mark.parametrize(
    ("shipments", "van"),
    [(1, True), (1, False), (2, True)],
    ids=["one", "one-before-the-van", "two"],
)
def test_amazon_tracking_keeps_shipments_out_of_another_package(
    shipments: int, van: bool
) -> None:
    """Shipments that reached the carrier with Paack's packages aren't CTT's.

    CTT's package names Amazon and comes on the shop's day, so the shop
    alone merged a lone shipment into it, or suggested it for two.
    """
    data = ParcelsData()
    if shipments == 1:
        _one, first = _one_paack_box(data, van=van)
        mine = {first}
    else:
        _one, _two, first, second = _two_paack_boxes(data, delivered=False)
        mine = {first, second}
    box = _ctt_box(data, delivered=False)

    result = reconcile(data, _jun(10, 8))

    assert not result.removed
    assert result.suggestions == []
    assert mine <= data.parcels.keys()
    assert data.parcels[box].auto_merged is None


def test_a_narrowed_suggestion_never_merges() -> None:
    """Leaving a shipment out of a suggestion never makes it a merge.

    A shipment whose tracking repeats no package's times fits CTT's package
    too. With the other left out it's the only one, but it wasn't before.
    """
    data = ParcelsData()
    _one, _first = _one_paack_box(data)
    sixth = _sixth(data)
    box = _ctt_box(data, delivered=False)

    result = reconcile(data, _jun(10, 8))

    assert not result.removed
    assert [(s.parcel_id, s.candidates) for s in result.suggestions] == [
        (box, (sixth,))
    ]
    assert data.parcels[box].auto_merged is None


def _ctt_came() -> tuple[ParcelEvent, ...]:
    """CTT's own tracking of its package of 10 June, delivered."""
    return (
        _scan(_jun(10, 1, 41), ParcelStatus.IN_TRANSIT, CTT_ARRIVED),
        _scan(_jun(10, 7, 12), ParcelStatus.OUT_FOR_DELIVERY, "Em entrega"),
        _scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, "Entregue"),
    )


def _guessed_into_ctt(data: ParcelsData) -> str:
    """A shipment the shop alone merged into CTT's package as the vans left.

    Its tracking repeats none of CTT's times, and no other package was
    known yet.
    """
    sixth = _sixth(data)
    box = _ctt_box(data, delivered=False)
    reconcile(data, _jun(10, 8))
    assert sixth not in data.parcels
    flag = data.parcels[box].auto_merged
    assert flag is not None
    assert flag.reason == REASON_SAME_MERCHANT_DAY
    assert flag.origin == "msg:a6#0"
    assert flag.all_origins == {"msg:a6#0", "pa:t6"}
    return box


def _late_paack(
    data: ParcelsData, key: int, number: str, first: datetime, came: datetime
) -> str:
    """Paack's e-mails about a package, read only after it came."""
    read = _jun(10, 10, 20)
    box = _apply(
        data, _paack_box(f"msg:p{key}#0", number, MailKind.IN_TRANSIT, first), read
    )
    delivered = _paack_box(f"msg:p{key + 4}#0", number, MailKind.DELIVERED, came)
    assert _apply(data, delivered, read) == box
    return box


def _sixth_came(data: ParcelsData, parcel_id: str) -> None:
    """Amazon's tracking of the sixth shipment, now delivered."""
    tracking = _parcel_app(
        "t6",
        "msg:a6#0",
        (
            _scan(_jun(9, 11, 11), ParcelStatus.IN_TRANSIT, ARRIVED),
            _scan(_jun(10, 6, 41), ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT),
            _scan(_jun(10, 10, 14), ParcelStatus.DELIVERED, HANDED),
        ),
        order_numbers=(ORDER_3,),
        amazon_shipment_id=SHIPMENT_6,
    )
    assert _apply(data, tracking, _jun(10, 10, 20)) == parcel_id


def test_a_guess_is_undone_when_amazons_tracking_points_to_another_package() -> None:
    """A shop's guess is undone when Amazon's tracking points to another package.

    As the vans left, the shop alone merged a shipment into CTT's package.
    Paack's e-mails, read later, came the minutes the shipment reached the
    carrier and was delivered; CTT's package came at another time. The
    guess is undone as Undo would, and the shipment joins Paack's package.
    """
    data = ParcelsData()
    box = _guessed_into_ctt(data)
    paack = _late_paack(data, 1, PAACK_1, _jun(9, 11, 11, 20), _jun(10, 10, 14, 22))
    _sixth_came(data, box)
    _own_scans(data, box, *_ctt_came())

    result = reconcile(data, _jun(10, 22))

    assert set(data.parcels) == {box, paack}
    assert {box, paack} <= result.changed
    ctt = data.parcels[box]
    assert set(ctt.origins) == {"msg:c1#0", "pa:c1"}
    assert ctt.auto_merged is None
    parcel = data.parcels[paack]
    assert set(parcel.origins) == {"msg:p1#0", "msg:p5#0", "msg:a6#0", "pa:t6"}
    flag = parcel.auto_merged
    assert flag is not None
    assert flag.reason == REASON_AMAZON_TRACKING
    assert flag.origin == "msg:a6#0"
    assert flag.all_origins == {"msg:a6#0", "pa:t6"}
    links = {"made": 1, "ambiguous": 0, "contradicted": 0, "undone": 1}
    assert data.engine[AMAZON_LINKS_KEY] == links

    again = reconcile(data, _jun(10, 23))

    assert not again.removed
    assert again.suggestions == []
    assert set(data.parcels[box].origins) == {"msg:c1#0", "pa:c1"}
    assert len(data.parcels[paack].origins) == 4
    assert data.engine[AMAZON_LINKS_KEY] == links


def _guessed_by_eta(data: ParcelsData) -> str:
    """CTT's e-mail naming Amazon, put in the shipment due that day."""
    first = _shipment(
        data,
        1,
        ORDER_1,
        SHIPMENT_1,
        _jun(8, 9),
        _scan(_jun(9, 12, 36), ParcelStatus.IN_TRANSIT, ARRIVED),
        _scan(_jun(10, 6, 41), ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT),
    )
    mail = _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _jun(10, 7, 30))
    assert _apply(data, mail) == first
    flag = data.parcels[first].auto_merged
    assert flag is not None
    assert (flag.reason, flag.origin, flag.origins) == (
        REASON_SAME_MERCHANT_ETA,
        "msg:c1#0",
        (),
    )
    return first


def _first_came(data: ParcelsData, parcel_id: str) -> None:
    """Amazon's tracking of the first shipment, delivered hours after CTT's."""
    tracking = _parcel_app(
        "t1",
        "msg:a1#0",
        (
            _scan(_jun(9, 12, 36), ParcelStatus.IN_TRANSIT, ARRIVED),
            _scan(_jun(10, 6, 41), ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT),
            _scan(_jun(10, 12, 30), ParcelStatus.DELIVERED, HANDED),
        ),
        order_numbers=(ORDER_1,),
        amazon_shipment_id=SHIPMENT_1,
    )
    assert _apply(data, tracking, _jun(10, 13)) == parcel_id


@pytest.mark.parametrize("by_hand", [False, True], ids=["scanned", "by-hand"])
def test_a_guess_is_undone_when_amazons_tracking_rules_its_package_out(
    by_hand: bool,
) -> None:
    """A shop's guess is undone when its package came hours before the shipment.

    CTT's e-mail named Amazon and came the day a shipment was due, so it
    joined the shipment. CTT's package came three hours before Amazon's
    tracking says the shipment did, by its own tracking or by the user's
    mark, which says it came by then. The package keeps the parcel and the
    shipment leaves it (#51); the user's edits stay with it, as with Undo,
    and then the shipment keeps the parcel.
    """
    data = ParcelsData()
    first = _guessed_by_eta(data)
    if by_hand:
        mark_delivered(data, first, _jun(10, 9, 27))
    else:
        _own_scans(data, first, *_ctt_came())
    _first_came(data, first)

    result = reconcile(data, _jun(10, 14))

    [other] = set(data.parcels) - {first}
    assert {first, other} <= result.changed
    shipment, package = (
        (data.parcels[first], data.parcels[other])
        if by_hand
        else (data.parcels[other], data.parcels[first])
    )
    mine = {"msg:a1#0", "pa:t1"}
    assert set(shipment.origins) == mine | (
        {manual_origin_id(first)} if by_hand else set()
    )
    assert shipment.auto_merged is None
    assert set(package.origins) == {"msg:c1#0"} | (set() if by_hand else {"pa:c1"})
    assert package.auto_merged is None
    links = {"made": 0, "ambiguous": 0, "contradicted": 0, "undone": 1}
    assert data.engine[AMAZON_LINKS_KEY] == links

    again = reconcile(data, _jun(10, 15))

    assert not again.removed
    assert again.suggestions == []
    assert set(data.parcels) == {first, other}
    assert data.engine[AMAZON_LINKS_KEY] == links


@pytest.mark.parametrize(
    "reason",
    [
        None,
        REASON_SAME_ORDER,
        REASON_SAME_NUMBER,
        REASON_SAME_REFERENCE,
        REASON_SAME_MERCHANT_DOMAIN,
        REASON_AMAZON_TRACKING,
    ],
)
def test_only_the_shops_guesses_are_undone(reason: str | None) -> None:
    """Only the shop's guesses are undone, never the user's merges.

    A merge the user made or kept carries no flag. An order, a number, a
    reference, a shop's own domain or Amazon's tracking are no guess.
    """
    data = ParcelsData()
    first = _guessed_by_eta(data)
    _own_scans(data, first, *_ctt_came())
    _first_came(data, first)
    guess = data.parcels[first].auto_merged
    assert guess is not None
    flag = None if reason is None else replace(guess, reason=reason)
    data.parcels[first].auto_merged = flag

    reconcile(data, _jun(10, 14))

    assert set(data.parcels) == {first}
    parcel = data.parcels[first]
    assert set(parcel.origins) == {"msg:a1#0", "pa:t1", "msg:c1#0", "pa:c1"}
    assert parcel.auto_merged == flag
    assert AMAZON_LINKS_KEY not in data.engine


def test_a_guess_put_away_stays() -> None:
    """A guess about a parcel put away stays: undoing it would bring it back."""
    data = ParcelsData()
    first = _guessed_by_eta(data)
    _own_scans(data, first, *_ctt_came())
    _first_came(data, first)
    data.parcels[first].archived = _jun(10, 13, 30)

    reconcile(data, _jun(10, 14))

    assert set(data.parcels) == {first}
    parcel = data.parcels[first]
    assert len(parcel.origins) == 4
    assert parcel.auto_merged is not None
    assert parcel.archived == _jun(10, 13, 30)
    assert AMAZON_LINKS_KEY not in data.engine


def test_a_guess_stays_when_the_user_merged_another_shipment_in() -> None:
    """A guess stays when the user merged another shipment into the parcel.

    Amazon's tracking of the two shipments then tells two stories, and the
    user put them together.
    """
    data = ParcelsData()
    first = _guessed_by_eta(data)
    _own_scans(data, first, *_ctt_came())
    _first_came(data, first)
    second = _shipment(data, 2, ORDER_2, SHIPMENT_2, _jun(8, 10), *_at_center())
    merge_parcels(data, first, [second], _jun(10, 13, 30))

    reconcile(data, _jun(10, 14))

    assert set(data.parcels) == {first}
    parcel = data.parcels[first]
    assert len(parcel.origins) == 6
    flag = parcel.auto_merged
    assert flag is not None
    assert flag.reason == REASON_SAME_MERCHANT_ETA
    assert AMAZON_LINKS_KEY not in data.engine


def _guess_and_others(data: ParcelsData, case: str) -> str:
    """A shop's guess into CTT's package, then Paack's packages, as in ``case``."""
    box = _guessed_into_ctt(data)
    first, came = _jun(9, 11, 11, 20), _jun(10, 10, 14, 22)
    if case == "came-only":
        first = _jun(9, 13, 30)
    if case == "reached-only":
        came = _jun(10, 11, 30)
    paack = _late_paack(data, 1, PAACK_1, first, came)
    if case == "two-packages":
        _late_paack(data, 2, PAACK_2, _jun(9, 11, 11, 30), _jun(10, 10, 14, 40))
    if case == "private":
        data.parcels[paack].private = True
    if case != "not-delivered":
        _sixth_came(data, box)
    scans = _ctt_came()
    if case == "merged-one-agrees":
        scans = (
            _scan(_jun(9, 11, 11), ParcelStatus.IN_TRANSIT, CTT_ARRIVED),
            scans[1],
            _scan(_jun(10, 10, 15), ParcelStatus.DELIVERED, "Entregue"),
        )
    _own_scans(data, box, *scans)
    return box


@pytest.mark.parametrize("case", ["merged-one-agrees", "private"])
def test_a_guess_stays_when_the_merged_package_agrees_or_no_other_may(
    case: str,
) -> None:
    """A guess stays when the merged package repeats the shipment's times.

    Or when the only other package repeating them can't have held the
    shipment: a private package doesn't hold a public one.
    """
    data = ParcelsData()
    box = _guess_and_others(data, case)

    reconcile(data, _jun(10, 22))

    parcel = data.parcels[box]
    assert set(parcel.origins) == {"msg:c1#0", "pa:c1", "msg:a6#0", "pa:t6"}
    flag = parcel.auto_merged
    assert flag is not None
    assert flag.reason == REASON_SAME_MERCHANT_DAY
    assert data.engine[AMAZON_LINKS_KEY] == NO_LINKS


@pytest.mark.parametrize(
    ("case", "ambiguous"),
    [
        ("two-packages", 1),
        ("came-only", 0),
        ("reached-only", 0),
        ("not-delivered", 0),
    ],
)
def test_a_guess_is_undone_when_the_merged_package_repeats_none_of_its_times(
    case: str, ambiguous: int
) -> None:
    """A guess is undone when the tracking points only to other packages.

    CTT's package repeats none of the shipment's times but the van leaving,
    and Paack's repeat some: two packages repeat both, one repeats only the
    minute the shipment came, or only the one it reached the carrier, or
    the shipment hasn't come yet. The guess is undone as Undo would, and the
    two stay apart. Two packages repeating both times are each suggested.
    """
    data = ParcelsData()
    box = _guess_and_others(data, case)

    result = reconcile(data, _jun(10, 22))

    ctt = data.parcels[box]
    assert set(ctt.origins) == {"msg:c1#0", "pa:c1"}
    assert ctt.auto_merged is None
    [shipment] = [
        parcel for parcel in data.parcels.values() if "msg:a6#0" in parcel.origins
    ]
    assert set(shipment.origins) == {"msg:a6#0", "pa:t6"}
    assert {box, shipment.id} <= result.changed
    assert all(box not in suggestion.candidates for suggestion in result.suggestions)
    assert len(result.suggestions) == 2 * ambiguous
    links = {"made": 0, "ambiguous": ambiguous, "contradicted": 0, "undone": 1}
    assert data.engine[AMAZON_LINKS_KEY] == links

    again = reconcile(data, _jun(10, 23))

    assert not again.removed
    assert set(data.parcels[box].origins) == {"msg:c1#0", "pa:c1"}
    assert set(data.parcels[shipment.id].origins) == {"msg:a6#0", "pa:t6"}
    assert data.engine[AMAZON_LINKS_KEY] == links


def _paack_first(data: ParcelsData, first: datetime) -> str:
    """Paack's package of 10 June: its first e-mail, and the van leaving."""
    paack = _apply(data, _paack_box("msg:p1#0", PAACK_1, MailKind.IN_TRANSIT, first))
    out = _paack_box("msg:p3#0", PAACK_1, MailKind.OUT_FOR_DELIVERY, _jun(10, 6, 52))
    assert _apply(data, out) == paack
    return paack


def _first_on_its_way() -> Contribution:
    """Amazon's tracking of the first shipment: at the carrier, then the van."""
    return _parcel_app(
        "t1",
        "msg:a1#0",
        (
            _scan(_jun(9, 12, 36), ParcelStatus.IN_TRANSIT, ARRIVED),
            _scan(_jun(10, 6, 41), ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT),
        ),
        order_numbers=(ORDER_1,),
        amazon_shipment_id=SHIPMENT_1,
    )


def test_the_shops_guess_skips_a_shipment_whose_tracking_points_elsewhere() -> None:
    """The shop and day don't put a package with a shipment pointing elsewhere.

    Amazon's tracking of the shipment due that day, read the evening
    before, says it reached the carrier the minute Paack's first e-mail
    came. CTT's e-mail naming Amazon, as the vans leave, makes a parcel of
    its own, and the day's look neither merges nor suggests the two.
    """
    data = ParcelsData()
    first = _shipment(data, 1, ORDER_1, SHIPMENT_1, _jun(8, 9))
    assert _apply(data, _first_on_its_way(), _jun(9, 19)) == first
    paack = _paack_first(data, _jun(9, 12, 36, 16))

    ctt = _apply(
        data, _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _jun(10, 7, 30))
    )

    assert ctt not in {first, paack}
    assert set(data.parcels[first].origins) == {"msg:a1#0", "pa:t1"}
    assert set(data.parcels[ctt].origins) == {"msg:c1#0"}

    result = reconcile(data, _jun(10, 8))

    assert not result.removed
    assert result.suggestions == []
    assert set(data.parcels) == {first, paack, ctt}
    assert all(parcel.auto_merged is None for parcel in data.parcels.values())
    assert data.engine[AMAZON_LINKS_KEY] == NO_LINKS


def test_the_shops_guess_stands_when_amazons_tracking_points_nowhere() -> None:
    """The shop's guess stands when the tracking repeats no package's times.

    Paack's first e-mail came at another time than the shipment reached the
    carrier: nothing tells CTT's package isn't the one.
    """
    data = ParcelsData()
    first = _shipment(data, 1, ORDER_1, SHIPMENT_1, _jun(8, 9))
    assert _apply(data, _first_on_its_way(), _jun(9, 19)) == first
    _paack_first(data, _jun(9, 13, 30))
    mail = _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _jun(10, 7, 30))
    assert _apply(data, mail) == first

    reconcile(data, _jun(10, 8))

    parcel = data.parcels[first]
    assert set(parcel.origins) == {"msg:a1#0", "pa:t1", "msg:c1#0"}
    flag = parcel.auto_merged
    assert flag is not None
    assert (flag.reason, flag.origin) == (REASON_SAME_MERCHANT_ETA, "msg:c1#0")
    assert AMAZON_LINKS_KEY not in data.engine


def test_a_guess_is_undone_once_amazons_tracking_points_elsewhere() -> None:
    """A guess made before the tracking was read is undone at the next look.

    CTT's e-mail naming Amazon joined the shipment due that day, whose
    tracking the Parcel app hadn't read yet. The tracking then says the
    shipment reached the carrier the minute Paack's first e-mail came, and
    repeats none of CTT's times: before anything came, the guess is undone
    as Undo would, and stays undone.
    """
    data = ParcelsData()
    first = _shipment(data, 1, ORDER_1, SHIPMENT_1, _jun(8, 9))
    paack = _paack_first(data, _jun(9, 12, 36, 16))
    mail = _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _jun(10, 7, 30))
    assert _apply(data, mail) == first
    guess = data.parcels[first].auto_merged
    assert guess is not None
    assert guess.reason == REASON_SAME_MERCHANT_ETA
    assert _apply(data, _first_on_its_way(), _jun(10, 7, 45)) == first

    result = reconcile(data, _jun(10, 8))

    # CTT's package keeps the parcel; the shipment leaves it (#51).
    [shipment] = set(data.parcels) - {first, paack}
    assert {first, shipment} <= result.changed
    assert set(data.parcels[shipment].origins) == {"msg:a1#0", "pa:t1"}
    assert data.parcels[first].auto_merged is None
    assert set(data.parcels[first].origins) == {"msg:c1#0"}
    assert result.suggestions == []
    links = {"made": 0, "ambiguous": 0, "contradicted": 0, "undone": 1}
    assert data.engine[AMAZON_LINKS_KEY] == links

    again = reconcile(data, _jun(10, 8, 5))

    assert not again.removed
    assert again.suggestions == []
    assert set(data.parcels) == {first, paack, shipment}
    assert set(data.parcels[first].origins) == {"msg:c1#0"}
    assert data.engine[AMAZON_LINKS_KEY] == links


def test_a_guess_stays_when_the_package_it_points_to_went_back() -> None:
    """A guess stays when the package Amazon's tracking points to went back.

    Paack's package came the minutes the shipment did, then went back to
    its sender. A package sent back is never linked, so nothing would take
    the shipment from CTT's package.
    """
    data = ParcelsData()
    box = _guessed_into_ctt(data)
    paack = _late_paack(data, 1, PAACK_1, _jun(9, 11, 11, 20), _jun(10, 10, 14, 22))
    _sixth_came(data, box)
    _own_scans(data, box, *_ctt_came())
    back = _paack_box("msg:p9#0", PAACK_1, MailKind.RETURN, _jun(10, 18))
    assert _apply(data, back) == paack
    assert data.parcels[paack].state.status is ParcelStatus.RETURNED

    reconcile(data, _jun(10, 22))

    assert set(data.parcels) == {box, paack}
    parcel = data.parcels[box]
    assert set(parcel.origins) == {"msg:c1#0", "pa:c1", "msg:a6#0", "pa:t6"}
    flag = parcel.auto_merged
    assert flag is not None
    assert flag.reason == REASON_SAME_MERCHANT_DAY
    assert data.engine[AMAZON_LINKS_KEY] == NO_LINKS


def test_a_guess_the_user_gave_a_tracking_number_stays() -> None:
    """A guess stays once the user gave the parcel a tracking number.

    Undo would leave the user's edits with the shipment, which would then
    have a carrier's number of its own: the user may have named its package.
    """
    data = ParcelsData()
    first = _guessed_by_eta(data)
    _own_scans(data, first, *_ctt_came())
    _first_came(data, first)
    update_parcel(data, first, {"tracking_number": "EX123456789099"}, _jun(10, 13))

    reconcile(data, _jun(10, 14))

    assert set(data.parcels) == {first}
    parcel = data.parcels[first]
    mine = {"msg:a1#0", "pa:t1", manual_origin_id(first)}
    assert set(parcel.origins) == mine | {"msg:c1#0", "pa:c1"}
    flag = parcel.auto_merged
    assert flag is not None
    assert flag.reason == REASON_SAME_MERCHANT_ETA
    assert AMAZON_LINKS_KEY not in data.engine


def test_a_guess_of_an_email_naming_no_package_stays() -> None:
    """A guess stays when the e-mail it put in names no package.

    Amazon's e-mail without an order or a number joined the shipment due
    that day. Paack's package repeats the shipment's times, but undoing the
    guess would leave the e-mail on its own: the shipment is only suggested
    for the package.
    """
    data = ParcelsData()
    arrived = _scan(_jun(9, 11, 11), ParcelStatus.IN_TRANSIT, ARRIVED)
    van = _scan(_jun(10, 6, 41), ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT)
    first = _shipment(data, 1, ORDER_1, SHIPMENT_1, _jun(8, 9), arrived, van)
    mail = contribution(
        "msg:a7#0",
        kind=MailKind.OUT_FOR_DELIVERY,
        time=_jun(10, 7, 30),
        merchant="Amazon.es",
        eta=Eta(start=JUNE_10, end=JUNE_10),
        label="amazon.es",
    )
    assert _apply(data, mail) == first
    guess = data.parcels[first].auto_merged
    assert guess is not None
    assert (guess.reason, guess.origin) == (REASON_SAME_MERCHANT_ETA, "msg:a7#0")
    came = _scan(_jun(10, 10, 14), ParcelStatus.DELIVERED, HANDED)
    tracking = _parcel_app(
        "t1",
        "msg:a1#0",
        (arrived, van, came),
        order_numbers=(ORDER_1,),
        amazon_shipment_id=SHIPMENT_1,
    )
    assert _apply(data, tracking, _jun(10, 10, 20)) == first
    paack = _late_paack(data, 1, PAACK_1, _jun(9, 11, 11, 20), _jun(10, 10, 14, 22))

    result = reconcile(data, _jun(10, 22))

    assert set(data.parcels) == {first, paack}
    parcel = data.parcels[first]
    assert set(parcel.origins) == {"msg:a1#0", "pa:t1", "msg:a7#0"}
    flag = parcel.auto_merged
    assert flag is not None
    assert (flag.reason, flag.origin) == (REASON_SAME_MERCHANT_ETA, "msg:a7#0")
    assert [(s.parcel_id, s.candidates) for s in result.suggestions] == [
        (paack, (first,))
    ]
    assert data.engine[AMAZON_LINKS_KEY] == NO_LINKS


def test_a_guess_undone_counts_when_the_shipment_left_a_month_before() -> None:
    """A guess undone counts when the shipment left over a month before.

    Only parcels with news in the last 30 days are looked at, so once apart
    the shipment, whose e-mail and tracking began in May, has nothing to
    link. The undo still counts.
    """
    data = ParcelsData()
    may = datetime(2026, 5, 4, 12, 36, tzinfo=UTC)
    arrived = _scan(may, ParcelStatus.IN_TRANSIT, ARRIVED)
    van = _scan(_jun(10, 6, 41), ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT)
    sent = datetime(2026, 5, 2, 9, tzinfo=UTC)
    first = _shipment(data, 1, ORDER_1, SHIPMENT_1, sent, arrived, van)
    mail = _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _jun(10, 7, 30))
    assert _apply(data, mail) == first
    guess = data.parcels[first].auto_merged
    assert guess is not None
    assert guess.reason == REASON_SAME_MERCHANT_ETA
    _own_scans(data, first, *_ctt_came())
    came = _scan(_jun(10, 12, 30), ParcelStatus.DELIVERED, HANDED)
    tracking = _parcel_app(
        "t1",
        "msg:a1#0",
        (arrived, van, came),
        order_numbers=(ORDER_1,),
        amazon_shipment_id=SHIPMENT_1,
    )
    assert _apply(data, tracking, _jun(10, 13)) == first

    result = reconcile(data, _jun(10, 14))

    # CTT's package keeps the parcel; the shipment leaves it (#51).
    [shipment] = set(data.parcels) - {first}
    assert {first, shipment} <= result.changed
    assert set(data.parcels[shipment].origins) == {"msg:a1#0", "pa:t1"}
    assert set(data.parcels[first].origins) == {"msg:c1#0", "pa:c1"}
    links = {"made": 0, "ambiguous": 0, "contradicted": 0, "undone": 1}
    assert data.engine[AMAZON_LINKS_KEY] == links


PICKED = "o pedido foi recolhido pela transportadora"


def _tied_box(data: ParcelsData) -> tuple[str, str, str]:
    """One order in two shipments, and CTT's package out on 10 June.

    The first shipment's tracking repeats the minute CTT picked the package
    up, naming no place; the second is due on the 10th, with no scans yet.
    """
    first = _shipment(
        data,
        1,
        ORDER_1,
        SHIPMENT_1,
        _jun(9, 7),
        _scan(_jun(9, 12, 12), ParcelStatus.IN_TRANSIT, PICKED),
        eta=Eta(start=JUNE_9, end=JUNE_9),
    )
    second = _apply(
        data,
        _amazon(
            "msg:a2#0",
            ORDER_1,
            _jun(10, 2, 45),
            Eta(start=JUNE_10, end=JUNE_10),
            shipment_id=SHIPMENT_2,
        ),
    )
    reconcile(data, _jun(10, 3))
    box = _mail_box(
        data, CTT_1, ("msg:c1#0", MailKind.OUT_FOR_DELIVERY, _jun(10, 7, 15))
    )
    _own_scans(data, box, *_tied_scans())
    return first, second, box


def _tied_scans(*, came: bool = False) -> tuple[ParcelEvent, ...]:
    """CTT's own scans of its package of 10 June, picked up on the 9th."""
    scans = (
        _scan(_jun(9, 12, 12), ParcelStatus.IN_TRANSIT, "Recolhido"),
        _scan(_jun(10, 2, 44), ParcelStatus.IN_TRANSIT, "Em trânsito, C.O. VILALFA"),
        _scan(_jun(10, 4, 12), ParcelStatus.IN_TRANSIT, "Chegou, C.O. BETAVILA"),
        _scan(_jun(10, 7, 13), ParcelStatus.OUT_FOR_DELIVERY, "Em distribuição"),
    )
    return (
        (*scans, _scan(_jun(10, 12, 9), ParcelStatus.DELIVERED, "Entregue"))
        if came
        else scans
    )


def test_a_package_amazons_tracking_asks_about_takes_no_other_by_the_day() -> None:
    """While Amazon's tracking ties a package to one shipment, asking about
    it, the order's other shipment due that day doesn't take the package as
    the only one left, nor is it asked about for it (#38 round 3)."""
    data = ParcelsData()
    first, second, box = _tied_box(data)

    result = reconcile(data, _jun(10, 8, 10))

    assert set(data.parcels) == {first, second, box}
    assert data.parcels[box].auto_merged is None
    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (box, (first,), REASON_AMAZON_TRACKING)
    ]

    came = _ctt("msg:c2#0", CTT_1, MailKind.DELIVERED, _jun(10, 12, 10))
    assert _apply(data, came) == box
    _own_scans(data, box, *_tied_scans(came=True))
    result = reconcile(data, _jun(10, 12, 50))

    assert set(data.parcels) == {first, second, box}
    assert data.parcels[second].state.status is ParcelStatus.SHIPPED
    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (box, (first,), REASON_AMAZON_TRACKING)
    ]


def test_a_package_amazons_tracking_asks_about_is_no_relay() -> None:
    """A package Amazon's tracking ties to a shipment, asking about it, isn't
    suggested with a shop's parcel that relays its delivery (#38 round 3)."""
    data = ParcelsData()
    mails = [
        mail
        if mail.origin.id.startswith("msg:s")
        else _agent(
            int(mail.origin.id[5]),
            mail.events[0].kind or MailKind.IN_TRANSIT,
            mail.origin.time,
            merchant=None,
        )
        for mail in _relay_case_2()
    ]
    _read_all(data, mails, _nov(18, 17))
    package = _holder(data, "msg:c1#0").id
    tracking = _parcel_app(
        "r1",
        "msg:c1#0",
        (_scan(_nov(17, 20, 4), ParcelStatus.IN_TRANSIT, "Recolhido"),),
        carrier="ctt_expresso",
        tracking_number=RELAY_1,
    )
    assert _apply(data, tracking) == package
    mail = _amazon("msg:a1#0", ORDER_1, _nov(17, 9), _eta(18), shipment_id=SHIPMENT_1)
    shipment = _apply(data, mail)
    picked = _parcel_app(
        "t1",
        "msg:a1#0",
        (_scan(_nov(17, 20, 4), ParcelStatus.IN_TRANSIT, PICKED),),
        order_numbers=(ORDER_1,),
        amazon_shipment_id=SHIPMENT_1,
    )
    assert _apply(data, picked) == shipment

    result = reconcile(data, _nov(18, 17, 5))

    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (package, (shipment,), REASON_AMAZON_TRACKING)
    ]


def _paired_by_the_day(data: ParcelsData) -> str:
    """The second shipment, due on 10 June, and CTT's package that came that
    day, which the shop and the day put together."""
    _apply(
        data,
        _amazon(
            "msg:a2#0",
            ORDER_1,
            _jun(10, 2, 45),
            Eta(start=JUNE_10, end=JUNE_10),
            shipment_id=SHIPMENT_2,
        ),
    )
    box = _mail_box(
        data,
        CTT_1,
        ("msg:c1#0", MailKind.OUT_FOR_DELIVERY, _jun(10, 7, 15)),
        ("msg:c2#0", MailKind.DELIVERED, _jun(10, 12, 10)),
    )
    _own_scans(data, box, *_tied_scans(came=True))
    reconcile(data, _jun(10, 12, 50))
    flag = data.parcels[box].auto_merged
    assert flag is not None
    assert flag.reason in (REASON_SAME_MERCHANT_ETA, REASON_SAME_MERCHANT_DAY)
    assert data.parcels[box].state.amazon_shipment_ids == (SHIPMENT_2,)
    return box


@pytest.mark.parametrize("news", ["tracking", "mail"])
def test_a_guess_by_the_day_is_undone_by_news_after_the_package_came(
    news: str,
) -> None:
    """A shipment the shop and the day put in a package leaves it when
    Amazon's tracking has news of it after the package came, or Amazon's
    e-mail says it's out for delivery on a later day, also without its
    tracking (#38 round 3)."""
    data = ParcelsData()
    _paired_by_the_day(data)
    if news == "tracking":
        later = _parcel_app(
            "t2",
            "msg:a2#0",
            (_scan(_jun(11, 1), ParcelStatus.IN_TRANSIT, PICKED),),
            order_numbers=(ORDER_1,),
            amazon_shipment_id=SHIPMENT_2,
        )
    else:
        later = _amazon(
            "msg:a3#0",
            ORDER_1,
            _jun(11, 8),
            None,
            shipment_id=SHIPMENT_2,
            kind=MailKind.OUT_FOR_DELIVERY,
        )
    _apply(data, later, _jun(11, 8, 40))

    result = reconcile(data, _jun(11, 8, 40))

    package, shipment = _holder(data, "msg:c1#0"), _holder(data, "msg:a2#0")
    assert package.id != shipment.id
    assert {package.id, shipment.id} <= result.changed
    assert package.state.amazon_shipment_ids == ()
    assert package.auto_merged is None
    assert shipment.state.amazon_shipment_ids == (SHIPMENT_2,)
    assert shipment.state.status is not ParcelStatus.DELIVERED


def test_a_guess_by_the_day_stays_with_news_of_that_day() -> None:
    """Amazon's e-mail that the shipment is out for delivery, the day its
    package came, keeps the guess."""
    data = ParcelsData()
    box = _paired_by_the_day(data)
    out = _amazon(
        "msg:a3#0",
        ORDER_1,
        _jun(10, 8),
        None,
        shipment_id=SHIPMENT_2,
        kind=MailKind.OUT_FOR_DELIVERY,
    )
    assert _apply(data, out, _jun(10, 13)) == box

    reconcile(data, _jun(10, 13))

    assert set(data.parcels) == {box}
    assert data.parcels[box].auto_merged is not None


@pytest.mark.parametrize("box_first", [True, False], ids=["box-first", "order-first"])
def test_a_shops_guess_by_the_day_is_undone_when_it_says_out_later(
    box_first: bool,
) -> None:
    """A shop's order, without Amazon's tracking or a shipment, put in a
    package by the shop and the day, leaves it when the shop's e-mail says
    it's out for delivery the day after the package came. Its e-mails that
    name only the order leave with it, whichever joined the other
    (#38 round 3)."""
    data = ParcelsData()
    shipped = _shop_order("msg:s1#0", _nov(24, 8))
    out = _ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _nov(25, 7, 15))
    out.origin.merchant = SHOP_NAME
    first, second = (out, shipped) if box_first else (shipped, out)
    parcel = _apply(data, first)
    assert _apply(data, second, _nov(25, 7, 30)) == parcel
    came = _ctt("msg:c2#0", CTT_1, MailKind.DELIVERED, _nov(25, 12, 10))
    came.origin.merchant = SHOP_NAME
    assert _apply(data, came) == parcel
    reconcile(data, _nov(25, 12, 50))
    assert data.parcels[parcel].auto_merged is not None
    news = contribution(
        "msg:s2#0",
        kind=MailKind.OUT_FOR_DELIVERY,
        time=_nov(26, 8),
        merchant=SHOP_NAME,
        orders=[SHOP_ORDER],
        label=SHOP,
    )
    assert _apply(data, news) == parcel

    reconcile(data, _nov(26, 8, 40))

    order = _holder(data, "msg:s1#0")
    package = _holder(data, "msg:c1#0")
    assert order.id != package.id
    assert set(order.origins) == {"msg:s1#0", "msg:s2#0"}
    assert set(package.origins) == {"msg:c1#0", "msg:c2#0"}
    assert order.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert package.state.order_numbers == ()


def test_a_guess_by_the_day_stays_with_news_just_after_midnight() -> None:
    """Amazon's e-mail that the shipment is out for delivery 40 minutes after
    its package came at 23:30, already the next day, keeps a guess by the
    shop and the day: a later day's news takes one back from 6 hours after
    the package came (#38 round 3)."""
    data = ParcelsData()
    due = Eta(start=JUNE_10, end=JUNE_10)
    shipped = _amazon("msg:a2#0", ORDER_1, _jun(9, 2, 45), due, shipment_id=SHIPMENT_2)
    _apply(data, shipped)
    box = _mail_box(
        data,
        CTT_1,
        ("msg:c1#0", MailKind.OUT_FOR_DELIVERY, _jun(10, 17)),
        ("msg:c2#0", MailKind.DELIVERED, _jun(10, 22, 30)),
    )
    reconcile(data, _jun(10, 22, 35))
    assert data.parcels[box].state.amazon_shipment_ids == (SHIPMENT_2,)
    assert data.parcels[box].auto_merged is not None
    out = _amazon(
        "msg:a3#0",
        ORDER_1,
        _jun(10, 23, 10),
        None,
        shipment_id=SHIPMENT_2,
        kind=MailKind.OUT_FOR_DELIVERY,
    )
    assert _apply(data, out, _jun(10, 23, 15)) == box

    reconcile(data, _jun(11, 9))

    assert set(data.parcels) == {box}
    assert data.parcels[box].auto_merged is not None


def test_a_guess_by_the_day_stays_with_amazons_tracking_just_after() -> None:
    """Amazon's tracking stamping "out for delivery" 5 minutes after the
    package came keeps a guess by the shop and the day: its news takes one
    back from half an hour after (#38 round 3)."""
    data = ParcelsData()
    box = _paired_by_the_day(data)
    tracking = _parcel_app(
        "t2",
        "msg:a2#0",
        (
            _scan(_jun(9, 14), ParcelStatus.IN_TRANSIT, PICKED),
            _scan(_jun(10, 12, 14), ParcelStatus.OUT_FOR_DELIVERY, "Entrega em curso"),
        ),
        order_numbers=(ORDER_1,),
        amazon_shipment_id=SHIPMENT_2,
    )
    assert _apply(data, tracking, _jun(10, 12, 20)) == box

    reconcile(data, _jun(10, 13))

    assert set(data.parcels) == {box}
    assert data.parcels[box].auto_merged is not None


def test_a_tied_package_put_away_takes_no_other_by_the_day() -> None:
    """A package Amazon's tracking ties to a shipment, put away before the
    question is answered, takes no other shipment by the day, and nothing
    is asked (#38 round 3)."""
    data = ParcelsData()
    first, second, box = _tied_box(data)
    data.parcels[box].archived = _jun(10, 8)

    result = reconcile(data, _jun(10, 8, 10))

    assert set(data.parcels) == {first, second, box}
    assert data.parcels[box].archived is not None
    assert data.parcels[box].auto_merged is None
    assert result.suggestions == []


def test_details_list_the_packages_amazons_tracking_points_away_from() -> None:
    """The details list the packages a shipment's tracking points away from.

    Both ways: from a shipment, the packages that don't repeat its times,
    when some do; from a package, the shipments pointing to others. Not the
    parcels the viewer may not see, nor a mark pointing only to those.
    """
    data = ParcelsData()
    one, two, first, second = _two_paack_boxes(data, delivered=False)
    sixth = _sixth(data)
    box, third, fourth = _ctt_with_two(data, delivered=False)
    engine: Any = SimpleNamespace(data=data, workdays=WEEKDAYS, translator=None)

    def elsewhere(parcel_id: str, viewer: Viewer = SYSTEM_VIEWER) -> list[str]:
        return details(engine, data.parcels[parcel_id], viewer)["elsewhere"]

    assert elsewhere(first) == sorted((two, box))
    assert elsewhere(third) == sorted((one, two))
    assert elsewhere(box) == sorted((first, second))
    assert elsewhere(one) == sorted((second, third, fourth))
    assert elsewhere(sixth) == []
    data.parcels[two].private = True
    stranger = Viewer(is_admin=False, persons=frozenset({"person.two"}))
    assert elsewhere(first, stranger) == [box]
    assert elsewhere(box, stranger) == [first]
    shipment = data.parcels[second]
    shipment.private = True
    for origin in shipment.origins.values():
        origin.owners = ("person.two",)
    shipment.touch(_jun(10, 8))
    both = Viewer(is_admin=False, persons=frozenset({"person.one", "person.two"}))
    assert elsewhere(second, both) == sorted((one, box))
    assert elsewhere(second, stranger) == []
    assert elsewhere(box, both) == sorted((first, second))
    assert elsewhere(box, stranger) == [first]


def _seen(data: ParcelsData, **reads: datetime) -> None:
    """When Parcels last read each delivery in the Parcel app."""
    records = data.parcelapp.setdefault("records", {})
    for key, when in reads.items():
        records[key] = {"seen": dt_to_str(when)}


@pytest.mark.parametrize("linked", [False, True])
@pytest.mark.parametrize(
    ("reads", "in_ctt"),
    [
        # Read with the shipments in CTT's package, which it showed delivered.
        ({"t3": _jun(10, 9, 40), "t4": _jun(10, 9, 40), "t6": _jun(10, 9, 40)}, False),
        # Read before that read: it may not have shown CTT's delivery yet.
        ({"t3": _jun(10, 9, 40), "t4": _jun(10, 9, 40), "t6": _jun(10, 9, 35)}, True),
        # Not read since.
        ({"t3": _jun(10, 9, 40), "t4": _jun(10, 9, 40)}, True),
        ({}, True),
    ],
)
def test_a_shipment_on_its_way_wasnt_in_a_package_shown_delivered(
    reads: dict[str, datetime], in_ctt: bool, linked: bool
) -> None:
    """A shipment still on its way wasn't in a package delivered before.

    The Parcel app read Amazon's tracking on the user's phone, so its reads
    tell only what Amazon's tracking showed then. That read showed CTT's
    package delivered with the shipments it carried, their times agreeing,
    and this one still on its way: it may only be in one of Paack's.
    Otherwise CTT's, which names its shop, still comes first. The shipment
    is still in transit here: out for delivery, it would go with Paack's
    packages, out for delivery too (#46 review 3).
    """
    data = ParcelsData()
    one, two, _first, _second = _two_paack_boxes(data, delivered=False)
    box, third, fourth = _ctt_with_two(data)
    sixth = _sixth(data, van=False)
    _seen(data, **reads)
    if linked:
        result = reconcile(data, _jun(10, 9, 45))
        assert result.removed == {third, fourth}
        assert _linked(data.parcels[box])

    riding = boxes_of_day(data, data.parcels.values(), JUNE_10)

    assert set(riding[sixth]) == ({box} if in_ctt else {one, two})


@pytest.mark.parametrize(
    ("after", "in_ctt"),
    [(AMAZON_CATCH_UP, False), (AMAZON_CATCH_UP - timedelta(minutes=1), True)],
)
def test_amazon_tracking_an_hour_after_a_package_came_shows_it(
    after: timedelta, in_ctt: bool
) -> None:
    """Amazon's tracking read with news an hour after a package came shows it.

    Another order's shipment, due later, had news then: the shipment still
    on its way, read with it, wasn't in CTT's package. A minute less proves
    nothing. The shipment is in transit, as above.
    """
    data = ParcelsData()
    one, two, _first, _second = _two_paack_boxes(data, delivered=False)
    box = _ctt_box(data)
    sixth = _sixth(data, van=False)
    _shipment(
        data,
        5,
        ORDER_1,
        SHIPMENT_5,
        _jun(8, 9),
        _scan(_jun(10, 9, 27) + after, ParcelStatus.IN_TRANSIT, ARRIVED),
        eta=Eta(start=date(2026, 6, 12), end=date(2026, 6, 12)),
    )
    _seen(data, t5=_jun(10, 10, 40), t6=_jun(10, 10, 40))

    riding = boxes_of_day(data, data.parcels.values(), JUNE_10)

    assert set(riding[sixth]) == ({box} if in_ctt else {one, two})


@pytest.mark.parametrize("van", [False, True])
def test_an_order_out_for_delivery_goes_with_packages_out_for_delivery(
    van: bool,
) -> None:
    """A shipment out for delivery may be only in the day's packages out for
    delivery, when there is one: not in CTT's, which came already, though
    it names its shop (#46 review 3). In transit, CTT's comes first."""
    data = ParcelsData()
    one, two, _first, _second = _two_paack_boxes(data, delivered=False)
    box = _ctt_box(data)
    sixth = _sixth(data, van=van)

    riding = boxes_of_day(data, data.parcels.values(), JUNE_10)

    assert set(riding[sixth]) == ({one, two} if van else {box})


def test_amazon_tracking_needs_the_parcel_app() -> None:
    """Without the Parcel app, Amazon's e-mails give no tracking to match."""
    data = ParcelsData()
    eta = Eta(start=JUNE_10, end=JUNE_10)
    fifth = _apply(
        data, _amazon("msg:a5#0", ORDER_1, _jun(8, 9), eta, shipment_id=SHIPMENT_5)
    )
    box = _mail_box(
        data,
        CTT_1,
        ("msg:c1#0", MailKind.SHIPPED, _jun(9, 15)),
        ("msg:c2#0", MailKind.DELIVERED, _jun(10, 11, 58)),
    )
    assert amazon_evidence(data.parcels[fifth]) is None
    assert not amazon_contradicts(data.parcels[fifth], data.parcels[box])

    reconcile(data, _jun(10, 22))

    assert AMAZON_LINKS_KEY not in data.engine


def test_amazon_tracking_skips_amazons_own_deliveries() -> None:
    """A delivery of Amazon's own, with its number, isn't another's package."""
    data = ParcelsData()
    _fifth(data)
    eta = Eta(start=JUNE_10, end=JUNE_10)
    own = _apply(
        data,
        _amazon(
            "msg:a6#0",
            ORDER_2,
            _jun(8, 10),
            eta,
            number=AMAZON_LOGISTICS,
            carrier="amazon",
            shipment_id=SHIPMENT_6,
        ),
    )
    tracking = _parcel_app(
        "tba", "msg:a6#0", _came(), carrier="amazon", tracking_number=AMAZON_LOGISTICS
    )
    assert _apply(data, tracking) == own

    reconcile(data, _jun(10, 22))

    assert data.engine[AMAZON_LINKS_KEY] == NO_LINKS
    assert not _linked(data.parcels[own])


@pytest.mark.parametrize(
    ("status", "label", "made"),
    [(ParcelStatus.IN_TRANSIT, ARRIVED, 1), (None, None, 0)],
)
def test_amazon_tracking_counts_only_news_of_the_shipment(
    status: ParcelStatus | None, label: str | None, made: int
) -> None:
    """A new estimate isn't news of where the shipment is."""
    data = ParcelsData()
    _fifth(
        data,
        _scan(_jun(9, 15, 2), status, label, eta=Eta(start=JUNE_10, end=JUNE_10)),
        _scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, "Entregue"),
    )
    _mail_box(
        data,
        CTT_1,
        ("msg:c1#0", MailKind.SHIPPED, _jun(9, 15, 2)),
        ("msg:c2#0", MailKind.DELIVERED, _jun(10, 9, 27, 30)),
    )

    reconcile(data, _jun(10, 22))

    assert data.engine[AMAZON_LINKS_KEY]["made"] == made


def _evidence(*events: ParcelEvent) -> AmazonEvidence | None:
    data = ParcelsData()
    return amazon_evidence(data.parcels[_fifth(data, *events)])


def test_amazon_evidence() -> None:
    """When and where Amazon's tracking says a shipment was delivered."""
    delivered = ParcelStatus.DELIVERED
    at_center = _scan(_jun(9, 15, 2), ParcelStatus.IN_TRANSIT, ARRIVED)
    assert _evidence(*_came()) == AmazonEvidence(_jun(10, 9, 27), False, None)
    assert _evidence(*_came(delivered=HANDED)) == AmazonEvidence(
        _jun(10, 9, 27), False, "Vila Exemplo"
    )
    # The country's code may come twice; a label of codes alone names no place.
    assert _evidence(*_came(delivered="Entregue, Vila Exemplo, PT PT")) == (
        AmazonEvidence(_jun(10, 9, 27), False, "Vila Exemplo")
    )
    assert _evidence(*_came(delivered="Entregue, PT PT")) == AmazonEvidence(
        _jun(10, 9, 27), False, None
    )
    # The day without the time, then no day at all.
    timeless = _scan(_jun(10, 12), delivered, "Entregue", undated=True, timeless=True)
    assert _evidence(at_center, timeless) == AmazonEvidence(_jun(10, 12), True, None)
    dayless = _scan(_jun(10, 12), delivered, "Entregue", undated=True, dayless=True)
    assert _evidence(at_center, dayless) is None
    assert _evidence(at_center) is None
    # A carrier's package isn't a shipment.
    data = ParcelsData()
    assert amazon_evidence(data.parcels[_ctt_box(data)]) is None


def test_page_shows_amazons_tracking() -> None:
    """The page shows when and where Amazon's tracking says a shipment came.

    Only for Amazon's shipments, and only to those who may see them.
    """
    data = ParcelsData()
    shipment = data.parcels[_fifth(data, *_came(delivered=HANDED))]
    box = data.parcels[_ctt_box(data)]

    assert parcel_json(shipment, SYSTEM_VIEWER)["amazon_tracking"] == {
        "delivered": "2026-06-10T09:27:00+00:00",
        "timeless": False,
        "place": "Vila Exemplo",
    }
    assert parcel_json(box, SYSTEM_VIEWER)["amazon_tracking"] is None
    shipment.private = True
    stranger = Viewer(is_admin=False, persons=frozenset({"person.two"}))
    assert parcel_json(shipment, stranger)["amazon_tracking"] is None


def test_details_list_the_parcels_amazons_tracking_rules_out() -> None:
    """The details list the parcels Amazon's tracking rules out, both ways.

    Not a package whose time agrees, nor one the viewer may not see.
    """
    data = ParcelsData()
    fifth = _fifth(data)
    apart = _apply(data, _ctt("msg:c1#0", CTT_1, MailKind.SHIPPED, _jun(9, 15)))
    _own_scans(data, apart, _scan(_jun(10, 11, 58), ParcelStatus.DELIVERED, "Entregue"))
    agrees = _mail_box(
        data, CTT_2, ("msg:c3#0", MailKind.DELIVERED, _jun(10, 9, 27, 30))
    )
    engine: Any = SimpleNamespace(data=data, workdays=WEEKDAYS, translator=None)

    def contradicted(parcel_id: str, viewer: Viewer = SYSTEM_VIEWER) -> list[str]:
        return details(engine, data.parcels[parcel_id], viewer)["contradicted"]

    assert contradicted(fifth) == [apart]
    assert contradicted(apart) == [fifth]
    assert contradicted(agrees) == []
    data.parcels[apart].private = True
    stranger = Viewer(is_admin=False, persons=frozenset({"person.two"}))
    assert contradicted(fifth, stranger) == []


@pytest.mark.parametrize(("carrier", "made"), [(None, 1), ("ctt", 1), ("dpd", 0)])
def test_amazon_tracking_keeps_the_named_carrier(
    carrier: str | None, made: int
) -> None:
    """A shipment Amazon says another carrier took isn't in CTT's package."""
    data = ParcelsData()
    _shipment(data, 3, ORDER_1, SHIPMENT_3, _jun(8, 9), *_at_center(), carrier=carrier)
    _ctt_box(data)

    reconcile(data, _jun(10, 22))

    assert data.engine[AMAZON_LINKS_KEY] == {
        "made": made,
        "ambiguous": 0,
        "contradicted": 0,
        "undone": 0,
    }


# Before Amazon's tracking tells a delivery, a shipment's scans repeat those of
# the package carrying it: here, the carrier's hub, reached and left.
UPS_2 = "1Z999AA10123456793"
UPS_3 = "1Z999AA10987654328"
HUB_IN = _jun(8, 13, 11)
HUB_OUT = _jun(9, 2, 48)
JUNE_9 = date(2026, 6, 9)
UPS_DELIVERED = "Delivered, Vila Exemplo, , Portugal"


def _via_hub(*times: datetime) -> tuple[ParcelEvent, ...]:
    """Amazon's tracking of a shipment at the carrier's hub."""
    label = "o pedido passou por uma instalação da transportadora, Herne-Norte, DE"
    return tuple(
        _scan(time, ParcelStatus.IN_TRANSIT, label)
        for time in times or (HUB_IN, HUB_OUT)
    )


def _ups_scans(
    *times: datetime, place: str | None = "Herne-Nord"
) -> tuple[ParcelEvent, ...]:
    """UPS's own scans of its package, in its words, as the Parcel app shows."""
    label = f"Facility scan, {place}, , Germany" if place else "Facility scan"
    return tuple(
        _scan(time, ParcelStatus.IN_TRANSIT, label)
        for time in times or (HUB_IN, HUB_OUT)
    )


def _ups_box(data: ParcelsData, key: int, number: str, *events: ParcelEvent) -> str:
    """UPS's e-mail about a package, naming no shop, and its own tracking."""
    mail = f"msg:u{key}#0"
    box = _apply(
        data,
        contribution(
            mail,
            kind=MailKind.IN_TRANSIT,
            time=_jun(7, 15),
            carrier="ups",
            number=number,
            label="ups.com",
        ),
    )
    tracking = _parcel_app(
        f"u{key}", mail, events or _ups_scans(), carrier="ups", tracking_number=number
    )
    assert _apply(data, tracking) == box
    return box


def _on_its_way(data: ParcelsData, *events: ParcelEvent) -> str:
    return _shipment(data, 6, ORDER_3, SHIPMENT_6, _jun(8, 9), *(events or _via_hub()))


@pytest.mark.parametrize("place", ["Herne-Nord", None])
def test_amazon_tracking_links_a_shipment_on_its_way(place: str | None) -> None:
    """Before its delivery, a shipment joins the package repeating two scans.

    The carrier names the place in its own words, or not at all. Undone, the
    shipment isn't linked again.
    """
    data = ParcelsData()
    sixth = _on_its_way(data)
    box = _ups_box(data, 1, UPS_2, *_ups_scans(place=place))

    result = reconcile(data, _jun(9, 12))

    assert result.removed == {sixth}
    assert result.suggestions == []
    assert _linked(data.parcels[box])
    assert data.parcels[box].state.amazon_shipment_ids == (SHIPMENT_6,)
    links = {**NO_LINKS, "made": 1}
    assert data.engine[AMAZON_LINKS_KEY] == links
    assert not reconcile(data, _jun(9, 12, 30)).removed

    undo_auto_merge(data, box, _jun(9, 13))
    again = reconcile(data, _jun(9, 13, 30))

    assert not again.removed
    assert again.suggestions == []
    assert len(data.parcels) == 2
    assert not any(_linked(parcel) for parcel in data.parcels.values())
    assert data.engine[AMAZON_LINKS_KEY] == links


VAN = _jun(10, 7, 12)
# One scan both repeat: the shipment reached the carrier's hub.
ONE_SCAN = [
    (_via_hub(), _ups_scans(HUB_IN)),
    # Two of Amazon's minutes agree with one of the carrier's.
    (_via_hub(HUB_IN, HUB_IN + timedelta(minutes=1)), _ups_scans(HUB_IN)),
    # Times at local midnight give only the day.
    (_via_hub(HUB_IN, _jun(8, 23)), _ups_scans(HUB_IN, _jun(8, 23))),
    # The van leaving: a van takes many packages.
    (
        (*_via_hub(HUB_IN), _scan(VAN, ParcelStatus.OUT_FOR_DELIVERY, VAN_OUT)),
        (
            *_ups_scans(HUB_IN),
            _scan(VAN, ParcelStatus.OUT_FOR_DELIVERY, "Out For Delivery Today"),
        ),
    ),
]
ONE_SCAN_IDS = ["one", "two-of-amazon-s", "midnight", "van"]


@pytest.mark.parametrize(("amazon", "own"), ONE_SCAN, ids=ONE_SCAN_IDS)
def test_amazon_tracking_takes_one_scan_at_its_place(
    amazon: tuple[ParcelEvent, ...], own: tuple[ParcelEvent, ...]
) -> None:
    """One scan both repeat the same minute, naming the same place, puts a
    shipment on its way in the package, undoably, when no other package
    repeats any (#38)."""
    data = ParcelsData()
    sixth = _on_its_way(data, *amazon)
    named = tuple(
        _scan(
            event.time, event.status, (event.label or "").replace("-Nord,", "-Norte,")
        )
        for event in own
    )
    box = _ups_box(data, 1, UPS_2, *named)

    result = reconcile(data, _jun(9, 12))

    assert result.removed == {sixth}
    assert _linked(data.parcels[box])
    assert data.engine[AMAZON_LINKS_KEY] == {**NO_LINKS, "made": 1}


@pytest.mark.parametrize(
    ("own", "why"),
    [
        (_ups_scans(HUB_IN), "the place in other words"),
        (_ups_scans(HUB_IN, place="Exemplo-Norte"), "a word in common"),
    ],
    ids=["other-words", "one-word"],
)
def test_amazon_tracking_suggests_one_scan_not_quite_its(
    own: tuple[ParcelEvent, ...], why: str
) -> None:
    """One scan at a place named in other words, or sharing a word, is only
    suggested (#38)."""
    data = ParcelsData()
    sixth = _on_its_way(data, *_via_hub(HUB_IN))
    box = _ups_box(data, 1, UPS_2, *own)

    result = reconcile(data, _jun(9, 12))

    assert not result.removed, why
    assert [(s.parcel_id, s.candidates) for s in result.suggestions] == [
        (box, (sixth,))
    ]


@pytest.mark.parametrize(("amazon", "own"), ONE_SCAN, ids=ONE_SCAN_IDS)
def test_amazon_tracking_suggests_one_scan_without_a_place(
    amazon: tuple[ParcelEvent, ...], own: tuple[ParcelEvent, ...]
) -> None:
    """When the package's scan names no place, one scan is only suggested,
    once (#38)."""
    data = ParcelsData()
    sixth = _on_its_way(data, *amazon)
    unplaced = tuple(
        _scan(event.time, event.status, (event.label or "").split(",")[0])
        for event in own
    )
    box = _ups_box(data, 1, UPS_2, *unplaced)

    result = reconcile(data, _jun(9, 12))

    assert not result.removed
    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (box, (sixth,), REASON_AMAZON_TRACKING)
    ]
    assert not _linked(data.parcels[box])


def test_one_scan_a_minute_off_is_no_question() -> None:
    """One scan a minute off is no evidence: the package isn't asked about,
    as without Amazon's tracking (#38 round 1)."""
    data = ParcelsData()
    _on_its_way(data, *_via_hub(HUB_IN))
    box = _ups_box(
        data, 1, UPS_2, *_ups_scans(HUB_IN + timedelta(minutes=1), place="Herne-Norte")
    )

    result = reconcile(data, _jun(9, 12))

    assert not result.removed
    assert all(s.reason != REASON_AMAZON_TRACKING for s in result.suggestions)
    assert not _linked(data.parcels[box])


# Amazon's tracking at the hub, naming no place.
UNPLACED_HUB = _scan(HUB_IN, ParcelStatus.IN_TRANSIT, "o pedido passou pelo centro")
OUT_TODAY = _scan(VAN, ParcelStatus.OUT_FOR_DELIVERY, "Out For Delivery Today")
CAME = _scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, UPS_DELIVERED)


@pytest.mark.parametrize(
    ("own", "now", "step"),
    [
        ((), _jun(10, 12), "wait"),
        ((OUT_TODAY,), _jun(10, 12), "ask"),
        ((OUT_TODAY, CAME), _jun(10, 12), "ask"),
        ((OUT_TODAY, CAME), _jun(11, 9, 26), "ask"),
        ((OUT_TODAY, CAME), _jun(11, 9, 28), "join"),
    ],
    ids=["on-its-way", "its-day", "came", "almost-a-day-after", "a-day-after"],
)
def test_one_scan_without_a_place_waits_for_the_package_s_day(
    own: tuple[ParcelEvent, ...], now: datetime, step: str
) -> None:
    """One scan both repeat to the minute, where Amazon's tracking names no
    place: nothing while the package is on its way, a question from its
    delivery day, and a day after it came, an undoable join; until then the
    shipment keeps its own status (#38 round 2)."""
    data = ParcelsData()
    sixth = _on_its_way(data, UNPLACED_HUB)
    box = _ups_box(data, 1, UPS_2, *_ups_scans(HUB_IN), *own)

    result = reconcile(data, now)

    asked = [(s.parcel_id, s.candidates) for s in result.suggestions]
    assert asked == ([(box, (sixth,))] if step == "ask" else [])
    assert (sixth in result.removed) is (step == "join")
    assert _linked(data.parcels[box]) is (step == "join")
    if step != "join":
        assert data.parcels[sixth].state.status is not ParcelStatus.DELIVERED


@pytest.mark.parametrize("why", ["another-package", "news-within-a-day", "news-after"])
def test_one_scan_without_a_place_asks_when_in_doubt(why: str) -> None:
    """A day after the package came, another package's scan within two
    minutes leaves it to the user; the shipment's news hours after it came,
    as Amazon's lagging tracking gives within that day, rules it out, the
    shipment never shown delivered; news after a join takes the shipment
    out again, open (#38 round 2)."""
    data = ParcelsData()
    late = _scan(_jun(10, 15), ParcelStatus.IN_TRANSIT, "o pedido passou pelo centro")
    sixth = _on_its_way(data, UNPLACED_HUB)
    if why == "another-package":
        _ups_box(data, 2, UPS_3, *_ups_scans(HUB_IN - timedelta(minutes=2)))
    box = _ups_box(data, 1, UPS_2, *_ups_scans(HUB_IN), OUT_TODAY, CAME)
    lagging = _parcel_app(
        "t6b",
        "msg:a6#0",
        (UNPLACED_HUB, late),
        order_numbers=(ORDER_3,),
        amazon_shipment_id=SHIPMENT_6,
    )
    if why == "news-within-a-day":
        assert not reconcile(data, _jun(10, 12)).removed
        assert data.parcels[sixth].state.status is not ParcelStatus.DELIVERED
        _apply(data, lagging)
    if why == "news-after":
        assert sixth in reconcile(data, _jun(11, 10)).removed
        _apply(data, lagging)

    result = reconcile(data, _jun(11, 16))

    assert not _linked(data.parcels[box])
    if why == "another-package":
        assert [(s.parcel_id, s.candidates) for s in result.suggestions] == [
            (box, (sixth,))
        ]
        assert data.parcels[sixth].state.status is not ParcelStatus.DELIVERED
    elif why == "news-within-a-day":
        # The package came hours before the shipment's news: it's ruled out.
        assert not result.suggestions
        assert data.parcels[sixth].state.status is not ParcelStatus.DELIVERED
    else:
        [shipment] = [
            p for p in data.parcels.values() if p.id != box and "msg:a6#0" in p.origins
        ]
        assert shipment.state.status is not ParcelStatus.DELIVERED


def test_a_one_scan_join_leaves_for_a_package_repeating_more() -> None:
    """A shipment joined on one scan at its place leaves the package once
    another carrier's package repeats more of its scans to the minute, and
    joins that one, in the same look (#38 round 1)."""
    data = ParcelsData()
    sixth = _on_its_way(data, *_via_hub(HUB_IN))
    first = _ups_box(data, 1, UPS_2, *_ups_scans(HUB_IN, place="Herne-Norte"))
    assert reconcile(data, _jun(8, 20)).removed == {sixth}
    _apply(
        data,
        _parcel_app(
            "t6b",
            "msg:a6#0",
            _via_hub(HUB_IN, HUB_OUT),
            order_numbers=(ORDER_3,),
            amazon_shipment_id=SHIPMENT_6,
        ),
    )
    second = _apply(
        data,
        contribution(
            "msg:d1#0",
            kind=MailKind.IN_TRANSIT,
            time=_jun(7, 16),
            carrier="dhl",
            number="JJD0001234567890",
            label="dhl.de",
        ),
    )
    _apply(
        data,
        _parcel_app(
            "d1",
            "msg:d1#0",
            _ups_scans(HUB_IN, HUB_OUT, place=None),
            carrier="dhl",
            tracking_number="JJD0001234567890",
        ),
    )

    reconcile(data, _jun(9, 12))

    assert not _linked(data.parcels[first])
    assert _linked(data.parcels[second])
    assert data.parcels[second].state.amazon_shipment_ids == (SHIPMENT_6,)


def test_a_guess_by_the_day_leaves_for_a_package_repeating_more() -> None:
    """A shipment the shop and the day put in one package, repeating one of
    its scans, leaves it for another package repeating three (#38 round 3).
    """
    data = ParcelsData()
    due = Eta(start=JUNE_10, end=JUNE_10)
    window = Eta(
        start=JUNE_10,
        end=JUNE_10,
        window_start=dt_time(9),
        window_end=dt_time(14),
    )

    def scans(*news: tuple[datetime, ParcelStatus, str]) -> tuple[ParcelEvent, ...]:
        return tuple(_scan(when, status, label) for when, status, label in news)

    madrid = (_jun(9, 18, 5), ParcelStatus.IN_TRANSIT, "MADRID")
    porto = (_jun(9, 22, 40), ParcelStatus.IN_TRANSIT, "PORTO")
    lisboa = (_jun(10, 6, 15), ParcelStatus.IN_TRANSIT, "LISBOA")
    shipment = _shipment(
        data,
        1,
        ORDER_1,
        SHIPMENT_1,
        _jun(8, 9),
        *scans((_jun(9, 9), ParcelStatus.SHIPPED, ""), madrid),
        eta=due,
    )
    near = contribution(
        "msg:w1#0",
        kind=MailKind.OUT_FOR_DELIVERY,
        time=_jun(10, 7, 59),
        carrier="correos_express",
        number=CEX,
        merchant="Amazon",
        eta=window,
        label="correosexpress.com",
    )
    assert _apply(data, near) == shipment
    flag = data.parcels[shipment].auto_merged
    assert flag is not None
    assert flag.reason == REASON_SAME_MERCHANT_ETA
    own = _parcel_app(
        "w1",
        "msg:w1#0",
        scans(
            madrid,
            (_jun(10, 6, 20), ParcelStatus.IN_TRANSIT, "LISBOA"),
            (_jun(10, 7, 58), ParcelStatus.OUT_FOR_DELIVERY, "LISBOA"),
        ),
        carrier="correos_express",
        tracking_number=CEX,
    )
    assert _apply(data, own) == shipment
    reconcile(data, _jun(10, 8))
    box = _mail_box(
        data, CTT_1, ("msg:c1#0", MailKind.OUT_FOR_DELIVERY, _jun(10, 8, 6))
    )
    out = (_jun(10, 8, 5), ParcelStatus.OUT_FOR_DELIVERY, "LISBOA")
    _own_scans(data, box, *scans(madrid, porto, lisboa, out))
    tracking = _parcel_app(
        "t1",
        "msg:a1#0",
        scans((_jun(9, 9), ParcelStatus.SHIPPED, ""), madrid, porto, lisboa),
        order_numbers=(ORDER_1,),
        amazon_shipment_id=SHIPMENT_1,
    )
    assert _apply(data, tracking) == shipment

    reconcile(data, _jun(10, 8, 10))

    assert _holder(data, "pa:t1").id == _holder(data, "msg:c1#0").id
    assert _holder(data, "msg:w1#0").state.amazon_shipment_ids == ()


def test_a_one_scan_join_leaves_when_the_package_misses_a_scan() -> None:
    """A shipment joined on one scan leaves the package, open, once it has a
    scan made while the package was being scanned that the package lacks
    (#38 round 1)."""
    data = ParcelsData()
    sixth = _on_its_way(data, *_via_hub(HUB_IN))
    box = _ups_box(
        data,
        1,
        UPS_2,
        *_ups_scans(HUB_IN, place="Herne-Norte"),
        *_ups_scans(HUB_OUT + timedelta(hours=3), place="Dortmund"),
    )
    assert reconcile(data, _jun(8, 20)).removed == {sixth}
    _apply(
        data,
        _parcel_app(
            "t6b",
            "msg:a6#0",
            _via_hub(HUB_IN, HUB_OUT),
            order_numbers=(ORDER_3,),
            amazon_shipment_id=SHIPMENT_6,
        ),
    )

    reconcile(data, _jun(9, 12))

    assert not _linked(data.parcels[box])
    assert len(data.parcels) == 2


@pytest.mark.parametrize(
    ("first", "second", "same"),
    [
        ("(CO) C.O. VILALFA", "1234567 - (CO) C.O. VILALFA", True),
        ("(OFC ) C.O. BETAVILA J25", "Betavila", True),
        ("Koeln-Muehle", "K\u00f6ln-M\u00fchle", True),
        ("VILALFA", "Vilalfa", True),
        ("(CO) C.O. GAMAVILA-MARL (OLX)", "(CO) C.O. GAMAVILA - MARL", True),
        ("Portugal", "Portugal", False),
        ("Centro operacional Deltavila", "(CO) C. O. VILALFA", False),
        ("Vilalfa Norte", "Vilalfa Sul", False),
        ("C.O.", "C.O.", False),
        ("Hub", "Hub", False),
        ("Paketzentrum Gie\u00dfen", "GIESSEN", True),
        ("Centre de tri Lyon", "LYON", True),
        ("Centro di smistamento Bologna", "Bologna", True),
        ("Sorteercentrum Utrecht", "Utrecht", True),
        ("Centre de tri Lyon", "Centre de tri Paris", False),
        ("Centro di smistamento Bologna", "Centro di smistamento Milano", False),
        ("Sorteercentrum Utrecht", "Sorteercentrum Amsterdam", False),
    ],
)
def test_the_same_place_by_its_telling_words(
    first: str, second: str, same: bool
) -> None:
    """Places compare by their telling words: no numbers, codes, countries or
    facility words, also French, Italian and Dutch ones, one being enough;
    "\u00df" is "ss" (#38 rounds 1 and 2)."""
    assert _same_place(first, second) is same
    assert _same_place(second, first) is same


def test_amazon_tracking_suggests_one_scan_the_package_s_others_deny() -> None:
    """One scan at its place, but the package was scanned elsewhere when the
    shipment left the hub: only suggested (#38)."""
    data = ParcelsData()
    sixth = _on_its_way(data)
    box = _ups_box(
        data,
        1,
        UPS_2,
        *_ups_scans(HUB_IN),
        *_ups_scans(HUB_OUT + timedelta(minutes=30), place="Dortmund"),
    )

    result = reconcile(data, _jun(9, 12))

    assert not result.removed
    assert [(s.parcel_id, s.candidates) for s in result.suggestions] == [
        (box, (sixth,))
    ]


@pytest.mark.parametrize(
    ("amazon", "own"),
    [
        # Another place.
        (_via_hub(), _ups_scans(place="Dortmund")),
        # Delivered hours before Amazon's latest news.
        (
            _via_hub(HUB_IN, HUB_OUT, _jun(10, 1, 41)),
            (
                *_ups_scans(),
                _scan(_jun(9, 9, 27), ParcelStatus.DELIVERED, UPS_DELIVERED),
            ),
        ),
    ],
    ids=["another-place", "delivered-before"],
)
def test_amazon_tracking_on_its_way_needs_a_scan_that_agrees(
    amazon: tuple[ParcelEvent, ...], own: tuple[ParcelEvent, ...]
) -> None:
    """A package that repeats none of its scans, or came hours before the
    shipment's latest news, takes nothing and isn't suggested."""
    data = ParcelsData()
    _on_its_way(data, *amazon)
    box = _ups_box(data, 1, UPS_2, *own)

    result = reconcile(data, _jun(10, 12))

    assert data.engine[AMAZON_LINKS_KEY] == NO_LINKS
    assert all(s.reason != REASON_AMAZON_TRACKING for s in result.suggestions)
    assert not _linked(data.parcels[box])


def test_the_carrier_s_label_tells_no_package_apart() -> None:
    """Two scans, but one is the carrier's "information received", which two
    packages of one sender can share: one scan, at no place, suggested (#38)."""
    data = ParcelsData()
    sixth = _on_its_way(data)
    label = _scan(HUB_IN, ParcelStatus.SHIPPED, "Shipment information received")
    box = _ups_box(data, 1, UPS_2, label, _scan(HUB_OUT, ParcelStatus.IN_TRANSIT))

    result = reconcile(data, _jun(9, 12))

    assert not result.removed
    assert [(s.parcel_id, s.candidates) for s in result.suggestions] == [
        (box, (sixth,))
    ]


@pytest.mark.parametrize("both", [True, False])
def test_amazon_tracking_suggests_packages_travelling_together(both: bool) -> None:
    """Packages travelling together repeat a shipment's scans: none is chosen.

    Each package repeating two is suggested, even when another of the
    carrier's repeats only one.
    """
    data = ParcelsData()
    sixth = _on_its_way(data)
    first = _ups_box(data, 1, UPS_2)
    second = _ups_box(data, 2, UPS_3, *(_ups_scans() if both else _ups_scans(HUB_IN)))

    result = reconcile(data, _jun(9, 12))

    assert not result.removed
    assert {
        (s.parcel_id, s.candidates, s.reason, s.day) for s in result.suggestions
    } == {
        (box, (sixth,), REASON_AMAZON_TRACKING, JUNE_9)
        for box in ((first, second) if both else (first,))
    }
    assert data.engine[AMAZON_LINKS_KEY] == {**NO_LINKS, "ambiguous": int(both)}


def test_amazon_tracking_puts_shipments_on_their_way_in_one_package() -> None:
    """Two shipments repeating one package's scans, and no other's, are both
    in it, undoably; Undo gives each back on its own (#38)."""
    data = ParcelsData()
    fifth = _shipment(data, 5, ORDER_1, SHIPMENT_5, _jun(8, 9), *_via_hub())
    sixth = _on_its_way(data)
    box = _ups_box(data, 1, UPS_2)

    result = reconcile(data, _jun(9, 12))

    assert result.removed == {fifth, sixth}
    assert result.suggestions == []
    assert set(data.parcels[box].state.amazon_shipment_ids) == {
        SHIPMENT_5,
        SHIPMENT_6,
    }
    assert data.engine[AMAZON_LINKS_KEY] == {**NO_LINKS, "made": 2}

    undo_auto_merge(data, box, _jun(9, 13))

    assert {parcel.state.amazon_shipment_ids for parcel in data.parcels.values()} == {
        (),
        (SHIPMENT_5,),
        (SHIPMENT_6,),
    }


@pytest.mark.parametrize("busy", ["delivered", "carrying"])
def test_amazon_tracking_links_to_a_busy_package(busy: str) -> None:
    """A shipment on its way joins a package already delivered, or carrying
    another shipment (#38)."""
    data = ParcelsData()
    if busy == "delivered":
        came = _scan(_jun(9, 9, 27), ParcelStatus.DELIVERED, UPS_DELIVERED)
        box = _ups_box(data, 1, UPS_2, *_ups_scans(), came)
    else:
        box = _ups_box(data, 1, UPS_2)
        _shipment(data, 5, ORDER_1, SHIPMENT_5, _jun(8, 9), *_via_hub())
        reconcile(data, _jun(9, 11))
        assert _linked(data.parcels[box])
    sixth = _on_its_way(data)

    result = reconcile(data, _jun(9, 12))

    assert result.removed == {sixth}
    assert result.suggestions == []
    assert data.engine[AMAZON_LINKS_KEY]["made"] == (2 if busy == "carrying" else 1)


def test_a_shipment_leaves_a_package_its_delivery_rules_out() -> None:
    """Joined on its way, a shipment leaves the package when Amazon's
    tracking says it came hours from the package; the package keeps the
    other (#38)."""
    data = ParcelsData()
    fifth = _shipment(data, 5, ORDER_1, SHIPMENT_5, _jun(8, 9), *_via_hub())
    sixth = _on_its_way(data)
    box = _ups_box(data, 1, UPS_2)
    reconcile(data, _jun(9, 12))
    assert {fifth, sixth}.isdisjoint(data.parcels)
    came = _scan(_jun(10, 9, 27), ParcelStatus.DELIVERED, UPS_DELIVERED)
    own = _parcel_app(
        "u1", "msg:u1#0", (*_ups_scans(), came), carrier="ups", tracking_number=UPS_2
    )
    assert _apply(data, own) == box
    late = _scan(_jun(10, 16, 5), ParcelStatus.DELIVERED, "Entregue")
    news = _parcel_app(
        "t6",
        "msg:a6#0",
        (*_via_hub(), late),
        order_numbers=(ORDER_3,),
        amazon_shipment_id=SHIPMENT_6,
    )
    assert _apply(data, news) == box

    reconcile(data, _jun(10, 17))

    assert data.parcels[box].state.amazon_shipment_ids == (SHIPMENT_5,)
    assert _linked(data.parcels[box])
    [left] = [
        parcel
        for parcel in data.parcels.values()
        if parcel.state.amazon_shipment_ids == (SHIPMENT_6,)
    ]
    assert left.id != box


def test_a_shipment_leaves_a_package_another_s_scan_rules_out() -> None:
    """Joined by one scan, a shipment leaves the package when a later scan of
    its own is another package's and not this one's (#38)."""
    data = ParcelsData()
    sixth = _on_its_way(data, *_via_hub(HUB_IN))
    first = _ups_box(data, 1, UPS_2, *_ups_scans(HUB_IN, place="Herne-Norte"))
    reconcile(data, _jun(9, 12))
    assert sixth not in data.parcels
    second = _ups_box(data, 2, UPS_3, *_ups_scans(HUB_OUT))
    news = _parcel_app(
        "t6",
        "msg:a6#0",
        _via_hub(HUB_IN, HUB_OUT),
        order_numbers=(ORDER_3,),
        amazon_shipment_id=SHIPMENT_6,
    )
    assert _apply(data, news) == first

    result = reconcile(data, _jun(9, 13))

    assert data.parcels[first].state.amazon_shipment_ids == ()
    assert data.parcels[first].auto_merged is None
    [left] = [
        parcel
        for parcel in data.parcels.values()
        if SHIPMENT_6 in parcel.state.amazon_shipment_ids
    ]
    assert left.id != first
    assert left.id == second or (second, (left.id,)) in {
        (s.parcel_id, s.candidates) for s in result.suggestions
    }


def test_amazon_tracking_keeps_an_archived_package_out() -> None:
    """A package put away takes no shipment, and isn't suggested (#38)."""
    data = ParcelsData()
    sixth = _on_its_way(data)
    box = _ups_box(data, 1, UPS_2)
    data.parcels[box].archived = _jun(9, 11)

    result = reconcile(data, _jun(9, 12))

    assert not result.removed
    assert result.suggestions == []
    assert sixth in data.parcels


# --- Guesses and private parcels ------------------------------------------------
# A guess never puts a private parcel together with someone else's parcel or
# e-mail: people who can see both get a merge suggestion instead.

SHARING = pytest.mark.parametrize(
    ("owner", "merged"), [("person.one", True), ("person.two", False)]
)
# A private parcel's owner, and someone else: no guess merges it with a
# parcel that isn't private (#38 round 1).
PRIVATE_OWNERS = pytest.mark.parametrize("owner", ["person.one", "person.two"])


def _private(contrib: Contribution) -> Contribution:
    contrib.private = True
    return contrib


def _of(owner: str, contrib: Contribution) -> Contribution:
    contrib.origin.owners = (owner,)
    return contrib


def _make_private(data: ParcelsData, parcel_id: str, owner: str) -> None:
    """Make a parcel the private parcel of ``owner``."""
    parcel = data.parcels[parcel_id]
    for origin in parcel.origins.values():
        origin.owners = (owner,)
    parcel.private = True
    parcel.touch(parcel.updated)


def _offered(
    data: ParcelsData, now: datetime
) -> list[tuple[str, tuple[str, ...], str]]:
    return [
        (s.parcel_id, s.candidates, s.reason) for s in reconcile(data, now).suggestions
    ]


@SHARING
def test_order_package_guess_keeps_a_private_package_apart(
    owner: str, merged: bool
) -> None:
    """The package picked by its items isn't someone else's private package."""
    data = ParcelsData()
    _apply(data, _amazon("msg:c1#0", ORDER_3, _nov(2, 9), _eta(5), items=[LAMP]))
    mug = _apply(
        data,
        _amazon(
            "msg:s2#0", ORDER_3, _nov(4, 10, 25), _eta(4), items=[MUG], private=True
        ),
        _nov(4, 12),
    )

    applied = apply_contribution(
        data,
        _amazon(
            "msg:s1#0",
            ORDER_3,
            _nov(4, 0, 40),
            _eta(6),
            shipment_id="DkSHIP0003",
            items=[MUG],
            owner=owner,
        ),
        _nov(4, 12),
    )

    assert (applied.parcel_id == mug) is merged
    if merged:
        assert applied.auto_merged == REASON_SAME_ORDER
        return
    assert applied.created
    assert data.engine["held_guesses"] == [
        [["msg:s2#0"], ["msg:s1#0"], REASON_SAME_ORDER]
    ]
    assert _offered(data, _nov(4, 13)) == [
        (str(applied.parcel_id), (mug,), REASON_SAME_ORDER)
    ]
    assert data.parcels[mug].state.amazon_shipment_ids == ()


@SHARING
def test_carrier_mail_of_the_order_keeps_a_private_parcel_apart(
    owner: str, merged: bool
) -> None:
    """A carrier's e-mail naming the order isn't put in someone's private parcel."""
    data = ParcelsData()
    shipped = _apply(
        data,
        _amazon(
            "msg:a1#0",
            ORDER_1,
            _nov(3, 9),
            _eta(5),
            shipment_id="DkSHIP0001",
            private=True,
        ),
    )
    carrier = contribution(
        "msg:c1#0",
        kind=MailKind.IN_TRANSIT,
        time=_nov(4, 9),
        carrier="ctt_expresso",
        number=CTT_1,
        merchant="Amazon",
        orders=[ORDER_1],
        label="cttexpresso.pt",
        owner=owner,
    )

    applied = apply_contribution(data, carrier, _nov(4, 9))

    assert (applied.parcel_id == shipped) is merged
    if merged:
        assert applied.auto_merged == REASON_SAME_ORDER
        return
    assert data.engine["held_guesses"] == [
        [["msg:a1#0"], ["msg:c1#0"], REASON_SAME_ORDER]
    ]
    reconcile(data, _nov(4, 10))
    assert len(data.parcels) == 2
    assert data.parcels[shipped].state.tracking_number is None


@PRIVATE_OWNERS
def test_order_merge_keeps_a_private_parcel_apart(owner: str) -> None:
    """Two parcels of an order, one private, are never merged by a guess,
    also when its owner may share: its owners are asked (#38 round 1)."""
    data = ParcelsData()
    delivered = _apply(
        data,
        _amazon(
            "msg:d1#0",
            ORDER_1,
            _nov(5, 15),
            None,
            kind=MailKind.DELIVERED,
            private=True,
        ),
        _nov(5, 16),
    )
    shipped = _apply(
        data,
        _amazon(
            "msg:s1#0",
            ORDER_1,
            _nov(3, 9),
            _eta(5),
            shipment_id="DkSHIP0001",
            items=[POT],
            owner=owner,
        ),
        _nov(5, 16),
    )
    assert shipped != delivered

    result = reconcile(data, _nov(5, 16))

    assert not result.removed
    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (shipped, (delivered,), REASON_SAME_ORDER)
    ]
    assert data.parcels[shipped].state.status is not ParcelStatus.DELIVERED


@PRIVATE_OWNERS
def test_carrier_delivery_of_the_day_keeps_a_private_parcel_apart(owner: str) -> None:
    """No order is joined to a private delivery of its day by a guess, its
    owner's or someone else's: its owners are asked (#38 round 1)."""
    data = ParcelsData()
    sync = _nov(4, 13)
    ctt = _apply(
        data,
        _private(_ctt("msg:c1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _nov(4, 9, 15))),
        sync,
    )
    assert (
        _apply(
            data,
            _private(_ctt("msg:c2#0", CTT_1, MailKind.DELIVERED, _nov(4, 10, 40))),
            sync,
        )
        == ctt
    )
    amazon = _apply(
        data, _amazon("msg:a1#0", ORDER_1, _nov(4, 2, 5), _eta(4), owner=owner), sync
    )
    assert amazon != ctt

    result = reconcile(data, sync)

    assert not result.removed
    assert [
        (s.parcel_id, s.candidates, s.day, s.reason) for s in result.suggestions
    ] == [(ctt, (amazon,), date(2026, 11, 4), REASON_SAME_MERCHANT_DAY)]


@PRIVATE_OWNERS
def test_shop_shipment_absorbs_no_private_order_of_someone_else(owner: str) -> None:
    """A shop's tracked shipment absorbs no private order, its owner's or
    someone else's: its owners are asked (#38 round 1)."""
    data = ParcelsData()
    order = _apply(data, _private(_shop_order("msg:o1#0", _nov(3, 20, 30))))
    shipment = _apply(data, _of(owner, _shop_gls("msg:g1#0", GLS[0], _nov(4, 17, 40))))
    assert shipment != order

    result = reconcile(data, _nov(4, 19))

    assert not result.removed
    assert [
        (s.parcel_id, s.candidates, s.day, s.reason) for s in result.suggestions
    ] == [(shipment, (order,), None, REASON_SAME_MERCHANT_DOMAIN)]


@PRIVATE_OWNERS
def test_paack_stem_left_to_a_private_package_is_suggested(owner: str) -> None:
    """The stem never joins the one package left when it's private: only
    suggested, also to its owner (#38 round 1)."""
    data = ParcelsData()
    one = _apply(
        data, _private(_paack("msg:p1#0", _nov(3, 8), number=f"{PAACK_STEM}_1"))
    )
    _apply(data, _paack("msg:p2#0", _nov(3, 9), number=f"{PAACK_STEM}_2"))
    stem = _apply(
        data,
        _of(
            owner,
            _paack(
                "msg:p3#0",
                _nov(3, 10),
                reference=PAACK_STEM,
                kind=MailKind.OUT_FOR_DELIVERY,
            ),
        ),
    )
    remove_message(data, "p2", _nov(3, 13))

    result = reconcile(data, _nov(3, 13))

    assert not result.removed
    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (one, (stem,), REASON_SAME_REFERENCE)
    ]


@PRIVATE_OWNERS
def test_amazon_tracking_carries_no_private_shipment_of_someone_else(
    owner: str,
) -> None:
    """A carrier's package takes no private shipment by itself, its owner's
    or someone else's: it would turn private (#38 round 1)."""
    data = ParcelsData()
    one, two, first, second = _two_paack_boxes(data)
    _make_private(data, first, owner)

    result = reconcile(data, _jun(10, 22))

    assert result.removed == {second}
    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (one, (first,), REASON_AMAZON_TRACKING)
    ]
    assert data.parcels[one].state.amazon_shipment_ids == ()
    assert data.parcels[two].state.amazon_shipment_ids == (SHIPMENT_2,)


@pytest.mark.parametrize("private_at", [0, 1, 2], ids=["first", "middle", "last"])
def test_a_private_order_never_makes_a_shared_box_private(private_at: int) -> None:
    """Of the orders a box carries, a private one (a gift) never joins it by
    itself: the box stays everyone's, its other orders join as usual, and
    only the gift's owner is asked about it (#38 round 1)."""
    data = ParcelsData()
    shipments = [
        _shipment(
            data,
            index,
            order,
            shipment,
            _jun(8, 9 + index),
            *_via_hub(),
        )
        for index, (order, shipment) in enumerate(
            ((ORDER_1, SHIPMENT_1), (ORDER_2, SHIPMENT_2), (ORDER_3, SHIPMENT_3))
        )
    ]
    for pid in shipments:
        for origin in data.parcels[pid].origins.values():
            origin.owners = ("person.one",)
    gift = shipments[private_at]
    _make_private(data, gift, "person.one")
    box = _ups_box(data, 1, UPS_2, *_ups_scans(place="Herne-Norte"))
    for origin in data.parcels[box].origins.values():
        origin.owners = ("person.one", "person.two")

    result = reconcile(data, _jun(9, 12))

    assert not data.parcels[box].private
    assert result.removed == set(shipments) - {gift}
    assert set(data.parcels[box].state.amazon_shipment_ids) == (
        {SHIPMENT_1, SHIPMENT_2, SHIPMENT_3}
        - {(SHIPMENT_1, SHIPMENT_2, SHIPMENT_3)[private_at]}
    )
    assert gift in data.parcels
    assert [(s.parcel_id, s.candidates, s.reason) for s in result.suggestions] == [
        (box, (gift,), REASON_AMAZON_TRACKING)
    ]


# --- A shop's relay of its carrier's news ----------------------------------------
# Some shops tell their carrier's news again in their own e-mails, hours after
# the carrier and without its number. The carrier's e-mails name only the
# shop's agent, who sent the package.

RELAY_SHOP = "Moda Exemplo"
RELAY_AGENT = "Envios Exemplo"
RELAY_ORDER = "ME1234567"
RELAY_1 = "DS314159268PT"
RELAY_2 = "DS271828189PT"
UPS_1 = "1Z999AA10123456784"
OFD = ParcelStatus.OUT_FOR_DELIVERY
DONE = ParcelStatus.DELIVERED


def _relayed(key: int, kind: MailKind, when: datetime, **fields: Any) -> Contribution:
    """The shop's own e-mail telling its carrier's news, read by the AI."""
    fields.setdefault("carrier", "ctt")
    fields.setdefault("orders", [RELAY_ORDER])
    return contribution(
        f"msg:s{key}#0",
        kind=kind,
        time=when,
        merchant=RELAY_SHOP,
        label="modaexemplo.example",
        source=Source.AI,
        **fields,
    )


def _agent(
    key: int, kind: MailKind, when: datetime, number: str = RELAY_1, **fields: Any
) -> Contribution:
    """The carrier's e-mail about the package, naming who sent it."""
    fields.setdefault("merchant", RELAY_AGENT)
    return contribution(
        f"msg:c{key}#0",
        kind=kind,
        time=when,
        carrier="ctt_expresso",
        number=number,
        label="cttexpress.com",
        **fields,
    )


def _tracked(number: str, *news: tuple[datetime, ParcelStatus]) -> Contribution:
    """17TRACK's news of a package, which names no order and no shop."""
    return Contribution(
        origin=Origin(
            id=f"17t:{number}",
            source=Source.SEVENTEENTRACK,
            time=min(time for time, _status in news),
            label="17TRACK",
            carrier="ctt_expresso",
            tracking_number=number,
        ),
        events=[
            ParcelEvent(time=time, source=Source.SEVENTEENTRACK, status=status)
            for time, status in news
        ],
    )


def _relay_case_1() -> list[Contribution]:
    """The van left at 09:30 and delivered at 12:20; the shop told both
    1 h 45 and 1 h 50 on."""
    return [
        _relayed(1, MailKind.SHIPPED, _nov(11, 9)),
        _agent(1, MailKind.IN_TRANSIT, _nov(12, 18)),
        _agent(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 9, 30)),
        _relayed(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 11, 15)),
        _agent(3, MailKind.DELIVERED, _nov(13, 12, 20)),
        _relayed(3, MailKind.DELIVERED, _nov(13, 14, 10)),
    ]


def _relay_case_2(told: datetime | None = None) -> list[Contribution]:
    """The carrier delivered at 11:40; the shop told only that, at ``told``
    (14:50 by default)."""
    return [
        _relayed(1, MailKind.SHIPPED, _nov(15, 9)),
        _agent(1, MailKind.OUT_FOR_DELIVERY, _nov(18, 9, 10)),
        _agent(2, MailKind.DELIVERED, _nov(18, 11, 40)),
        _relayed(2, MailKind.DELIVERED, told or _nov(18, 14, 50)),
    ]


def _read_all(
    data: ParcelsData, mails: Iterable[Contribution], now: datetime
) -> Reconciled:
    """Read e-mails one by one, reconciling after each; return the last pass."""
    result = Reconciled()
    for mail in mails:
        apply_contribution(data, mail, now)
        result = reconcile(data, now)
    return result


def _read_at_once(
    data: ParcelsData, mails: Iterable[Contribution], now: datetime
) -> Reconciled:
    """Read e-mails and reconcile once, as the first start after an update."""
    for mail in mails:
        apply_contribution(data, mail, now)
    return reconcile(data, now)


def _by_time(mails: Iterable[Contribution]) -> list[Contribution]:
    return sorted(mails, key=lambda mail: mail.origin.time)


Reader = Callable[[ParcelsData, Iterable[Contribution], datetime], Reconciled]
READERS = pytest.mark.parametrize(
    "read", [_read_all, _read_at_once], ids=["one-by-one", "at-once"]
)


def _relay_offers(result: Reconciled) -> list[tuple[str, tuple[str, ...], str]]:
    return sorted((s.parcel_id, s.candidates, s.reason) for s in result.suggestions)


TIE_NUMBER = "DS100000003PT"


def _seed_tie(
    data: ParcelsData,
    *,
    merchant: str = RELAY_SHOP,
    label: str = "modaexemplo.example",
    agent: str = RELAY_AGENT,
    key: int = 9,
    number: str = TIE_NUMBER,
) -> str:
    """Add an earlier package the agent sent for the shop, and return its id.

    The shop's e-mail gave the package's number, which joined it to the
    carrier's e-mail naming the agent: the agent sends the shop's parcels.
    """
    mails = [
        contribution(
            f"msg:t{key}#0",
            time=_nov(2, 9),
            carrier="ctt_expresso",
            number=number,
            merchant=merchant,
            orders=[f"ME000000{key}"],
            label=label,
        ),
        _agent(key, MailKind.DELIVERED, _nov(4, 12), number, merchant=agent),
    ]
    _read_all(data, mails, _nov(4, 13))
    tie = _holder(data, f"msg:t{key}#0")
    assert tie.origins.keys() == {f"msg:t{key}#0", f"msg:c{key}#0"}
    return tie.id


def _besides(data: ParcelsData, tie: str) -> list[Parcel]:
    """Return the parcels other than the one :func:`_seed_tie` added."""
    return [parcel for parcel in data.parcels.values() if parcel.id != tie]


@pytest.mark.parametrize(
    "order",
    [
        pytest.param((0, 1, 2, 3, 4, 5), id="as-sent"),
        pytest.param((5, 4, 3, 2, 1, 0), id="newest-first"),
        pytest.param((0, 3, 5, 1, 2, 4), id="shop-first"),
        pytest.param((1, 2, 4, 0, 3, 5), id="carrier-first"),
    ],
)
def test_relay_joins_the_shop_parcel_to_the_carrier_package(
    order: tuple[int, ...],
) -> None:
    """The shop told the van leaving and the delivery as long after the
    carrier, whose agent sent the shop's parcels before."""
    data = ParcelsData()
    tie = _seed_tie(data)
    mails = _relay_case_1()

    result = _read_all(data, [mails[i] for i in order], _nov(13, 15))

    assert not result.suggestions
    [parcel] = _besides(data, tie)
    assert set(parcel.origins) == {
        f"msg:{key}#0" for key in ("s1", "s2", "s3", "c1", "c2", "c3")
    }
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_RELAY
    state = parcel.state
    assert state.status is ParcelStatus.DELIVERED
    assert (state.merchant, state.carrier, state.tracking_number) == (
        RELAY_SHOP,
        "ctt_expresso",
        RELAY_1,
    )
    assert state.delivered_at == _nov(13, 12, 20)
    assert data.engine[RELAY_LINKS_KEY] == {"made": 1, "suggested": 0}


def test_relay_is_suggested_until_the_shop_tells_the_delivery() -> None:
    """Read as they come: one relayed status is a suggestion, two the join."""
    data = ParcelsData()
    tie = _seed_tie(data)

    offered = []
    for mail in _relay_case_1():
        apply_contribution(data, mail, mail.origin.time)
        offered.append(_relay_offers(reconcile(data, mail.origin.time)))

    package = _holder(data, "msg:c1#0").id
    assert [len(offers) for offers in offered] == [0, 0, 0, 1, 1, 0]
    assert offered[3] == [(package, (offered[3][0][1][0],), REASON_RELAY)]
    assert set(data.parcels) == {package, tie}
    assert data.engine[RELAY_LINKS_KEY] == {"made": 1, "suggested": 0}


def test_relay_undone_stays_apart() -> None:
    """Undo splits the shop's e-mails off, and nothing joins them again."""
    data = ParcelsData()
    tie = _seed_tie(data)
    _read_all(data, _relay_case_1(), _nov(13, 15))
    [parcel] = _besides(data, tie)

    split = undo_auto_merge(data, parcel.id, _nov(13, 16))

    assert split is not None
    assert set(split.origins) == {"msg:s1#0", "msg:s2#0", "msg:s3#0"}
    assert split.state.merchant == RELAY_SHOP
    assert parcel.state.merchant == RELAY_AGENT
    result = reconcile(data, _nov(13, 17))
    assert not result.removed
    assert not result.suggestions
    assert set(data.parcels) == {parcel.id, split.id, tie}
    assert data.engine[RELAY_LINKS_KEY] == {"made": 1, "suggested": 0}


@pytest.mark.parametrize("newest_first", [False, True], ids=["as-sent", "newest-first"])
def test_relay_of_the_delivery_alone_is_suggested(newest_first: bool) -> None:
    """The shop told only the delivery, 3 h 10 after the carrier: a suggestion."""
    data = ParcelsData()
    mails = _relay_case_2()
    if newest_first:
        mails.reverse()

    result = _read_all(data, mails, _nov(18, 17))

    package, shop = _holder(data, "msg:c1#0").id, _holder(data, "msg:s1#0").id
    assert package != shop
    assert not result.removed
    assert [
        (s.parcel_id, s.candidates, s.day, s.reason) for s in result.suggestions
    ] == [(package, (shop,), date(2026, 11, 18), REASON_RELAY)]
    assert data.engine[RELAY_LINKS_KEY] == {"made": 0, "suggested": 1}


@pytest.mark.parametrize(
    ("told", "offered"),
    [
        pytest.param(_nov(18, 11, 35), False, id="before-the-carrier"),
        pytest.param(_nov(18, 11, 40), True, id="with-the-carrier"),
        pytest.param(_nov(18, 15, 40), True, id="4-h-later"),
        pytest.param(_nov(18, 15, 41), False, id="over-4-h-later"),
        pytest.param(_nov(19, 10), False, id="the-next-day"),
    ],
)
def test_relay_follows_the_carrier_by_up_to_four_hours(
    told: datetime, offered: bool
) -> None:
    """The shop tells the carrier's news the same day, up to 4 h later."""
    data = ParcelsData()

    result = _read_all(data, _relay_case_2(told), _nov(19, 12))

    assert not result.removed
    assert bool(result.suggestions) is offered
    assert data.engine[RELAY_LINKS_KEY] == {"made": 0, "suggested": int(offered)}


@pytest.mark.parametrize(
    ("van", "outcome"),
    [
        pytest.param(_nov(13, 11), "merged", id="20-min-sooner"),
        pytest.param(_nov(13, 10, 59), "suggested", id="21-min-sooner"),
        pytest.param(_nov(13, 11, 40), "merged", id="20-min-later"),
        pytest.param(_nov(13, 11, 41), "suggested", id="21-min-later"),
        pytest.param(_nov(13, 9), "apart", id="before-the-van"),
    ],
)
def test_relay_joins_only_when_both_lags_agree(van: datetime, outcome: str) -> None:
    """The van leaving and the delivery follow the carrier's within 20 min.

    A shop telling of a van that left before the carrier's tells of another
    package, whatever it says of the delivery.
    """
    data = ParcelsData()
    _seed_tie(data)
    mails = _relay_case_1()
    mails[3] = _relayed(2, MailKind.OUT_FOR_DELIVERY, van)

    result = _read_all(data, mails, _nov(13, 15))

    package, shop = _holder(data, "msg:c1#0").id, _holder(data, "msg:s1#0").id
    assert (package == shop) is (outcome == "merged")
    if outcome == "suggested":
        assert _relay_offers(result) == [(package, (shop,), REASON_RELAY)]
    elif outcome == "apart":
        assert not result.suggestions


def test_relay_needs_the_same_day() -> None:
    """A shop's news after midnight isn't the carrier's of the day before."""
    data = ParcelsData()
    mails = [
        _relayed(1, MailKind.SHIPPED, _nov(11, 9)),
        _agent(1, MailKind.IN_TRANSIT, _nov(12, 18)),
        _agent(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 19, 30)),
        _relayed(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 21, 15)),
        _agent(3, MailKind.DELIVERED, _nov(13, 22, 20)),
        _relayed(3, MailKind.DELIVERED, _nov(14, 0, 10)),
    ]

    result = _read_all(data, mails, _nov(14, 9))

    assert not result.suggestions
    assert len(data.parcels) == 2


@pytest.mark.parametrize(
    "tracked",
    [
        pytest.param(_nov(13, 8, 50), id="sooner"),
        pytest.param(_nov(13, 10), id="later"),
    ],
)
def test_relay_counts_each_time_the_carrier_told_it(tracked: datetime) -> None:
    """17TRACK may tell of the van at another time than the carrier's e-mail."""
    data = ParcelsData()
    tie = _seed_tie(data)
    mails = _relay_case_1()
    van = _tracked(RELAY_1, (tracked, OFD))

    result = _read_all(data, [*mails[:3], van, *mails[3:]], _nov(13, 15))

    assert not result.suggestions
    [parcel] = _besides(data, tie)
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_RELAY


def test_relay_needs_news_told_at_a_time() -> None:
    """News placed without a time of its own tells no lag: one is left."""
    data = ParcelsData()
    mails = _relay_case_1()
    mails[5] = _relayed(3, MailKind.DELIVERED, _nov(13, 14, 10), undated=True)

    result = _read_all(data, mails, _nov(13, 15))

    package, shop = _holder(data, "msg:c1#0").id, _holder(data, "msg:s1#0").id
    assert package != shop
    assert _relay_offers(result) == [(package, (shop,), REASON_RELAY)]


def test_relay_leaves_other_carriers_and_shops_alone() -> None:
    """A GLS shop parcel, a UPS package and Amazon's two CTT packages that day."""
    data = ParcelsData()

    def market(key: int, kind: MailKind, when: datetime) -> Contribution:
        return contribution(
            f"msg:m{key}#0",
            kind=kind,
            time=when,
            carrier="gls",
            merchant="Mercado Exemplo",
            orders=["MX-1001"],
            label="mercadoexemplo.example",
        )

    def ups(key: int, kind: MailKind, when: datetime) -> Contribution:
        return contribution(
            f"msg:u{key}#0",
            kind=kind,
            time=when,
            carrier="ups",
            number=UPS_1,
            label="ups.com",
        )

    mails = [
        market(1, MailKind.SHIPPED, _nov(17, 9)),
        market(2, MailKind.OUT_FOR_DELIVERY, _nov(19, 9, 35)),
        market(3, MailKind.DELIVERED, _nov(19, 11, 5)),
        ups(1, MailKind.OUT_FOR_DELIVERY, _nov(19, 9, 30)),
        ups(2, MailKind.DELIVERED, _nov(19, 11)),
        _ctt("msg:a1#0", CTT_1, MailKind.OUT_FOR_DELIVERY, _nov(19, 8)),
        _ctt("msg:a2#0", CTT_1, MailKind.DELIVERED, _nov(19, 10, 30)),
        _ctt("msg:a3#0", CTT_2, MailKind.OUT_FOR_DELIVERY, _nov(19, 8, 30)),
        _ctt("msg:a4#0", CTT_2, MailKind.DELIVERED, _nov(19, 10, 45)),
    ]

    result = _read_all(data, mails, _nov(19, 12))

    assert not result.removed
    assert not result.suggestions
    assert len(data.parcels) == 4
    assert data.engine[RELAY_LINKS_KEY] == {"made": 0, "suggested": 0}


@READERS
def test_relay_with_two_packages_that_day_is_only_suggested(read: Reader) -> None:
    """Either of the owner's two CTT packages could be what the shop told of."""
    data = ParcelsData()
    _seed_tie(data)
    mails = _by_time(
        [
            *_relay_case_1(),
            _agent(4, MailKind.OUT_FOR_DELIVERY, _nov(13, 10, 30), RELAY_2),
            _agent(5, MailKind.DELIVERED, _nov(13, 13, 10), RELAY_2),
        ]
    )

    result = read(data, mails, _nov(13, 15))

    one, two, shop = (
        _holder(data, origin_id).id
        for origin_id in ("msg:c1#0", "msg:c4#0", "msg:s1#0")
    )
    assert len({one, two, shop}) == 3
    assert not result.removed
    assert _relay_offers(result) == sorted(
        [(one, (shop,), REASON_RELAY), (two, (shop,), REASON_RELAY)]
    )
    assert data.engine[RELAY_LINKS_KEY] == {"made": 0, "suggested": 2}


@READERS
def test_relay_of_two_orders_that_day_is_only_suggested(read: Reader) -> None:
    """The package could be either of two orders the shop told of that day."""
    data = ParcelsData()
    _seed_tie(data)
    other = ["ME7654321"]
    mails = _by_time(
        [
            *_relay_case_1(),
            _relayed(4, MailKind.SHIPPED, _nov(11, 10), orders=other),
            _relayed(5, MailKind.OUT_FOR_DELIVERY, _nov(13, 11, 20), orders=other),
            _relayed(6, MailKind.DELIVERED, _nov(13, 14, 15), orders=other),
        ]
    )

    result = read(data, mails, _nov(13, 16))

    package, one, two = (
        _holder(data, origin_id).id
        for origin_id in ("msg:c1#0", "msg:s1#0", "msg:s4#0")
    )
    assert len({package, one, two}) == 3
    assert not result.removed
    assert _relay_offers(result) == [(package, (one, two), REASON_RELAY)]
    assert data.engine[RELAY_LINKS_KEY] == {"made": 0, "suggested": 1}


def test_relay_isnt_contested_by_a_package_whose_times_dont_fit() -> None:
    """Another of the owner's CTT packages that day whose van left, and
    which was delivered, after the shop told of them can't be what the
    shop told of: the shop's parcel still joins its package."""
    data = ParcelsData()
    _seed_tie(data)
    mails = _by_time(
        [
            *_relay_case_1(),
            _agent(4, MailKind.OUT_FOR_DELIVERY, _nov(13, 13), RELAY_2),
            _agent(5, MailKind.DELIVERED, _nov(13, 16), RELAY_2),
        ]
    )

    result = _read_all(data, mails, _nov(13, 17))

    one, two, shop = (
        _holder(data, origin_id).id
        for origin_id in ("msg:c1#0", "msg:c4#0", "msg:s1#0")
    )
    assert one == shop != two
    assert not result.suggestions
    assert data.engine[RELAY_LINKS_KEY] == {"made": 1, "suggested": 0}


def test_relay_isnt_contested_by_an_order_whose_times_dont_fit() -> None:
    """Another order the shop told of that day, before the carrier told of
    the package, isn't the package's: the shop's parcel still joins it."""
    data = ParcelsData()
    _seed_tie(data)
    other = ["ME7654321"]
    mails = _by_time(
        [
            *_relay_case_1(),
            _relayed(4, MailKind.SHIPPED, _nov(11, 10), orders=other),
            _relayed(5, MailKind.OUT_FOR_DELIVERY, _nov(13, 8), orders=other),
            _relayed(6, MailKind.DELIVERED, _nov(13, 9), orders=other),
        ]
    )

    result = _read_all(data, mails, _nov(13, 17))

    package, one, two = (
        _holder(data, origin_id).id
        for origin_id in ("msg:c1#0", "msg:s1#0", "msg:s4#0")
    )
    assert package == one != two
    assert not result.suggestions
    assert data.engine[RELAY_LINKS_KEY] == {"made": 1, "suggested": 0}


@PRIVATE_OWNERS
def test_relay_into_a_private_parcel_needs_its_owner(owner: str) -> None:
    """A private shop parcel never joins a package that isn't private by
    itself: its owner is asked (#38 round 1). Nobody else's is even
    suggested: it would show the private parcel to someone it isn't about.
    """
    data = ParcelsData()
    tie = _seed_tie(data)
    mails = [
        _private(mail) if mail.origin.id.startswith("msg:s") else _of(owner, mail)
        for mail in _relay_case_1()
    ]

    result = _read_all(data, mails, _nov(13, 15))

    assert not result.removed
    assert [s.reason for s in result.suggestions] == (
        [REASON_RELAY] if owner == "person.one" else []
    )
    assert len(_besides(data, tie)) == 2


def test_relay_suggests_no_private_package_to_someone_else() -> None:
    """Someone's private package isn't offered for another person's shop parcel."""
    data = ParcelsData()
    mails = [
        _private(_of("person.two", mail))
        if mail.origin.id.startswith("msg:c")
        else mail
        for mail in _relay_case_2()
    ]

    result = _read_all(data, mails, _nov(18, 17))

    assert not result.suggestions
    assert len(data.parcels) == 2
    assert data.engine.get(RELAY_LINKS_KEY) in (None, {"made": 0, "suggested": 0})


def test_relay_needs_the_same_people() -> None:
    """Someone else's package isn't what a shop told another person of."""
    data = ParcelsData()
    mails = [
        _of("person.two", mail) if mail.origin.id.startswith("msg:c") else mail
        for mail in _relay_case_1()
    ]

    result = _read_all(data, mails, _nov(13, 15))

    assert not result.removed
    assert not result.suggestions
    assert len(data.parcels) == 2


def test_relay_joins_the_package_17track_and_the_parcel_app_follow() -> None:
    """The Parcel app's person follows the package too; the e-mails say whose."""
    data = ParcelsData()
    tie = _seed_tie(data)
    mails = _relay_case_1()
    tracked = _tracked(RELAY_1, (_nov(13, 9, 24), OFD), (_nov(13, 12, 15), DONE))
    app = _parcel_app(
        "p1",
        "msg:c1#0",
        (
            _scan(_nov(13, 9, 24), OFD, "Em distribuição"),
            _scan(_nov(13, 12, 15), DONE, "Entregue"),
        ),
        carrier="ctt_expresso",
        tracking_number=RELAY_1,
        owners=("person.two",),
    )

    result = _read_all(data, [*mails[:3], tracked, app, *mails[3:]], _nov(13, 15))

    assert not result.suggestions
    [parcel] = _besides(data, tie)
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_RELAY
    assert parcel.state.merchant == RELAY_SHOP
    assert parcel.state.delivered_at == _nov(13, 12, 15)


def test_relay_to_a_package_nobody_owns_is_suggested() -> None:
    """17TRACK alone doesn't say whose a package is."""
    data = ParcelsData()
    shop_mails = [m for m in _relay_case_1() if m.origin.id.startswith("msg:s")]
    tracked = _tracked(RELAY_1, (_nov(13, 9, 30), OFD), (_nov(13, 12, 20), DONE))

    result = _read_all(data, [tracked, *shop_mails], _nov(13, 15))

    package, shop = _holder(data, "17t:" + RELAY_1).id, _holder(data, "msg:s1#0").id
    assert not result.removed
    assert _relay_offers(result) == [(package, (shop,), REASON_RELAY)]


@pytest.mark.parametrize(
    "merchant",
    [pytest.param("Amazon.es", id="known"), pytest.param("Loja Exemplo", id="mailing")],
)
def test_relay_needs_a_package_naming_no_shop(merchant: str) -> None:
    """A package of a shop Parcels knows, or one whose own e-mails it reads.

    The shop whose e-mails it reads may have sent it: Parcels asks about its
    open order (#54)."""
    data = ParcelsData()
    shop = contribution(
        "msg:l1#0",
        time=_nov(5, 9),
        merchant="Loja Exemplo",
        orders=["LX-55"],
        label="lojaexemplo.example",
    )
    mails = [
        replace(mail, origin=replace(mail.origin, merchant=merchant))
        if mail.origin.id.startswith("msg:c")
        else mail
        for mail in _relay_case_1()
    ]

    result = _read_all(data, [shop, *mails], _nov(13, 15))

    assert len(data.parcels) == 3
    asked = (
        [(_holder(data, "msg:c1#0").id, (_holder(data, "msg:l1#0").id,))]
        if merchant == "Loja Exemplo"
        else []
    )
    assert [
        (s.parcel_id, s.candidates)
        for s in result.suggestions
        if s.reason == REASON_SAME_MERCHANT
    ] == asked
    assert not [s for s in result.suggestions if s.reason != REASON_SAME_MERCHANT]


def test_relay_needs_the_shops_own_e_mails() -> None:
    """E-mails from free mail don't speak for one shop."""
    data = ParcelsData()
    mails = [
        replace(mail, origin=replace(mail.origin, label="gmail.com"))
        if mail.origin.id.startswith("msg:s")
        else mail
        for mail in _relay_case_1()
    ]

    result = _read_all(data, mails, _nov(13, 15))

    assert not result.suggestions
    assert len(data.parcels) == 2


def test_relay_needs_no_other_order() -> None:
    """A package whose e-mails name another order isn't the shop's."""
    data = ParcelsData()
    mails = [
        replace(mail, origin=replace(mail.origin, order_numbers=("ME7654321",)))
        if mail.origin.id.startswith("msg:c")
        else mail
        for mail in _relay_case_1()
    ]

    result = _read_all(data, mails, _nov(13, 15))

    assert not result.suggestions
    assert len(data.parcels) == 2


def test_relay_into_a_guess_is_only_suggested() -> None:
    """A package an earlier guess made gets a suggestion: one Undo, one guess."""
    data = ParcelsData()
    mails = _relay_case_1()
    _read_all(data, mails[:3], _nov(13, 11))
    package = _holder(data, "msg:c1#0")
    package.auto_merged = AutoMerge(
        origin="msg:c2#0", at=_nov(13, 11), reason=REASON_SAME_MERCHANT_ETA
    )

    result = _read_all(data, mails[3:], _nov(13, 15))

    shop = _holder(data, "msg:s1#0").id
    assert shop != package.id
    assert _relay_offers(result) == [(package.id, (shop,), REASON_RELAY)]


def test_relay_keeps_a_private_parcel_from_the_parcel_app_person() -> None:
    """The Parcel app's person would see the private parcel: a suggestion."""
    data = ParcelsData()
    mails = [
        _private(mail) if mail.origin.id.startswith("msg:s") else mail
        for mail in _relay_case_1()
    ]
    app = _parcel_app(
        "p1",
        "msg:c1#0",
        (_scan(_nov(13, 9, 30), OFD, "Em distribuição"),),
        carrier="ctt_expresso",
        tracking_number=RELAY_1,
        owners=("person.two",),
    )

    result = _read_all(data, [*mails[:3], app, *mails[3:]], _nov(13, 15))

    package, shop = _holder(data, "msg:c1#0").id, _holder(data, "msg:s1#0").id
    assert package != shop
    assert _relay_offers(result) == [(package, (shop,), REASON_RELAY)]


@pytest.mark.parametrize(
    "put_away", ["msg:c1#0", "msg:s1#0"], ids=["the-package", "the-shops"]
)
def test_relay_suggests_nothing_put_away(put_away: str) -> None:
    """Once either parcel is put away, neither is suggested."""
    data = ParcelsData()
    assert _relay_offers(_read_all(data, _relay_case_2(), _nov(18, 17)))
    _holder(data, put_away).archived = _nov(18, 17)

    result = reconcile(data, _nov(18, 17))

    assert not result.suggestions
    assert len(data.parcels) == 2


@READERS
def test_relay_reads_the_shops_first_news_of_each(read: Reader) -> None:
    """A shop telling of the delivery again the next morning relays it once."""
    data = ParcelsData()
    tie = _seed_tie(data)
    again = _relayed(4, MailKind.DELIVERED, _nov(14, 9))

    result = read(data, [*_relay_case_1(), again], _nov(14, 10))

    assert not result.suggestions
    [parcel] = _besides(data, tie)
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_RELAY


def test_relay_leaves_a_package_naming_the_shops_seller_to_the_shop() -> None:
    """The carrier may name the seller of a marketplace's order.

    Then the shop's rule joins them as the carrier's first e-mail comes, and
    the relay adds no suggestion (#54).
    """
    data = ParcelsData()
    seller = "Loja Exemplo"
    mails = [
        _relayed(1, MailKind.SHIPPED, _nov(11, 9), seller=seller),
        _agent(1, MailKind.IN_TRANSIT, _nov(12, 18), merchant=seller),
        _agent(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 9, 30), merchant=seller),
        _relayed(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 11, 15), seller=seller),
    ]

    result = _read_all(data, mails, _nov(13, 12, 30))

    assert not result.suggestions
    [parcel] = data.parcels.values()
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT


def test_relay_leaves_a_pair_another_rule_suggested() -> None:
    """A pair another rule suggested isn't joined, nor suggested again."""
    data = ParcelsData()
    for mail in _relay_case_1():
        apply_contribution(data, mail, _nov(13, 15))
    package, shop = _holder(data, "msg:c1#0"), _holder(data, "msg:s1#0")
    earlier = MergeSuggestion(
        id="m-earlier",
        parcel_id=package.id,
        candidates=(shop.id,),
        merchant=None,
        day=date(2026, 11, 13),
        reason=REASON_SAME_MERCHANT_DAY,
    )
    result = Reconciled(suggestions=[earlier])

    _pair_by_relay(
        data, list(data.parcels.values()), lambda _a, _b: False, _nov(13, 15), result
    )

    assert set(data.parcels) == {package.id, shop.id}
    assert result.suggestions == [earlier]


def test_relay_shows_the_agent_as_who_sent_it() -> None:
    """After the join, the shop is the merchant; the agent sent the package."""
    data = ParcelsData()
    tie = _seed_tie(data)
    _read_all(data, _relay_case_1(), _nov(13, 15))
    [parcel] = _besides(data, tie)
    engine: Any = SimpleNamespace(data=data, workdays=WEEKDAYS, translator=None)

    shown = details(engine, parcel, SYSTEM_VIEWER)

    assert shown["parcel"]["merchant"] == RELAY_SHOP
    assert {row["id"]: row["sent_by"] for row in shown["origins"]} == {
        "msg:s1#0": None,
        "msg:s2#0": None,
        "msg:s3#0": None,
        "msg:c1#0": RELAY_AGENT,
        "msg:c2#0": RELAY_AGENT,
        "msg:c3#0": RELAY_AGENT,
    }


# --- The relay's ties: who sent the shop's parcels before ----------------------
# The carrier's e-mails name its client, the shop or the shop's agent, alike.
# So a package naming no shop Parcels knows may be any shop's: the relay joins
# it only when the user joined that name's packages with the shop's parcels
# before, and suggests it otherwise. A name tied to another shop sends none of
# this shop's parcels.

RELAY_3 = "DS161803397PT"
STRAY_1 = "DS141421354PT"
CASA_NUMBER = "DS173205087PT"


def _relay_case_3() -> list[Contribution]:
    """Relay case 1 a week later, for another order: the carrier at 09:30 and
    12:20, the shop 1 h 45 and 1 h 50 on."""
    order = {"orders": ["ME7654321"]}
    return [
        _relayed(4, MailKind.SHIPPED, _nov(18, 9), **order),
        _agent(4, MailKind.OUT_FOR_DELIVERY, _nov(20, 9, 30), RELAY_3),
        _relayed(5, MailKind.OUT_FOR_DELIVERY, _nov(20, 11, 15), **order),
        _agent(5, MailKind.DELIVERED, _nov(20, 12, 20), RELAY_3),
        _relayed(6, MailKind.DELIVERED, _nov(20, 14, 10), **order),
    ]


def _sent_by(sender: str, mails: Iterable[Contribution]) -> list[Contribution]:
    """Return the e-mails with the carrier's naming ``sender`` as its client."""
    return [
        replace(mail, origin=replace(mail.origin, merchant=sender))
        if mail.origin.id.startswith("msg:c")
        else mail
        for mail in mails
    ]


@pytest.mark.parametrize(
    "sender", [RELAY_AGENT, "Desporto Exemplo"], ids=["an-agent", "a-shop"]
)
def test_relay_of_a_package_not_tied_to_the_shop_is_only_suggested(
    sender: str,
) -> None:
    """A package whose sender never sent the shop's parcels may be anyone's,
    an agent's or another shop's the carrier names: both news as long after
    it make only a suggestion."""
    data = ParcelsData()

    result = _read_all(data, _sent_by(sender, _relay_case_1()), _nov(13, 15))

    package, shop = _holder(data, "msg:c1#0"), _holder(data, "msg:s1#0")
    assert package is not shop
    assert not package.auto_merged
    assert not shop.auto_merged
    assert _relay_offers(result) == [(package.id, (shop.id,), REASON_RELAY)]
    assert data.engine[RELAY_LINKS_KEY] == {"made": 0, "suggested": 1}


def test_relay_of_a_package_more_people_follow_is_only_suggested() -> None:
    """A package someone else's e-mails tell of too may be theirs: the shop's
    parcel is only suggested for it, even when its agent is tied."""
    data = ParcelsData()
    _seed_tie(data)
    mails = [
        _of("person.two", mail) if mail.origin.id == "msg:c2#0" else mail
        for mail in _relay_case_1()
    ]

    result = _read_all(data, mails, _nov(13, 15))

    package, shop = _holder(data, "msg:c1#0"), _holder(data, "msg:s1#0")
    assert package is _holder(data, "msg:c2#0")
    assert package is not shop
    assert _relay_offers(result) == [(package.id, (shop.id,), REASON_RELAY)]


def test_relay_ties_no_shop_to_itself() -> None:
    """A carrier's e-mail naming the shop itself names no agent: it ties
    nothing. One naming the shop's agent ties that agent."""
    data = ParcelsData()
    _seed_tie(data, agent=RELAY_SHOP)
    assert relay_tie_count(data) == 0

    _seed_tie(data, key=8, number=CASA_NUMBER)

    assert relay_tie_count(data) == 1


@pytest.mark.parametrize("tied", [False, True], ids=["fresh", "tied"])
def test_relay_of_two_fitting_packages_is_only_suggested(tied: bool) -> None:
    """Another agent's package fits the shop's news as well as its own: the
    shop's parcel is suggested for each, before its own package is read and
    after, and joins neither."""
    data = ParcelsData()
    if tied:
        _seed_tie(data)
    stray = {"number": STRAY_1, "merchant": "Agente Exemplo"}
    first = [
        _relayed(1, MailKind.SHIPPED, _nov(11, 9)),
        _agent(6, MailKind.OUT_FOR_DELIVERY, _nov(13, 9, 20), **stray),
        _relayed(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 10)),
        _agent(7, MailKind.DELIVERED, _nov(13, 12, 5), **stray),
        _relayed(3, MailKind.DELIVERED, _nov(13, 12, 40)),
    ]
    own = [
        _agent(1, MailKind.OUT_FOR_DELIVERY, _nov(13, 9, 30)),
        _agent(2, MailKind.DELIVERED, _nov(13, 12, 20)),
    ]

    result = _read_all(data, first, _nov(13, 15))

    other, shop = _holder(data, "msg:c6#0").id, _holder(data, "msg:s1#0").id
    assert _relay_offers(result) == [(other, (shop,), REASON_RELAY)]

    result = _read_all(data, own, _nov(13, 16))

    package = _holder(data, "msg:c1#0").id
    assert len({other, shop, package}) == 3
    assert _relay_offers(result) == sorted(
        [(other, (shop,), REASON_RELAY), (package, (shop,), REASON_RELAY)]
    )
    assert not any(parcel.auto_merged for parcel in data.parcels.values())


@READERS
def test_relay_joins_two_peoples_relays_of_one_day(read: Reader) -> None:
    """Two people's shops relayed their packages the same day: each package
    takes its own shop's parcel, whichever pair is weighed first."""
    data = ParcelsData()
    _seed_tie(data)
    two = {"owner": "person.two"}
    mails = [
        *_relay_case_1(),
        _relayed(4, MailKind.SHIPPED, _nov(11, 10), orders=["ME7654321"], **two),
        _agent(4, MailKind.OUT_FOR_DELIVERY, _nov(13, 10), RELAY_3, **two),
        _relayed(
            5, MailKind.OUT_FOR_DELIVERY, _nov(13, 11, 50), orders=["ME7654321"], **two
        ),
        _agent(5, MailKind.DELIVERED, _nov(13, 13), RELAY_3, **two),
        _relayed(6, MailKind.DELIVERED, _nov(13, 14, 55), orders=["ME7654321"], **two),
    ]

    result = read(data, mails, _nov(13, 16))

    ours, theirs = _holder(data, "msg:c1#0"), _holder(data, "msg:c4#0")
    assert ours is not theirs
    assert ours is _holder(data, "msg:s1#0")
    assert theirs is _holder(data, "msg:s4#0")
    assert ours.auto_merged
    assert theirs.auto_merged
    assert ours.auto_merged.reason == theirs.auto_merged.reason == REASON_RELAY
    assert not _relay_offers(result)
    assert data.engine[RELAY_LINKS_KEY] == {"made": 2, "suggested": 0}


CASA = {"merchant": "Casa Exemplo", "label": "casaexemplo.example"}


def _casa_relay(
    agent: str = RELAY_AGENT, owner: str = "person.one"
) -> list[Contribution]:
    """Casa Exemplo's package the day of relay case 1's: the carrier at 09:40
    and 12:30, the shop 1 h 40 and 1 h 45 on. Either shop's news fits either
    package."""
    order = {"orders": ["CE7654321"], "owner": owner}
    sent = {"merchant": agent, "owner": owner}
    mails = [
        _relayed(4, MailKind.SHIPPED, _nov(11, 10), **order),
        _agent(4, MailKind.OUT_FOR_DELIVERY, _nov(13, 9, 40), RELAY_3, **sent),
        _relayed(5, MailKind.OUT_FOR_DELIVERY, _nov(13, 11, 20), **order),
        _agent(5, MailKind.DELIVERED, _nov(13, 12, 30), RELAY_3, **sent),
        _relayed(6, MailKind.DELIVERED, _nov(13, 14, 15), **order),
    ]
    return [
        replace(mail, origin=replace(mail.origin, **CASA))
        if mail.origin.id.startswith("msg:s")
        else mail
        for mail in mails
    ]


@pytest.mark.parametrize(
    ("casa_agent", "owner", "offered"),
    [
        pytest.param("Agente Exemplo", "person.one", False, id="an-agent-each"),
        pytest.param(RELAY_AGENT, "person.one", True, id="one-agent-for-both"),
        pytest.param(RELAY_AGENT, "person.two", False, id="two-peoples"),
    ],
)
def test_relay_undone_twice_swaps_nothing(
    casa_agent: str, owner: str, offered: bool
) -> None:
    """Two shops' relays of one day each joined their package. Once the user
    undoes both, each shop's parcel may fit the other's package: the times
    fitted a package that wasn't it, so that's no join, only a suggestion
    when they're the same people's and the other package's agent sends the
    shop's parcels too. An agent tied only to the other shop isn't
    suggested: each parcel had a match that day, the one the user undid."""
    data = ParcelsData()
    _seed_tie(data)
    _seed_tie(data, **CASA, agent=casa_agent, key=8, number=CASA_NUMBER)
    _read_all(data, _relay_case_1(), _nov(13, 15))
    _read_all(data, _casa_relay(casa_agent, owner), _nov(13, 15))
    moda, casa = _holder(data, "msg:c1#0"), _holder(data, "msg:c4#0")
    assert moda is _holder(data, "msg:s1#0")
    assert casa is _holder(data, "msg:s4#0")
    assert moda.auto_merged is not None
    assert casa.auto_merged is not None

    moda_shop = undo_auto_merge(data, moda.id, _nov(13, 16))
    assert moda_shop is not None
    result = reconcile(data, _nov(13, 16))
    assert not result.removed
    assert not result.suggestions
    casa_shop = undo_auto_merge(data, casa.id, _nov(13, 17))
    assert casa_shop is not None

    for hour in (17, 18):
        result = reconcile(data, _nov(13, hour))

        assert not result.removed
        assert {_holder(data, f"msg:{key}#0").id for key in ("s1", "s4")} == {
            moda_shop.id,
            casa_shop.id,
        }
        assert {_holder(data, f"msg:{key}#0").id for key in ("c1", "c4")} == {
            moda.id,
            casa.id,
        }
        assert not any(parcel.auto_merged for parcel in data.parcels.values())
        expected = [
            (casa.id, (moda_shop.id,), REASON_RELAY),
            (moda.id, (casa_shop.id,), REASON_RELAY),
        ]
        assert _relay_offers(result) == (sorted(expected) if offered else [])


@pytest.mark.parametrize("late", ["the-shops-package", "another-shops-parcel"])
def test_relay_after_an_undo_is_only_suggested(late: str) -> None:
    """The user undid a relay guess: the day's times fitted a package that
    wasn't the shop's. A parcel read later that fits them as well, the
    shop's own package or another shop's parcel, is only suggested."""
    data = ParcelsData()
    _seed_tie(data)
    _seed_tie(data, **CASA, key=8, number=CASA_NUMBER)
    mails = _relay_case_1()
    if late == "the-shops-package":
        stray = [
            _agent(6, MailKind.OUT_FOR_DELIVERY, _nov(13, 9, 40), STRAY_1),
            _agent(7, MailKind.DELIVERED, _nov(13, 12, 30), STRAY_1),
        ]
        first = [mail for mail in mails if mail.origin.id.startswith("msg:s")]
        first += stray
        later = [mail for mail in mails if mail.origin.id.startswith("msg:c")]
        package_key, shop_key = "c1", "s1"
    else:
        first = mails
        later = [mail for mail in _casa_relay() if mail.origin.id.startswith("msg:s")]
        package_key, shop_key = "c1", "s4"
    _read_all(data, first, _nov(13, 15))
    guess = _holder(data, "msg:s1#0")
    assert guess.auto_merged is not None
    assert guess.auto_merged.reason == REASON_RELAY
    assert undo_auto_merge(data, guess.id, _nov(13, 16)) is not None

    result = _read_all(data, later, _nov(13, 17))

    package, shop = (
        _holder(data, f"msg:{package_key}#0"),
        _holder(data, f"msg:{shop_key}#0"),
    )
    assert package is not shop
    assert not any(parcel.auto_merged for parcel in data.parcels.values())
    assert _relay_offers(result) == [(package.id, (shop.id,), REASON_RELAY)]


@pytest.mark.parametrize("join", [accept_suggestion, merge_by_hand])
def test_relay_joined_by_the_user_ties_the_agent(
    join: Callable[..., Parcel],
) -> None:
    """Once the user joins a package with the shop's parcel it relays, the
    package's agent is tied to the shop: its next relayed package joins by
    itself."""
    data = ParcelsData()
    [(package, (shop,), _reason)] = _relay_offers(
        _read_all(data, _relay_case_1(), _nov(13, 15))
    )
    assert relay_tie_count(data) == 0
    if join is merge_by_hand:
        merge_by_hand(data, package, [shop], _nov(13, 16))
    else:
        accept_suggestion(data, package, shop, _nov(13, 16))
    assert relay_tie_count(data) == 1

    result = _read_all(data, _relay_case_3(), _nov(20, 15))

    assert not result.suggestions
    joined = _holder(data, "msg:s4#0")
    assert joined is _holder(data, "msg:c4#0")
    assert joined.auto_merged is not None
    assert joined.auto_merged.reason == REASON_RELAY
    assert data.engine[RELAY_LINKS_KEY] == {"made": 1, "suggested": 0}


def test_relay_guess_ties_the_agent_once_kept() -> None:
    """A relay guess ties nothing until the user keeps it. Once the parcel
    that tied the agent is gone, its next package is only suggested; keeping
    the guess ties the agent again."""
    data = ParcelsData()
    tie = _seed_tie(data)
    _read_all(data, _relay_case_1(), _nov(13, 15))
    guess = _holder(data, "msg:s1#0")
    assert guess is _holder(data, "msg:c1#0")
    assert guess.auto_merged is not None
    remove_message(data, "t9", _nov(13, 16))
    remove_message(data, "c9", _nov(13, 16))
    assert tie not in data.parcels
    assert relay_tie_count(data) == 0

    result = _read_all(data, _relay_case_3(), _nov(20, 15))

    package, shop = _holder(data, "msg:c4#0").id, _holder(data, "msg:s4#0").id
    assert _relay_offers(result) == [(package, (shop,), REASON_RELAY)]

    update_parcel(data, guess.id, {"confirm_merge": True}, _nov(20, 16))
    result = reconcile(data, _nov(20, 16))

    assert not result.suggestions
    assert relay_tie_count(data) == 1
    joined = _holder(data, "msg:s4#0")
    assert joined is _holder(data, "msg:c4#0")
    assert joined.auto_merged is not None
    assert joined.auto_merged.reason == REASON_RELAY


@pytest.mark.parametrize(
    ("shops", "joined"),
    [
        pytest.param(("casa",), False, id="another-shops"),
        pytest.param(("casa", "moda"), True, id="both-shops"),
    ],
)
def test_relay_of_a_package_whose_agent_sends_another_shops(
    shops: tuple[str, ...], joined: bool
) -> None:
    """A package whose agent sent only another shop's parcels before, an
    ordinary order's, may still be this shop's: an agent may send several
    shops' parcels. It's only suggested. An agent tied to both shops sends
    either's."""
    data = ParcelsData()
    _seed_tie(
        data,
        merchant="Casa Exemplo",
        label="casaexemplo.example",
        key=8,
        number=CASA_NUMBER,
    )
    if "moda" in shops:
        _seed_tie(data)
    assert relay_tie_count(data) == 1

    result = _read_all(data, _relay_case_1(), _nov(13, 15))

    package, shop = _holder(data, "msg:c1#0"), _holder(data, "msg:s1#0")
    assert (shop is package) is joined
    offers = [] if joined else [(package.id, (shop.id,), REASON_RELAY)]
    assert _relay_offers(result) == offers
    assert data.engine[RELAY_LINKS_KEY] == {
        "made": int(joined),
        "suggested": int(not joined),
    }


def test_relay_suggests_another_shops_agent_only_when_nothing_else_fits() -> None:
    """The shop's news follows its own agent's package and another agent's,
    one that sent only another shop's parcels: the shop's parcel joins its
    own, and the other package isn't suggested."""
    data = ParcelsData()
    _seed_tie(data)
    _seed_tie(data, **CASA, agent="Agente Exemplo", key=8, number=CASA_NUMBER)
    stray = {"number": STRAY_1, "merchant": "Agente Exemplo"}
    mails = [
        _agent(6, MailKind.OUT_FOR_DELIVERY, _nov(13, 9, 20), **stray),
        _agent(7, MailKind.DELIVERED, _nov(13, 12, 5), **stray),
        *_relay_case_1(),
    ]

    result = _read_all(data, mails, _nov(13, 15))

    joined = _holder(data, "msg:s1#0")
    assert joined is _holder(data, "msg:c1#0")
    assert joined.auto_merged is not None
    assert joined.auto_merged.reason == REASON_RELAY
    assert _holder(data, "msg:c6#0") is not joined
    assert not result.suggestions
    assert data.engine[RELAY_LINKS_KEY] == {"made": 1, "suggested": 0}


@pytest.mark.parametrize(
    "put_away", ["msg:c1#0", "msg:s1#0"], ids=["the-package", "the-shops"]
)
def test_relay_joins_nothing_put_away(put_away: str) -> None:
    """An archived parcel stays as it is: the relay neither shows the shop's
    parcel again nor hides it in an archived package."""
    data = ParcelsData()
    tie = _seed_tie(data)
    for mail in _relay_case_1():
        apply_contribution(data, mail, _nov(13, 15))
    archived = _holder(data, put_away)
    archived.archived = _nov(13, 15)

    result = reconcile(data, _nov(13, 15))

    assert not result.suggestions
    assert len(_besides(data, tie)) == 2
    assert _holder(data, put_away) is archived
    assert archived.archived == _nov(13, 15)
    assert not any(parcel.auto_merged for parcel in data.parcels.values())


@pytest.mark.parametrize("told", ["kept-apart", "suggested"])
def test_relay_leaves_a_delivery_told_apart_from_its_order(told: str) -> None:
    """A shop's delivery told apart from the rest of its order, which has no
    number, may be that order's news: telling it as long after a package
    naming the same carrier doesn't make it that package's."""
    data = ParcelsData()
    mails = [
        _relayed(1, MailKind.SHIPPED, _nov(11, 9)),
        _relayed(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 8)),
        _relayed(3, MailKind.DELIVERED, _nov(13, 14, 10)),
        _agent(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 9, 30)),
        _agent(3, MailKind.DELIVERED, _nov(13, 12, 20)),
    ]
    _read_all(data, mails, _nov(13, 15))
    order, package = _holder(data, "msg:s1#0"), _holder(data, "msg:c2#0")
    assert order.origins.keys() == {"msg:s1#0", "msg:s2#0", "msg:s3#0"}
    delivery = split_parcel(data, order.id, ["msg:s3#0"], _nov(13, 15))

    if told == "kept-apart":
        result = reconcile(data, _nov(13, 15, 30))
    else:
        data.engine.pop(KEPT_APART)
        earlier = MergeSuggestion(
            id="m-order",
            parcel_id=order.id,
            candidates=(delivery.id,),
            merchant=RELAY_SHOP,
            day=date(2026, 11, 13),
            reason=REASON_SAME_ORDER,
        )
        result = Reconciled(suggestions=[earlier])
        _pair_by_relay(
            data,
            list(data.parcels.values()),
            lambda _a, _b: False,
            _nov(13, 15, 30),
            result,
        )

    assert set(data.parcels) == {order.id, delivery.id, package.id}
    assert REASON_RELAY not in {suggestion.reason for suggestion in result.suggestions}


def test_relay_leaves_a_delivery_the_order_suggests() -> None:
    """A shop's delivery that the order's rules held back as a suggestion
    isn't also offered for a package delivered that day.

    The local AI read the order and two sub-orders' news, naming the carrier
    but no number: one sub-order out for delivery, the other's delivery
    with an item the order didn't list. An unrelated package of the same
    carrier was delivered an hour before.
    """
    data = ParcelsData()
    shop = {"merchant": FASHION, "label": FASHION_DOMAIN, "source": Source.AI}
    number = "RR482915732PT"

    def at(hour: int) -> datetime:
        return datetime(2026, 11, 20, hour, tzinfo=UTC)

    mails = [
        contribution(
            "msg:o#0",
            kind=MailKind.ORDER,
            time=at(8),
            orders=("MXO1", "MXS1A", "MXS1B"),
            items=("Vestido Exemplo floral", "Mala Exemplo de palha"),
            **shop,
        ),
        contribution(
            "msg:p1#0",
            kind=MailKind.OUT_FOR_DELIVERY,
            time=at(9),
            number=number,
            carrier="ctt",
            merchant="Casa Exemplo",
            label="ctt.pt",
        ),
        contribution(
            "msg:s1#0",
            kind=MailKind.OUT_FOR_DELIVERY,
            time=at(10),
            orders=("MXS1A",),
            carrier="ctt",
            **shop,
        ),
        contribution(
            "msg:p2#0",
            kind=MailKind.DELIVERED,
            time=at(12),
            number=number,
            carrier="ctt",
            label="ctt.pt",
        ),
        contribution(
            "msg:s2#0",
            kind=MailKind.DELIVERED,
            time=at(13),
            orders=("MXS1B",),
            items=("Carteira Exemplo de pele",),
            carrier="ctt",
            **shop,
        ),
    ]
    for mail in mails:
        apply_contribution(data, mail, mail.origin.time)
        reconcile(data, mail.origin.time)

    result = reconcile(data, at(18))

    order, delivery = _holder(data, "msg:o#0"), _holder(data, "msg:s2#0")
    package = _holder(data, "msg:p1#0")
    assert order.origins.keys() == {"msg:o#0", "msg:s1#0"}
    assert order.state.status is OFD
    assert delivery.origins.keys() == {"msg:s2#0"}
    assert package.origins.keys() == {"msg:p1#0", "msg:p2#0"}
    assert _relay_offers(result) == [(order.id, (delivery.id,), REASON_SAME_ORDER)]
    assert not any(parcel.auto_merged for parcel in data.parcels.values())

    dismiss_suggestion(data, order.id, [delivery.id])

    assert not reconcile(data, at(18)).suggestions
    assert len(data.parcels) == 3


# --- The relay leaves an order's news to its packages ----------------------------
# A shop's delivery naming only its order, whose packages the shop's e-mails
# gave with their numbers, is one of those packages: the order's rules decide
# which, and the relay doesn't offer it for other packages delivered that day.

GATE_1 = "RR555000128PT"
LOCKER_1 = "RR555000131PT"
ORDER_PACKAGE = "RR555000145PT"


def _order_of_two(
    day: int, carrier: str | None, items: tuple[str, ...]
) -> list[Contribution]:
    """Return :func:`_packages_of`'s e-mails on ``day``, both packages holding
    the lamp; the shop's delivery (t5) names ``items`` and ``carrier``."""
    mails = []
    for index, (kind, hour, fields) in enumerate(_packages_of(LAMP, LAMP)):
        if kind is MailKind.DELIVERED:
            fields = {**fields, "items": items}
            if carrier is not None:
                fields["carrier"] = carrier
        mails.append(
            contribution(
                f"msg:t{index}#0",
                kind=kind,
                time=_nov(day, hour),
                label=SELLER_SHOP,
                **fields,
            )
        )
    return mails


def _delivered_before(day: int) -> list[Contribution]:
    """Return packages delivered on ``day`` before 13:00 that name no shop
    Parcels knows: one naming an agent, one naming a shop, and one picked up
    at a locker."""

    def ctt(key: str, kind: MailKind, when: datetime, **fields: Any) -> Contribution:
        return contribution(
            f"msg:{key}#0",
            kind=kind,
            time=when,
            carrier="ctt",
            label="ctt.pt",
            **fields,
        )

    gate = {"number": GATE_1, "merchant": "Loja Gate Exemplo"}
    return [
        _agent(1, MailKind.OUT_FOR_DELIVERY, _nov(day, 9, 30)),
        _agent(2, MailKind.DELIVERED, _nov(day, 12, 20)),
        ctt("g1", MailKind.OUT_FOR_DELIVERY, _nov(day, 8), **gate),
        ctt("g2", MailKind.DELIVERED, _nov(day, 12), **gate),
        ctt("l1", MailKind.READY_FOR_PICKUP, _nov(day, 8, 15), number=LOCKER_1),
        ctt("l2", MailKind.DELIVERED, _nov(day, 11), number=LOCKER_1),
    ]


@READERS
@pytest.mark.parametrize("items", [(LAMP,), ()], ids=["item-both-hold", "no-item"])
@pytest.mark.parametrize("carrier", [None, "ctt"], ids=["no-carrier", "ctt"])
@pytest.mark.parametrize("newest_first", [False, True], ids=["as-sent", "newest-first"])
def test_relay_leaves_an_orders_delivery_to_its_packages(
    read: Reader, items: tuple[str, ...], carrier: str | None, newest_first: bool
) -> None:
    """A shop's delivery naming only the order stays with the order's
    packages on their way, as a note on one that closes neither (#39): it
    isn't a relay of other packages delivered earlier that day, whether it
    names a carrier or not."""
    mails = _by_time([*_order_of_two(10, carrier, items), *_delivered_before(10)])
    if newest_first:
        mails.reverse()
    data = ParcelsData()

    result = read(data, mails, _nov(10, 15))

    packages = [_holder(data, "msg:t1#0"), _holder(data, "msg:t2#0")]
    assert _holder(data, "msg:t5#0") in packages
    assert {package.state.status for package in packages} == {
        ParcelStatus.OUT_FOR_DELIVERY
    }
    assert not result.suggestions
    assert len(data.parcels) == 5
    assert data.engine.get(RELAY_LINKS_KEY) in (None, {"made": 0, "suggested": 0})


@READERS
def test_relay_isnt_contested_by_an_orders_delivery(read: Reader) -> None:
    """Another order's delivery, left to its packages (#39), isn't a rival
    for the carrier's package: the shop that relayed its news still joins
    it."""
    data = ParcelsData()
    _seed_tie(data)
    mails = _by_time([*_relay_case_1(), *_order_of_two(13, "ctt", (LAMP,))])

    result = read(data, mails, _nov(13, 15))

    relayed = _holder(data, "msg:s1#0")
    assert relayed.origins.keys() == {
        f"msg:{key}#0" for key in ("s1", "s2", "s3", "c1", "c2", "c3")
    }
    assert relayed.auto_merged is not None
    assert relayed.auto_merged.reason == REASON_RELAY
    assert data.engine[RELAY_LINKS_KEY] == {"made": 1, "suggested": 0}
    assert _holder(data, "msg:t5#0") in (
        _holder(data, "msg:t1#0"),
        _holder(data, "msg:t2#0"),
    )
    assert not result.suggestions


def _unnamed(mails: Iterable[Contribution]) -> list[Contribution]:
    """Return the e-mails with the shop's own naming no carrier."""
    return [
        replace(mail, origin=replace(mail.origin, carrier=None))
        if mail.origin.merchant == RELAY_SHOP
        else mail
        for mail in mails
    ]


def _van_sooner() -> list[Contribution]:
    """Return relay case 1 with the shop telling of the van 21 min sooner
    after the carrier than of the delivery."""
    mails = _relay_case_1()
    mails[3] = _relayed(2, MailKind.OUT_FOR_DELIVERY, _nov(13, 10, 59))
    return mails


@pytest.mark.parametrize(
    ("mails", "now", "joined"),
    [
        pytest.param(_relay_case_1, _nov(13, 15), True, id="lags-agree"),
        pytest.param(_van_sooner, _nov(13, 15), False, id="lags-differ"),
        pytest.param(_relay_case_2, _nov(18, 17), False, id="delivery-alone"),
    ],
)
def test_relay_of_a_shop_naming_no_carrier_needs_both_news(
    mails: Callable[[], list[Contribution]], now: datetime, joined: bool
) -> None:
    """A shop's parcel naming no carrier may be any package delivered that
    day, so it's paired by both news, as long after the carrier's: one, or
    lags that differ, gives no suggestion either (see
    :func:`test_relay_of_the_delivery_alone_is_suggested` and
    :func:`test_relay_joins_only_when_both_lags_agree` for a shop naming
    the carrier)."""
    data = ParcelsData()
    _seed_tie(data)

    result = _read_all(data, _unnamed(mails()), now)

    assert not result.suggestions
    package, shop = _holder(data, "msg:c1#0"), _holder(data, "msg:s1#0")
    assert (package is shop) is joined
    if joined:
        assert package.auto_merged is not None
        assert package.auto_merged.reason == REASON_RELAY
    assert data.engine[RELAY_LINKS_KEY] == {"made": int(joined), "suggested": 0}


def _of_order(key: int, kind: MailKind, when: datetime) -> Contribution:
    """The shop's own e-mail about another package of the order, with its number."""
    return contribution(
        f"msg:s{key}#0",
        kind=kind,
        time=when,
        carrier="ctt",
        number=ORDER_PACKAGE,
        merchant=RELAY_SHOP,
        orders=[RELAY_ORDER],
        label="modaexemplo.example",
    )


@READERS
@pytest.mark.parametrize(
    ("other", "now", "moved"),
    [
        pytest.param(
            [
                _of_order(7, MailKind.SHIPPED, _nov(9, 9)),
                contribution(
                    "msg:k1#0",
                    kind=MailKind.DELIVERED,
                    time=_nov(10, 12),
                    carrier="ctt",
                    number=ORDER_PACKAGE,
                    label="ctt.pt",
                ),
            ],
            _nov(13, 15),
            True,
            id="delivered-days-before",
        ),
        pytest.param(
            [
                _of_order(7, MailKind.SHIPPED, _nov(12, 9)),
                _of_order(8, MailKind.CANCELLED, _nov(13, 15)),
            ],
            _nov(13, 15, 10),
            True,
            id="cancelled",
        ),
        pytest.param(
            [_of_order(7, MailKind.SHIPPED, _nov(14, 9))],
            _nov(14, 10),
            False,
            id="first-heard-after",
        ),
    ],
)
def test_relay_pairs_a_shop_parcel_whose_order_has_no_package_for_it(
    read: Reader, other: list[Contribution], now: datetime, moved: bool
) -> None:
    """An order's package that can't be what the shop's news is about
    doesn't leave that news to the order's rules: one delivered days
    before, cancelled, or first heard of after the news. The shop's parcel
    joins the carrier's package it relays."""
    data = ParcelsData()
    _seed_tie(data)
    read(data, _by_time([*_relay_case_1(), *other]), now)
    if moved:
        # The order's rules put the shop's news on its only package, and
        # the user moved it to a parcel of its own.
        held = _holder(data, "msg:s3#0")
        assert held.state.tracking_number == ORDER_PACKAGE
        split_parcel(
            data,
            held.id,
            ["msg:s1#0", "msg:s2#0", "msg:s3#0"],
            now + timedelta(minutes=20),
        )

    result = reconcile(data, now + timedelta(hours=1))

    assert not result.suggestions
    relayed = _holder(data, "msg:s3#0")
    assert relayed.origins.keys() == {
        f"msg:{key}#0" for key in ("s1", "s2", "s3", "c1", "c2", "c3")
    }
    assert relayed.auto_merged is not None
    assert relayed.auto_merged.reason == REASON_RELAY
    assert _holder(data, "msg:s7#0").state.tracking_number == ORDER_PACKAGE
    assert data.engine[RELAY_LINKS_KEY] == {"made": 1, "suggested": 0}


# CTT Expresso's package, on its way from 9 November 09:00 by its own scans.
SCANNED_FROM = _nov(9, 9)


def _scanned_box(data: ParcelsData, eta: Eta | None = None) -> str:
    """CTT Expresso's e-mail about an Amazon package, due ``eta``, and its
    own scans on the way in the Parcel app."""
    box = _apply(
        data,
        contribution(
            "msg:c1#0",
            kind=MailKind.IN_TRANSIT,
            time=_nov(9, 10),
            carrier="ctt_expresso",
            number=CTT_1,
            merchant="Amazon",
            label="cttexpresso.pt",
            eta=eta,
        ),
    )
    scans = (
        _scan(SCANNED_FROM, ParcelStatus.IN_TRANSIT, "Em trânsito"),
        _scan(_nov(10, 6), ParcelStatus.IN_TRANSIT, "Em trânsito"),
    )
    tracking = _parcel_app(
        "c1", "msg:c1#0", scans, carrier="ctt_expresso", tracking_number=CTT_1
    )
    assert _apply(data, tracking) == box
    return box


@pytest.mark.parametrize(
    ("sent", "paired"),
    [(_nov(9, 8), True), (_nov(9, 17), True), (_nov(10, 10), False)],
    ids=["before", "hours-after", "after"],
)
def test_an_order_shipped_a_day_after_a_packages_first_scan_isnt_paired_with_it(
    sent: datetime, paired: bool
) -> None:
    """The order Amazon shipped before CTT Expresso first scanned its
    package pairs with it by the shop and the day once it came; so does one
    shipped hours after it, as pairing keeps a day's margin (#46 review 3).
    Shipped over a day after, it isn't in that package: it isn't paired by
    the day, nor asked about (#46 review)."""
    data = ParcelsData()
    # Without a day yet, nothing guesses the order onto it as it's read.
    box = _scanned_box(data)
    order = _apply(data, _amazon("msg:a1#0", ORDER_1, sent, _eta(11)))
    assert order != box
    _apply(data, _ctt("msg:c2#0", CTT_1, MailKind.DELIVERED, _nov(11, 12)))

    result = reconcile(data, _nov(11, 13))

    joined = _holder(data, "msg:a1#0").id == _holder(data, "msg:c1#0").id
    assert joined is paired
    assert not result.suggestions
    if paired:
        assert data.parcels[box].auto_merged is not None
        assert data.parcels[box].auto_merged.reason == REASON_SAME_MERCHANT_DAY


@pytest.mark.parametrize(
    ("sent", "guessed"),
    [(_nov(9, 8), True), (_nov(10, 10), False)],
    ids=["before", "after"],
)
def test_an_order_shipped_a_day_after_a_packages_first_scan_isnt_guessed_onto_it(
    sent: datetime, guessed: bool
) -> None:
    """Read while the package is on its way, Amazon's "Shipped" for an order
    due its day is guessed onto it only when the order shipped before a day
    after the package's first scan (#46 review)."""
    data = ParcelsData()
    box = _scanned_box(data, _eta(11))

    applied = apply_contribution(
        data, _amazon("msg:a1#0", ORDER_1, sent, _eta(11)), _nov(10, 12)
    )

    assert (applied.parcel_id == box) is guessed
    assert applied.auto_merged == (REASON_SAME_MERCHANT_ETA if guessed else None)


@pytest.mark.parametrize(
    ("shop", "fields"),
    [
        ("Amazon", {"orders": ["406-3333333-4444444"], "shipment_id": "X4qtjcjrj"}),
        ("Loja Exemplo", {"orders": ["4521"]}),
    ],
    ids=["amazon", "shop"],
)
@pytest.mark.parametrize(
    ("came", "paired"),
    [(_nov(11, 9, 31), True), (_nov(11, 15), False)],
    ids=["with", "later"],
)
def test_news_that_an_unknown_order_came_waits_for_the_carriers(
    shop: str, fields: dict[str, Any], came: datetime, paired: bool
) -> None:
    """The shop's "Delivered" for an order Parcels hasn't heard of, as when
    its "Shipped" came late, closes no package of the shop out for delivery
    that day: it waits as a parcel of its own (#51). Once the carrier says
    the package came with it, they're paired by the shop and the day; a
    package that came hours later held another order."""
    data = ParcelsData()
    box = _apply(
        data,
        contribution(
            "msg:b1#0",
            kind=MailKind.OUT_FOR_DELIVERY,
            time=_nov(11, 8, 16),
            carrier="ctt_expresso",
            number=CTT_1,
            merchant=shop,
            label="cttexpresso.pt",
            eta=_eta(11),
        ),
    )
    reconcile(data, _nov(11, 8, 20))

    news = apply_contribution(
        data,
        contribution(
            "msg:o1#0",
            kind=MailKind.DELIVERED,
            time=_nov(11, 9, 35),
            merchant=shop,
            label="shop.example",
            **fields,
        ),
        _nov(11, 9, 40),
    )
    reconcile(data, _nov(11, 9, 40))

    assert news.parcel_id != box
    assert news.auto_merged is None
    assert data.parcels[box].state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert data.parcels[news.parcel_id].state.status is ParcelStatus.DELIVERED

    _apply(
        data,
        contribution(
            "msg:b2#0",
            kind=MailKind.DELIVERED,
            time=came,
            carrier="ctt_expresso",
            number=CTT_1,
            merchant=shop,
            label="cttexpresso.pt",
        ),
        _nov(11, 15, 30),
    )
    reconcile(data, _nov(11, 15, 30))

    together = _holder(data, "msg:o1#0").id == _holder(data, "msg:b1#0").id
    assert together is paired
    assert _holder(data, "msg:b1#0").state.status is ParcelStatus.DELIVERED


# --- A shop's order and the package its carrier names the shop on (#54) --------
# A small shop's e-mails often give no tracking number, and no days. GLS's
# notice names the shop and gives a number of its own as the "pedido".

SHOP_54 = "Moda Exemplo"
ORDER_54 = "50000000001"
OTHER_ORDER_54 = "50000000002"
PEDIDO_54 = "460000000001"
GLS_54 = "1405000001"
OTHER_GLS_54 = "1405000002"


def _shop_mail(key: int, kind: MailKind, when: datetime, **fields: Any) -> Contribution:
    """The shop's own e-mail about its order, without a tracking number."""
    fields.setdefault("orders", (ORDER_54,))
    return contribution(
        f"msg:s{key}#0",
        kind=kind,
        time=when,
        merchant=SHOP_54,
        label="modaexemplo.example",
        **fields,
    )


def _gls_mail(
    key: int, kind: MailKind, when: datetime, number: str = GLS_54, **fields: Any
) -> Contribution:
    """GLS's notice naming the shop, with its "pedido" of its own."""
    fields.setdefault("orders", (PEDIDO_54,))
    return contribution(
        f"msg:g{key}#0",
        kind=kind,
        time=when,
        carrier="gls",
        number=number,
        merchant="MODA EXEMPLO",
        label="gls-portugal.com",
        **fields,
    )


def _in_turn(data: ParcelsData, mails: Iterable[Contribution]) -> Reconciled:
    """Read e-mails as they come, reconciling a minute after each; return the
    last pass."""
    result = Reconciled()
    for mail in sorted(mails, key=lambda mail: mail.origin.time):
        apply_contribution(data, mail, mail.origin.time)
        result = reconcile(data, mail.origin.time + timedelta(minutes=1))
    return result


def _asked(
    result: Reconciled, reason: str = REASON_SAME_MERCHANT
) -> list[tuple[str, tuple[str, ...], date | None]]:
    """Return the questions of one reason: package, orders, day."""
    return sorted(
        (s.parcel_id, s.candidates, s.day)
        for s in result.suggestions
        if s.reason == reason
    )


@pytest.mark.parametrize(
    ("pedido", "one"),
    [(PEDIDO_54, True), ("50000000009", False)],
    ids=["its-own", "like-the-shops"],
)
def test_a_carriers_own_order_number_never_rules_a_match_out(
    pedido: str, one: bool
) -> None:
    """GLS's "pedido" is the shop's reference for GLS: its notice joins the
    shop's order expected that day. One written like the shop's own order
    numbers is another order (#54)."""
    data = ParcelsData()
    shop = _shop_mail(1, MailKind.SHIPPED, _nov(3, 10), eta=_eta(4, 9))
    gls = _gls_mail(1, MailKind.IN_TRANSIT, _nov(3, 15), orders=(pedido,), eta=_eta(4))

    _in_turn(data, [shop, gls])

    assert len(data.parcels) == (1 if one else 2)
    if one:
        [parcel] = data.parcels.values()
        assert parcel.auto_merged is not None
        assert parcel.auto_merged.reason == REASON_SAME_MERCHANT_ETA


@pytest.mark.parametrize("pedido", [(PEDIDO_54,), ()], ids=["pedido", "no-pedido"])
@pytest.mark.parametrize("shipped", [_nov(3, 10), _nov(4, 9)], ids=["before", "after"])
def test_the_shops_order_joins_the_package_naming_the_shop(
    pedido: tuple[str, ...], shipped: datetime
) -> None:
    """The shop's e-mails give no days: its only order on its way joins the
    only package naming the shop by a guess, as the shop said it shipped
    within a day of the package's first news, which came within three days
    of the shop's. The guess notes the order it took (#54)."""
    data = ParcelsData()
    order = _apply(data, _shop_mail(1, MailKind.ORDER, _nov(1, 21)))

    result = _in_turn(
        data,
        [
            _shop_mail(2, MailKind.SHIPPED, shipped),
            _gls_mail(1, MailKind.IN_TRANSIT, _nov(3, 15), orders=pedido),
        ],
    )

    [parcel] = data.parcels.values()
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT
    assert parcel.state.tracking_number == GLS_54
    assert result.joined == {order: parcel.id}
    assert not result.suggestions


@pytest.mark.parametrize(
    ("kind", "at_once"),
    [(MailKind.IN_TRANSIT, False), (MailKind.OUT_FOR_DELIVERY, True)],
    ids=["in-transit", "out-for-delivery"],
)
def test_the_package_naming_the_shop_is_asked_about_when_times_dont_fit(
    kind: MailKind, at_once: bool
) -> None:
    """Shipped four days before the package's first news: no guess. The
    package is asked about, without a day, once Parcels has known it for a
    day, or at once when it's out for delivery (#54)."""
    data = ParcelsData()
    order = _apply(data, _shop_mail(1, MailKind.SHIPPED, _nov(1, 10)))

    result = _in_turn(data, [_gls_mail(1, kind, _nov(5, 15))])
    package = _holder(data, "msg:g1#0").id
    asked = [(package, (order,), None)]

    assert len(data.parcels) == 2
    assert _asked(result) == (asked if at_once else [])
    assert _asked(reconcile(data, _nov(6, 15, 1))) == asked


def test_an_order_only_placed_is_asked_about_never_joined() -> None:
    """The shop said nothing of its order's shipping: the package naming the
    shop is asked about, a day on, but never joins it by a guess (#54)."""
    data = ParcelsData()
    order = _apply(data, _shop_mail(1, MailKind.ORDER, _nov(3, 10)))

    _in_turn(data, [_gls_mail(1, MailKind.IN_TRANSIT, _nov(3, 15))])
    result = reconcile(data, _nov(4, 16))

    package = _holder(data, "msg:g1#0").id
    assert len(data.parcels) == 2
    assert _asked(result) == [(package, (order,), None)]


@pytest.mark.parametrize(
    ("days", "kind", "reason"),
    [
        (None, MailKind.IN_TRANSIT, REASON_SAME_MERCHANT),
        (_eta(5, 9), MailKind.IN_TRANSIT, REASON_SAME_MERCHANT),
        (_eta(5, 9), MailKind.OUT_FOR_DELIVERY, REASON_SAME_MERCHANT_DAY),
    ],
    ids=["no-days", "one-with-days", "one-with-days-out"],
)
def test_two_open_orders_of_the_shop_leave_the_package_to_the_user(
    days: Eta | None, kind: MailKind, reason: str
) -> None:
    """Two of the shop's orders on their way, one of them maybe with days:
    no guess picks one, by the times or by the day, and Parcels asks (#54)."""
    data = ParcelsData()
    first = _apply(data, _shop_mail(1, MailKind.SHIPPED, _nov(3, 10), eta=days))
    second = _apply(
        data,
        _shop_mail(2, MailKind.SHIPPED, _nov(3, 11), orders=(OTHER_ORDER_54,)),
    )

    _in_turn(data, [_gls_mail(1, kind, _nov(5, 9), orders=(), eta=_eta(5))])
    result = reconcile(data, _nov(6, 10))

    package = _holder(data, "msg:g1#0").id
    assert len(data.parcels) == 3
    if reason == REASON_SAME_MERCHANT:
        assert _asked(result) == [(package, (first, second), None)]
    else:
        assert _asked(result, reason) == [(package, (first,), date(2026, 11, 5))]


def test_an_order_another_question_names_joins_nothing() -> None:
    """The first sync reads everything at once. The day's rule asks about the
    box out for delivery for the order expected days before; the package that
    moved as the order shipped isn't joined with it by a guess, but asked
    about too, and every question names parcels that are there (#54)."""
    data = ParcelsData()
    now = _nov(18, 10)
    for mail in (
        _shop_mail(1, MailKind.SHIPPED, _nov(2, 10), eta=_eta(5, 6)),
        _gls_mail(1, MailKind.IN_TRANSIT, _nov(2, 15), orders=()),
        _gls_mail(2, MailKind.IN_TRANSIT, _nov(17, 9), OTHER_GLS_54, orders=()),
        _gls_mail(
            3,
            MailKind.OUT_FOR_DELIVERY,
            _nov(18, 9),
            OTHER_GLS_54,
            orders=(),
            eta=_eta(18),
        ),
    ):
        apply_contribution(data, mail, now)

    result = reconcile(data, now)

    order = _holder(data, "msg:s1#0").id
    package, box = _holder(data, "msg:g1#0").id, _holder(data, "msg:g2#0").id
    assert len(data.parcels) == 3
    assert _asked(result) == [(package, (order,), None)]
    assert _asked(result, REASON_SAME_MERCHANT_DAY) == [
        (box, (order,), date(2026, 11, 18))
    ]
    assert all(
        {s.parcel_id, *s.candidates} <= data.parcels.keys() for s in result.suggestions
    )


def test_a_joined_parcel_shows_the_shops_order_and_gls_s_reference() -> None:
    """After the join, the parcel's order is the shop's, and GLS's number a
    shipment reference: in its numbers, its details and its e-mail's row,
    and in the export. Both still find it (#54)."""
    data = ParcelsData()
    _in_turn(
        data,
        [
            _shop_mail(1, MailKind.SHIPPED, _nov(3, 10)),
            _gls_mail(1, MailKind.IN_TRANSIT, _nov(3, 15)),
        ],
    )
    [parcel] = data.parcels.values()
    engine: Any = SimpleNamespace(data=data, workdays=WEEKDAYS, translator=None)

    shown = details(engine, parcel, SYSTEM_VIEWER)

    state = parcel.state
    assert (state.order_numbers, state.references) == ((ORDER_54,), (PEDIDO_54,))
    assert [order["number"] for order in shown["orders"]] == [ORDER_54]
    rows = {row["id"]: row for row in shown["origins"]}
    assert (rows["msg:g1#0"]["order_numbers"], rows["msg:g1#0"]["reference"]) == (
        [],
        PEDIDO_54,
    )
    assert rows["msg:s1#0"]["order_numbers"] == [ORDER_54]
    assert parcel_row(parcel)["order_numbers"] == [ORDER_54]
    found = parcel_json(parcel, SYSTEM_VIEWER)
    assert {*found["order_numbers"], *found["references"]} == {ORDER_54, PEDIDO_54}


@pytest.mark.parametrize(
    ("pedido", "may"), [(PEDIDO_54, True), ("50000000009", False)], ids=["own", "shops"]
)
def test_a_delivery_with_gls_s_own_number_may_hold_the_shops_order(
    pedido: str, may: bool
) -> None:
    """A delivery may have held the shop's order when its only order number
    is GLS's own; one written like the shop's own is another order (#54)."""
    data = ParcelsData()
    order = _apply(data, _shop_mail(1, MailKind.SHIPPED, _nov(3, 10), eta=_eta(5, 6)))
    package = _apply(
        data, _gls_mail(1, MailKind.DELIVERED, _nov(6, 12), orders=(pedido,))
    )

    held = _may_hold(
        data.parcels[order], data.parcels[package], _nov(6, 12), [], lambda *_: False
    )

    assert held is may


# Order 2's "shipped", sent before GLS's package moved, is read late: the
# package is order 2's, and order 1 joined it by a guess as the shop's only
# order on its way then (#54).


def _guessed(data: ParcelsData, *, came: bool = False) -> str:
    """Let order 1 join GLS's package by the shop's guess, GLS delivering it
    on 6 November when ``came``; return the package's parcel."""
    mails = [
        _gls_mail(1, MailKind.IN_TRANSIT, _nov(3, 9, 58)),
        _shop_mail(1, MailKind.SHIPPED, _nov(3, 10)),
    ]
    if came:
        mails += [
            _gls_mail(2, MailKind.OUT_FOR_DELIVERY, _nov(6, 8)),
            _gls_mail(3, MailKind.DELIVERED, _nov(6, 13)),
        ]
    _in_turn(data, mails)
    [parcel] = data.parcels.values()
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT
    return parcel.id


def _order_2_shipped() -> Contribution:
    """Order 2's "shipped", sent three minutes before the package moved."""
    return _shop_mail(2, MailKind.SHIPPED, _nov(3, 9, 55), orders=(OTHER_ORDER_54,))


@pytest.mark.parametrize("came", [False, True], ids=["on-its-way", "came"])
def test_a_shops_guess_is_taken_back_when_its_other_order_turns_up(
    came: bool,
) -> None:
    """Order 2's "shipped" is read late: Parcels takes back the guess of
    order 1 and asks which order the package holds. The package keeps its
    parcel, and order 1 gets its own status back, also once the package
    came (#54)."""
    data = ParcelsData()
    package = _guessed(data, came=came)
    read = _nov(6, 18) if came else _nov(5, 12)

    second = _apply(data, _order_2_shipped(), read)
    result = reconcile(data, read + timedelta(minutes=1))

    first = _holder(data, "msg:s1#0").id
    assert _holder(data, "msg:g1#0").id == package
    assert len(data.parcels) == 3
    assert data.parcels[package].auto_merged is None
    assert data.parcels[package].state.status is (
        ParcelStatus.DELIVERED if came else ParcelStatus.IN_TRANSIT
    )
    assert data.parcels[first].state.status is ParcelStatus.SHIPPED
    assert result.taken_apart == {first: package}
    assert [(p, {*c}, d) for p, c, d in _asked(result)] == [
        (package, {first, second}, None)
    ]


def test_a_shops_guess_taken_back_is_neither_made_again_nor_undone_again() -> None:
    """After the take-back, 50 looks change nothing: the package is still
    asked about with both orders (#54)."""
    data = ParcelsData()
    package = _guessed(data, came=True)
    _apply(data, _order_2_shipped(), _nov(6, 18))
    asked = _asked(reconcile(data, _nov(6, 18, 1)))
    parcels = set(data.parcels)

    for hours in range(1, 51):
        result = reconcile(data, _nov(6, 18, 1) + timedelta(hours=hours))
        assert (result.changed, result.removed, result.taken_apart) == (
            set(),
            set(),
            {},
        )
        assert _asked(result) == asked

    assert set(data.parcels) == parcels
    assert asked[0][0] == package


@pytest.mark.parametrize("at_once", [False, True], ids=["in-turn", "at-once"])
def test_an_order_placed_after_the_package_moved_isnt_in_it(at_once: bool) -> None:
    """He ordered again an hour after GLS's package moved, and the shop said
    it shipped that day: that order isn't in the package. Read at once, it
    doesn't keep the first order from joining the package by a guess; read
    in turn, it doesn't take the guess back (#54)."""
    data = ParcelsData()
    mails = [
        _gls_mail(1, MailKind.IN_TRANSIT, _nov(3, 9, 58)),
        _shop_mail(1, MailKind.SHIPPED, _nov(3, 10)),
        _shop_mail(5, MailKind.ORDER, _nov(3, 11), orders=(OTHER_ORDER_54,)),
        _shop_mail(6, MailKind.SHIPPED, _nov(3, 18), orders=(OTHER_ORDER_54,)),
    ]
    if at_once:
        for mail in mails:
            apply_contribution(data, mail, _nov(3, 18, 5))
        result = reconcile(data, _nov(3, 18, 6))
    else:
        result = _in_turn(data, mails)

    package = _holder(data, "msg:g1#0")
    assert "msg:s1#0" in package.origins
    assert package.auto_merged is not None
    assert package.auto_merged.reason == REASON_SAME_MERCHANT
    assert _holder(data, "msg:s6#0").id != package.id
    assert not result.taken_apart
    assert not result.suggestions


@pytest.mark.parametrize("why", ["shop-says-it-came", "done"])
def test_a_shops_guess_something_confirms_stays(why: str) -> None:
    """Order 2's "shipped" is read late, but something confirms the guess
    of order 1: the shop said order 1 came an hour after GLS delivered the
    package, or the user keeps order 2 apart from the package, as Done does
    (#54)."""
    data = ParcelsData()
    package = _guessed(data, came=True)
    if why == "shop-says-it-came":
        _in_turn(data, [_shop_mail(3, MailKind.DELIVERED, _nov(6, 14))])
    second = _apply(data, _order_2_shipped(), _nov(6, 18))
    if why == "done":
        dismiss_suggestion(data, package, [second])

    result = reconcile(data, _nov(6, 18, 1))

    parcel = _holder(data, "msg:s1#0")
    assert parcel.id == package
    assert parcel.auto_merged is not None
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert not result.taken_apart


def test_a_days_guess_stays_when_the_other_orders_days_miss_the_delivery() -> None:
    """GLS delivered on order 1's day, so the day's rule joined them. Order 2
    is due over a week later: the shop's times say it could be in the
    package, its days say not. The guess stays, and isn't taken back and
    made again at every look (#54)."""
    data = ParcelsData()
    _apply(
        data,
        _shop_mail(
            2, MailKind.SHIPPED, _nov(3, 11), orders=(OTHER_ORDER_54,), eta=_eta(14, 15)
        ),
    )
    _in_turn(
        data,
        [
            _shop_mail(1, MailKind.SHIPPED, _nov(3, 10), eta=_eta(5, 6)),
            _gls_mail(1, MailKind.IN_TRANSIT, _nov(4, 9), orders=()),
            _gls_mail(2, MailKind.DELIVERED, _nov(5, 13), orders=()),
        ],
    )
    package = _holder(data, "msg:g1#0")
    assert package.auto_merged is not None
    assert package.auto_merged.reason == REASON_SAME_MERCHANT_DAY

    for hours in range(1, 51):
        result = reconcile(data, _nov(5, 13, 1) + timedelta(hours=hours))
        assert (result.changed, result.removed, result.taken_apart) == (
            set(),
            set(),
            {},
        )

    assert _holder(data, "msg:s1#0") is package


@pytest.mark.parametrize("rang", [None, _nov(3, 10)], ids=["now", "rang-before"])
def test_a_shops_guess_the_user_said_came_stays(rang: datetime | None) -> None:
    """Once matched, the user marked the parcel delivered, now or at a
    doorbell's ring from before the match: when the user acted counts.
    Order 2's "shipped", read late, doesn't take the guess back, also after
    a restart (#54)."""
    data = ParcelsData()
    package = _guessed(data)
    mark_delivered(data, package, _nov(5, 14), rang)
    data = ParcelsData.from_dict(json.loads(json.dumps(data.as_dict())))

    _apply(data, _order_2_shipped(), _nov(5, 18))
    result = reconcile(data, _nov(5, 18, 1))

    parcel = _holder(data, "msg:s1#0")
    assert parcel.id == package
    assert parcel.auto_merged is not None
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert not result.taken_apart


@pytest.mark.parametrize("mark", ["on-its-own", "taken-back"])
def test_a_mark_that_says_nothing_of_the_order_keeps_no_guess(mark: str) -> None:
    """The user marked GLS's package delivered while it was on its own,
    before the shop's "shipped" joined it by a guess; or marked the joined
    parcel delivered by mistake, and took it back. Neither says the order
    came: order 2's "shipped", read late, still takes the guess back, and
    Parcels asks (#54)."""
    data = ParcelsData()
    if mark == "on-its-own":
        package = _apply(data, _gls_mail(1, MailKind.IN_TRANSIT, _nov(3, 9, 58)))
        mark_delivered(data, package, _nov(3, 11))
        _in_turn(data, [_shop_mail(1, MailKind.SHIPPED, _nov(3, 12))])
        assert _holder(data, "msg:s1#0").id == package
    else:
        package = _guessed(data)
        mark_delivered(data, package, _nov(4, 9))
        undo_delivery(data, package, _nov(4, 10))

    second = _apply(data, _order_2_shipped(), _nov(4, 12))
    result = reconcile(data, _nov(4, 12, 1))

    first = _holder(data, "msg:s1#0").id
    assert first != package
    assert data.parcels[package].state.status is (
        ParcelStatus.DELIVERED if mark == "on-its-own" else ParcelStatus.IN_TRANSIT
    )
    assert result.taken_apart == {first: package}
    assert [(p, {*c}) for p, c, _day in _asked(result)] == [(package, {first, second})]


# --- A shop's "delivered" that tells the order came (#56) ---------------------
# Zara's order and "sent" e-mails, and Paack's package that names the shop:
# one parcel, by the shop's name (#54). Made up.

ZARA = "zara.com"
ZARA_ORDER = "50000000001"
PAACK_NUMBER = "40000000001200100033"
Step = tuple[datetime, Contribution | Callable[[ParcelsData, datetime], object]]


def _dec(day: int, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC)


def _zara(
    index: int,
    kind: MailKind,
    time: datetime,
    order: str = ZARA_ORDER,
    label: str = ZARA,
    **kwargs: Any,
) -> Step:
    """Return a shop's e-mail naming only its order, read when it came."""
    merchant = "Zara" if label == ZARA else "Moda Exemplo"
    mail = contribution(
        f"msg:z{index}#0",
        kind=kind,
        time=time,
        orders=(order,),
        label=label,
        merchant=merchant,
        **kwargs,
    )
    return time, mail


def _paack_notice(
    index: int,
    kind: MailKind,
    time: datetime,
    number: str = PAACK_NUMBER,
    merchant: str = "ZARA",
    **kwargs: Any,
) -> Step:
    """Return Paack's notice about its package, which names the shop."""
    mail = contribution(
        f"msg:p{index}#0",
        kind=kind,
        time=time,
        carrier="paack",
        number=number,
        merchant=merchant,
        label="paack.co",
        **kwargs,
    )
    return time, mail


def _bought(label: str = ZARA) -> list[Step]:
    """Return the order and its "sent", and Paack's package, out on the 30th."""
    paack = "ZARA" if label == ZARA else "MODA EXEMPLO"
    due = Eta(date(2026, 12, 30), date(2026, 12, 31))
    return [
        _zara(1, MailKind.ORDER, _dec(28, 10), label=label),
        _paack_notice(1, MailKind.SHIPPED, _dec(29, 14), merchant=paack),
        _zara(2, MailKind.SHIPPED, _dec(29, 18), label=label, eta=due),
    ]


def _out(day: int = 30, hour: int = 9) -> Step:
    today = Eta(date(2026, 12, day), date(2026, 12, day))
    return _paack_notice(2, MailKind.OUT_FOR_DELIVERY, _dec(day, hour), eta=today)


def _zara_came(label: str = ZARA) -> Step:
    """Return the shop's "your order was delivered", at 13:04 on the 30th."""
    return _zara(9, MailKind.DELIVERED, _dec(30, 13, 4), label=label)


def _read_at(step: Step, read: datetime) -> Step:
    return read, step[1]


def _play(*steps: Step) -> tuple[ParcelsData, list[Contribution], Reconciled]:
    """Read e-mails one mail check at a time, with the user's actions.

    As the engine does: a shop's news that its order came waits while #39
    holds it, and leaves once it doesn't (see engine._release_order_news).
    The store is saved and loaded at the end.
    """
    data = ParcelsData()
    waiting: list[Contribution] = []
    now = _dec(1)
    for now, step in sorted(steps, key=lambda step: step[0]):
        if isinstance(step, Contribution):
            if held_order_news(data, step):
                waiting.append(step)
            else:
                apply_contribution(data, step, now)
        else:
            step(data, now)
        reconcile(data, now + _MINUTE)
        for news in list(waiting):
            if (answer := waiting_order_news(data, news)) != ORDER_NEWS_WAITS:
                waiting.remove(news)
                if answer == ORDER_NEWS_READ:
                    apply_contribution(data, news, now)
                    reconcile(data, now + _MINUTE)
    stored = ParcelsData.from_dict(json.loads(json.dumps(data.as_dict())))
    return stored, waiting, reconcile(stored, now + timedelta(hours=1))


_MINUTE = timedelta(minutes=1)


@pytest.mark.parametrize(
    "case", ["out-first", "out-read-after", "carrier-delivered-after"]
)
def test_zara_s_delivered_closes_its_only_package_out_that_day(case: str) -> None:
    """Zara's "delivered" closes the order's only package, out for delivery
    since that day, by itself (#56): also when the carrier's "out for
    delivery" is read after it, which releases it. The carrier's own
    "delivered" read later gives its own time."""
    steps = [*_bought(), _out(), _zara_came()]
    if case == "out-read-after":
        steps[3] = _read_at(steps[3], _dec(30, 13, 20))
    if case == "carrier-delivered-after":
        delivered = _paack_notice(3, MailKind.DELIVERED, _dec(30, 13, 1))
        steps.append(_read_at(delivered, _dec(30, 13, 9)))

    data, waiting, again = _play(*steps)

    [parcel] = data.parcels.values()
    assert parcel.state.status is ParcelStatus.DELIVERED
    came = _dec(30, 13, 1) if case == "carrier-delivered-after" else _dec(30, 13, 4)
    assert parcel.state.delivered_at == came
    assert parcel.origins["msg:z9#0"].order_came
    assert not waiting
    assert not again.changed
    assert not again.suggestions


@pytest.mark.parametrize(
    ("case", "status"),
    [
        ("in-transit", ParcelStatus.IN_TRANSIT),
        ("out-the-day-before", ParcelStatus.OUT_FOR_DELIVERY),
        ("missed", ParcelStatus.ATTEMPTED),
        ("two-packages", ParcelStatus.OUT_FOR_DELIVERY),
        ("sent-twice", ParcelStatus.OUT_FOR_DELIVERY),
        ("another-package-of-the-shop", ParcelStatus.OUT_FOR_DELIVERY),
        ("another-shop", ParcelStatus.OUT_FOR_DELIVERY),
    ],
)
def test_zara_s_delivered_waits_unless_it_s_sure(
    case: str, status: ParcelStatus
) -> None:
    """In doubt it waits, as #39 has it: the package isn't out for delivery
    that day, or was missed; the order may be in two packages; another
    package of the shop comes that day; or the shop's "delivered" doesn't
    tell (#56)."""
    label = "moda-exemplo.example" if case == "another-shop" else ZARA
    steps = [*_bought(label), _out(), _zara_came(label)]
    if case == "in-transit":
        steps[3] = _paack_notice(2, MailKind.IN_TRANSIT, _dec(30, 7))
    elif case == "out-the-day-before":
        steps[3] = _out(29)
    elif case == "missed":
        steps.append(_paack_notice(3, MailKind.ATTEMPTED, _dec(30, 11)))
    elif case == "two-packages":
        steps.append(
            _zara(3, MailKind.SHIPPED, _dec(29, 19), number=S10, carrier="ctt")
        )
    elif case == "sent-twice":
        steps.append(_zara(3, MailKind.SHIPPED, _dec(29, 19)))
    elif case == "another-package-of-the-shop":
        today = Eta(date(2026, 12, 30), date(2026, 12, 30))
        other = "40000000002200100044"
        steps.append(
            _paack_notice(
                3, MailKind.OUT_FOR_DELIVERY, _dec(30, 9, 30), other, eta=today
            )
        )

    data, waiting, _again = _play(*steps)

    assert len(waiting) == 1
    assert _holder(data, "msg:p1#0").state.status is status
    assert all("msg:z9#0" not in parcel.origins for parcel in data.parcels.values())


def test_undo_gives_the_order_back_with_zara_s_delivered() -> None:
    """Undo of the match takes the order out with the shop's e-mails that
    name only it, its "delivered" too: the order came, and the package is
    out for delivery again (#56)."""

    def undo(data: ParcelsData, now: datetime) -> None:
        undo_auto_merge(data, _holder(data, "msg:z1#0").id, now)

    data, _waiting, _again = _play(
        *_bought(), _out(), _zara_came(), (_dec(30, 14), undo)
    )

    order, package = _holder(data, "msg:z1#0"), _holder(data, "msg:p1#0")
    assert order is not package
    assert {*order.origins} == {"msg:z1#0", "msg:z2#0", "msg:z9#0"}
    assert (order.state.status, order.state.delivered_at) == (
        ParcelStatus.DELIVERED,
        _dec(30, 13, 4),
    )
    assert package.state.status is ParcelStatus.OUT_FOR_DELIVERY


def test_a_later_order_of_zara_leaves_the_match_its_delivered_closed() -> None:
    """Another order of the shop that turns up after its "delivered" closed
    the package doesn't take the match back (#56)."""
    later = _zara(7, MailKind.SHIPPED, _dec(29, 17), order="50000000002")

    data, waiting, again = _play(
        *_bought(), _out(), _zara_came(), _read_at(later, _dec(30, 20))
    )

    package = _holder(data, "msg:p1#0")
    assert {"msg:z1#0", "msg:z9#0"} <= package.origins.keys()
    assert package.state.status is ParcelStatus.DELIVERED
    assert _holder(data, "msg:z7#0").state.status is ParcelStatus.SHIPPED
    assert not waiting
    assert not again.suggestions


def test_zara_s_delivered_read_again_keeps_what_it_decided() -> None:
    """Read again, with the package it closed, the e-mail still closes it: it
    was decided when it was read, and nothing since says otherwise (#56)."""
    data, _waiting, _again = _play(*_bought(), _out(), _zara_came())

    apply_contribution(data, _zara_came()[1], _dec(30, 15))
    reconcile(data, _dec(30, 15, 1))

    [parcel] = data.parcels.values()
    assert parcel.origins["msg:z9#0"].order_came
    assert (parcel.state.status, parcel.state.delivered_at) == (
        ParcelStatus.DELIVERED,
        _dec(30, 13, 4),
    )


_ZARA_TODAY = Eta(date(2026, 12, 30), date(2026, 12, 30))


def _zara_tracker(kind: MailKind, time: datetime) -> Step:
    """Return 17TRACK's news of Paack's package."""
    news = contribution(
        "17t:paack",
        kind=kind,
        time=time,
        carrier="paack",
        number=PAACK_NUMBER,
        source=Source.SEVENTEENTRACK,
        label="17track",
    )
    news.origin.message = None
    return time, news


def _zara_other_package(time: datetime) -> Step:
    """Return another carrier's "delivered" for a package naming the shop."""
    mail = contribution(
        "msg:c6#0",
        kind=MailKind.DELIVERED,
        time=time,
        carrier="ctt",
        number=S10_2,
        merchant="ZARA",
        label="ctt.pt",
    )
    return time, mail


def _zara_after(case: str) -> Step:
    """Return later news that doesn't fit Zara's "delivered" of 13:04."""
    if case == "ready-for-pickup-read-late":
        ready = _paack_notice(3, MailKind.READY_FOR_PICKUP, _dec(30, 12))
        return _read_at(ready, _dec(30, 14))
    if case == "attempted-after-it":
        return _paack_notice(3, MailKind.ATTEMPTED, _dec(30, 13, 20))
    if case == "out-again-the-next-day":
        tomorrow = Eta(date(2026, 12, 31), date(2026, 12, 31))
        return _paack_notice(3, MailKind.OUT_FOR_DELIVERY, _dec(31, 8), eta=tomorrow)
    if case == "carrier-s-out-50-minutes-after-it":
        return _paack_notice(
            3, MailKind.OUT_FOR_DELIVERY, _dec(30, 13, 54), eta=_ZARA_TODAY
        )
    return _read_at(_zara(3, MailKind.SHIPPED, _dec(29, 19)), _dec(30, 20))


@pytest.mark.parametrize(
    ("case", "status"),
    [
        ("ready-for-pickup-read-late", ParcelStatus.READY_FOR_PICKUP),
        ("attempted-after-it", ParcelStatus.ATTEMPTED),
        ("out-again-the-next-day", ParcelStatus.OUT_FOR_DELIVERY),
        ("carrier-s-out-50-minutes-after-it", ParcelStatus.OUT_FOR_DELIVERY),
        ("order-sent-twice-read-late", ParcelStatus.OUT_FOR_DELIVERY),
    ],
)
def test_zara_s_delivered_opens_again_when_later_news_doesn_t_fit(
    case: str, status: ParcelStatus
) -> None:
    """The package Zara's "delivered" closed opens again, for good, once
    later news says it hasn't come: its own, read late or timed after it (a
    carrier's "out for delivery" more than 30 minutes after it), or the
    order's second "sent", read late (#56). The e-mail stays a note."""
    data, waiting, again = _play(*_bought(), _out(), _zara_came(), _zara_after(case))

    package = _holder(data, "msg:p1#0")
    assert package.state.status is status
    assert "msg:z9#0" in package.origins
    assert not package.origins["msg:z9#0"].order_came
    assert not waiting
    assert not again.changed


@pytest.mark.parametrize(
    "case",
    [
        "tracker-s-out-50-minutes-after-it",
        "another-package-came-later-that-day",
        "order-s-second-package-sent-after-it",
    ],
)
def test_zara_s_delivered_holds_by_what_was_known_then(case: str) -> None:
    """What comes after Zara's "delivered" doesn't open the package, nor
    keep Zara's e-mail, read late, from closing it (#56): a tracker's "out
    for delivery" within 90 minutes, as its clock may be an hour off (#53);
    another package of the shop that came later that day; the order's second
    package, sent the next day."""
    steps = [*_bought(), _out()]
    if case == "tracker-s-out-50-minutes-after-it":
        steps += [
            _zara_came(),
            _zara_tracker(MailKind.OUT_FOR_DELIVERY, _dec(30, 13, 54)),
        ]
    elif case == "another-package-came-later-that-day":
        steps += [
            _zara_other_package(_dec(30, 17)),
            _read_at(_zara_came(), _dec(30, 18)),
        ]
    else:
        steps += [
            _zara(3, MailKind.SHIPPED, _dec(31, 10)),
            _read_at(_zara_came(), _dec(31, 12)),
        ]

    data, waiting, again = _play(*steps)

    package = _holder(data, "msg:p1#0")
    assert (package.state.status, package.state.delivered_at) == (
        ParcelStatus.DELIVERED,
        _dec(30, 13, 4),
    )
    assert package.origins["msg:z9#0"].order_came
    assert not waiting
    assert not again.changed


def test_reconciling_names_the_package_it_opened_again() -> None:
    """The package and the e-mail whose news it was go in
    ``Reconciled.reopened``, once (#56)."""
    data, _waiting, _again = _play(*_bought(), _out(), _zara_came())
    package = _holder(data, "msg:p1#0")
    attempted = _paack_notice(3, MailKind.ATTEMPTED, _dec(30, 13, 20))[1]
    apply_contribution(data, attempted, _dec(30, 13, 21))

    result = reconcile(data, _dec(30, 13, 22))

    assert result.reopened == {package.id: {"msg:z9#0"}}
    assert package.id in result.changed
    assert not reconcile(data, _dec(30, 13, 23)).reopened


def test_undo_says_zara_s_delivered_didn_t_come() -> None:
    """Undo takes back a close only Zara's news made: the package is out for
    delivery again, and Zara's "delivered", read again, waits in Needs
    review. Once the carrier says it came, Undo is refused (#56)."""
    data, _waiting, _again = _play(*_bought(), _out(), _zara_came())
    package = _holder(data, "msg:p1#0")

    undo_delivery(data, package.id, _dec(30, 14))

    assert package.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert package.delivery_rejected
    assert not package.origins["msg:z9#0"].order_came
    remove_message(data, "z9", _dec(30, 15))
    assert held_order_news(data, _zara_came()[1])
    carrier = _paack_notice(3, MailKind.DELIVERED, _dec(31, 11))[1]
    apply_contribution(data, carrier, _dec(31, 11))
    assert package.state.status is ParcelStatus.DELIVERED
    with pytest.raises(DedupError, match="no_delivery_to_undo"):
        undo_delivery(data, package.id, _dec(31, 12))
