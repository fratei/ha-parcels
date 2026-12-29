"""A number one parcel has as its tracking number and another as an order (#32).

A shop's e-mail, or the local AI's reading of a carrier's, may give the
carrier's tracking number as an order number. Made-up shops and numbers.
"""

from __future__ import annotations

import dataclasses
from datetime import date
import itertools

import pytest

from custom_components.parcels.const import MailKind, ParcelStatus
from custom_components.parcels.dedup import (
    AI_ORDER_REPAIR_KEY,
    NUMBER_REPAIR_KEY,
    REASON_SAME_NUMBER,
    Contribution,
    apply_contribution,
    join_keys,
    reconcile,
    repair_store,
    split_parcel,
    tracking_format,
)
from custom_components.parcels.models import (
    ParcelsData,
    ReviewItem,
    Source,
    Suggestion,
)
from custom_components.parcels.parsers.base import Eta
from custom_components.parcels.views import Viewer

from .factories import T0, at, contribution

GLS_NUMBER = "12345678901"
OTHER_GLS_NUMBER = "10987654321"
# GLS's 12-digit numbers: the first with its check digit, the second without.
GLS_12 = "123456789011"
GLS_12_UNCHECKED = "123456789012"
OTHER_GLS_12 = "109876543211"
SHOP_ORDER = "EX-1001"
CTT_NUMBER = "RR123456785PT"
# No carrier's format: only the user can tell it's the same parcel.
LOOSE_NUMBER = "KX20481632"
TOMORROW = Eta(start=date(2026, 11, 5), end=date(2026, 11, 5))


def shop_shipped(**kwargs: object) -> Contribution:
    """The shop's e-mail: shipped with GLS, with the tracking number."""
    values: dict[str, object] = {
        "time": T0,
        "carrier": "gls",
        "number": GLS_NUMBER,
        "merchant": "Exemplo Store",
        "orders": (SHOP_ORDER,),
        "source": Source.AI,
        "label": "exemplostore.com",
    }
    values.update(kwargs)
    return contribution("msg:shop#0", **values)  # type: ignore[arg-type]


def carrier_news(
    name: str = "gls", *, hours: float = 72, **kwargs: object
) -> Contribution:
    """The local AI's reading of a carrier's e-mail: the number as an order."""
    values: dict[str, object] = {
        "kind": MailKind.IN_TRANSIT,
        "carrier": "gls",
        "merchant": "Exemplostore.com",
        "orders": (GLS_NUMBER,),
        "eta": TOMORROW,
        "source": Source.AI,
        "label": "gls-portugal.com",
    }
    values.update(kwargs)
    return contribution(f"msg:{name}#0", time=at(hours=hours), **values)  # type: ignore[arg-type]


def one_parcel(data: ParcelsData) -> None:
    """Assert the e-mails made one parcel, with the carrier's number."""
    ((parcel_id, parcel),) = data.parcels.items()
    assert parcel.id == parcel_id
    assert parcel.auto_merged is None
    state = parcel.state
    assert state.tracking_number == GLS_NUMBER
    assert state.carrier == "gls"
    assert state.eta == TOMORROW


def test_the_carrier_s_news_joins_the_shop_s_parcel() -> None:
    """The shop's parcel first: the carrier's news, its number as an order,
    joins it as by its tracking number, not as a guess."""
    data = ParcelsData()
    shop = apply_contribution(data, shop_shipped(), T0)

    applied = apply_contribution(data, carrier_news(), at(hours=72))

    assert applied.parcel_id == shop.parcel_id
    assert applied.auto_merged is None
    one_parcel(data)
    assert not reconcile(data, at(hours=73)).suggestions


def test_the_shop_s_news_joins_the_carrier_s_parcel() -> None:
    """The other order of arrival makes the same parcel."""
    data = ParcelsData()
    carrier = apply_contribution(data, carrier_news(hours=0), T0)

    applied = apply_contribution(data, shop_shipped(time=at(hours=1)), at(hours=1))

    assert applied.parcel_id == carrier.parcel_id
    one_parcel(data)


def made_apart(data: ParcelsData, *items: Contribution) -> list[str]:
    """Give each e-mail a parcel of its own, as earlier releases did."""
    ids: list[str] = []
    for item in items:
        alone = ParcelsData()
        parcel_id = apply_contribution(alone, item, item.origin.time).parcel_id
        assert parcel_id is not None
        data.parcels[parcel_id] = alone.parcels[parcel_id]
        ids.append(parcel_id)
    return ids


@pytest.mark.parametrize("shop_first", [True, False])
def test_reconcile_joins_a_pair_made_apart(shop_first: bool) -> None:
    """A pair an earlier release left apart joins, the younger parcel into
    the older, and the next reconcile finds nothing more to do."""
    data = ParcelsData()
    items = (
        (shop_shipped(), carrier_news())
        if shop_first
        else (carrier_news(hours=0), shop_shipped(time=at(hours=1)))
    )
    older, younger = made_apart(data, *items)

    result = reconcile(data, at(hours=73))

    assert result.removed == {younger}
    assert list(data.parcels) == [older]
    one_parcel(data)
    assert not reconcile(data, at(hours=74)).removed


def test_the_repair_joins_old_pairs_once() -> None:
    """Version 8's repair joins pairs of any age, as the e-mails would join
    now, counts them for the diagnostics, and finds nothing the next time."""
    data = ParcelsData()
    made_apart(data, shop_shipped(), carrier_news())
    # Months ago: too old for reconciling.
    for parcel in data.parcels.values():
        for origin in parcel.origins.values():
            origin.time = origin.time.replace(year=2025)
        for event in parcel.events:
            event.time = event.time.replace(year=2025)
        parcel.touch(at(days=200))

    repair_store(data, at(days=200), since=6)

    assert data.engine[NUMBER_REPAIR_KEY] == {"parcels": 1}
    assert len(data.parcels) == 1
    repair_store(data, at(days=201), since=7)
    assert data.engine[NUMBER_REPAIR_KEY] == {"parcels": 0}
    assert len(data.parcels) == 1


@pytest.mark.parametrize(
    "news",
    [
        # Another carrier's.
        {"carrier": "dpd"},
        # The shop's own reference, not the number.
        {"orders": (), "reference": "EX-2002"},
        # Another tracking number of its own, in a shop's e-mail: a carrier's
        # own e-mail naming the parcel by both numbers joins (#37).
        {
            "orders": (GLS_NUMBER,),
            "number": OTHER_GLS_NUMBER,
            "label": "exemplostore.com",
        },
        # Another order besides.
        {"orders": (GLS_NUMBER, "EX-3003"), "merchant": "Exemplo Store"},
    ],
    ids=["other carrier", "other reference", "other number", "other order"],
)
def test_nothing_else_may_tell_them_apart(news: dict[str, object]) -> None:
    """The same number joins nothing when anything else says they differ,
    neither as the e-mails come nor in the repair."""
    data = ParcelsData()
    apply_contribution(data, shop_shipped(), T0)
    apply_contribution(data, carrier_news(**news), at(hours=72))
    assert len(data.parcels) == 2

    result = reconcile(data, at(hours=73))
    repair_store(data, at(hours=74), since=6)

    assert len(data.parcels) == 2
    assert not result.suggestions
    assert data.engine[NUMBER_REPAIR_KEY] == {"parcels": 0}


def test_a_reference_joins_as_an_order_does() -> None:
    """A shop's reference for the shipment that is the carrier's number."""
    data = ParcelsData()
    apply_contribution(data, shop_shipped(), T0)

    apply_contribution(
        data, carrier_news(orders=(), reference=GLS_NUMBER), at(hours=72)
    )

    one_parcel(data)


def test_a_number_in_no_carrier_s_format_is_suggested() -> None:
    """Only the user can say whether a number without a carrier's format is
    the same parcel's: suggested, and accepted, one parcel."""
    data = ParcelsData()
    tracked = apply_contribution(
        data, shop_shipped(carrier=None, number=LOOSE_NUMBER), T0
    ).parcel_id
    ordered = apply_contribution(
        data, carrier_news(carrier=None, orders=(LOOSE_NUMBER,)), at(hours=72)
    ).parcel_id
    assert tracked != ordered

    (suggestion,) = reconcile(data, at(hours=73)).suggestions

    assert suggestion.reason == REASON_SAME_NUMBER
    assert (suggestion.parcel_id, suggestion.candidates) == (tracked, (ordered,))
    assert not tracking_format(LOOSE_NUMBER, None)
    assert tracking_format(GLS_NUMBER, "gls")
    assert tracking_format(CTT_NUMBER, None)


def test_split_keeps_them_apart() -> None:
    """Joined as by a key, they can still be split, and stay apart: read
    again, and with more e-mails giving the number as an order."""
    data = ParcelsData()
    shop = apply_contribution(data, shop_shipped(), T0).parcel_id
    news = carrier_news()
    apply_contribution(data, news, at(hours=72))
    assert shop is not None

    new = split_parcel(data, shop, [news.origin.id], at(hours=73))
    apply_contribution(data, carrier_news(), at(hours=74))
    again = apply_contribution(data, carrier_news("gls2", hours=75), at(hours=75))
    reconcile(data, at(hours=76))

    assert set(data.parcels) == {shop, new.id}
    assert again.parcel_id == new.id
    assert not data.parcels[shop].auto_merged


def test_the_number_is_a_join_key_of_the_parcel_with_it_as_an_order() -> None:
    """So nobody may give a parcel the number of someone else's private
    parcel that has it as an order (see services.key_check)."""
    data = ParcelsData()
    parcel_id = apply_contribution(data, carrier_news(hours=0), T0).parcel_id
    assert parcel_id is not None

    assert ("number", GLS_NUMBER) in join_keys(data.parcels[parcel_id])


JJD_NUMBER = "JJD000390001234567890"


def typed(number: str, carrier: str | None) -> Contribution:
    """A parcel the user adds by hand, with the number and carrier typed."""
    item = contribution(
        "man:p_typed",
        time=at(hours=1),
        carrier=carrier,
        number=number,
        merchant="Exemplo Store",
        source=Source.MANUAL,
    )
    item.origin.message = None
    item.origin.confirmed = True
    return item


@pytest.mark.parametrize(
    ("carrier", "joins"),
    [("dhl", True), ("other", False), (None, False)],
    ids=["dhl", "other", "none"],
)
def test_a_typed_number_joins_only_in_its_carrier_s_format(
    carrier: str | None, joins: bool
) -> None:
    """A typed number joins the parcel of a shop's e-mail that gives it as its
    order in the carrier's format; with "Other", only in a format whose check
    digit proves it. Otherwise the user says (#32)."""
    data = ParcelsData()
    shop = apply_contribution(
        data,
        contribution(
            "msg:shop#0", time=T0, merchant="Exemplo Store", orders=(JJD_NUMBER,)
        ),
        T0,
    ).parcel_id

    applied = apply_contribution(data, typed(JJD_NUMBER, carrier), at(hours=1))
    suggestions = reconcile(data, at(hours=2)).suggestions

    assert (applied.parcel_id == shop) is joins
    assert len(data.parcels) == (1 if joins else 2)
    if joins:
        assert not suggestions
    else:
        (suggestion,) = suggestions
        assert suggestion.reason == REASON_SAME_NUMBER
        assert (suggestion.parcel_id, suggestion.candidates) == (
            applied.parcel_id,
            (shop,),
        )


def test_a_typed_number_with_a_check_digit_joins_with_other() -> None:
    """With "Other", a number whose check digit proves it joins (#32)."""
    data = ParcelsData()
    shop = apply_contribution(
        data,
        contribution(
            "msg:shop#0", time=T0, merchant="Exemplo Store", orders=(CTT_NUMBER,)
        ),
        T0,
    ).parcel_id

    applied = apply_contribution(data, typed(CTT_NUMBER, "other"), at(hours=1))

    assert applied.parcel_id == shop
    assert data.parcels[shop].state.tracking_number == CTT_NUMBER


# -- An order in two packages (#32): which one is the user's to say ---------------


def two_packages(shop: str = "Loja Exemplo") -> Contribution:
    """The shop's e-mail, as the local AI reads it: one order sent in two GLS
    packages, both numbers given as orders."""
    return contribution(
        "msg:shop2#0",
        time=at(hours=2),
        carrier="gls",
        merchant=shop,
        orders=(GLS_NUMBER, OTHER_GLS_NUMBER, SHOP_ORDER),
        source=Source.AI,
        label="loja.example",
    )


def package(name: str, number: str, shop: str, hours: float) -> Contribution:
    """A GLS e-mail with its tracking number, naming the shop that sent it."""
    return contribution(
        f"msg:{name}#0",
        kind=MailKind.IN_TRANSIT,
        time=at(hours=hours),
        carrier="gls",
        number=number,
        merchant=shop,
        label="gls-portugal.com",
    )


def origin_sets(data: ParcelsData) -> set[frozenset[str]]:
    return {frozenset(parcel.origins) for parcel in data.parcels.values()}


TRIO_APART = {
    frozenset({"msg:p1#0"}),
    frozenset({"msg:p2#0"}),
    frozenset({"msg:shop2#0"}),
}


@pytest.mark.parametrize("order", list(itertools.permutations(("p1", "p2", "shop"))))
@pytest.mark.parametrize("same_shop", [False, True])
def test_an_order_in_two_packages_joins_neither_in_any_order(
    order: tuple[str, ...], same_shop: bool
) -> None:
    """An e-mail naming two packages' numbers as its orders may be either:
    three parcels in every order of arrival, never one. When the carriers
    name the same shop, the user is asked about each package; when they
    name different shops, it's neither for sure."""
    shops = (
        ("Loja Exemplo", "Loja Exemplo")
        if same_shop
        else ("Livros Exemplo", "Moda Exemplo")
    )
    items = {
        "p1": package("p1", GLS_NUMBER, shops[0], 0),
        "p2": package("p2", OTHER_GLS_NUMBER, shops[1], 1),
        "shop": two_packages(),
    }
    data = ParcelsData()
    for name in order:
        apply_contribution(data, items[name], at(hours=3))

    result = reconcile(data, at(hours=4))

    assert origin_sets(data) == TRIO_APART
    offered = {
        (
            frozenset(data.parcels[item.parcel_id].origins),
            frozenset(o for pid in item.candidates for o in data.parcels[pid].origins),
        )
        for item in result.suggestions
        if item.reason == REASON_SAME_NUMBER
    }
    assert offered == (
        {
            (frozenset({"msg:p1#0"}), frozenset({"msg:shop2#0"})),
            (frozenset({"msg:p2#0"}), frozenset({"msg:shop2#0"})),
        }
        if same_shop
        else set()
    )


def test_the_repair_leaves_an_order_in_two_packages_apart() -> None:
    """Version 8's repair joins what the live rule joins: nothing here."""
    data = ParcelsData()
    made_apart(
        data,
        package("p1", GLS_NUMBER, "Livros Exemplo", 0),
        package("p2", OTHER_GLS_NUMBER, "Moda Exemplo", 1),
        two_packages(),
    )

    repair_store(data, at(hours=3), since=7)

    assert data.engine[NUMBER_REPAIR_KEY] == {"parcels": 0}
    assert origin_sets(data) == TRIO_APART


def test_one_package_of_an_order_in_two_still_isnt_joined() -> None:
    """Before the other package's e-mail comes, the order still names two
    packages: the first isn't joined either, as it wouldn't be later."""
    data = ParcelsData()
    apply_contribution(data, two_packages(), at(hours=2))
    apply_contribution(data, package("p1", GLS_NUMBER, "Loja Exemplo", 3), at(hours=3))
    reconcile(data, at(hours=4))

    assert origin_sets(data) == {frozenset({"msg:p1#0"}), frozenset({"msg:shop2#0"})}


# -- A private parcel and someone else's mailbox (#32) ---------------------------


SAM, ALEX = "person.sam", "person.alex"


def sams_private_order() -> Contribution:
    """Sam's shop e-mail giving the GLS number as its order, kept private."""
    return contribution(
        "msg:gift#0",
        time=T0,
        carrier="gls",
        merchant="Exemplo Store",
        orders=(GLS_NUMBER,),
        owner=SAM,
        private=True,
        label="exemplostore.com",
    )


def alexs_gls_news(hours: float = 72) -> Contribution:
    """The GLS e-mail in Alex's mailbox, with the tracking number."""
    return contribution(
        "msg:alexgls#0",
        kind=MailKind.IN_TRANSIT,
        time=at(hours=hours),
        carrier="gls",
        number=GLS_NUMBER,
        owner=ALEX,
        label="gls-portugal.com",
    )


def check_private_joined(data: ParcelsData) -> None:
    """One parcel, still Sam's alone: Alex sees "Private parcel" (#33)."""
    (parcel,) = data.parcels.values()
    assert set(parcel.origins) == {"msg:gift#0", "msg:alexgls#0"}
    assert parcel.private
    assert parcel.state.owners == (SAM,)
    assert parcel.state.tracking_number == GLS_NUMBER
    assert Viewer(is_admin=False, persons=frozenset({SAM})).can_see(parcel)
    assert not Viewer(is_admin=True, persons=frozenset({ALEX})).can_see(parcel)


@pytest.mark.parametrize("private_first", [True, False])
def test_a_private_parcel_joins_someone_elses_email_without_them(
    private_first: bool,
) -> None:
    """Sam's private parcel gives the number of a GLS e-mail in Alex's mailbox
    as its order: they're one parcel, in either order of arrival, and Alex's
    e-mail doesn't make Alex one of its people (#33)."""
    data = ParcelsData()
    items = (
        (sams_private_order(), alexs_gls_news())
        if private_first
        else (alexs_gls_news(hours=0), sams_private_order())
    )
    for item in items:
        apply_contribution(data, item, at(hours=72))

    check_private_joined(data)
    assert not reconcile(data, at(hours=73)).suggestions


def test_the_repair_joins_a_private_parcel_without_someone_elses_people() -> None:
    """Version 8's repair joins them too, Sam's alone (#33)."""
    data = ParcelsData()
    made_apart(data, sams_private_order(), alexs_gls_news())

    repair_store(data, at(hours=73), since=7)

    assert data.engine[NUMBER_REPAIR_KEY] == {"parcels": 1}
    check_private_joined(data)


def test_a_private_parcel_joins_its_owners_email() -> None:
    """The GLS e-mail in Sam's own mailbox joins Sam's private parcel."""
    data = ParcelsData()
    apply_contribution(data, sams_private_order(), T0)
    news = dataclasses.replace(
        alexs_gls_news(),
        origin=dataclasses.replace(alexs_gls_news().origin, owners=(SAM,)),
    )

    apply_contribution(data, news, at(hours=72))

    (parcel,) = data.parcels.values()
    assert parcel.private
    assert parcel.state.tracking_number == GLS_NUMBER


# -- Repair 9: the AI's GLS orders that are tracking numbers (#35) -------------


def test_the_repair_makes_the_ai_s_checked_order_the_tracking_number() -> None:
    """Version 9's repair: the local AI gave GLS's 12-digit number, check digit
    right, as an order: it becomes the tracking number, with GLS's link,
    once, and counts for the diagnostics (#35)."""
    data = ParcelsData()
    (parcel_id,) = made_apart(data, carrier_news(orders=(GLS_12,)))

    repair_store(data, at(hours=73), since=8)

    parcel = data.parcels[parcel_id]
    ((origin),) = parcel.origins.values()
    assert (origin.tracking_number, origin.order_numbers) == (GLS_12, ())
    assert (parcel.state.tracking_number, parcel.state.carrier) == (GLS_12, "gls")
    assert parcel.state.tracking_url == f"https://gls-group.com/track/{GLS_12}"
    counts = {"parcels": 1, "answers": 0, "joined": 0}
    assert data.engine[AI_ORDER_REPAIR_KEY] == counts
    repair_store(data, at(hours=74), since=8)
    assert data.engine[AI_ORDER_REPAIR_KEY] == {"parcels": 0, "answers": 0, "joined": 0}
    assert origin.tracking_number == GLS_12


@pytest.mark.parametrize(
    "news",
    [
        {"orders": (GLS_NUMBER,)},
        {"orders": (GLS_12_UNCHECKED,)},
        {"orders": (GLS_12,), "carrier": None},
        {"orders": (GLS_12,), "source": Source.PARSER},
        {"orders": (GLS_12, OTHER_GLS_12)},
        {"orders": (GLS_12,), "number": OTHER_GLS_NUMBER},
    ],
    ids=["11-digits", "unchecked", "no-carrier", "parser", "two", "own-number"],
)
def test_the_repair_leaves_other_orders(news: dict[str, object]) -> None:
    """Only the local AI's, with its carrier, the one checked order of a
    reading without a tracking number of its own (#35)."""
    data = ParcelsData()
    (parcel_id,) = made_apart(data, carrier_news(**news))
    before = data.parcels[parcel_id].as_dict()

    repair_store(data, at(hours=73), since=8)

    assert data.parcels[parcel_id].as_dict() == before
    assert data.engine[AI_ORDER_REPAIR_KEY]["parcels"] == 0


@pytest.mark.parametrize("source", [Source.PARSER, Source.AI])
def test_the_repair_joins_what_has_or_gives_the_number(source: Source) -> None:
    """Now the number is the tracking number, the one other parcel that gives
    it as an order joins, as #32 joins them (#35). The shop's e-mail keeps
    it as its order, whether a parser or the local AI read it: GLS's check
    digit counts only in GLS's own e-mails."""
    data = ParcelsData()
    news, shop = made_apart(
        data,
        carrier_news(orders=(GLS_12,), hours=0),
        shop_shipped(number=None, orders=(GLS_12,), time=at(hours=1), source=source),
    )

    repair_store(data, at(hours=73), since=8)

    assert list(data.parcels) == [news]
    assert data.parcels[news].state.tracking_number == GLS_12
    counts = {"parcels": 1, "answers": 0, "joined": 1}
    assert data.engine[AI_ORDER_REPAIR_KEY] == counts
    assert shop not in data.parcels
    assert data.parcels[news].origins["msg:shop#0"].order_numbers == (GLS_12,)


def test_the_repair_leaves_a_shop_s_order_that_passes_gls_check_digit() -> None:
    """A shop's order number passes GLS's check digit one time in 10: the
    local AI's reading of the shop's own e-mail, naming GLS, keeps it as
    its order, labelled or not, and the answers waiting too (#35)."""
    data = ParcelsData()
    (parcel_id,) = made_apart(
        data, shop_shipped(number=None, orders=("400012345677",), time=at(hours=1))
    )
    before = data.parcels[parcel_id].as_dict()
    data.review["r1"] = ReviewItem(
        id="r1",
        created=T0,
        message="m-r1",
        received=T0,
        sender="Exemplo Store <encomendas@exemplostore.com>",
        sender_domain="exemplostore.com",
        subject="A sua encomenda foi enviada",
        mailbox="entry",
        owner="person.one",
        reason="ai_suggestion",
        authenticated=True,
        source=Source.AI,
        suggestion=Suggestion(
            kind=MailKind.SHIPPED, carrier="gls", order_numbers=("400012345677",)
        ),
    )

    repair_store(data, at(hours=73), since=8)

    assert data.parcels[parcel_id].as_dict() == before
    assert data.review["r1"].suggestion.order_numbers == ("400012345677",)
    assert data.review["r1"].suggestion.tracking_numbers == ()
    assert data.engine[AI_ORDER_REPAIR_KEY] == {
        "parcels": 0,
        "answers": 0,
        "joined": 0,
    }


def test_the_repair_fixes_an_answer_waiting_in_needs_review() -> None:
    """An AI answer waiting in "Needs review" gives the number as its
    tracking number when accepted (#35)."""
    data = ParcelsData()
    data.review["r1"] = ReviewItem(
        id="r1",
        created=T0,
        message="m-r1",
        received=T0,
        sender="GLS PT Informa <noreply@gls-portugal.com>",
        sender_domain="gls-portugal.com",
        subject="Que comece a contagem decrescente!",
        mailbox="entry",
        owner="person.one",
        reason="ai_suggestion",
        authenticated=True,
        source=Source.AI,
        suggestion=Suggestion(
            kind=MailKind.IN_TRANSIT, carrier="gls", order_numbers=(GLS_12, SHOP_ORDER)
        ),
    )

    repair_store(data, at(hours=1), since=8)

    suggestion = data.review["r1"].suggestion
    assert suggestion is not None
    assert (suggestion.tracking_numbers, suggestion.order_numbers) == (
        (GLS_12,),
        (SHOP_ORDER,),
    )
    assert data.engine[AI_ORDER_REPAIR_KEY] == {"parcels": 0, "answers": 1, "joined": 0}


# -- A carrier's own e-mail naming the parcel by two numbers (#37) ---------------

# GLS Portugal's number for the parcel, after "N.º de seguimento GLS"; its
# "pedido" is the number the shop and GLS abroad know it by.
GLS_LOCAL = "1234567890"
OTHER_GLS_LOCAL = "1098765432"


def gls_notice(
    name: str = "gls",
    *,
    hours: float = 72,
    local: str = GLS_LOCAL,
    order: str = GLS_NUMBER,
    kind: MailKind = MailKind.IN_TRANSIT,
    **kwargs: object,
) -> Contribution:
    """GLS Portugal's own notice, as the parser reads it: its tracking
    number, and the parcel's other number as its "pedido"."""
    values: dict[str, object] = {
        "kind": kind,
        "carrier": "gls",
        "number": local,
        "merchant": "Exemplostore.com",
        "orders": (order,),
        "eta": TOMORROW,
        "label": "gls-portugal.com",
    }
    values.update(kwargs)
    return contribution(f"msg:{name}#0", time=at(hours=hours), **values)  # type: ignore[arg-type]


def shop_package(name: str, number: str, hours: float) -> Contribution:
    """A shop's e-mail giving GLS's number of one of its packages."""
    return contribution(
        f"msg:{name}#0",
        time=at(hours=hours),
        carrier="gls",
        number=number,
        merchant="Exemplo Store",
        orders=(SHOP_ORDER,),
        label="exemplostore.com",
    )


def one_gls_parcel(data: ParcelsData, *, shop: bool = False) -> None:
    """Assert one parcel, not a guess, showing GLS Portugal's number and
    still found by the other: its order, or once the ``shop``'s own order is
    known, a reference (#54)."""
    ((_, parcel),) = data.parcels.items()
    assert parcel.auto_merged is None
    state = parcel.state
    assert (state.tracking_number, state.carrier) == (GLS_LOCAL, "gls")
    if shop:
        assert (state.order_numbers, state.references) == ((SHOP_ORDER,), (GLS_NUMBER,))
    else:
        assert GLS_NUMBER in state.order_numbers


@pytest.mark.parametrize("shop_first", [True, False])
def test_gls_s_own_notice_joins_the_shop_s_parcel(shop_first: bool) -> None:
    """The shop gives GLS's number as the tracking number; GLS's own notice
    gives its Portuguese number and that one as its "pedido": one parcel in
    either order of arrival, as by a key (#37)."""
    data = ParcelsData()
    items = (
        (shop_shipped(), gls_notice())
        if shop_first
        else (gls_notice(hours=0), shop_shipped(time=at(hours=1)))
    )
    first = apply_contribution(data, items[0], items[0].origin.time).parcel_id

    applied = apply_contribution(data, items[1], items[1].origin.time)

    assert applied.parcel_id == first
    assert applied.auto_merged is None
    one_gls_parcel(data, shop=True)
    assert not reconcile(data, at(hours=73)).suggestions


def test_gls_s_notices_by_either_number_make_one_parcel() -> None:
    """A countdown known only by its subject's number, then the notices with
    both numbers: one parcel, delivered (#37)."""
    data = ParcelsData()
    for item in (
        gls_notice("countdown", hours=0, number=GLS_NUMBER, orders=()),
        gls_notice("ofd", hours=20, kind=MailKind.OUT_FOR_DELIVERY),
        gls_notice("delivered", hours=24, kind=MailKind.DELIVERED, eta=None),
    ):
        apply_contribution(data, item, item.origin.time)
        reconcile(data, item.origin.time)

    one_gls_parcel(data)
    (parcel,) = data.parcels.values()
    assert parcel.state.status is ParcelStatus.DELIVERED


@pytest.mark.parametrize("misread_first", [True, False])
def test_reconcile_joins_the_notice_0_7_1_misread(misread_first: bool) -> None:
    """0.7.1 took the out-for-delivery notice's "encomenda" for its tracking
    number: reconciling joins that parcel and the one with GLS's own number,
    the younger into the older (#37)."""
    data = ParcelsData()
    misread = gls_notice(
        "ofd", hours=20, kind=MailKind.OUT_FOR_DELIVERY, number=GLS_NUMBER, orders=()
    )
    countdown = gls_notice("countdown", hours=0)
    items = (misread, countdown) if misread_first else (countdown, misread)
    made = dict(zip(("first", "second"), made_apart(data, *items), strict=True))
    older = made["second" if misread_first else "first"]
    younger = made["first" if misread_first else "second"]

    result = reconcile(data, at(hours=21))

    assert result.removed == {younger}
    assert list(data.parcels) == [older]
    one_gls_parcel(data)
    assert data.parcels[older].state.status is ParcelStatus.OUT_FOR_DELIVERY


@pytest.mark.parametrize(
    "order", list(itertools.permutations(("shop1", "shop2", "gls1", "gls2")))
)
def test_two_gls_parcels_of_one_shop_stay_two(order: tuple[str, ...]) -> None:
    """Two packages of one order, each with its two numbers: two parcels, in
    every order of arrival (#37)."""
    items = {
        "shop1": shop_package("shop1", GLS_NUMBER, 0),
        "shop2": shop_package("shop2", OTHER_GLS_NUMBER, 1),
        "gls1": gls_notice("gls1", hours=2),
        "gls2": gls_notice(
            "gls2", hours=3, local=OTHER_GLS_LOCAL, order=OTHER_GLS_NUMBER
        ),
    }
    data = ParcelsData()
    for name in order:
        apply_contribution(data, items[name], at(hours=4))
    reconcile(data, at(hours=5))

    assert origin_sets(data) == {
        frozenset({"msg:shop1#0", "msg:gls1#0"}),
        frozenset({"msg:shop2#0", "msg:gls2#0"}),
    }


@pytest.mark.parametrize(
    "shop",
    [{"carrier": "dpd"}, {"number": OTHER_GLS_NUMBER}],
    ids=["other carrier", "other number"],
)
def test_gls_s_notice_joins_no_other_parcel(shop: dict[str, object]) -> None:
    """Another carrier's parcel with that number, or another GLS number,
    stays apart, and isn't suggested (#37)."""
    data = ParcelsData()
    apply_contribution(data, shop_shipped(**shop), T0)
    apply_contribution(data, gls_notice(), at(hours=72))

    result = reconcile(data, at(hours=73))

    assert len(data.parcels) == 2
    assert not result.suggestions


def test_a_shop_s_two_numbers_join_nothing() -> None:
    """Only the carrier's own e-mail names one parcel by two numbers: a
    shop's e-mail with another tracking number and the number as its order
    stays apart (#37)."""
    data = ParcelsData()
    apply_contribution(data, shop_shipped(), T0)
    apply_contribution(data, gls_notice(label="exemplostore.com"), at(hours=72))

    reconcile(data, at(hours=73))

    assert len(data.parcels) == 2


def test_split_keeps_gls_s_numbers_apart() -> None:
    """Split, they stay apart, also when GLS sends more news (#37)."""
    data = ParcelsData()
    shop = apply_contribution(data, shop_shipped(), T0).parcel_id
    notice = gls_notice()
    apply_contribution(data, notice, at(hours=72))
    assert shop is not None

    new = split_parcel(data, shop, [notice.origin.id], at(hours=73))
    again = apply_contribution(data, gls_notice("gls2", hours=74), at(hours=74))
    reconcile(data, at(hours=75))

    assert set(data.parcels) == {shop, new.id}
    assert again.parcel_id == new.id


@pytest.mark.parametrize("private_first", [True, False])
def test_a_private_parcel_joins_gls_s_notice_without_them(private_first: bool) -> None:
    """Sam's private parcel has GLS's number; GLS's notice in Alex's mailbox
    names it: one parcel, Sam's alone (#33, #37)."""
    data = ParcelsData()
    sams = contribution(
        "msg:gift#0",
        time=T0,
        carrier="gls",
        number=GLS_NUMBER,
        merchant="Exemplo Store",
        owner=SAM,
        private=True,
        label="exemplostore.com",
    )
    alexs = gls_notice("alexgls", hours=0 if not private_first else 72, owner=ALEX)
    for item in (sams, alexs) if private_first else (alexs, sams):
        apply_contribution(data, item, at(hours=72))

    (parcel,) = data.parcels.values()
    assert set(parcel.origins) == {"msg:gift#0", "msg:alexgls#0"}
    assert parcel.private
    assert parcel.state.owners == (SAM,)
    assert parcel.state.tracking_number == GLS_LOCAL
    assert not Viewer(is_admin=True, persons=frozenset({ALEX})).can_see(parcel)
