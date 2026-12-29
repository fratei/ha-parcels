"""GLS e-mails (FlexDeliveryService, ParcelShop), in many languages.

FlexDeliveryService e-mails announce today's or tomorrow's delivery with a
time window; ParcelShop e-mails say where to collect. Parcel numbers have
11 to 14 digits; the 8-character Track ID works too.

GLS Portugal's countdown notice, "Que comece a contagem decrescente! Temos o
seu envio <número> de <remetente> para entregar nos próximos dias.", says in
its subject that the parcel's data reached GLS: in transit, with no day of
its own; its text gives the day GLS plans, "Planeamos entregá-lo a
<dia> na seguinte morada", and lists GLS Parcel Shops with their opening
hours, never a delivery window. Its notices give the parcel's number
after "N.º de seguimento GLS" or "número de seguimento GLS", which may have
10 digits there, and the 11- or 12-digit number the shop and GLS abroad
know the parcel by as its "pedido", "encomenda" or "envio": an order, while
that label gives the tracking number (research-071-gls, 1 and 5; #37).
"""

from __future__ import annotations

import re
from typing import Final

from ...const import MailKind
from ._common import CarrierSpec

# "N.º de seguimento GLS 1234567890", "número de seguimento GLS …": a
# 10-digit reference only after it; in GLS's own e-mails also without "GLS",
# as "Pedido: 123456789011 / N.º de seguimento: 1234567890" (#50).
_TRACKING_LABELS: Final = (
    "n.o de seguimento gls",
    "no de seguimento gls",
    "numero de seguimento gls",
    "n.o de seguimento",
    "no de seguimento",
    "numero de seguimento",
)
_TEN_DIGITS: Final = re.compile(r"\d{10}", re.ASCII)
# The shop in GLS's templates, folded, up to the template's next words: the
# delivered notice's "O seu pedido <pedido> de <loja> com o N.º de
# seguimento GLS", the out-for-delivery notice's "A sua encomenda
# <encomenda> da <loja>, com o número de seguimento GLS", the countdown's
# "Temos o seu envio <número> de <remetente> para entregar" and Spain's "Tu
# envío <número> de <tienda> no se ha podido entregar". A "pedido" refused
# as a date still has its shop. The shop stays on one line, at any length (a
# name over 60 characters is none); the gaps around it may break one ("de
# Casa do Gato\ncom o N.º de seguimento").
_GAP: Final = r"[^\S\n]+"
_EDGE: Final = r"\s+"
_SHOP: Final = r"(?P<shop>[^\n]+?)"
_SEGUIMENTO: Final = rf"com o (?:numero|n\.?o\.?)(?:{_GAP})?de seguimento(?![a-z])"
_SHOP_SLOTS: Final = (
    re.compile(
        rf"(?<![a-z])o seu pedido{_GAP}(?:(?!de\s)\S+{_GAP})?de{_EDGE}{_SHOP}{_EDGE}"
        rf"{_SEGUIMENTO}"
    ),
    re.compile(
        rf"(?<![a-z])(?:a{_GAP})?sua encomenda{_GAP}\S+{_GAP}d[aeo]{_EDGE}{_SHOP}"
        rf"{_EDGE}{_SEGUIMENTO}"
    ),
    re.compile(
        rf"(?<![a-z])temos o seu envio{_GAP}\S+{_GAP}de{_EDGE}{_SHOP}{_EDGE}"
        r"para entregar(?![a-z])"
    ),
    re.compile(
        rf"(?<![a-z])tu envio{_GAP}\S+{_GAP}de{_EDGE}{_SHOP}{_EDGE}"
        r"no se ha podido entregar(?![a-z])"
    ),
)
# The day GLS Portugal's countdown plans, folded: "Planeamos entregá-lo a
# 18/12/2026 na seguinte morada", also "entregá-la", "entregar-lhe",
# "entregar o seu envio" and "Prevemos …". Read before any other date, as the
# day alone: the times the e-mail lists are its Parcel Shops' opening hours.
_PLANNED_DAY_SLOTS: Final = (
    re.compile(
        r"(?<![a-z])(?:planeamos|prevemos)\s+"
        r"(?:entrega-l[oa]s?|entregar-lh[eoa]s?|entregar"
        r"(?:\s+(?:o|a|os|as)\s+(?:seus?|suas?)\s+(?:envios?|encomendas?|pedidos?"
        r"|volumes?))?)"
        r"\s+(?:(?:a|em|no\s+dia|dia)\s+)?"
        r"(?P<day>\d|hoje|amanha|segunda|terca|quarta|quinta|sexta|sabado|domingo)"
    ),
)
# The 11- or 12-digit number GLS Portugal's notices give as the parcel's
# "pedido", "encomenda" or "envio", folded: the shop's and GLS abroad's
# number for it, an order while the sentence goes on to the tracking number
# ("A sua encomenda 123456789011 da Loja Exemplo, com o número de seguimento
# GLS 1234567890"), or as a field beside the tracking number's ("Número de
# seguimento GLS: 1234567890 / Encomenda: 123456789011", with or without
# colons and "GLS", #37 rounds 1 and 2, #50).
# Otherwise it's the tracking number, also beside another of GLS's numbers
# for the parcel, as its Track ID.
_NEAR: Final = r"(?:[^\n]|\n(?![^\S\n]*\n)){0,160}?"
_TRACKING_FIELD: Final = (
    r"(?:numero|n\.?o\.?)\s*de seguimento(?:\s*gls)?\s*:?\s*\d{10}(?![0-9a-z])"
)
_ORDER_FIELD: Final = (
    r"(?<![a-z])(?:pedido|encomenda|envio)\s*:?\s*(?P<order>\d{11,12})(?![0-9a-z])"
)
_ORDER_SLOTS: Final = (
    re.compile(
        r"(?<![a-z])(?:(?:o|a)\s+)?(?:seu|sua)\s+(?:pedido|encomenda|envio)\s+"
        r"(?P<order>\d{11,12})(?![0-9a-z])"
        rf"(?={_NEAR}(?:numero|n\.?o\.?)\s*de seguimento"
        r"(?![a-z]))"
    ),
    re.compile(rf"{_TRACKING_FIELD}{_NEAR}{_ORDER_FIELD}"),
    re.compile(rf"{_ORDER_FIELD}(?={_NEAR}{_TRACKING_FIELD})"),
)

SPEC: Final = CarrierSpec(
    carrier="gls",
    brands=("gls", "flexdeliveryservice", "gls parcelshop"),
    link_hosts=(
        "gls-group.eu",
        "gls-group.com",
        "gls-portugal.pt",
        "gls-portugal.com",
        "gls-spain.es",
        "gls-spain.com",
        "gls-italy.com",
        "gls-info.nl",
        "gls-netherlands.com",
        "gls-pakete.de",
        "gls-france.com",
        "gls.*",
    ),
    link_params=("match", "parcelno", "parcelnumber", "trackid", "numero", "match1"),
    labels=(
        "trackid",
        "track id",
        "track-id",
        "gls-paketnummer",
        "gls paketnummer",
        "numero de bulto",
        "numero de volume",
        "parcel id",
        "pakketnummer gls",
        *_TRACKING_LABELS,
    ),
    phrases=(
        (MailKind.IN_TRANSIT, "que comece a contagem decrescente"),
        (MailKind.IN_TRANSIT, "para entregar nos proximos dias"),
    ),
    label_formats=tuple((label, _TEN_DIGITS) for label in _TRACKING_LABELS),
    subject_number=re.compile(
        r"(?<![a-z])temos o seu envio\s+(?P<number>\d{11,12})(?![0-9a-z])"
    ),
    shop_slots=_SHOP_SLOTS,
    eta_slots=_PLANNED_DAY_SLOTS,
    order_slots=_ORDER_SLOTS,
)
