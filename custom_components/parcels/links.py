"""Links to a parcel's carrier and shop pages, for the page and the buttons.

Every pattern here is the carrier's or the shop's own: the comment next to
it cites the page it comes from, and how it was checked in December 2026.
LIVE: the URL was opened with a made-up number; CODE or SITE: read from the
site's own form or script; TEXT: stated on its help pages; ARCHIVE: an
archived copy of its help pages; INDEX: the site blocks automated reading,
so the URL is the search engine's copy of an official one. No test or tool
here opens any of them: a made-up number can show someone else's parcel.

Links are built only from what Parcels keeps: the tracking number, the
shop's order number and the e-mail's sender. A number that doesn't have
its carrier's whole format (see
:func:`.parsers.tracking.validate_tracking_number`) gets no link, so that a
partial or mistyped number can't show someone else's parcel; a page that
needs the destination's postcode, which Parcels doesn't keep, is linked
without the number. Only the hosts listed here are linked to: no shorteners
or redirectors, and a link taken from an e-mail counts only on its shop's
own host.

Tracking
    The carrier's page for the number (see ``CARRIER_PAGES``); for other
    carriers, the link the parsers kept (see
    :func:`.parsers.tracking.tracking_url`).
Manage delivery
    The carrier's public page to change a delivery (another day, address,
    pickup point or safe place). For CTT and Correos Express that's the
    tracking page, which offers the changes; for DPD, DHL Express and SEUR
    a page of their own, where the number is typed. GLS, UPS, FedEx and
    Paack offer changes only through their own e-mails, text messages or
    accounts, so they have none.
Track live
    Where the courier shows on a map on the day of delivery: DPD (myDPD),
    SEUR (its tracking page) and Amazon (its own "Track package" link).
Open order
    Amazon's order details, in the store the order came from (the domain of
    its e-mails), and Leroy Merlin Portugal's orders page: both ask to sign
    in.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
import re
from typing import Final
from urllib.parse import quote, urlsplit

from .models import Parcel, ParcelState
from .parsers.senders import organizational_domain
from .parsers.tracking import (
    FALLBACK_URL,
    SEARCH_PAGES,
    URL_TEMPLATES,
    normalize_tracking_number,
    validate_tracking_number,
)

# The carrier's tracking page offers it.
TRACKING_PAGE: Final = "tracking"

# A DHL Express waybill: ten digits, the last the others modulo 7.
_DHL_EXPRESS_RE: Final = re.compile(r"\d{10}")


def _dhl_express(number: str) -> bool:
    return bool(_DHL_EXPRESS_RE.fullmatch(number)) and int(number[:-1]) % 7 == int(
        number[-1]
    )


@dataclass(frozen=True, slots=True)
class CarrierPages:
    """A carrier's pages for a parcel.

    ``tracking`` takes the number as ``{n}``, or is a page to type it in.
    ``manage`` and ``live`` are pages of their own, or ``TRACKING_PAGE``;
    ``manage_for`` limits ``manage`` to the numbers it takes.
    """

    tracking: str
    manage: str | None = None
    live: str | None = None
    manage_for: Callable[[str], bool] | None = None


_CTT_TRACKING: Final = (
    # LIVE, TEXT: https://www.ctt.pt/feapl_2/app/open/objectSearch/objectSearch.jspx
    # ("Seguir objeto"), for CTT and CTT Expresso alike.
    "https://www.ctt.pt/feapl_2/app/open/objectSearch/objectSearch.jspx"
    "?lang=def&objects={n}"
)

CARRIER_PAGES: Final[dict[str, CarrierPages]] = {
    # Changing a delivery: "Seguir objeto", then "alterar entrega" (TEXT:
    # https://www.ctt.pt/particulares/receber/seguir-ou-alterar-uma-entrega/
    # alterar-uma-entrega-expresso). Which items may change, the page tells.
    "ctt": CarrierPages(tracking=_CTT_TRACKING, manage=TRACKING_PAGE),
    "ctt_expresso": CarrierPages(tracking=_CTT_TRACKING, manage=TRACKING_PAGE),
    # LIVE: https://s.correosexpress.com/SeguimientoSinCP/search-es takes
    # shippingNumber; its "Gestionar entrega" changes the delivery (TEXT:
    # https://www.correosexpress.es/es/atencion-al-cliente/seguimiento-envio/
    # gestiona-tu-entrega).
    "correos_express": CarrierPages(
        tracking="https://s.correosexpress.com/SeguimientoSinCP/search-es"
        "?shippingNumber={n}",
        manage=TRACKING_PAGE,
    ),
    # SITE: GLS Portugal's tracking page fills in the number from match; an
    # international parcel needs nothing more, a domestic one, in Portugal or
    # Spain, the postcode too, typed there (CODE:
    # https://www.gls-portugal.pt/en/iframe-parcel-tracking-cloned/).
    # FlexDelivery changes come only through GLS's own e-mails (TEXT:
    # https://gls-group.com/PT/pt/flexdeliveryservice-entrega/).
    "gls": CarrierPages(
        tracking="https://gls-group.com/PT/pt/receber-envios/seguir-envio/?match={n}"
    ),
    # CODE, TEXT: Paack's page asks for the number and the postcode
    # (https://paack.co/shipments/tracking); changes go through its chat.
    "paack": CarrierPages(tracking="https://paack.co/shipments/tracking"),
    # LIVE: https://tracking.dpd.pt/pt?reference= (TEXT:
    # https://www.dpd.com/pt/en/receive-parcels/track/). myDPD changes the
    # day or the place, without an account, and shows the courier live on
    # the day (TEXT: https://www.dpd.com/pt/pt/receber-encomenda/,
    # https://www.dpd.com/pt/pt/ajuda/dicas-e-truques/apoio-mydpd/).
    "dpd": CarrierPages(
        tracking="https://tracking.dpd.pt/pt?reference={n}",
        manage="https://www.dpdgroup.com/pt/mydpd/",
        live="https://www.dpdgroup.com/pt/mydpd/",
    ),
    # INDEX: https://www.ups.com/track?loc=pt_PT. My Choice changes need an
    # account or UPS's own notifications (INDEX:
    # https://www.ups.com/pt/en/track/change-delivery).
    "ups": CarrierPages(tracking="https://www.ups.com/track?loc=pt_PT&tracknum={n}"),
    # INDEX: https://www.fedex.com/fedextrack/?trknbr=. Delivery Manager
    # only when the sender allows it, through FedEx's own messages (INDEX:
    # https://www.fedex.com/en-pt/shipping-tools/deliverymanager.html).
    "fedex": CarrierPages(tracking="https://www.fedex.com/fedextrack/?trknbr={n}"),
    # INDEX: https://www.seur.com/livetracking/ with segOnlineIdentificador
    # and segOnlineIdioma; it shows the courier on a map once he has the
    # parcel (ARCHIVE: https://www.seur.com/es/recibir/seur-predict/).
    # "Change my delivery" (INDEX:
    # https://www.seur.com/en/private/change-my-delivery/).
    "seur": CarrierPages(
        tracking="https://www.seur.com/livetracking/"
        "?segOnlineIdentificador={n}&segOnlineIdioma=es",
        manage="https://www.seur.com/en/private/change-my-delivery/",
        live=TRACKING_PAGE,
    ),
    # LIVE: https://www.dhl.com/pt-pt/home/tracking.html with tracking-id.
    # On Demand Delivery changes a DHL Express delivery from its 10-digit
    # waybill, as a guest (LIVE:
    # https://delivery.dhl.com/prg/waybill.xhtml?ctrycode=PT).
    "dhl": CarrierPages(
        tracking="https://www.dhl.com/pt-pt/home/tracking.html"
        "?submit=1&tracking-id={n}",
        manage="https://delivery.dhl.com/prg/waybill.xhtml?ctrycode=PT",
        manage_for=_dhl_express,
    ),
    # SITE: MRW's former results page now leads to its tracking page, where
    # the number is typed (https://www.mrw.es/seguimiento/).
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
AMAZON_ORDER_RE: Final = re.compile(r"\d{3}-\d{7}-\d{7}")
# ARCHIVE: Leroy Merlin's help ("Ver estado da encomenda") links its
# orders page, which asks to sign in; no page per order is documented.
LEROY_MERLIN_ORDERS: Final = (
    "https://www.leroymerlin.pt/area-de-cliente/seguir-encomenda/"
)
LEROY_MERLIN_STORE: Final = "leroymerlin.pt"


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
            for url in (pages.tracking, pages.manage, pages.live)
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
    if "{n}" in pages.tracking:
        if not normalized or not validate_tracking_number(normalized, carrier):
            return ParcelLinks()
        tracking = pages.tracking.format(n=quote(normalized, safe=""))
    else:
        tracking = pages.tracking

    def page(value: str | None) -> str | None:
        return tracking if value == TRACKING_PAGE else value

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
                    url = AMAZON_ORDER.format(store=store, order=order)
                    links[order] = OrderLink(url=url, order=order)
        elif store == LEROY_MERLIN_STORE and LEROY_MERLIN_STORE not in links:
            links[LEROY_MERLIN_STORE] = OrderLink(url=LEROY_MERLIN_ORDERS)
    return tuple(links.values())


def parcel_links(parcel: Parcel, state: ParcelState | None = None) -> ParcelLinks:
    """Return a parcel's links (see the module's description)."""
    state = state or parcel.state
    links = carrier_links(state.carrier, state.tracking_number, state.tracking_url)
    return ParcelLinks(
        tracking=links.tracking,
        manage=links.manage,
        live=links.live,
        orders=order_links(parcel),
    )
