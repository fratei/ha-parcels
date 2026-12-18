"""GLS e-mails (FlexDeliveryService, ParcelShop), in many languages.

FlexDeliveryService e-mails announce today's or tomorrow's delivery with a
time window; ParcelShop e-mails say where to collect. Parcel numbers have
11 to 14 digits; the 8-character Track ID works too.

GLS Portugal's countdown notice, "Que comece a contagem decrescente! Temos o
seu envio <número> de <remetente> para entregar nos próximos dias.", says in
its subject that the parcel's data reached GLS: in transit, with no day of
its own; its text may give the expected day. Its delivered notice gives the
number after "N.º de seguimento GLS", which may have 10 digits there, and
the shop's order as "pedido" (research-071-gls, 1 and 5).
"""

from __future__ import annotations

import re
from typing import Final

from ...const import MailKind
from ._common import CarrierSpec

# "N.º de seguimento GLS 1234567890": a 10-digit reference only after it.
_TRACKING_LABELS: Final = ("n.o de seguimento gls", "no de seguimento gls")
_TEN_DIGITS: Final = re.compile(r"\d{10}", re.ASCII)
# The shop in GLS's templates, folded, up to the template's next words: the
# delivered notice's "O seu pedido <pedido> de <loja> com o N.º de
# seguimento GLS", the countdown's "Temos o seu envio <número> de
# <remetente> para entregar" and Spain's "Tu envío <número> de <tienda> no
# se ha podido entregar". A "pedido" refused as a date still has its shop.
# The shop stays on one line, at any length (a name over 60 characters is
# none); the gaps around it may break one ("de Casa do Gato\ncom o N.º de
# seguimento").
_GAP: Final = r"[^\S\n]+"
_EDGE: Final = r"\s+"
_SHOP: Final = r"(?P<shop>[^\n]+?)"
_SHOP_SLOTS: Final = (
    re.compile(
        rf"(?<![a-z])o seu pedido{_GAP}(?:(?!de\s)\S+{_GAP})?de{_EDGE}{_SHOP}{_EDGE}"
        rf"com o n\.?o\.?(?:{_GAP})?de seguimento(?![a-z])"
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
)
