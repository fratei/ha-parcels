"""Tests for the Shopify store and Shop app e-mail parsers."""

from __future__ import annotations

from collections.abc import Callable
import dataclasses
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.parcels.const import CONFIDENCE_APPLY, MailKind
from custom_components.parcels.parsers import parse_message, tracking
from custom_components.parcels.parsers.base import (
    Eta,
    Link,
    MailMessage,
    ParseResult,
    SenderVerdict,
)
from custom_components.parcels.parsers.shopify import (
    parse_shop,
    parse_shopify,
    subject_order,
)

type Parse = Callable[[str], ParseResult]

STORES = {
    "pt": "Loja Exemplo",
    "es": "Tienda Ejemplo",
    "en": "Example Outfitters",
    "de": "Beispiel Laden",
    "fr": "Boutique Exemple",
    "it": "Negozio Esempio",
    "nl": "Winkel Voorbeeld",
}
ORDER_ITEMS = {
    "pt": ("Vela aromática de soja, lavanda", "Difusor de aromas em cerâmica"),
    "es": ("Taza de cerámica esmaltada", "Plato llano de gres"),
    "en": ("Merino Wool Beanie", "Waxed Cotton Jacket \u2013 M"),
    "de": ("Schneidebrett aus Eichenholz", "Leinen-Geschirrtuch, 2er-Set"),
    "fr": ("Carnet en papier recyclé A5", "Stylo plume en laiton"),
    "it": ("Caffè in grani, miscela classica 1 kg", "Moka in alluminio, 6 tazze"),
    "nl": ("Plantenpot van terracotta, 18 cm", "Gieter van gegalvaniseerd staal"),
}
# A shipping notification's items, each with its variant's first option (#39).
SHIPPED_ITEMS = {
    **ORDER_ITEMS,
    "pt": ("Vela aromática de soja, lavanda \u2013 200 g", ORDER_ITEMS["pt"][1]),
    "es": ("Taza de cerámica esmaltada \u2013 Azul", ORDER_ITEMS["es"][1]),
    "en": ("Merino Wool Beanie \u2013 Charcoal", "Waxed Cotton Jacket \u2013 M"),
    "de": ("Schneidebrett aus Eichenholz \u2013 Groß", ORDER_ITEMS["de"][1]),
    "fr": ("Carnet en papier recyclé A5 \u2013 Pointillé", ORDER_ITEMS["fr"][1]),
}


def _day(day: int) -> Eta:
    """Return a one-day estimate in November 2026."""
    return Eta(date(2026, 11, day), date(2026, 11, day))


@pytest.fixture
def parse(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> Parse:
    """Return a helper that parses a fixture with the parser for its folder."""

    def run(path: str) -> ParseResult:
        message = load_eml(f"{path}.eml")
        verdict = verdict_for(message)
        assert verdict.verified
        parser = parse_shop if path.startswith("shop/") else parse_shopify
        result = parser(message, verdict, tz)
        assert result is not None
        return result

    return run


def _assert_tracked(result: ParseResult, carrier: str, number: str) -> None:
    """Assert one shipment with a validated number and its tracking page."""
    [shipment] = result.shipments
    assert shipment.carrier == carrier
    assert shipment.tracking_number == number
    assert tracking.validate_tracking_number(number, carrier)
    assert shipment.tracking_url == tracking.tracking_url(carrier, number)
    assert shipment.kind is None
    assert shipment.order_numbers == result.order_numbers


@pytest.mark.parametrize(
    ("lang", "order", "eta"),
    [
        ("pt", "#1001", None),
        ("es", "#2047", _day(19)),
        ("en", "#1052", None),
        ("de", "#1203", None),
        ("fr", "#3310", None),
        ("it", "#4521", None),
        ("nl", "#5610", None),
    ],
)
def test_order_confirmation(
    parse: Parse, lang: str, order: str, eta: Eta | None
) -> None:
    """Order confirmations in every language have one ORDER shipment."""
    result = parse(f"shopify/order_{lang}")
    assert result.parser == "shopify"
    assert result.kind is MailKind.ORDER
    assert result.language == lang
    assert result.merchant == STORES[lang]
    assert result.order_numbers == (order,)
    assert result.items == ORDER_ITEMS[lang]
    assert result.confidence >= max(0.85, CONFIDENCE_APPLY)
    [shipment] = result.shipments
    assert shipment.kind is MailKind.ORDER
    assert shipment.eta == eta
    assert shipment.carrier is None
    assert shipment.tracking_number is None
    assert shipment.tracking_url is None
    assert shipment.order_numbers == (order,)
    assert shipment.items == ORDER_ITEMS[lang]


@pytest.mark.parametrize(
    ("lang", "order", "carrier", "number", "eta"),
    [
        ("pt", "#1001", "ctt", "RR123456785PT", None),
        ("es", "#2047", "dpd", "01906004718236", None),
        ("en", "#1052", "ups", "1Z999AA10123456784", _day(19)),
        ("de", "#1203", "dpd", "01906004718250", None),
        ("fr", "#3310", "colissimo", "CP718304267FR", None),
        ("it", "#4521", "ups", "1Z5R89390357567127", None),
        ("nl", "#5610", "postnl", "3SWVBX0451239", None),
    ],
)
def test_shipping_confirmation(
    parse: Parse, lang: str, order: str, carrier: str, number: str, eta: Eta | None
) -> None:
    """Shipping confirmations carry the carrier and its validated number."""
    result = parse(f"shopify/shipped_{lang}")
    assert result.kind is MailKind.SHIPPED
    assert result.language == lang
    assert result.merchant == STORES[lang]
    assert result.order_numbers == (order,)
    assert result.confidence >= 0.85
    _assert_tracked(result, carrier, number)
    [shipment] = result.shipments
    assert shipment.eta == eta
    assert shipment.event_time is None
    assert shipment.items == SHIPPED_ITEMS[lang]


@pytest.mark.parametrize(
    ("name", "kind", "order", "carrier", "number", "eta", "items"),
    [
        (
            "out_for_delivery_pt",
            MailKind.OUT_FOR_DELIVERY,
            "#1008",
            "ctt",
            "LA908172638PT",
            _day(19),
            ("Vela aromática de soja, baunilha",),
        ),
        (
            "out_for_delivery_es",
            MailKind.OUT_FOR_DELIVERY,
            "#2051",
            "correos",
            "PQ4B7C0712345670128001L",
            _day(19),
            ("Jarra de cerámica, 1 litro",),
        ),
        (
            "delivered_en",
            MailKind.DELIVERED,
            "#1060",
            "royal_mail",
            "TT405182734GB",
            None,
            ("Leather Card Holder",),
        ),
        (
            "delivered_de",
            MailKind.DELIVERED,
            "#1203",
            "dpd",
            "01906004718250",
            None,
            SHIPPED_ITEMS["de"],
        ),
        (
            "shipping_update_en",
            MailKind.IN_TRANSIT,
            "#1052",
            "ups",
            "1Z999AA10123456784",
            _day(20),
            SHIPPED_ITEMS["en"],
        ),
    ],
)
def test_status_update(
    parse: Parse,
    name: str,
    kind: MailKind,
    order: str,
    carrier: str,
    number: str,
    eta: Eta | None,
    items: tuple[str, ...],
) -> None:
    """Out-for-delivery, delivered and updated shipments are recognised."""
    result = parse(f"shopify/{name}")
    lang = name.rsplit("_", 1)[1]
    assert result.kind is kind
    assert result.language == lang
    assert result.merchant == STORES[lang]
    assert result.order_numbers == (order,)
    assert result.confidence >= 0.85
    _assert_tracked(result, carrier, number)
    [shipment] = result.shipments
    assert shipment.eta == eta
    assert shipment.event_time is None
    assert shipment.items == items


def test_marketing_is_not_parsed(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A store's newsletter isn't an order or shipping notification."""
    message = load_eml("shopify/marketing_pt.eml")
    assert parse_shopify(message, verdict_for(message), tz) is None


def _replace_everywhere(message: MailMessage, old: str, new: str) -> MailMessage:
    """Return the message with ``old`` replaced in its text and links."""
    return dataclasses.replace(
        message,
        text=message.text.replace(old, new),
        links=tuple(
            Link(link.url.replace(old, new), link.text.replace(old, new))
            for link in message.links
        ),
    )


def test_wrong_check_digit_is_dropped(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A number that fails the carrier's check digit is never used."""
    message = load_eml("shopify/shipped_pt.eml")
    verdict = verdict_for(message)
    message = _replace_everywhere(message, "RR123456785PT", "RR123456786PT")
    result = parse_shopify(message, verdict, tz)
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert result.confidence < 0.85
    [shipment] = result.shipments
    assert shipment.carrier is None
    assert shipment.tracking_number is None
    assert shipment.tracking_url is None
    assert shipment.order_numbers == ("#1001",)


def test_store_name_from_domain(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """Without a display name, the store's name comes from its domain."""
    message = load_eml("shopify/order_pt.eml")
    verdict = verdict_for(message)
    message = dataclasses.replace(message, sender_name="", links=())
    result = parse_shopify(message, verdict, tz)
    assert result is not None
    assert result.merchant == "Loja Exemplo"


def test_sizes_are_not_items(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """Titles may end in a digit; dimensions such as "30 x 40" aren't items."""
    message = load_eml("shopify/order_en.eml")
    verdict = verdict_for(message)
    text = (
        "Order summary\n"
        "Poster 30 x 40 cm \u00d7 1\n"
        "Frame size: 30 x 40\n"
        "Notebook A5 \u00d7 2\n"
        "Subtotal\n"
    )
    result = parse_shopify(dataclasses.replace(message, text=text), verdict, tz)
    assert result is not None
    assert result.items == ("Poster 30 x 40 cm", "Notebook A5")


@pytest.mark.parametrize(
    ("name", "kind", "order", "carrier", "number", "eta", "event", "item"),
    [
        (
            "on_the_way_en",
            MailKind.IN_TRANSIT,
            "#1057",
            "ups",
            "1Z0X118A0398765439",
            _day(19),
            None,
            "Waxed Canvas Weekender Bag",
        ),
        (
            "out_for_delivery_pt",
            MailKind.OUT_FOR_DELIVERY,
            "#1012",
            "ctt",
            "RL528147367PT",
            _day(19),
            None,
            "Vela aromática de soja, canela",
        ),
        (
            "delivered_es",
            MailKind.DELIVERED,
            "#2063",
            "dpd",
            "05212009845376",
            None,
            (19, 12, 31),
            "Cuenco de cerámica artesanal",
        ),
        (
            "arriving_today_de",
            MailKind.OUT_FOR_DELIVERY,
            "#1215",
            "dpd",
            "05212009845413",
            _day(20),
            None,
            "Teekanne aus Gusseisen, 1,2 l",
        ),
        (
            "on_the_way_fr",
            MailKind.IN_TRANSIT,
            "#3318",
            "colissimo",
            "6A19283746501",
            _day(23),
            None,
            "Agenda 2027 relié en lin",
        ),
        (
            "shipped_it",
            MailKind.SHIPPED,
            "#4530",
            "gls",
            "61234567890",
            None,
            None,
            "Macinacaffè manuale in acciaio",
        ),
        (
            "delivered_nl",
            MailKind.DELIVERED,
            "#5622",
            "dhl",
            "JVGL06241736251840",
            None,
            None,
            "Hangplant in macramé hanger",
        ),
    ],
)
def test_shop_app_update(
    parse: Parse,
    tz: ZoneInfo,
    name: str,
    kind: MailKind,
    order: str,
    carrier: str,
    number: str,
    eta: Eta | None,
    event: tuple[int, int, int] | None,
    item: str,
) -> None:
    """Shop app updates name the store the order came from as the merchant."""
    result = parse(f"shop/{name}")
    lang = name.rsplit("_", 1)[1]
    assert result.parser == "shop"
    assert result.kind is kind
    assert result.language == lang
    assert result.merchant == STORES[lang]
    assert result.order_numbers == (order,)
    assert result.confidence >= 0.85
    _assert_tracked(result, carrier, number)
    [shipment] = result.shipments
    assert shipment.eta == eta
    expected = datetime(2026, 11, *event, tzinfo=tz) if event else None
    assert shipment.event_time == expected
    assert shipment.items == (item,)


def test_shop_store_name_does_not_decide_kind(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A store called "Delivered Goods Co" doesn't make a parcel delivered."""
    message = load_eml("shop/on_the_way_en.eml")
    verdict = verdict_for(message)
    message = dataclasses.replace(
        message, subject="Your order from Delivered Goods Co is on its way"
    )
    result = parse_shop(message, verdict, tz)
    assert result is not None
    assert result.merchant == "Delivered Goods Co"
    assert result.kind is MailKind.IN_TRANSIT


def test_shop_non_delivery_email(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """Shop app e-mails that aren't delivery updates aren't parsed."""
    message = load_eml("shop/on_the_way_en.eml")
    verdict = verdict_for(message)
    message = dataclasses.replace(
        message,
        subject="New arrivals from stores you follow",
        text="See what is new this week.\nOpen the Shop app\n",
        links=(),
    )
    assert parse_shop(message, verdict, tz) is None


# Delivery codes added to a Shopify status update: the lines, then the code.
STATUS_CODES = {
    "code": ("Código de entrega: 5937", "5937"),
    # A PIN with the shape of a CTT number, next to the carrier's name.
    "code_like_a_number": (
        "Transportadora: CTT\nCódigo de entrega: 7391520486",
        "7391520486",
    ),
}


@pytest.mark.parametrize("case", STATUS_CODES)
def test_status_update_with_a_delivery_code(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
    case: str,
) -> None:
    """A delivery code in a status update is kept, and is never a parcel."""
    lines, code = STATUS_CODES[case]
    message = load_eml("shopify/out_for_delivery_pt.eml")
    verdict = verdict_for(message)
    text = message.text.replace(
        "Artigos neste envio", f"{lines}\n\nArtigos neste envio"
    )
    result = parse_shopify(dataclasses.replace(message, text=text), verdict, tz)
    assert result is not None
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.order_numbers == ("#1008",)
    _assert_tracked(result, "ctt", "LA908172638PT")
    [shipment] = result.shipments
    assert shipment.pickup_code == code
    assert shipment.eta == _day(19)
    assert shipment.items == ("Vela aromática de soja, baunilha",)


def _code_email(message: MailMessage, subject: str, text: str) -> MailMessage:
    """Return the message with another subject and text, and no links."""
    return dataclasses.replace(message, subject=subject, text=text, links=())


def test_code_only_email(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """An e-mail whose only news is a delivery code has the kind CODE."""
    message = load_eml("shopify/out_for_delivery_pt.eml")
    verdict = verdict_for(message)
    message = _code_email(
        message,
        "O código de entrega da encomenda #1008",
        "Loja Exemplo\nEncomenda #1008\n\n"
        "O código de entrega da sua encomenda é 5937.\n"
        "Número de seguimento CTT: LA908172638PT\n",
    )
    result = parse_shopify(message, verdict, tz)
    assert result is not None
    assert result.kind is MailKind.CODE
    assert result.confidence >= CONFIDENCE_APPLY
    assert result.merchant == STORES["pt"]
    assert result.order_numbers == ("#1008",)
    [shipment] = result.shipments
    assert shipment.kind is MailKind.CODE
    assert shipment.carrier == "ctt"
    assert shipment.tracking_number == "LA908172638PT"
    assert shipment.pickup_code == "5937"
    assert shipment.eta is None
    assert shipment.order_numbers == ("#1008",)


def test_code_only_email_needs_an_order_or_a_parcel(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A code for an order is a CODE result; a code for nothing is none."""
    message = load_eml("shopify/out_for_delivery_pt.eml")
    verdict = verdict_for(message)
    order = _code_email(
        message,
        "O código de entrega da encomenda #1008",
        "Loja Exemplo\nEncomenda #1008\n\n"
        "O código de entrega da sua encomenda é 5937.\n",
    )
    result = parse_shopify(order, verdict, tz)
    assert result is not None
    assert result.kind is MailKind.CODE
    [shipment] = result.shipments
    assert shipment.kind is MailKind.CODE
    assert shipment.tracking_number is None
    assert shipment.order_numbers == ("#1008",)
    assert shipment.pickup_code == "5937"
    nothing = _code_email(
        message,
        "O seu código de entrega",
        "Loja Exemplo\n\nO seu código de entrega é 5937.\n",
    )
    assert parse_shopify(nothing, verdict, tz) is None


def test_order_name_is_no_code(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """The order's number under a pickup code label isn't the pickup code."""
    message = load_eml("shopify/out_for_delivery_pt.eml")
    verdict = verdict_for(message)
    message = _code_email(
        message,
        "A encomenda #1008 está pronta para levantamento",
        "Loja Exemplo\nEncomenda #1008\n\n"
        "A sua encomenda está pronta para levantamento.\n"
        "Código de levantamento: 1008\n",
    )
    result = parse_shopify(message, verdict, tz)
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP
    assert result.order_numbers == ("#1008",)
    [shipment] = result.shipments
    assert shipment.pickup_code is None


def test_same_item_is_listed_once(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A title cut short next to the full title is one item: the full one."""
    message = load_eml("shopify/out_for_delivery_pt.eml")
    verdict = verdict_for(message)
    text = message.text.replace(
        "Vela aromática de soja, baunilha \u00d7 1",
        "Exemplo Frigideira Origem 24... \u00d7 1\n"
        "Exemplo Frigideira Origem 24 cm, antiaderente \u00d7 1",
    )
    result = parse_shopify(dataclasses.replace(message, text=text), verdict, tz)
    assert result is not None
    title = "Exemplo Frigideira Origem 24 cm, antiaderente"
    assert result.items == (title,)
    [shipment] = result.shipments
    assert shipment.items == (title,)


def test_shop_update_with_a_delivery_code(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A Shop app update keeps its status and gains the delivery code."""
    message = load_eml("shop/on_the_way_en.eml")
    verdict = verdict_for(message)
    number = "Tracking number: 1Z0X118A0398765439"
    text = message.text.replace(number, f"{number}\nDelivery code: 4821")
    result = parse_shop(dataclasses.replace(message, text=text), verdict, tz)
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT
    _assert_tracked(result, "ups", "1Z0X118A0398765439")
    [shipment] = result.shipments
    assert shipment.pickup_code == "4821"


def test_shop_code_only_email(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A Shop app e-mail that only gives a delivery code has the kind CODE."""
    message = load_eml("shop/on_the_way_en.eml")
    verdict = verdict_for(message)
    message = _code_email(
        message,
        "Your delivery code for your order from Example Outfitters",
        "Shop\nYour delivery code for your order from Example Outfitters\n"
        "Order #1057\nCarrier: UPS\nTracking number: 1Z0X118A0398765439\n"
        "Delivery code: 4821\n",
    )
    result = parse_shop(message, verdict, tz)
    assert result is not None
    assert result.kind is MailKind.CODE
    assert result.confidence >= CONFIDENCE_APPLY
    assert result.merchant == STORES["en"]
    assert result.order_numbers == ("#1057",)
    [shipment] = result.shipments
    assert shipment.kind is MailKind.CODE
    assert shipment.carrier == "ups"
    assert shipment.tracking_number == "1Z0X118A0398765439"
    assert shipment.pickup_code == "4821"
    assert shipment.eta is None


# A store that names its orders without "#" (#39), in Shopify's default
# shipping notification.
BARE_ORDER = "EX800000000000000001"
BARE_SHIPPED = (
    f"A shipment from order {BARE_ORDER} is on the way",
    f"{BARE_ORDER}\nYour order is on the way\n"
    "Your order is on the way. Track your shipment to see the delivery status.\n"
    "View your order\nor Visit our store\n"
    "DHL tracking number: CE123456785DE\n"
    "Items in this shipment\n"
    "Example Printer 3H \u00d7 1\n"
    "Example Spool \u00d7 1\n"
    "Teal Exemplo (90001) / Refill / 0.5kg\n"
    "Example Spool \u00d7 1\n"
    "Grey Exemplo (90002) / Refill / 0.5kg\n"
    "Need help with your order?\n",
)


@pytest.fixture
def bambu(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> Callable[[str, str], ParseResult | None]:
    """Return a helper that parses a store's notification with this subject
    and text."""
    message = load_eml("shopify/shipped_en.eml")
    verdict = verdict_for(message)

    def run(subject: str, text: str) -> ParseResult | None:
        return parse_shopify(_code_email(message, subject, text), verdict, tz)

    return run


def test_an_order_named_without_a_hash(
    bambu: Callable[[str, str], ParseResult | None],
) -> None:
    """A store's order name without "#" is the order, never a tracking
    number, and the carrier's number is never the order. Each item shows its
    variant's first option, so the two spools are told apart (#39)."""
    result = bambu(*BARE_SHIPPED)
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert result.order_numbers == (BARE_ORDER,)
    assert result.confidence >= CONFIDENCE_APPLY
    _assert_tracked(result, "dhl", "CE123456785DE")
    assert result.items == (
        "Example Printer 3H",
        "Example Spool \u2013 Teal Exemplo (90001)",
        "Example Spool \u2013 Grey Exemplo (90002)",
    )


def test_an_order_named_without_a_hash_out_for_delivery_and_delivered(
    bambu: Callable[[str, str], ParseResult | None],
) -> None:
    """The store's out-for-delivery notice names FedEx by its service; its
    delivered notice names only the order: news of the order (#39)."""
    out = bambu(
        f"Your shipment from order {BARE_ORDER} is out for delivery",
        f"{BARE_ORDER}\nYour package is out for delivery\n"
        "Your package is out for delivery and will arrive soon.\n"
        "MGL_FEDEX_EU_TRUCK tracking number: 123456789012\n",
    )
    assert out is not None
    assert out.kind is MailKind.OUT_FOR_DELIVERY
    assert out.order_numbers == (BARE_ORDER,)
    _assert_tracked(out, "fedex", "123456789012")

    delivered = bambu(
        f"Your order {BARE_ORDER} has been delivered",
        f"{BARE_ORDER}\nYour order {BARE_ORDER} has been successfully delivered, "
        "according to the carrier's tracking information!\nView your order\n",
    )
    assert delivered is not None
    assert delivered.kind is MailKind.DELIVERED
    assert delivered.order_numbers == (BARE_ORDER,)
    assert delivered.confidence >= CONFIDENCE_APPLY
    [shipment] = delivered.shipments
    assert shipment.tracking_number is None
    assert shipment.order_numbers == (BARE_ORDER,)


@pytest.mark.parametrize(
    "subject",
    [
        "Uma remessa da encomenda EX1001 está a caminho",
        "Un envío del pedido EX1001 está en camino",
        "A shipment from order EX1001 is on the way",
        "Eine Sendung aus Bestellung EX1001 ist unterwegs",
        "Une expédition de la commande EX1001 est en route",
        "Una spedizione dell'ordine EX1001 è in arrivo",
        "Een zending van bestelling EX1001 is onderweg",
    ],
    ids=["pt", "es", "en", "de", "fr", "it", "nl"],
)
def test_an_order_named_without_a_hash_in_each_language(
    bambu: Callable[[str, str], ParseResult | None], subject: str
) -> None:
    """Shopify's default subjects name the order in our seven languages."""
    result = bambu(subject, "DHL tracking number: CE123456785DE\n")
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert result.order_numbers == ("EX1001",)
    _assert_tracked(result, "dhl", "CE123456785DE")


@pytest.mark.parametrize(
    ("first", "order"),
    [
        ("EX1001", "EX1001"),
        ("Order EX1001", "EX1001"),
        ("RR123456785PT", None),
        ("2026-12-22", None),
        ("Example Store", None),
        ("2026", None),
        ("912345678", None),
    ],
    ids=["name", "labelled", "tracking-number", "date", "words", "year", "mobile"],
)
def test_an_order_named_alone_on_the_first_line(
    bambu: Callable[[str, str], ParseResult | None], first: str, order: str | None
) -> None:
    """Without one in the subject, the order is the name alone on the body's
    first line: not a number whose format names a carrier, nor a date."""
    result = bambu(
        "Your order is on the way",
        f"{first}\nYour order is on the way.\nDHL tracking number: CE123456785DE\n",
    )
    assert result is not None
    assert result.order_numbers == ((order,) if order else ())


def test_a_price_between_two_items_doesnt_end_them(
    bambu: Callable[[str, str], ParseResult | None],
) -> None:
    """An item's price on a line of its own is no next section (#39 round 1)."""
    result = bambu(
        f"A shipment from order {BARE_ORDER} is on the way",
        f"{BARE_ORDER}\nDHL tracking number: CE123456785DE\n"
        "Items in this shipment\n"
        "Example Hoodie \u00d7 1\n\u20ac49,90\n"
        "Example Cap \u00d7 2\n19,90 EUR\n"
        "Subtotal \u20ac89,70\nShipping address\nAlex Exemplo\n",
    )
    assert result is not None
    assert result.items == ("Example Hoodie", "Example Cap")


@pytest.mark.parametrize(
    "subject",
    [
        "A shipment from order RR123456785PT is on the way",
        "A shipment from order 1Z999AA10123456784 is on the way",
        "A shipment from order 2026 is on the way",
        "Encomenda 2026 enviada",
        "A shipment from order 912345678 is on the way",
    ],
    ids=["s10", "ups", "year", "year-pt", "mobile"],
)
def test_a_subject_s_bare_order_is_never_a_number_of_another_kind(
    bambu: Callable[[str, str], ParseResult | None], subject: str
) -> None:
    """A carrier's number, a year or a mobile number after "order" in the
    subject is no order name: the first line's name is (#39 round 1)."""
    result = bambu(subject, "EX1001\nDHL tracking number: CE123456785DE\n")
    assert result is not None
    assert result.order_numbers == ("EX1001",)
    _assert_tracked(result, "dhl", "CE123456785DE")
    assert subject_order(subject) is None


# A store's own templates on Shopify's model, sent without Shopify: no
# signature, header or link of Shopify's, an unknown sender (#39 round 1).
UNSIGNED_ORDER = "EX104063771596259001"
UNSIGNED_HELP = (
    "Need help with your order?\n"
    "Please check out our FAQ or contact us at Customer Support.\n"
    "How to get your invoice?\n"
    "You will be able to download the invoice from your Account Center after "
    "your order is completed.\n"
)


def _unsigned(subject: str, text: str, tz: ZoneInfo) -> ParseResult:
    """Read a store's e-mail sent without Shopify, from an unknown sender."""
    message = MailMessage(
        message_id="<unsigned@exemplo-print.example>",
        provider_id="unsigned",
        provider="google",
        mailbox="alex@example.com",
        sender="notify-eu@exemplo-print.example",
        sender_name="Exemplo Print",
        subject=subject,
        date=datetime(2026, 12, 20, 10, 0),
        text=text,
        links=(Link("https://eu.exemplo-print.example/account/orders"),),
    )
    verdict = SenderVerdict(
        domain="exemplo-print.example", authenticated=True, known=False, method="dmarc"
    )
    return parse_message(message, verdict, tz)


@pytest.mark.parametrize(
    ("subject", "line", "heading"),
    [
        (
            "Un envoi de la commande EX1001 est en route",
            "Numéro de suivi DHL : CE123456785DE",
            "Articles dans cet envoi",
        ),
        (
            "Una spedizione dell'ordine EX1001 è in arrivo",
            "Numero di tracking DHL: CE123456785DE",
            "Articoli in questa spedizione",
        ),
        (
            "Pedido EX1001",
            "Número de seguimento DHL: CE123456785DE",
            "Artigos neste envio",
        ),
        (
            "Bestellung EX1001",
            "DHL-Sendungsnummer: CE123456785DE",
            "Artikel in dieser Sendung",
        ),
    ],
    ids=["fr-subject", "it-subject", "pt-label-first", "de-hyphen"],
)
def test_shopify_s_translated_template_is_read_unsigned(
    tz: ZoneInfo, subject: str, line: str, heading: str
) -> None:
    """Shopify's French and Italian subjects, and its translations' tracking
    lines with the label first or the carrier joined by a hyphen, tell its
    template whoever sends it (#39 round 2)."""
    result = _unsigned(
        subject,
        f"EX1001\nYour order is on the way\n{line}\n{heading}\nExample Spool \u00d7 1\n"
        + UNSIGNED_HELP,
        tz,
    )
    assert result.parser == "shopify"
    assert result.order_numbers == ("EX1001",)
    assert result.items == ("Example Spool",)
    _assert_tracked(result, "dhl", "CE123456785DE")


@pytest.mark.parametrize(
    ("line", "carrier", "number"),
    [
        ("XYZ_FEDEX_EU_TRUCK tracking number: 123456789012", "fedex", "123456789012"),
        ("DHL tracking number: CE123456785DE", "dhl", "CE123456785DE"),
        ("GLS tracking number: 51234567890", "gls", "51234567890"),
    ],
    ids=["fedex", "dhl", "gls"],
)
def test_shopify_s_shipping_template_without_shopify(
    tz: ZoneInfo, line: str, carrier: str, number: str
) -> None:
    """Shopify's shipping template sent by another service is read as
    Shopify's: the order, the carrier's number and the items, a model's
    name ("X9") kept whole (#39 round 1)."""
    result = _unsigned(
        f"A shipment from order {UNSIGNED_ORDER} is on the way",
        f"{UNSIGNED_ORDER}\nYour order is on the way\nYour order is on the way. "
        "Track your shipment to see the delivery status.\nView your order\n"
        f"or Visit our store\n{line}\nItems in this shipment\n"
        f"Example Printer X9 \u00d7 1\n{UNSIGNED_HELP}",
        tz,
    )
    assert result.parser == "shopify"
    assert result.kind is MailKind.SHIPPED
    assert result.order_numbers == (UNSIGNED_ORDER,)
    _assert_tracked(result, carrier, number)
    assert result.items == ("Example Printer X9",)


def test_shopify_s_out_for_delivery_template_without_shopify(tz: ZoneInfo) -> None:
    """Variants told apart by a later option keep it; a variant line with a
    model's name ("Shop X2/P2") is no item of its own (#39 round 1)."""
    result = _unsigned(
        f"Your shipment from order {UNSIGNED_ORDER} is out for delivery",
        f"{UNSIGNED_ORDER}\nYour package is out for delivery\nYour package is out "
        "for delivery and will arrive soon. Please be prepared to receive it.\n"
        "View your order\nor Visit our store\nDHL tracking number: CE123456785DE\n"
        "Items in this shipment\n"
        "Example Nozzle - Shop X2/P2 \u00d7 1\nShop X2/P2 / 0.4mm Example Nozzle\n"
        "Example Nozzle - Shop X2/P2 \u00d7 1\nShop X2/P2 / 0.6mm Example Nozzle\n"
        "0.2mm Example Tool (for 1.75mm filament) - Shop X2 \u00d7 1\nShop X2\n"
        f"{UNSIGNED_HELP}",
        tz,
    )
    assert result.parser == "shopify"
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.order_numbers == (UNSIGNED_ORDER,)
    _assert_tracked(result, "dhl", "CE123456785DE")
    assert result.items == (
        "Example Nozzle - Shop X2/P2 \u2013 0.4mm Example Nozzle",
        "Example Nozzle - Shop X2/P2 \u2013 0.6mm Example Nozzle",
        "0.2mm Example Tool (for 1.75mm filament) - Shop X2",
    )


@pytest.mark.parametrize(
    ("subject", "text", "kind"),
    [
        (
            f"Your order {UNSIGNED_ORDER} has been successfully delivered",
            "Ordered Packed In Transit Delivered\nHi, alex\nYour order "
            f"{UNSIGNED_ORDER} has been successfully delivered, according to the "
            "carrier's tracking information!\nView Order Status\n",
            MailKind.DELIVERED,
        ),
        (
            f"Your order {UNSIGNED_ORDER} is confirmed",
            "Order Confirmation\nHi user_100000001,\nThank you for your order. "
            "We're preparing it for shipment and will notify you once your items "
            "are on the way.\nOrder Summary\nExample Filament x 2\n"
            "Teal Exemplo(90001) / With spool / 1kg\n\u20ac19.98 EUR\n",
            MailKind.ORDER,
        ),
    ],
    ids=["delivered", "confirmed"],
)
def test_a_store_s_own_order_e_mails_name_their_order(
    tz: ZoneInfo, subject: str, text: str, kind: MailKind
) -> None:
    """The generic reader takes an order name without "#" after "order" in
    the subject, below the confidence that applies alone (#39 round 1)."""
    result = _unsigned(subject, text, tz)
    assert result.parser == "generic"
    assert result.kind is kind
    assert result.order_numbers == (UNSIGNED_ORDER,)
    assert result.confidence < CONFIDENCE_APPLY
