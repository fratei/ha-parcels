"""The shop's order page, from a shipped e-mail without a tracking number.

Some shops show the tracking number only on their order page, behind the
user's sign-in. Parcels never opens links nor signs in to shops: it keeps
the e-mail's own "Track" or "View order" link so the user can open it, and
add the number they find there (see ``reminders.py``).

The link is picked by its text, or its image's alt text, in the languages
Parcels reads. A link to the order comes before the account's list of
orders, and links to feedback, loyalty points, receipts, e-mail preferences
or unsubscribing are never picked. Microsoft's Safe Links (Outlook's, and
its US government cloud's) and Amazon SES's click tracking are taken off, so
opening it skips them; a Safe Link whose target can't be read is dropped,
as it holds the recipient's address. Other click trackers stay as they are.
Only https links are kept.
"""

from __future__ import annotations

from collections.abc import Iterable
from itertools import islice
import re
from urllib.parse import parse_qsl, unquote, urlsplit

from .base import Link
from .lang import fold
from .senders import lookup, organizational_domain
from .tracking import TRACKING_HOSTS, path_links

# At most this many links of an e-mail are looked at.
MAX_LINKS = 200
# Links this long may have been cut when the e-mail was read.
MAX_LINK_CHARS = 2048
# Longer link texts are sentences, not buttons.
MAX_TEXT_CHARS = 80
# Wrappers are taken off this many levels deep.
MAX_UNWRAP = 3

# Safe Links on Microsoft 365, and on its US government cloud.
_SAFELINKS = ("safelinks.protection.outlook.com", "safelinks.protection.office365.us")
_AWSTRACK = "awstrack.me"

# Links that are never the order page: invoices and receipts, stopping
# e-mails and their preferences, returns, reviews and feedback, loyalty
# points, help, legal pages, social networks, apps and "keep shopping".
_EXCLUDE_RE = re.compile(
    r"invoice|factura|fatura|rechnung|facture|fattura|factuur"
    r"|receipt|comprovativo|comprovante|recibo|quittung|ricevuta|ontvangstbewijs"
    r"|unsubscri|abbestell|abmeld|desinscri|desabonn|disiscri|afmeld|uitschrijv"
    r"|\bstopp?\b|\bno longer\b|\bopt.?out\b|\bde baja\b"
    r"|\b(deix\w* de|nao) receber\b|\b(dej\w* de|no) recibir\b"
    r"|\bkeine [\w-]+ mehr\b|\bnicht mehr\b|\bne plus\b|\bne recev\w* plus\b"
    r"|\bnon ricev|\bniet meer\b"
    r"|preferen|einstellung|voorkeur"
    r"|settings|definicoes|configurac|parametres|impostazioni|instellingen"
    r"|\breturn|devol|retour|rucksend|\breso\b"
    r"|review|avali|opini|bewert|\bavis\b|beoordel|\brate\b|rating|recension"
    r"|feedback|\bsurvey|inquerito|encuesta|umfrage|sondage|sondaggio|enquete"
    r"|\bhow (was|were|did|would)\b|\bhow do you\b|\btell us\b|\blet us know\b"
    r"|\bque tal\b|\bcomo (foi|correu|fue)\b|\bgostou\b|gustado"
    r"|\bwie war\b|gefall(t|en)\b|\bplu\b|piaciut|\bcom'e andat"
    r"|\b(hoe|wat) (was|vond|bevalt|beviel)\b"
    r"|\bvalor(a|ar|acion)\b|\bcalifica|\bclassifi|\bnot(ez|er)\b"
    r"|\bvalut(a|are|azione)\b|\bopina|meinung|\bparere\b|\bmening\b"
    r"|satisf|soddisf|zufrieden|tevreden"
    r"|\b(points|pontos|puntos|punti)\b|punkte\b|punten\b"
    r"|loyalty|\brewards?\b|fidelida|fidelite|fedelta"
    r"|cancel|anular|stornier|annul"
    r"|\bhelp\b|ajuda|ayuda|hilfe|\baide\b|aiuto|contact|contat|kontakt"
    r"|privacy|privacidad|datenschutz|confidentialite|riservatezza"
    r"|\bterms\b|termos|terminos|\bagb\b|conditions|condizioni|voorwaarden"
    r"|facebook|instagram|twitter|tiktok|youtube|pinterest|linkedin|whatsapp"
    r"|follow us|\w-nos\b|siganos|siguenos|folge uns|suivez-nous|seguici|volg ons"
    r"|app store|google play|download|descarga|herunterladen|telecharger|scarica"
    r"|shopping|\bshop now\b|\bcompra(r|ndo)\b|einkaufen|\bachats\b|acquisti|winkelen"
)
# Tracking links: "Track", "Acompanhar", "Seguir", "Sendung verfolgen",
# "Suivre", "Traccia", "Volg"...
_TRACK_RE = re.compile(
    r"\btrack(ing)?\b"
    r"|\bacompanh\w*|\brastre\w*|\bseguimi?ento\b|\bseguir\b|\bsigue\b|\bsiga\b"
    r"|verfolg|sendungsstatus|lieferstatus"
    r"|\bsuivre\b|\bsuivi\b|\bsuivez\b"
    r"|\btraccia\w*|\btracciamento\b|\bsegui\b"
    r"|\bvolg(en)?\b"
)
_PT_ES_ORDER = r"(pedido|encomenda|compra)s?"
_PT_ES_DET = r"(o|a|os|as|el|la|los|las|tu|mi|su|tus|mis|sus|meu|seu|minha|sua)"
# Order pages: "View order", "Ver pedido", "Bestellung ansehen", "Voir ma
# commande", "Visualizza ordine", "Bekijk je bestelling", "Order #123"...
_ORDER_RE = re.compile(
    r"\b(view|see|check|manage|show|open|go to)( (your|my|the))? orders?\b"
    r"|\border (status|details|summary|history)\b|\b(my|your) orders?\b"
    rf"|\b(ver|veja|vea|consultar|consulte|consulta|revisar|revise)( {_PT_ES_DET})*"
    rf" {_PT_ES_ORDER}\b"
    r"|\b(detalhes|detalle|detalles|estado|status) (do|da|del|de)"
    rf"( (tu|su|mi|seu|meu|sua|minha))? {_PT_ES_ORDER}\b"
    r"|\b(meus|minhas|mis) (pedidos|encomendas|compras)\b"
    r"|\bbestellung (ansehen|anzeigen|verfolgen|einsehen|aufrufen)\b"
    r"|\b(meine|ihre|deine|zur|zu ihrer|zu deiner) bestellung(en)?\b"
    r"|\bbestell(details|status|ubersicht|historie)\b"
    r"|\b(voir|consulter|suivre|afficher|acceder a) (ma |votre |ta |la )?commande\b"
    r"|\b(ma|votre|mes|vos) commandes?\b"
    r"|\b(details|statut|etat|suivi) de (la |ma |votre )?commande\b"
    r"|\b(vedi|visualizza|controlla|verifica) (l'|il )?(mio |tuo |suo )?ordine\b"
    r"|\b(dettagli|stato) (dell'|del )?ordine\b|\b(mio|tuo|suo) ordine\b"
    r"|\bmiei ordini\b"
    r"|\bbekijk (je |jouw |uw |de )?bestelling\b|\b(mijn|je|jouw|uw) bestelling(en)?\b"
    r"|\bbestel(status|overzicht|gegevens)\b"
    r"|\b(order|pedido|encomenda|bestellung|commande|ordine|bestelling)\b"
    r"[\s#:.nro\u00b0]{0,6}[a-z]{0,3}\d"
)
# The account's list of orders ("My orders", "Minhas encomendas", "Meine
# Bestellungen", "Order history"): a link to the order itself is better.
_ORDER_LIST_RE = re.compile(
    r"\borders\b|\border history\b|\b(pedidos|encomendas|compras)\b"
    r"|\bbestellungen\b|\bbestellhistorie\b|\bcommandes\b|\bordini\b"
    r"|\bbestellingen\b"
)
_SPACES_RE = re.compile(r"\s+")

# How good a candidate is: lower is better.
_TRACK = 0
_ORDER = 1
_ORDER_LIST = 2
# A tracking link to a carrier's page: the shop's order page is better.
_CARRIER_TRACK = 3

# Hosts that are never an order page.
_BLOCKED_HOSTS = frozenset(
    {
        "apple.com",
        "facebook.com",
        "google.com",
        "instagram.com",
        "linkedin.com",
        "pinterest.com",
        "t.me",
        "tiktok.com",
        "twitter.com",
        "wa.me",
        "whatsapp.com",
        "x.com",
        "youtube.com",
    }
)


def _text(link: Link) -> str:
    text = link.text.replace("\u2019", "'").replace("\u2018", "'")
    return _SPACES_RE.sub(" ", fold(text)).strip()


def _rank(link: Link) -> int | None:
    """Return how good a link's text is for the order page, or None."""
    text = _text(link)
    if not text or len(text) > MAX_TEXT_CHARS or _EXCLUDE_RE.search(text):
        return None
    if _TRACK_RE.search(text):
        return _TRACK
    if _ORDER_RE.search(text):
        if _ORDER_LIST_RE.search(text) and not any(char.isdigit() for char in text):
            return _ORDER_LIST
        return _ORDER
    return None


def _split(url: str) -> tuple[str, str] | None:
    """Return a link's scheme and host, if it is a plain http(s) link."""
    if len(url) >= MAX_LINK_CHARS or any(char.isspace() for char in url):
        return None
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    if (
        scheme not in ("http", "https")
        or not host
        or "." not in host
        or "@" in parts.netloc
        or not host.isascii()
    ):
        return None
    return scheme, host.lower()


def is_https_link(url: str) -> bool:
    """Return True for a plain https link, such as the order page kept."""
    split = _split(url)
    return split is not None and split[0] == "https"


def _wrapped(host: str, suffix: str) -> bool:
    return host == suffix or host.endswith(f".{suffix}")


def _decoded(value: str) -> str:
    """Return a link written in another, decoding it once more if needed."""
    value = value.strip()
    if not value.lower().startswith(("http://", "https://")):
        value = unquote(value).strip()
    return value


def unwrap_link(url: str) -> str | None:
    """Return the https link inside Safe Links and Amazon SES click tracking.

    Other https links come back as they are. Returns None for a link that
    isn't plain https, and for a wrapper whose target can't be read.
    """
    for _ in range(MAX_UNWRAP + 1):
        split = _split(url)
        if split is None:
            return None
        scheme, host = split
        if any(_wrapped(host, suffix) for suffix in _SAFELINKS):
            targets = [
                _decoded(value)
                for key, value in parse_qsl(urlsplit(url).query)
                if key.lower() == "url"
            ]
        elif _wrapped(host, _AWSTRACK):
            targets = path_links(urlsplit(url).path)
        else:
            return url if scheme == "https" else None
        if not targets:
            return None
        url = targets[0]
    return None


def _carrier_host(host: str) -> bool:
    if organizational_domain(host) in TRACKING_HOSTS:
        return True
    info = lookup(host)
    return info is not None and info.kind == "carrier"


def order_page_link(links: Iterable[Link]) -> str | None:
    """Return the link to an order's page in a shop's e-mail, or None.

    The first tracking link ("Track your order") wins, then the first link
    to the order ("View order"), then the account's list of orders ("My
    orders"). A tracking link to a carrier's page comes after the shop's
    pages: without a number it shows nothing.
    """
    best: tuple[int, str] | None = None
    for link in islice(links, MAX_LINKS):
        rank = _rank(link)
        if rank is None or (best is not None and rank >= best[0]):
            continue
        url = unwrap_link(link.url)
        split = _split(url) if url else None
        if url is None or split is None:
            continue
        host = split[1]
        if organizational_domain(host) in _BLOCKED_HOSTS:
            continue
        if rank == _TRACK and _carrier_host(host):
            rank = _CARRIER_TRACK
            if best is not None and rank >= best[0]:
                continue
        best = (rank, url)
        if rank == _TRACK:
            break
    return best[1] if best else None
