"""Links to a parcel's carrier and shop pages, for the page and the buttons.

Every pattern here is the carrier's or the shop's own: the comment next to
it cites the page it comes from, and how it was checked in December 2026.
LIVE: the URL was opened, with a made-up number where it takes one; CODE:
read from the site's own form or script; TEXT: stated on its help pages;
ARCHIVE: an archived copy of its help pages; INDEX: the site blocks
automated reading, so the URL is the search engine's copy of an official
one. No test or tool here opens any of them: a made-up number can show
someone else's parcel.

Links are built only from what Parcels keeps: the tracking number, the
shop's order number and the e-mail's sender. A carrier's page carries the
number only when it's in one of the carrier's full formats, with its check
digit where the format has one (see ``CarrierPages.number``). Any other
number, partial, with a wrong check digit or of a format Parcels can't
check, opens the carrier's search page instead, where it's typed, so that
such a number can't show someone else's parcel. A check digit catches most
typos; a typo in a format without one (GLS, SEUR, DPD without its check
character, DHL's JJD numbers), or in an S10 number's letters, still links,
to the number as typed. A page that needs the destination's postcode, which
Parcels doesn't keep, is linked without the number. Only the hosts listed
here are linked to: no shorteners or redirectors, and a link taken from an
e-mail counts only on its shop's own host.

Tracking
    The carrier's page for the number, or its search page (see
    ``CARRIER_PAGES``); for other carriers, the link the parsers kept (see
    :func:`.parsers.tracking.tracking_url`), for a number in their format
    (see :func:`.parsers.tracking.validate_tracking_number`).
Manage delivery
    The carrier's public page to change a delivery (another day, address,
    pickup point or safe place). For CTT and Correos Express that's the
    tracking page, which offers the changes, so a number not in a full
    format has none; for DPD, DHL Express and SEUR a page of their own,
    where the number is typed. GLS, UPS, FedEx and Paack offer changes only
    through their own e-mails, text messages or accounts, so they have none.
Track live
    Where the courier shows on a map on the day of delivery: DPD (myDPD),
    SEUR (its tracking page, for a number in a full format) and Amazon (its
    own "Track package" link).
Open order
    Amazon's order details, in the store the order came from (the domain of
    its e-mails), and Leroy Merlin Portugal's orders page: both ask to sign
    in.
Pay customs
    CTT's clearance portal, for a parcel CTT holds at customs; for DHL and
    FedEx, the payment page their own notice links, on the host their pages
    document (see :mod:`.parsers.customs`). Other carriers have none: their
    official site or app takes the payment.
Open the e-mail
    The e-mail in Gmail or Outlook.com on the web, from the ID its mailbox
    gave it, which Parcels keeps: the Gmail API's message ID, which never
    changes, in the account the mailbox is (``authuser``); for Outlook.com,
    the form of Microsoft Graph's ``webLink`` for personal accounts, with
    Graph's message ID, which changes when the message is moved to a folder
    Parcels doesn't read. On an iPhone they open in the browser.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
import re
from typing import Final
from urllib.parse import quote, urlsplit

from .const import PROVIDER_GOOGLE, PROVIDER_MICROSOFT
from .models import Parcel, ParcelState
from .parsers.customs import PAYMENT_HOSTS
from .parsers.senders import organizational_domain
from .parsers.tracking import (
    FALLBACK_URL,
    SEARCH_PAGES,
    URL_TEMPLATES,
    check_digit_ok,
    correos_express_number,
    is_s10,
    normalize_tracking_number,
    validate_tracking_number,
)

# The carrier's tracking page offers it.
TRACKING_PAGE: Final = "tracking"

# A DHL Express waybill: ten digits, the last the others modulo 7.
_DHL_EXPRESS_RE: Final = re.compile(r"[0-9]{10}")


def _dhl_express(number: str) -> bool:
    return bool(_DHL_EXPRESS_RE.fullmatch(number)) and int(number[:-1]) % 7 == int(
        number[-1]
    )


def _exact(pattern: str) -> Callable[[str], str | None]:
    """Take a number that is all of ``pattern``, in ASCII letters and digits."""
    compiled = re.compile(pattern, re.ASCII)

    def number(value: str) -> str | None:
        return value if compiled.fullmatch(value) else None

    return number


_ALPHANUMERIC: Final = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# A DPD parcel number: 14 digits, sometimes with its check character.
_DPD_RE: Final = re.compile(r"([0-9]{14})([0-9A-Z])?", re.ASCII)


def _mod_37_36_ok(value: str) -> bool:
    """Return True when ISO 7064 Mod 37,36 accepts letters and digits."""
    check = 18
    for char in value:
        check = (((check or 36) * 2) % 37 + _ALPHANUMERIC.index(char)) % 36
    return check == 1


def _dpd(value: str) -> str | None:
    """Take a DPD parcel number, as its 14 digits.

    Written with its check character (ISO 7064 Mod 37,36), that character
    must be right.
    """
    match = _DPD_RE.fullmatch(value)
    if match is None or (match[2] is not None and not _mod_37_36_ok(value)):
        return None
    return match[1]


def _s10(value: str) -> str | None:
    """Take a UPU S10 number whose check digit is right."""
    return value if is_s10(value) else None


def _checked(carrier: str, *also: str) -> Callable[[str], str | None]:
    """Take the carrier's numbers in a format with a check digit, a right one.

    ``also`` adds formats without one that are whole on their own.
    """
    whole = tuple(re.compile(pattern, re.ASCII) for pattern in also)

    def number(value: str) -> str | None:
        if not validate_tracking_number(value, carrier):
            return None
        if check_digit_ok(value, carrier) or any(
            pattern.fullmatch(value) for pattern in whole
        ):
            return value
        return None

    return number


@dataclass(frozen=True, slots=True)
class CarrierPages:
    """A carrier's pages for a parcel.

    ``tracking`` takes the number as ``{n}``, or is a page to type it in.
    ``number`` gives the number as ``tracking`` takes it when it's in one of
    the carrier's full formats, with its check digit where the format has
    one, and None for any other; ``search`` is then the page to type it in.
    ``manage`` and ``live`` are pages of their own, or ``TRACKING_PAGE``;
    ``manage_for`` limits ``manage`` to the numbers it takes.
    """

    tracking: str
    number: Callable[[str], str | None] | None = None
    search: str | None = None
    manage: str | None = None
    live: str | None = None
    manage_for: Callable[[str], bool] | None = None


_CTT_SEARCH: Final = (
    # LIVE, TEXT: https://www.ctt.pt/feapl_2/app/open/objectSearch/objectSearch.jspx
    # ("Seguir objeto"), for CTT and CTT Expresso alike.
    "https://www.ctt.pt/feapl_2/app/open/objectSearch/objectSearch.jspx"
)
_CTT_TRACKING: Final = _CTT_SEARCH + "?lang=def&objects={n}"

CARRIER_PAGES: Final[dict[str, CarrierPages]] = {
    # CTT's objects are UPU S10 numbers, with their check digit. Changing a
    # delivery: "Seguir objeto", then "alterar entrega" (TEXT:
    # https://www.ctt.pt/particulares/receber/seguir-ou-alterar-uma-entrega/
    # alterar-uma-entrega-expresso). Which items may change, the page tells.
    "ctt": CarrierPages(
        tracking=_CTT_TRACKING,
        number=_s10,
        search=_CTT_SEARCH,
        manage=TRACKING_PAGE,
    ),
    "ctt_expresso": CarrierPages(
        tracking=_CTT_TRACKING,
        number=_s10,
        search=_CTT_SEARCH,
        manage=TRACKING_PAGE,
    ),
    # LIVE: https://s.correosexpress.com/SeguimientoSinCP/search-es takes
    # shippingNumber, and matches a number loosely, so only a shipment
    # number, or the one a label number holds, both with their check digit,
    # goes there (see correos_express_number). Its form (CODE:
    # https://www.correosexpress.es/es/herramientas/localizador-de-envios)
    # takes the others. Its "Gestionar entrega" changes the delivery (TEXT:
    # https://www.correosexpress.es/es/atencion-al-cliente/seguimiento-envio/
    # gestiona-tu-entrega).
    "correos_express": CarrierPages(
        tracking="https://s.correosexpress.com/SeguimientoSinCP/search-es"
        "?shippingNumber={n}",
        number=correos_express_number,
        search="https://www.correosexpress.es/es/herramientas/localizador-de-envios",
        manage=TRACKING_PAGE,
    ),
    # LIVE: GLS Portugal's tracking page fills in the number from match; an
    # international parcel needs nothing more, a domestic one, in Portugal or
    # Spain, the postcode too, typed there (CODE:
    # https://www.gls-portugal.pt/en/iframe-parcel-tracking-cloned/). A GLS
    # parcel number is eleven digits, or eight letters and digits (INDEX:
    # https://gls-group.com/FR/en/parcel-tracking), and fourteen digits
    # between countries (INDEX: format references). FlexDelivery changes
    # come only through GLS's own e-mails (TEXT:
    # https://gls-group.com/PT/pt/flexdeliveryservice-entrega/).
    "gls": CarrierPages(
        tracking="https://gls-group.com/PT/pt/receber-envios/seguir-envio/?match={n}",
        number=_exact(
            r"[0-9]{11}|[0-9]{14}|(?=[0-9A-Z]*[A-Z])(?=[0-9A-Z]*[0-9])[0-9A-Z]{8}"
        ),
        search="https://gls-group.com/PT/pt/receber-envios/seguir-envio/",
    ),
    # CODE, TEXT: Paack's page asks for the number and the postcode
    # (https://paack.co/shipments/tracking); changes go through its chat.
    "paack": CarrierPages(tracking="https://paack.co/shipments/tracking"),
    # LIVE: https://tracking.dpd.pt/pt?reference=, for the 14-digit parcel
    # number (TEXT: https://www.dpd.com/pt/en/receive-parcels/track/), also
    # when written with its check character (INDEX: format references). myDPD
    # changes the day or the place, without an account, and shows the
    # courier live on the day (TEXT: https://www.dpd.com/pt/pt/receber-encomenda/,
    # https://www.dpd.com/pt/pt/ajuda/dicas-e-truques/apoio-mydpd/).
    "dpd": CarrierPages(
        tracking="https://tracking.dpd.pt/pt?reference={n}",
        number=_dpd,
        search="https://tracking.dpd.pt/pt",
        manage="https://www.dpdgroup.com/pt/mydpd/",
        live="https://www.dpdgroup.com/pt/mydpd/",
    ),
    # INDEX: https://www.ups.com/track?loc=pt_PT, for 1Z numbers with their
    # check digit. My Choice changes need an account or UPS's own
    # notifications (INDEX: https://www.ups.com/pt/en/track/change-delivery).
    "ups": CarrierPages(
        tracking="https://www.ups.com/track?loc=pt_PT&tracknum={n}",
        number=_checked("ups"),
        search="https://www.ups.com/track?loc=pt_PT",
    ),
    # INDEX: https://www.fedex.com/fedextrack/?trknbr=, for FedEx's numbers
    # with a check digit (12, 15 and 22 digits). Delivery Manager only when
    # the sender allows it, through FedEx's own messages (INDEX:
    # https://www.fedex.com/en-pt/shipping-tools/deliverymanager.html).
    "fedex": CarrierPages(
        tracking="https://www.fedex.com/fedextrack/?trknbr={n}",
        number=_checked("fedex"),
        search="https://www.fedex.com/fedextrack/",
    ),
    # INDEX: https://www.seur.com/livetracking/ with segOnlineIdentificador
    # and segOnlineIdioma; it shows the courier on a map once he has the
    # parcel (ARCHIVE: https://www.seur.com/es/recibir/seur-predict/), and
    # takes "any identifier associated with the shipment" (INDEX), so only
    # the 14-digit parcel number of Geopost, SEUR's and DPD's group, goes
    # there (INDEX: trackers' descriptions; SEUR's site blocks automated
    # reading). "Change my delivery" (INDEX:
    # https://www.seur.com/en/private/change-my-delivery/).
    "seur": CarrierPages(
        tracking="https://www.seur.com/livetracking/"
        "?segOnlineIdentificador={n}&segOnlineIdioma=es",
        number=_exact(r"[0-9]{14}"),
        search="https://www.seur.com/livetracking/",
        manage="https://www.seur.com/en/private/change-my-delivery/",
        live=TRACKING_PAGE,
    ),
    # LIVE: https://www.dhl.com/pt-pt/home/tracking.html with tracking-id,
    # for DHL Express waybills (modulo 7), SSCCs (GS1) and JJD numbers. On
    # Demand Delivery changes a DHL Express delivery from its 10-digit
    # waybill, as a guest (LIVE:
    # https://delivery.dhl.com/prg/waybill.xhtml?ctrycode=PT).
    "dhl": CarrierPages(
        tracking="https://www.dhl.com/pt-pt/home/tracking.html"
        "?submit=1&tracking-id={n}",
        number=_checked("dhl", r"JJD[0-9]{18}"),
        search="https://www.dhl.com/pt-pt/home/tracking.html",
        manage="https://delivery.dhl.com/prg/waybill.xhtml?ctrycode=PT",
        manage_for=_dhl_express,
    ),
    # LIVE: MRW's former results page (/seguimiento_envios/
    # MRW_resultados_consultas.asp) now redirects to its tracking section
    # (https://www.mrw.es/seguimiento/envio.asp), so the link opens MRW's
    # tracking page, where the number is typed.
    "mrw": CarrierPages(tracking="https://www.mrw.es/seguimiento/"),
}

# Amazon's stores, by the domain of their e-mails (LIVE: each answers
# /your-orders/order-details?orderID= with its sign-in page).
AMAZON_STORES: Final = frozenset(
    {
        "amazon.co.uk",
        "amazon.com",
        "amazon.com.be",
        "amazon.de",
        "amazon.es",
        "amazon.fr",
        "amazon.ie",
        "amazon.it",
        "amazon.nl",
        "amazon.pl",
        "amazon.se",
    }
)
AMAZON_ORDER: Final = "https://www.{store}/your-orders/order-details?orderID={order}"
# An Amazon order number; digital orders ("D01-…") have no parcel.
AMAZON_ORDER_RE: Final = re.compile(r"[0-9]{3}-[0-9]{7}-[0-9]{7}")
# ARCHIVE: Leroy Merlin's help ("Ver estado da encomenda") links its
# orders page, which asks to sign in; no page per order is documented.
LEROY_MERLIN_ORDERS: Final = (
    "https://www.leroymerlin.pt/area-de-cliente/seguir-encomenda/"
)
LEROY_MERLIN_STORE: Final = "leroymerlin.pt"
# TEXT (CTT-C1): CTT's clearance portal, where its customs charges are paid
# (MB WAY, Multibanco or Payshop); CTT sends no payment data by e-mail.
CTT_CUSTOMS_PORTAL: Final = "https://p1.appserver.ctt.pt/ProcessoAduaneiro/"
_CTT_CARRIERS: Final = frozenset({"ctt", "ctt_expresso"})
# The e-mail in Gmail on the web: the Gmail API's message ID (TEXT:
# developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages,
# "The immutable ID of the message"), in the account authuser names.
GMAIL_MESSAGE: Final = "https://mail.google.com/mail/u/?authuser={account}#all/{id}"
# The e-mail in Outlook.com on the web: Microsoft Graph's webLink (TEXT:
# learn.microsoft.com/graph/api/resources/message, "The URL to open the
# message in Outlook on the web"), as it reads for personal accounts.
OUTLOOK_MESSAGE: Final = (
    "https://outlook.live.com/owa/?ItemID={id}&exvsurl=1&viewmodel=ReadMessageItem"
)
_GMAIL_ID_RE: Final = re.compile(r"[0-9a-f]{8,32}")
_GRAPH_ID_RE: Final = re.compile(r"[A-Za-z0-9+/=_-]{16,512}")
_ADDRESS_RE: Final = re.compile(r"[^@\s/?#&=]+@[^@\s/?#&=]+\.[A-Za-z]{2,}")


# Spaces or control characters inside a link, as a header injected into it.
_UNSAFE_URL_RE: Final = re.compile(r"[\s\x00-\x1f\x7f]")


def _host(url: str) -> str | None:
    """Return a link's host when it's plain https, without a user or a port."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.port is not None
    ):
        return None
    return parts.hostname.lower()


def _hosts(urls: Iterable[str]) -> frozenset[str]:
    return frozenset(host for url in urls if (host := _host(url)) is not None)


# Where a link may go: the carriers' pages here and the parsers', Amazon's
# stores, Leroy Merlin and 17TRACK.
ALLOWED_HOSTS: Final = _hosts(
    [
        *(
            url
            for pages in CARRIER_PAGES.values()
            for url in (pages.tracking, pages.search, pages.manage, pages.live)
            if url and url != TRACKING_PAGE
        ),
        *URL_TEMPLATES.values(),
        *SEARCH_PAGES.values(),
        FALLBACK_URL,
        LEROY_MERLIN_ORDERS,
    ]
) | {f"www.{store}" for store in AMAZON_STORES}


def allowed(url: str | None) -> bool:
    """Return True for an https link to one of the allowed hosts."""
    return url is not None and _host(url) in ALLOWED_HOSTS


def _amazon_host(url: str | None) -> bool:
    host = _host(url) if url else None
    return host is not None and host.removeprefix("www.") in AMAZON_STORES


@dataclass(frozen=True, slots=True)
class OrderLink:
    """A shop's page for an order: ``order`` is its number, when the page has one."""

    url: str
    order: str | None = None


@dataclass(frozen=True, slots=True)
class ParcelLinks:
    """A parcel's links; None, or empty, where there's none."""

    tracking: str | None = None
    manage: str | None = None
    live: str | None = None
    orders: tuple[OrderLink, ...] = ()
    # Where to pay what customs hold the parcel for (see customs_payment_url).
    pay: str | None = None

    @property
    def order(self) -> str | None:
        """Return the first order's page."""
        return self.orders[0].url if self.orders else None


def carrier_links(
    carrier: str | None, number: str | None, kept: str | None = None
) -> ParcelLinks:
    """Return the carrier's links for a tracking number.

    ``kept`` is the link the parsers kept, used for carriers without pages
    here, and for Amazon's own "Track package" link.
    """
    pages = CARRIER_PAGES.get(carrier or "")
    normalized = normalize_tracking_number(number) if number else None
    if pages is None:
        if not allowed(kept):
            return ParcelLinks()
        if _amazon_host(kept):
            # Amazon's own "Track package" link shows the courier on the day.
            return ParcelLinks(tracking=kept, live=kept)
        if normalized and not validate_tracking_number(normalized, carrier):
            return ParcelLinks()
        return ParcelLinks(tracking=kept)
    if "{n}" not in pages.tracking:
        linked, tracking = normalized, pages.tracking
    elif not normalized:
        return ParcelLinks()
    elif (linked := pages.number(normalized) if pages.number else None) is not None:
        tracking = pages.tracking.format(n=quote(linked, safe=""))
    else:
        # Not in one of the carrier's full formats: its search page, where
        # the number is typed.
        tracking = pages.search

    def page(value: str | None) -> str | None:
        if value != TRACKING_PAGE:
            return value
        # Its tracking page offers it only for the number.
        return tracking if linked is not None else None

    manage = page(pages.manage)
    if pages.manage_for is not None and not (
        normalized and pages.manage_for(normalized)
    ):
        manage = None
    return ParcelLinks(tracking=tracking, manage=manage, live=page(pages.live))


def order_links(parcel: Parcel) -> tuple[OrderLink, ...]:
    """Return the shop's pages for a parcel's orders, newest e-mail first.

    Amazon's order details come from the orders of Amazon's own e-mails, in
    the store each came from; Leroy Merlin Portugal's orders page from any
    of its e-mails.
    """
    links: dict[str, OrderLink] = {}
    for origin in sorted(
        parcel.origins.values(),
        key=lambda origin: (origin.time, origin.id),
        reverse=True,
    ):
        store = organizational_domain(origin.label) if origin.label else ""
        if store in AMAZON_STORES:
            for order in origin.order_numbers:
                if AMAZON_ORDER_RE.fullmatch(order) and order not in links:
                    url = AMAZON_ORDER.format(store=store, order=quote(order))
                    links[order] = OrderLink(url=url, order=order)
        elif store == LEROY_MERLIN_STORE and LEROY_MERLIN_STORE not in links:
            links[LEROY_MERLIN_STORE] = OrderLink(url=LEROY_MERLIN_ORDERS)
    return tuple(links.values())


def email_url(provider: str | None, address: str | None, message_id: str) -> str | None:
    """Return a link to an e-mail in its mailbox on the web, or None.

    ``message_id`` is the ID the mailbox's provider gave it; ``address`` is
    the mailbox's, for Gmail to open the right account.
    """
    if provider == PROVIDER_GOOGLE:
        if not _GMAIL_ID_RE.fullmatch(message_id):
            return None
        account = address if address and _ADDRESS_RE.fullmatch(address) else "0"
        return GMAIL_MESSAGE.format(account=quote(account, safe="@"), id=message_id)
    if provider == PROVIDER_MICROSOFT and _GRAPH_ID_RE.fullmatch(message_id):
        return OUTLOOK_MESSAGE.format(id=quote(message_id, safe=""))
    return None


def customs_payment_url(state: ParcelState) -> str | None:
    """Return where to pay what customs hold a parcel for, when Parcels knows.

    CTT's portal; else the carrier's payment page from its own notice, on a
    host its pages document. None for others.
    """
    customs = state.customs
    if customs is None or not customs.payment:
        return None
    if state.carrier in _CTT_CARRIERS:
        return CTT_CUSTOMS_PORTAL
    hosts = PAYMENT_HOSTS.get(state.carrier or "", frozenset())
    url = customs.url
    if url and not _UNSAFE_URL_RE.search(url) and _host(url) in hosts:
        return url
    return None


def parcel_links(parcel: Parcel, state: ParcelState | None = None) -> ParcelLinks:
    """Return a parcel's links (see the module's description)."""
    state = state or parcel.state
    links = carrier_links(state.carrier, state.tracking_number, state.tracking_url)
    return ParcelLinks(
        tracking=links.tracking,
        manage=links.manage,
        live=links.live,
        orders=order_links(parcel),
        pay=customs_payment_url(state),
    )
