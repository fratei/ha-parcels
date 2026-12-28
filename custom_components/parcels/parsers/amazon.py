"""Parser for Amazon order and shipping e-mails.

Amazon's layouts differ per marketplace and change often, so the parser is
driven by keywords and labels rather than one fixed template. The subject
gives the e-mail's kind (with phrases near the top of the body as a weaker
fallback), labels such as "Arriving:", "Chegada:" or "Zustellung:" give
the delivery estimates, and the order number, the shipment ID (from the
"Track package" link) and any carrier tracking number are collected from
the whole e-mail. Links are only read as strings, never fetched.

A delivery PIN or one-time password is read for any kind; an e-mail whose
only news is such a code for an order or a package gets the kind ``CODE``.
Products below a recommendations heading ("Buy again", "Inspired by your
shopping trends") weren't ordered and aren't items.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import tzinfo
import re
from typing import TypeGuard
from urllib.parse import urlencode, urlsplit, urlunsplit

from ..const import MailKind
from . import returns, tracking
from ._amazon_shopify_common import (
    MAX_POINT_CHARS,
    CarrierMention,
    FoundNumber,
    KindPattern,
    add_item,
    carrier_mentions,
    clip,
    detect_kind,
    event_time,
    find_numbers,
    fold_text,
    kind_table,
    label_values,
    line_bounds,
    local_date,
    named_carriers,
    own_https_url,
    pickup_point,
    quantity_items,
    query_params,
    today_eta,
    unwrap_url,
    url_host,
    url_path,
    words_regex,
)
from .base import (
    Eta,
    Link,
    MailMessage,
    ParsedShipment,
    ParseResult,
    SenderVerdict,
    shipment_base,
    shipment_key,
)
from .codes import find_code, has_code_label, mask_codes
from .eta import find_eta, parse_eta, parse_time_window
from .items import recommendations_start, unique_items
from .senders import lookup

PARSER = "amazon"
MERCHANT = "Amazon"

ORDER_NUMBER_RE = re.compile(r"(?<![\dA-Za-z-])\d{3}-\d{7}-\d{7}(?![\d-])")
# Digital orders (Kindle, apps, video) never ship a parcel.
_DIGITAL_ORDER_RE = re.compile(r"(?<![\dA-Za-z-])D\d{2}-\d{7}-\d{7}(?![\d-])")
_SHIPMENT_ID_RE = re.compile(r"[A-Za-z0-9]{6,20}")
# A package's place in its shipment, from 0.
_PACKAGE_INDEX_RE = re.compile(r"[0-9]{1,3}")
_ASIN_PATH_RE = re.compile(r"/(?:dp|gp/product|gp/aw/d)/([A-Z0-9]{10})(?=[/?#]|$)")
# A quoted product title in a folded subject; truncated titles lose the
# closing quote.
_QUOTED_RE = re.compile(r'"[^"]*(?:"|$)')
_KEPT_PARAMS = frozenset({"orderid", "shipmentid", "packageindex", "itemid"})
_MAX_ORDERS = 10

# Kinds whose key identifier is the order number.
_ORDER_KINDS = frozenset({MailKind.ORDER, MailKind.CANCELLED, MailKind.RETURN})
# Kinds whose e-mails may give a locker code under a bare "Code:" label.
_LOCKER_KINDS = frozenset({MailKind.READY_FOR_PICKUP, MailKind.ATTEMPTED})
# Kinds without a delivery code: the parcel won't be delivered.
_NO_CODE_KINDS = frozenset({MailKind.CANCELLED, MailKind.RETURN})
# Confidence by (kind found in the subject, key identifier present).
_CONFIDENCE: dict[tuple[bool, bool], float] = {
    (True, True): 0.9,
    (True, False): 0.7,
    (False, True): 0.6,
    (False, False): 0.5,
}
# Confidence of a code-only e-mail, with and without a code label in the
# subject.
_CODE_CONFIDENCE = {True: 0.9, False: 0.8}
# Kinds that carry a delivery estimate.
_ETA_KINDS = frozenset(
    {
        MailKind.ORDER,
        MailKind.SHIPPED,
        MailKind.IN_TRANSIT,
        MailKind.OUT_FOR_DELIVERY,
        MailKind.DELAYED,
        MailKind.ATTEMPTED,
    }
)


# Subject patterns, on the folded subject without quoted product titles,
# in order of precedence.
_SUBJECT_PATTERNS: tuple[KindPattern, ...] = (
    *kind_table(
        MailKind.CANCELLED,
        en=r"cancel(?:l?ed|lation)",
        pt=r"cancelad[oa]s?|cancelamento",
        es=r"cancelad[oa]s?|cancelacion",
        de=r"storniert|stornierung|storno",
        fr=r"annulee?s?|annulation",
        it=r"annullat[oaie]|cancellat[oaie]|annullamento",
        nl=r"geannuleerd|annulering",
    ),
    *kind_table(
        MailKind.RETURN,
        en=r"refund(?:ed|s)?|your\s+return|return\s+(?:received|processed|started"
        r"|requested|request|label|confirmation|confirmed|dropped\s+off)",
        pt=r"reembols\w*|devolucao|devolvid[oa]",
        es=r"reembols\w*|devolucion|devuelt[oa]",
        de=r"erstattung|ruckerstattung|erstattet|rucksendung|retoure",
        fr=r"rembours\w*|votre\s+retour|retour\s+(?:recu|enregistre|accepte)",
        it=r"rimbors\w*|il\s+tuo\s+reso|reso\s+(?:ricevuto|accettato|registrato)",
        nl=r"terugbetal\w*|terugbetaald|restitutie|(?:je|uw)\s+retour"
        r"|retour\s+(?:ontvangen|aangemeld)",
    ),
    *kind_table(
        MailKind.ATTEMPTED,
        en=r"delivery\s+attempt(?:ed)?|attempted\s+delivery|missed\s+delivery"
        r"|we\s+(?:attempted|tried)\s+to\s+deliver"
        r"|(?:could\s+not|couldn't|unable\s+to)\s+(?:be\s+)?deliver(?:ed)?",
        pt=r"tentativa\s+de\s+entrega|tentamos\s+entregar"
        r"|nao\s+(?:foi\s+possivel|conseguimos)\s+entregar",
        es=r"intento\s+de\s+entrega|intentamos\s+entregar"
        r"|hemos\s+intentado\s+entregar|no\s+(?:hemos\s+podido|pudimos)\s+entregar",
        de=r"zustellversuch|zustellung\s+nicht\s+moglich"
        r"|(?:konnte|konnten)\s+nicht\s+zugestellt|nicht\s+zugestellt\s+werden",
        fr=r"tentative\s+de\s+livraison|nous\s+avons\s+tente\s+de\s+livrer"
        r"|livraison\s+(?:tentee|impossible|echouee)|n'avons\s+pas\s+pu\s+livrer",
        it=r"tentativo\s+di\s+consegna|abbiamo\s+tentato\s+di\s+consegnare"
        r"|consegna\s+(?:non\s+riuscita|tentata|fallita|mancata)|mancata\s+consegna",
        nl=r"bezorgpoging|bezorging\s+(?:mislukt|niet\s+gelukt)"
        r"|geprobeerd\s+(?:\w+\s+){0,3}te\s+bezorgen|niet\s+bezorgd\s+kunnen",
    ),
    *kind_table(
        MailKind.READY_FOR_PICKUP,
        en=r"ready\s+for\s+(?:pick\s?-?up|collection)"
        r"|ready\s+to\s+(?:be\s+)?(?:picked\s+up|collected|pick\s+up|collect)"
        r"|available\s+for\s+(?:pick\s?-?up|collection)"
        r"|(?:pick\s+up|collect)\s+your\s+(?:package|parcel|order)",
        pt=r"pront[oa]s?\s+para\s+(?:levantamento|levantar|recolha)"
        r"|disponivel\s+para\s+(?:levantamento|levantar|recolha)"
        r"|aguarda\s+(?:o\s+seu\s+)?levantamento",
        es=r"list[oa]s?\s+para\s+(?:recoger|recogida|retirar)"
        r"|disponible\s+para\s+(?:recoger|recogida)|recoge\s+tu\s+(?:paquete|pedido)",
        de=r"abholbereit|bereit\s+zur\s+abholung|zur\s+abholung\s+bereit"
        r"|kann\s+(?:jetzt\s+)?abgeholt\s+werden|liegt\s+zur\s+abholung",
        fr=r"pret\s+(?:a\s+etre\s+retire|pour\s+le\s+retrait|a\s+retirer)"
        r"|disponible\s+(?:au|en|pour\s+le)\s+retrait|retirez\s+votre\s+colis",
        it=r"pront[oa]\s+(?:per\s+il\s+ritiro|da\s+ritirare|per\s+essere\s+ritirat[oa])"
        r"|disponibile\s+per\s+il\s+ritiro|ritira\s+il\s+tuo\s+pacco",
        nl=r"klaar\s+(?:om\s+(?:op|af)\s+te\s+halen|voor\s+ophalen)"
        r"|ligt\s+(?:voor\s+je\s+)?klaar|kan\s+(?:worden\s+)?opgehaald",
    ),
    *kind_table(
        MailKind.DELAYED,
        en=r"delayed|running\s+late|now\s+arriving|new\s+delivery\s+date"
        r"|later\s+than\s+(?:expected|planned|originally\s+expected)|delivery\s+delay",
        pt=r"atrasad[oa]s?|atraso|mais\s+tarde\s+do\s+que\s+(?:o\s+)?previsto"
        r"|nova\s+data\s+de\s+entrega",
        es=r"retrasad[oa]s?|retraso|mas\s+tarde\s+de\s+lo\s+previsto"
        r"|nueva\s+fecha\s+de\s+entrega",
        de=r"verspatet|verspatung|verzogert|verzogerung"
        r"|spater\s+als\s+(?:erwartet|geplant)"
        r"|neue[rs]?\s+(?:liefertermin|zustelltermin|lieferdatum)",
        fr=r"en\s+retard|retardee?s?|plus\s+tard\s+que\s+prevu"
        r"|nouvelle\s+date\s+de\s+livraison",
        it=r"in\s+ritardo|ritardat[oaie]|ritardo|piu\s+tardi\s+del\s+previsto"
        r"|nuova\s+data\s+di\s+consegna",
        nl=r"vertraagd|vertraging|later\s+dan\s+verwacht|nieuwe\s+bezorgdatum",
    ),
    *kind_table(
        MailKind.OUT_FOR_DELIVERY,
        en=r"out\s+for\s+delivery|arriving\s+today|arrives\s+today"
        r"|will\s+be\s+delivered\s+today|delivering\s+today",
        pt=r"saiu\s+para\s+(?:a\s+)?entrega|em\s+(?:distribuicao|entrega)"
        r"|chega\s+hoje|entrega\s+hoje|sera\s+entregue\s+hoje",
        es=r"en\s+reparto|llega\s+hoy|(?:se\s+)?entrega\s+hoy"
        r"|sera\s+entregad[oa]\s+hoy",
        de=r"in\s+zustellung|wird\s+heute\s+(?:zugestellt|geliefert)"
        r"|kommt\s+heute(?:\s+an)?|zustellung\s+heute|lieferung\s+heute",
        fr=r"en\s+cours\s+de\s+livraison|livraison\s+aujourd'hui"
        r"|arrive\s+aujourd'hui|sera\s+livree?\s+aujourd'hui",
        it=r"in\s+consegna|arriva\s+oggi|consegna\s+oggi|in\s+arrivo\s+oggi"
        r"|sara\s+consegnat[oa]\s+oggi",
        nl=r"wordt\s+vandaag\s+(?:bezorgd|geleverd)|vandaag\s+verwacht"
        r"|bezorging\s+vandaag|komt\s+vandaag(?:\s+aan)?"
        r"|onderweg\s+voor\s+bezorging",
    ),
    *kind_table(
        MailKind.DELIVERED,
        en=r"delivered",
        pt=r"entregues?",
        es=r"entregad[oa]s?",
        de=r"zugestellt|geliefert",
        fr=r"livree?s?",
        it=r"consegnat[oaie]",
        nl=r"bezorgd|afgeleverd|geleverd",
    ),
    *kind_table(
        MailKind.SHIPPED,
        en=r"shipped|dispatched|on\s+(?:its|the)\s+way|in\s+transit|arriving"
        r"|will\s+arrive",
        pt=r"enviad[oa]s?|expedid[oa]s?|a\s+caminho|em\s+transito|chega(?:ra)?"
        r"|vai\s+chegar",
        es=r"enviad[oa]s?|en\s+camino|en\s+transito|llega(?:ra)?|va\s+a\s+llegar",
        de=r"versandt|verschickt|versendet|unterwegs|ist\s+auf\s+dem\s+weg"
        r"|kommt\s+(?:morgen|bald|am)",
        fr=r"expediee?s?|en\s+route|en\s+chemin|en\s+transit|arrivera",
        it=r"spedit[oaie]|in\s+arrivo|in\s+viaggio|in\s+transito|arrivera",
        nl=r"verzonden|verstuurd|onderweg|komt\s+(?:morgen|eraan)",
    ),
    *kind_table(
        MailKind.ORDER,
        en=r"ordered|order\s+(?:confirmation|confirmed|placed|received)"
        r"|your\s+(?:amazon(?:\.[a-z.]+)?\s+)?order\s+(?:of|from|for|with)"
        r"|thank(?:s|\s+you)\s+for\s+your\s+order",
        pt=r"encomenda\s+(?:efetuada|confirmada|realizada|recebida)|encomendado"
        r"|confirmacao\s+d[ae]\s+encomenda|a\s+sua\s+encomenda\s+d[ae]\s+amazon"
        r"|obrigad[oa]\s+pela\s+sua\s+encomenda|^\s*encomenda\s*:"
        # Newer e-mails say "pedido"; "pedido confirmado/realizado" and
        # "pedido:" are Spanish too and stay with es, so that a Spanish
        # e-mail of unknown language isn't read as Portuguese. "O seu
        # pedido da Amazon" starts the subject, as an update about the
        # order can name it further on.
        r"|pedido\s+(?:efetuado|recebido)|confirmacao\s+d[eo]\s+(?:seu\s+)?pedido"
        r"|^\s*o\s+seu\s+pedido\s+(?:d[aeo]|n[ao])\s+amazon"
        r"|obrigad[oa]\s+pelo\s+seu\s+pedido",
        es=r"pedido\s+(?:realizado|confirmado|recibido|efectuado)"
        r"|confirmacion\s+del?\s+pedido|tu\s+pedido\s+(?:de|en)\s+amazon"
        r"|gracias\s+por\s+tu\s+pedido|^\s*pedido\s*:",
        de=r"bestellt|bestellbestatigung|bestellung\s+(?:bestatigt|eingegangen)"
        r"|ihre\s+amazon(?:\.[a-z.]+)?(?:-|\s+)bestellung"
        r"|(?:vielen\s+)?dank\s+fur\s+ihre\s+bestellung",
        fr=r"commandee?s?\s*:|commande\s+(?:confirmee|passee|recue|enregistree)"
        r"|confirmation\s+de\s+(?:votre\s+)?commande|votre\s+commande\s+amazon"
        r"|merci\s+pour\s+votre\s+commande",
        it=r"ordinat[oaie]|ordine\s+(?:confermato|effettuato|ricevuto)"
        r"|conferma\s+(?:d'ordine|dell'ordine|ordine)|il\s+tuo\s+ordine\s+amazon"
        r"|grazie\s+per\s+il\s+tuo\s+ordine",
        nl=r"besteld|bestelbevestiging|bestelling\s+(?:bevestigd|geplaatst|ontvangen)"
        r"|(?:je|uw)\s+amazon(?:\.[a-z.]+)?(?:-|\s+)bestelling"
        r"|bedankt\s+voor\s+(?:je|uw)\s+bestelling",
    ),
)

# Body sentences, used only when the subject has no known pattern; the
# earliest one near the top of the e-mail wins.
_BODY_PATTERNS: tuple[KindPattern, ...] = (
    *kind_table(
        MailKind.CANCELLED,
        en=r"(?:has\s+been|was|have\s+been|were)\s+cancel+ed",
        pt=r"foi\s+cancelad[oa]|foram\s+cancelad[oa]s",
        es=r"ha\s+sido\s+cancelad[oa]|se\s+ha\s+cancelado",
        de=r"wurde\s+storniert|wurden\s+storniert",
        fr=r"a\s+ete\s+annulee?",
        it=r"e\s+stat[oa]\s+annullat[oa]",
        nl=r"is\s+geannuleerd",
    ),
    *kind_table(
        MailKind.RETURN,
        en=r"refund\s+(?:of|for|has|was|issued)"
        r"|(?:we've|we\s+have)\s+(?:issued|processed)\s+(?:a|your)\s+refund",
        pt=r"reembolso\s+(?:de|do|da|emitido|processado)",
        es=r"reembolso\s+(?:de|del|emitido|procesado)",
        de=r"erstattung\s+(?:fur|von|veranlasst)",
        fr=r"remboursement\s+(?:de|pour|effectue)",
        it=r"rimborso\s+(?:di|per|emesso)",
        nl=r"terugbetaling\s+(?:van|voor)",
    ),
    *kind_table(
        MailKind.ATTEMPTED,
        en=r"(?:attempted|tried)\s+to\s+deliver",
        pt=r"tentamos\s+entregar",
        es=r"(?:intentamos|hemos\s+intentado)\s+entregar",
        de=r"zustellversuch",
        fr=r"tente\s+de\s+livrer",
        it=r"tentato\s+di\s+consegnare",
        nl=r"geprobeerd\s+(?:\w+\s+){0,3}te\s+bezorgen|bezorgpoging",
    ),
    *kind_table(
        MailKind.READY_FOR_PICKUP,
        en=r"ready\s+for\s+(?:pick\s?-?up|collection)",
        pt=r"pront[oa]\s+para\s+levantamento",
        es=r"list[oa]\s+para\s+recoger",
        de=r"abholbereit|bereit\s+zur\s+abholung",
        fr=r"pret\s+a\s+etre\s+retire",
        it=r"pront[oa]\s+per\s+il\s+ritiro",
        nl=r"klaar\s+om\s+op\s+te\s+halen|ligt\s+(?:voor\s+je\s+)?klaar",
    ),
    *kind_table(
        MailKind.DELAYED,
        en=r"(?:is|has\s+been)\s+delayed|running\s+late|later\s+than\s+expected",
        pt=r"esta\s+atrasad[oa]|mais\s+tarde\s+do\s+que\s+(?:o\s+)?previsto",
        es=r"se\s+ha\s+retrasado|mas\s+tarde\s+de\s+lo\s+previsto",
        de=r"(?:verspatet|verzogert)\s+sich",
        fr=r"est\s+retardee?|en\s+retard",
        it=r"e\s+in\s+ritardo",
        nl=r"is\s+vertraagd",
    ),
    *kind_table(
        MailKind.OUT_FOR_DELIVERY,
        en=r"out\s+for\s+delivery|arriving\s+today",
        pt=r"saiu\s+para\s+(?:a\s+)?entrega|chega\s+hoje",
        es=r"esta\s+en\s+reparto|llega\s+hoy",
        de=r"in\s+zustellung|wird\s+heute\s+zugestellt",
        fr=r"en\s+cours\s+de\s+livraison|arrive\s+aujourd'hui",
        it=r"e\s+in\s+consegna|arriva\s+oggi",
        nl=r"wordt\s+vandaag\s+bezorgd|komt\s+vandaag",
    ),
    *kind_table(
        MailKind.DELIVERED,
        en=r"(?:was|has\s+been)\s+delivered",
        pt=r"foi\s+entregue",
        es=r"(?:se\s+ha|ha\s+sido)\s+entregad[oa]",
        de=r"wurde\s+zugestellt",
        fr=r"a\s+ete\s+livree?",
        it=r"e\s+stat[oa]\s+consegnat[oa]",
        nl=r"is\s+(?:bezorgd|afgeleverd)",
    ),
    # Footers say "this e-mail was sent from an address that ...", so a
    # "sent from" never counts.
    *kind_table(
        MailKind.SHIPPED,
        en=r"(?:has|have)\s+(?:been\s+)?shipped|is\s+on\s+(?:its|the)\s+way",
        pt=r"foi\s+enviad[oa](?!\s+(?:de|desde|a\s+partir)\s)|esta\s+a\s+caminho",
        es=r"(?:se\s+ha|ha\s+sido)\s+enviad[oa](?!\s+(?:de|desde)\s)"
        r"|esta\s+en\s+camino",
        de=r"wurde\s+versandt|ist\s+unterwegs",
        fr=r"a\s+ete\s+expediee?|est\s+en\s+route",
        it=r"e\s+stat[oa]\s+spedit[oa]|e\s+in\s+arrivo",
        nl=r"is\s+(?:verzonden|onderweg)(?!\s+vanaf\s)",
    ),
    *kind_table(
        MailKind.ORDER,
        en=r"thank(?:s|\s+you)\s+for\s+your\s+order",
        pt=r"obrigad[oa]\s+(?:pela\s+sua\s+encomenda|pelo\s+seu\s+pedido)",
        es=r"gracias\s+por\s+tu\s+pedido",
        de=r"(?:vielen\s+)?dank\s+fur\s+ihre\s+bestellung",
        fr=r"merci\s+pour\s+votre\s+commande",
        it=r"grazie\s+per\s+il\s+tuo\s+ordine",
        nl=r"bedankt\s+voor\s+(?:je|uw)\s+bestelling",
    ),
)

# Requests for a rating or a review: never about a parcel.
_FEEDBACK_RE = re.compile(
    r"(?<![a-z0-9])(?:rate\s+your|how\s+was\s+your|how\s+did\s+we\s+do"
    r"|review\s+your\s+(?:recent\s+)?purchase|leave\s+(?:seller\s+)?feedback"
    r"|share\s+your\s+experience|avalie\s+(?:a\s+sua|o\s+seu)"
    r"|como\s+foi\s+(?:a\s+sua|o\s+seu)|valora\s+tu|que\s+te\s+ha\s+parecido"
    r"|bewerten?\s+(?:sie|deine?n?|ihre?n?)|wie\s+war|evaluez\s+votre"
    r"|donnez\s+votre\s+avis|valuta\s+(?:il|la|l')|lascia\s+una\s+recensione"
    r"|beoordeel\s+(?:je|uw)|hoe\s+was)(?![a-z0-9])"
)

# Delivery estimate labels. Distinctive phrases may stand without a colon;
# single words only count as a label when a colon follows.
_ETA_LOOSE = (
    "arriving",
    "now arriving",
    "estimated delivery",
    "expected delivery",
    "delivery estimate",
    "guaranteed delivery",
    "estimated arrival",
    "new delivery date",
    "new estimated delivery",
    "entrega prevista",
    "chegada prevista",
    "previsao de entrega",
    "data de entrega prevista",
    "data prevista de entrega",
    "nova data de entrega",
    "llegada prevista",
    "entrega estimada",
    "fecha de entrega",
    "fecha de entrega prevista",
    "fecha estimada de entrega",
    "nueva fecha de entrega",
    "voraussichtliche zustellung",
    "voraussichtliche lieferung",
    "neue voraussichtliche zustellung",
    "voraussichtliches lieferdatum",
    "zustellung voraussichtlich",
    "lieferung voraussichtlich",
    "lieferdatum",
    "neues lieferdatum",
    "livraison prevue",
    "livraison estimee",
    "date de livraison",
    "date de livraison prevue",
    "nouvelle date de livraison",
    "arrivee prevue",
    "consegna prevista",
    "consegna stimata",
    "arrivo previsto",
    "data di consegna",
    "data di consegna prevista",
    "nuova data di consegna",
    "verwachte bezorging",
    "verwachte levering",
    "verwachte bezorgdatum",
    "geschatte bezorging",
    "bezorgdatum",
    "nieuwe bezorgdatum",
)
_ETA_STRICT = (
    "arrives",
    "arrive",
    "expected",
    "delivery",
    "chegada",
    "chega",
    "entrega",
    "llegada",
    "llega",
    "zustellung",
    "lieferung",
    "ankunft",
    "livraison",
    "arrivee",
    "arrivo",
    "consegna",
    "bezorging",
    "levering",
)


def _alternation(words: tuple[str, ...]) -> str:
    """Join folded phrases into a regex alternation, longest first."""
    ordered = sorted(set(words), key=len, reverse=True)
    return "|".join(r"\s+".join(re.escape(w) for w in p.split()) for p in ordered)


_ETA_LABEL_RE = re.compile(
    rf"(?<![a-z0-9])(?:(?:{_alternation(_ETA_LOOSE)})(?![a-z0-9])(?:\s*:)?"
    rf"|(?:{_alternation(_ETA_STRICT)})\s*:)"
)
# A label for the old estimate in a delay notice ("Previously expected:").
_PREVIOUS_RE = re.compile(
    r"(?<![a-z])(?:previous(?:ly)?|originally|original|anteriormente|anterior"
    r"|inicialmente|ursprunglich\w*|bisherig\w*|zuvor|initialement|precedemment"
    r"|precedentemente|originariamente|inizialmente|eerder|oorspronkelijk\w*)"
    r"(?![a-z])"
)

# Link texts of buttons that point to a product page.
_BUTTON_RE = words_regex(
    (
        "buy it again",
        "buy again",
        "view item",
        "view your item",
        "write a review",
        "track package",
        "view order",
        "view or edit order",
        "return or replace items",
        "comprar de novo",
        "comprar novamente",
        "ver artigo",
        "acompanhar encomenda",
        "seguir encomenda",
        "comprar de nuevo",
        "volver a comprar",
        "ver articulo",
        "ver producto",
        "seguir paquete",
        "seguir envio",
        "ver pedido",
        "erneut kaufen",
        "nochmals kaufen",
        "artikel ansehen",
        "sendung verfolgen",
        "paket verfolgen",
        "bestellung ansehen",
        "acheter a nouveau",
        "acheter de nouveau",
        "voir l'article",
        "suivre votre colis",
        "suivre le colis",
        "voir la commande",
        "acquista di nuovo",
        "acquista ancora",
        "visualizza articolo",
        "traccia il pacco",
        "monitora il pacco",
        "visualizza ordine",
        "opnieuw kopen",
        "nogmaals kopen",
        "artikel bekijken",
        "pakket volgen",
        "volg je pakket",
        "bestelling bekijken",
    )
)

_LOCKER_RE = words_regex(
    ("amazon locker", "amazon hub", "amazon counter", "hub locker", "hub counter")
)


@dataclass(slots=True)
class _Context:
    """What the helpers of one parse need to know about the e-mail."""

    message: MailMessage
    verdict: SenderVerdict
    tz: tzinfo
    text: str
    folded: str
    lang: str | None
    orders: tuple[str, ...]
    items: tuple[str, ...]
    urls: tuple[str, ...]


def _is_amazon_url(url: str) -> bool:
    """Return True for a link to an Amazon marketplace."""
    host = url_host(url)
    info = lookup(host) if host else None
    return info is not None and info.parser == PARSER


def _amazon_urls(links: tuple[Link, ...]) -> tuple[str, ...]:
    """Return every Amazon URL in the links, unwrapping click trackers."""
    urls: list[str] = []
    for link in links:
        urls.extend(
            url
            for url in unwrap_url(link.url)
            if url not in urls and _is_amazon_url(url)
        )
    return tuple(urls)


def _add_unique(values: list[str], value: str, limit: int = _MAX_ORDERS) -> None:
    if value not in values and len(values) < limit:
        values.append(value)


def _order_numbers(subject: str, text: str, urls: tuple[str, ...]) -> tuple[str, ...]:
    """Return the order numbers in the subject, the text and Amazon links."""
    orders: list[str] = []
    for source in (subject, text):
        for match in ORDER_NUMBER_RE.finditer(source):
            _add_unique(orders, match.group(0))
    for url in urls:
        for key, value in query_params(url):
            if key.lower() == "orderid" and ORDER_NUMBER_RE.fullmatch(value):
                _add_unique(orders, value)
    return tuple(orders)


def _link_shipments(url: str) -> list[tuple[str, int | None]]:
    """Return the shipments a link names, with its package's index if it gives one.

    The index counts when every one the link gives is the same small number.
    """
    params = query_params(url)
    indexes = [value for key, value in params if key.lower() == "packageindex"]
    index: int | None = None
    if (
        indexes
        and all(_PACKAGE_INDEX_RE.fullmatch(value) for value in indexes)
        and len({int(value) for value in indexes}) == 1
    ):
        index = int(indexes[0])
    return [
        (value, index)
        for key, value in params
        if key.lower() == "shipmentid" and _SHIPMENT_ID_RE.fullmatch(value)
    ]


def _shipment_ids(urls: tuple[str, ...]) -> list[str]:
    """Return the shipments of the "Track package" links, one per package.

    A package after its shipment's first adds its index (see shipment_key).
    A link without an index is about a package another link gives one of.
    """
    found = [pair for url in urls for pair in _link_shipments(url)]
    indexed = {shipment for shipment, index in found if index is not None}
    ids: list[str] = []
    for shipment, index in found:
        if index is None and shipment in indexed:
            continue
        _add_unique(ids, shipment_key(shipment, index))
    return ids


def link_shipment_ids(links: tuple[Link, ...]) -> list[str]:
    """Return the shipments the Amazon links of an e-mail name, as this
    parser reads them (see ``_shipment_ids``)."""
    return _shipment_ids(_amazon_urls(links))


def _link_asins(link: Link) -> list[str]:
    """Return the ASINs of the Amazon product pages a link goes to."""
    return [
        match.group(1)
        for url in unwrap_url(link.url)
        if _is_amazon_url(url) and (match := _ASIN_PATH_RE.search(url_path(url)))
    ]


def product_buttons(links: Iterable[Link]) -> list[str]:
    """Return the texts of the links to Amazon product pages.

    A "Buy again" button under an ordered item is such a link, so it isn't
    taken for the recommendations heading of the same name (see
    ``items.recommendations_start``).
    """
    return [link.text for link in links if _link_asins(link)]


def _subject_title(subject: str) -> str | None:
    """Return the quoted product title of a subject, if any."""
    folded = fold_text(subject)
    match = _QUOTED_RE.search(folded)
    if match is None:
        return None
    return subject[match.start() + 1 : match.end()].rstrip("\"'\u201d\u00bb")


def _items(
    message: MailMessage, text: str, folded: str
) -> tuple[tuple[str, ...], frozenset[str]]:
    """Return the product titles and the ASINs of the product links.

    Only product links whose text appears in the body before any
    recommendations heading ("Buy again", "Recommended for you") count:
    image links (whose text is the image's alt text) and recommended or
    previously bought products aren't ordered items.
    """
    items: list[str] = []
    asins: set[str] = set()
    products: list[Link] = []
    for link in message.links:
        if found := _link_asins(link):
            asins.update(found)
            products.append(link)
    # A "Buy again" button under an ordered item links to the product; it
    # isn't the heading of the same name.
    cut = recommendations_start(text, buttons=[link.text for link in products])
    if cut is not None:
        text, folded = text[:cut], folded[:cut]
    flat = " ".join(folded.split())
    for link in products:
        title = " ".join(fold_text(link.text).split())
        if title and not _BUTTON_RE.search(title) and title in flat:
            add_item(items, link.text)
    if not items:
        quantity_items(text, folded, items)
    if not items and (title := _subject_title(message.subject)):
        add_item(items, title)
    return tuple(unique_items(items)), frozenset(asins)


def _label_etas(ctx: _Context, kind: MailKind) -> list[tuple[int, Eta]]:
    """Return the estimates that follow a delivery label, in text order."""
    found: list[tuple[int, Eta]] = []
    for value in label_values(ctx.text, ctx.folded, _ETA_LABEL_RE):
        line_start, _ = line_bounds(ctx.folded, value.label_start)
        if _PREVIOUS_RE.search(ctx.folded, line_start, value.start):
            continue
        eta = parse_eta(value.value, ctx.message.date, ctx.tz, ctx.lang)
        if (
            eta is None
            and kind is MailKind.OUT_FOR_DELIVERY
            and (window := parse_time_window(value.value)) is not None
        ):
            day = local_date(ctx.message.date, ctx.tz)
            eta = Eta(day, day, window[0], window[1])
        if eta is not None:
            found.append((value.label_start, eta))
    return found


def _etas(ctx: _Context, kind: MailKind) -> list[tuple[int, Eta]]:
    """Return the delivery estimates for kinds that have one."""
    if kind not in _ETA_KINDS:
        return []
    found = _label_etas(ctx, kind)
    if not found and (eta := find_eta(ctx.text, ctx.message.date, ctx.tz, ctx.lang)):
        found = [(-1, eta)]
    if not found and kind is MailKind.OUT_FOR_DELIVERY:
        found = [(-1, today_eta(ctx.message, ctx.tz))]
    return found


def _group_items(
    ctx: _Context, marks: list[tuple[int, int]], count: int
) -> list[tuple[str, ...]]:
    """Split the items between deliveries by the label each one follows.

    ``marks`` holds the text position of each delivery's estimate label and
    the delivery's index; an item goes to the last label before it.
    """
    groups: list[list[str]] = [[] for _ in range(count)]
    ordered = sorted(marks)
    first = ordered[0][0]
    for item in ctx.items:
        pos = ctx.text.find(item, first)
        if pos < 0:
            pos = ctx.text.find(item)
        index = ordered[0][1]
        for label_pos, group in ordered:
            if label_pos <= pos:
                index = group
        groups[index].append(item)
    return [tuple(group) for group in groups]


def _order_shipments(
    ctx: _Context, etas: list[tuple[int, Eta]]
) -> list[ParsedShipment]:
    """One ORDER shipment, or one per delivery when estimates differ."""
    distinct: list[Eta] = []
    marks: list[tuple[int, int]] = []
    for pos, eta in etas:
        if eta not in distinct:
            distinct.append(eta)
        if pos >= 0:
            marks.append((pos, distinct.index(eta)))
    if len(distinct) < 2 or not marks:
        return [
            ParsedShipment(
                kind=MailKind.ORDER,
                eta=distinct[0] if distinct else None,
                order_numbers=ctx.orders,
                items=ctx.items,
            )
        ]
    groups = _group_items(ctx, marks, len(distinct))
    return [
        ParsedShipment(
            kind=MailKind.ORDER,
            eta=eta,
            order_numbers=ctx.orders,
            items=group,
        )
        for eta, group in zip(distinct, groups, strict=True)
    ]


def _pickup_point(ctx: _Context) -> str | None:
    """Return the pickup point of a pickup notice."""
    point = pickup_point(ctx.text, ctx.folded)
    if point is None and (match := _LOCKER_RE.search(ctx.folded)):
        _, end = line_bounds(ctx.text, match.start())
        point = clip(ctx.text[match.start() : end], MAX_POINT_CHARS).rstrip(".") or None
    return point


def _track_url(ctx: _Context, shipment: str | None) -> str | None:
    """Return the cleaned "Track package" link for a package, if it's safe.

    ``shipment`` is the package's key: its shipment ID, and its index after
    the first.
    """
    if shipment is None:
        return None
    for url in ctx.urls:
        if shipment not in {
            shipment_key(found, index) for found, index in _link_shipments(url)
        } or not own_https_url(url, ctx.message, ctx.verdict):
            continue
        try:
            path = urlsplit(url).path
        except ValueError:
            continue
        path = "/".join(part for part in path.split("/") if not part.startswith("ref="))
        params = query_params(url)
        kept = [(key, value) for key, value in params if key.lower() in _KEPT_PARAMS]
        return urlunsplit(("https", url_host(url), path or "/", urlencode(kept), ""))
    return None


# The heading of each package's part of a multi-package e-mail
# ("Package 1 of 2", "Paquete 2 de 2", "Paket 1 von 2", "Colis 1 sur 2").
_PACKAGE_HEADING_RE = re.compile(
    r"^[^\S\n]*(?:package|parcel|shipment|delivery|pacote|embalagem|encomenda"
    r"|envio|entrega|paquete|paket|sendung|lieferung|colis|envoi|livraison"
    r"|pacco|spedizione|consegna|pakket|zending|levering)\s+(\d{1,2})\s*"
    r"(?:(?:of|de|von|sur|di|van)\s+|/\s*)(\d{1,2})(?![0-9])",
    re.MULTILINE,
)


def _package_blocks(ctx: _Context, count: int) -> list[tuple[int, int]] | None:
    """Return the span of each package's part of the e-mail, in order.

    A part runs from its heading to the next one; the headings must number
    the packages 1 to ``count`` in order, else the parts are unknown.
    """
    headings = list(_PACKAGE_HEADING_RE.finditer(ctx.folded))
    if [(int(m[1]), int(m[2])) for m in headings] != [
        (index, count) for index in range(1, count + 1)
    ]:
        return None
    starts = [m.start() for m in headings]
    return list(zip(starts, [*starts[1:], len(ctx.folded)], strict=True))


def _only(carriers: set[str]) -> str | None:
    return next(iter(carriers)) if len(carriers) == 1 else None


def _blocks_of(
    text: str, number: str, blocks: list[tuple[int, int]]
) -> set[int | None]:
    """Return the parts a number is written in (None: before the first part)."""
    pattern = re.compile(
        rf"(?<![0-9A-Za-z]){re.escape(number)}(?![0-9A-Za-z])", re.IGNORECASE
    )
    return {
        next((i for i, (start, end) in enumerate(blocks) if start <= pos < end), None)
        for pos in (m.start() for m in pattern.finditer(text))
    }


def _carriers(
    ctx: _Context, count: int, numbers: list[FoundNumber]
) -> list[tuple[str | None, str | None]]:
    """Return the carrier and tracking number of each package.

    The carrier is the one the e-mail names (Amazon's own delivery service
    whenever it's named, since Amazon hands many parcels to other
    carriers), unless a tracking number shows another. With several
    packages, a carrier or number goes to a package only when it's written
    in that package's part of the e-mail alone; nothing is guessed.
    """
    named: list[CarrierMention] = named_carriers(ctx.folded)
    named += [m for m in carrier_mentions(ctx.folded) if m.carrier == "amazon"]
    if count == 1:
        if other := next((n for n in numbers if n.carrier != "amazon"), None):
            return [(other.carrier, other.number)]
        if own := next((n for n in numbers if n.carrier == "amazon"), None):
            return [("amazon", own.number)]
        return [(_only({m.carrier for m in named}), None)]
    everywhere = "amazon" if {m.carrier for m in named} == {"amazon"} else None
    blocks = _package_blocks(ctx, count)
    if blocks is None:
        return [(everywhere, None)] * count
    where = {n.number: _blocks_of(ctx.text, n.number, blocks) for n in numbers}
    found: list[tuple[str | None, str | None]] = []
    for index, (start, end) in enumerate(blocks):
        inside = [n for n in numbers if index in where[n.number]]
        if len(inside) == 1 and where[inside[0].number] == {index}:
            found.append((inside[0].carrier, inside[0].number))
            continue
        carriers = {m.carrier for m in named if start <= m.start < end}
        found.append((everywhere or _only(carriers), None))
    return found


def _status_shipments(
    ctx: _Context,
    kind: MailKind,
    shipment_ids: list[str],
    numbers: list[FoundNumber],
    etas: list[tuple[int, Eta]],
    code: str | None = None,
) -> list[ParsedShipment]:
    """Build one shipment per Amazon shipment, all with the delivery code."""
    if kind in _NO_CODE_KINDS:
        return [ParsedShipment(order_numbers=ctx.orders, items=ctx.items)]
    point = _pickup_point(ctx) if kind is MailKind.READY_FOR_PICKUP else None
    when = event_time(ctx.folded, kind, ctx.message, ctx.tz, ctx.lang)
    slots: list[str | None] = [*shipment_ids] or [None]
    single = len(slots) == 1
    # Several packages share the items only when the labels split them.
    per_slot: list[tuple[str, ...]] = [ctx.items] if single else [()] * len(slots)
    if not single and len(etas) == len(slots):
        marks = [(pos, index) for index, (pos, _) in enumerate(etas) if pos >= 0]
        if len(marks) == len(slots):
            per_slot = _group_items(ctx, marks, len(slots))
    carriers = _carriers(ctx, len(slots), numbers)
    shipments: list[ParsedShipment] = []
    for index, shipment_id in enumerate(slots):
        if len(etas) == len(slots):
            eta: Eta | None = etas[index][1]
        else:
            eta = etas[0][1] if etas else None
        carrier, number = carriers[index]
        # Amazon's page tracks the parcel until the carrier's number is known.
        url = (
            _track_url(ctx, shipment_id)
            if number is None or carrier == "amazon"
            else None
        )
        if url is None and number is not None:
            url = tracking.tracking_url(carrier, number)
        shipments.append(
            ParsedShipment(
                carrier=carrier,
                tracking_number=number,
                kind=MailKind.CODE if kind is MailKind.CODE else None,
                eta=eta,
                event_time=when,
                pickup_point=point,
                pickup_code=code,
                amazon_shipment_id=shipment_id,
                order_numbers=ctx.orders,
                items=per_slot[index],
                tracking_url=url,
            )
        )
    return shipments


def _not_parcel(message: MailMessage) -> ParseResult:
    return ParseResult(
        parser=PARSER,
        kind=MailKind.NOT_PARCEL,
        merchant=MERCHANT,
        confidence=0.9,
        language=message.language,
    )


def _code(message: MailMessage, exclude: list[str], locker: bool) -> str | None:
    """Return the delivery code written in the body or, failing that, the subject."""
    return find_code(message.text, exclude=exclude, locker=locker) or find_code(
        message.subject, exclude=exclude, locker=locker
    )


def _return_wins(
    found: returns.Classification | None, pattern: KindPattern | None
) -> TypeGuard[returns.Classification]:
    """Return True when return wording outranks the body's status words.

    A pickup label always does. Customer-return wording and a refund only
    do when the body names no other status.
    """
    if found is None or found.kind is returns.ReturnClass.TO_SENDER:
        return False
    if found.kind is returns.ReturnClass.PICKUP:
        return True
    return pattern is None or pattern.kind is MailKind.RETURN


def _orderless_return(
    kind: MailKind, from_subject: bool, found: returns.Classification | None
) -> bool:
    """Return True for a return e-mail that counts without its order number.

    Unclassified, it counts only when its subject says it's a return; a
    parcel going back to its sender never does.
    """
    if kind is not MailKind.RETURN:
        return False
    if found is None:
        return from_subject
    return found.kind is not returns.ReturnClass.TO_SENDER


def parse_amazon(
    message: MailMessage, verdict: SenderVerdict, tz: tzinfo
) -> ParseResult | None:
    """Parse an Amazon order or shipping e-mail.

    Returns None when the e-mail isn't recognised (marketing, account
    e-mails, or a layout the parser can't read), a CODE result for an
    e-mail that only gives a delivery code for an order or a package, and
    a NOT_PARCEL result for review requests and digital orders.
    """
    subject = _QUOTED_RE.sub(" ", fold_text(message.subject))
    if _FEEDBACK_RE.search(subject):
        return _not_parcel(message)
    text = message.text
    folded = fold_text(text)
    urls = _amazon_urls(message.links)
    orders = _order_numbers(message.subject, text, urls)
    if not orders and _DIGITAL_ORDER_RE.search(f"{message.subject}\n{text}"):
        return _not_parcel(message)
    pattern, from_subject = detect_kind(
        subject, folded, _SUBJECT_PATTERNS, _BODY_PATTERNS
    )
    # Without a status, the e-mail can only be about a delivery code.
    kind = pattern.kind if pattern is not None else MailKind.CODE
    lang = pattern.lang if pattern is not None else None
    found: returns.Classification | None = None
    if not from_subject or (kind is MailKind.RETURN and not orders):
        found = returns.classify(message.subject, text)
        if not from_subject and _return_wins(found, pattern):
            kind, lang = MailKind.RETURN, found.language or lang
    # Order e-mails need their order number, except return e-mails: a
    # customer return still has its pickup day, and a refund is dropped.
    if (
        kind in _ORDER_KINDS
        and not orders
        and not _orderless_return(kind, from_subject, found)
    ):
        return None
    locker = kind in _LOCKER_KINDS
    items, asins = _items(message, text, folded)
    shipment_ids: list[str] = []
    bases: list[str] = []
    numbers: list[FoundNumber] = []
    if kind not in _ORDER_KINDS:
        shipment_ids = _shipment_ids(urls)
        bases = [shipment_base(sid) for sid in shipment_ids]
        exclude = frozenset(
            {
                *asins,
                *(base.upper() for base in bases),
                *(order.replace("-", "") for order in orders),
            }
        )
        # Numbers are read without the codes, so a PIN is never one of them.
        plain = mask_codes(text, locker=locker)
        numbers = find_numbers(
            plain,
            fold_text(plain),
            message.links,
            exclude=exclude,
            window=120,
            allow_other=False,
        )
        if not (orders or shipment_ids or numbers):
            return None
    code: str | None = None
    if kind not in _NO_CODE_KINDS:
        known = [*orders, *bases, *(found.number for found in numbers)]
        code = _code(message, known, locker)
    if kind is MailKind.CODE and code is None:
        return None
    ctx = _Context(
        message=message,
        verdict=verdict,
        tz=tz,
        text=text,
        folded=folded,
        lang=message.language or lang,
        orders=orders,
        items=items,
        urls=urls,
    )
    etas = _etas(ctx, kind)
    if kind in _ORDER_KINDS:
        shipments = (
            _order_shipments(ctx, etas)
            if kind is MailKind.ORDER
            else _status_shipments(ctx, kind, [], [], etas)
        )
        if code is not None and len(shipments) == 1:
            shipments = [replace(shipments[0], pickup_code=code)]
        key = bool(orders)
    else:
        shipments = _status_shipments(ctx, kind, shipment_ids, numbers, etas, code)
        key = bool(shipment_ids or numbers or code)
    if kind is MailKind.CODE:
        confidence = _CODE_CONFIDENCE[has_code_label(message.subject)]
    else:
        confidence = _CONFIDENCE[from_subject, key]
    return ParseResult(
        parser=PARSER,
        kind=kind,
        merchant=MERCHANT,
        order_numbers=orders,
        shipments=shipments,
        items=items,
        confidence=confidence,
        language=ctx.lang,
    )
