"""Anonymised samples of e-mails: synthetic fixtures for new readers.

Made in memory from an e-mail's MIME, never stored or logged
(research-070-recipient-anon.md, B). Every part is decoded (quoted-printable,
base64, charsets), the HTML and the plain text alike, its personal data
replaced, consistently within the sample, then encoded again:

- names, addresses, postcodes, phone numbers and e-mail addresses;
- tracking, order, reference and customer numbers, by made-up ones of the
  same format (see synthetic.py); PINs and pickup codes;
- items, by neutral placeholders; pickup points;
- the personal parts of links, which keep their scheme, host and path's
  shape; images, attachments and file names are dropped.

Headers keep what parsing needs: From with its domain, a made-up To, the
subject, the date. A From behind Apple's private relay becomes a made-up
relay address of the same sender: its random groups never leave Home
Assistant. Message-ID is made up; Received, DKIM, ARC,
Authentication-Results and the like are dropped, so the sample is read with
the original's sender check (never a forged pass). The sample must read as
the original does, but for the values it replaced, and no value Parcels knew
may remain: else there's no sample. It still needs review: dates, the shop
and what was bought can identify an order, and a clean scan only proves that
the values Parcels knew are gone.
"""

from __future__ import annotations

import base64
import binascii
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, tzinfo
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import formataddr, getaddresses, parseaddr
from functools import cache
import html
from html.entities import codepoint2name
import random
import re
import unicodedata
from urllib.parse import parse_qsl, quote, quote_plus, urlencode, urlsplit, urlunsplit

from .parsers import parse_message
from .parsers.auth import verify_sender
from .parsers.base import MailMessage, ParseResult
from .parsers.lang import fold_aligned
from .parsers.normalize import html_to_text, message_from_bytes
from .parsers.senders import relay_address, relay_parts, sender_address
from .parsers.tracking import normalize_tracking_number
from .recipients import own_words, recipient_fields
from .synthetic import made_up_number, same_shape

# The kinds of what a sample replaces, as the review names them.
KIND_TRACKING = "tracking_number"
KIND_ORDER = "order_number"
KIND_REFERENCE = "reference"
KIND_CODE = "code"
KIND_ITEM = "item"
KIND_PICKUP = "pickup_point"
KIND_NAME = "name"
KIND_ADDRESS = "address"
KIND_EMAIL = "email_address"
KIND_PHONE = "phone_number"
KIND_POSTCODE = "postcode"
KIND_NUMBER = "other_number"
KIND_LINK = "link"
KIND_IMAGE = "image"
KIND_ATTACHMENT = "attachment"

# Why there's no sample.
REASON_UNREADABLE = "unreadable"
REASON_NUMBER = "number"
REASON_DIFFERENT = "different_reading"
REASON_LEAK = "leak"
REASON_NOT_AS_SENT = "unreadable_as_sent"

# The e-mail as it was sent reads too little when it holds fewer words than
# this share of what its mailbox showed, of at least so many words.
_AS_SENT_SHARE = 0.67
_AS_SENT_MIN_WORDS = 20
# How many of its parts the outline of an e-mail Parcels can't read lists.
_MAX_PARTS = 40

# How many times a sample is made again when its made-up values happen to
# hold an original one.
_ATTEMPTS = 3
# The words a sample makes up names, streets, points and addresses from. A
# sample uses only those that share no word with the e-mail, a person's or
# user's name or a mailbox's address (see _Vocabulary): a made-up word never
# hides an original one from the leak scan, and never stays what it was.
_FIRST_NAMES = (
    "Bruna",
    "Caio",
    "Dalila",
    "Elio",
    "Flora",
    "Gaspar",
    "Hilda",
    "Ivone",
    "Jacinto",
    "Nadia",
    "Otavio",
)
_SURNAMES = (
    "Quintela",
    "Ribeirinha",
    "Sabrosa",
    "Tondela",
    "Lousada",
    "Mealhada",
    "Penacova",
    "Arganil",
    "Belmonte",
)
_STREETS = (
    "Rua Fictícia",
    "Avenida Imaginária",
    "Travessa Suposta",
    "Largo Hipotético",
)
_DOMAINS = ("example.org", "example.net", "example.com", "sample.invalid")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Phone numbers: international ("+351 912 345 678", "0034 612 34 56 78"),
# three groups of three digits ("912 345 678"), French pairs ("06 12 34 56
# 78", "06.12.34.56.78"), Spanish ("612 34 56 78") and Italian ("347 123
# 4567") groups; never dates or times.
_PHONE_RE = re.compile(
    r"(?<![\w+])(?:\+|00)\d{1,3}(?:[ .-]?\(?\d{1,4}\)?){2,5}(?!\w)"
    r"|(?<![\w.-])\d{3}[ .-]\d{3}[ .-]\d{3}(?![\w.-])"
    r"|(?<![\w.-])0\d(?:[ .-]\d{2}){4}(?![\w.-])"
    r"|(?<![\w.-])\d{3}[ .-]\d{2}[ .-]\d{2}[ .-]\d{2}(?![\w.-])"
    r"|(?<![\w.-])\d{3}[ .-]\d{3}[ .-]\d{4}(?![\w.-])"
)
# Postcodes: Portuguese ("1000-001") and Dutch ("1234 AB") anywhere, five
# digits before a place's name ("28001 Madrid", "10115 Berlin").
_POSTCODE_RE = re.compile(
    r"(?<!\d)\d{4}-\d{3}(?!\d)|(?<![\w])\d{4} ?[A-Z]{2}(?![\w])"
    r"|(?<![\w.,-])\d{5}(?=[^\S\n]+[A-ZÀ-Þ][^\W\d_]+)"
)
# Who signed for or received a parcel, folded: their name is a person's
# ("Recebido por: Rita Gomes", "Entregue a Rita Gomes", "Signed for by").
_SIGNED_RE = re.compile(
    r"(?m)^[^\S\n]*(?:recebido por|entregue a|assinado por|received by"
    r"|signed(?: for)? by|delivered to|recibido por|entregado a|firmado por"
    r"|empfangen von|zugestellt an|unterschrieben von|recu par|receptionne par"
    r"|signe par|livre a|ricevuto da|consegnato a|firmato da|ontvangen door"
    r"|getekend door|afgeleverd aan)[^\S\n]*:?[^\S\n]*(?P<value>[^\n,;(]{2,60})"
)
# Words a signed-for field may give that are no one's name: a place or who.
_NOT_SIGNERS = frozenset(
    {
        "vizinho",
        "vizinha",
        "neighbour",
        "neighbor",
        "vecino",
        "vecina",
        "nachbar",
        "nachbarin",
        "voisin",
        "voisine",
        "vicino",
        "vicina",
        "buren",
        "buurman",
        "buurvrouw",
        "portaria",
        "porteiro",
        "conserje",
        "conserjeria",
        "reception",
        "rececao",
        "recepcion",
        "empfang",
        "accueil",
        "receptie",
        "recipient",
        "destinatario",
        "destinataire",
        "empfanger",
        "ontvanger",
        "safe",
        "seguro",
        "cliente",
        "customer",
    }
)
# A labelled order number, folded, whichever reader reads the e-mail:
# "Encomenda n.º 4521", "N.º de pedido: 4521", "Order #4521", "Pedido 4521",
# "Bestellnummer 4521", "Commande n° 4521", "Ordine n. 4521", "Bestelnummer".
_ORDER_FIELD_RE = re.compile(
    r"(?<![a-z])(?:n\.?[^\S\n]?[ºo°]\.?[^\S\n]*(?:de|do|da|del)?[^\S\n]*"
    r"(?:pedido|encomenda|commande)|numero[^\S\n]+(?:de|do|da|del)[^\S\n]+"
    r"(?:pedido|encomenda)|numero[^\S\n]+de[^\S\n]+commande"
    r"|numero[^\S\n]+(?:d'|dell')?ordine|encomenda|pedido|order(?:[^\S\n]+"
    r"(?:number|no\.?|nr\.?|id))?|bestellnummer|bestell-?nr\.?|auftragsnummer"
    r"|commande|ordine|bestelnummer|ordernummer)[^\S\n]*(?:n\.?[^\S\n]?[ºo°]\.?"
    r"|nr\.?|no\.?|n\.)?[^\S\n]*[:#]?[^\S\n]*#?(?P<value>[a-z0-9][a-z0-9/-]{3,30})"
)
# Mail services people have their own addresses at: a From there is a
# person's, as a forward's is.
_PERSONAL_DOMAINS = frozenset(
    {
        "gmail.com",
        "googlemail.com",
        "outlook.com",
        "outlook.pt",
        "outlook.es",
        "hotmail.com",
        "hotmail.es",
        "hotmail.fr",
        "hotmail.it",
        "live.com",
        "live.nl",
        "msn.com",
        "icloud.com",
        "me.com",
        "mac.com",
        "yahoo.com",
        "yahoo.es",
        "yahoo.fr",
        "yahoo.it",
        "ymail.com",
        "aol.com",
        "proton.me",
        "protonmail.com",
        "pm.me",
        "gmx.de",
        "gmx.net",
        "web.de",
        "t-online.de",
        "sapo.pt",
        "iol.pt",
        "free.fr",
        "orange.fr",
        "laposte.net",
        "libero.it",
        "virgilio.it",
        "tiscali.it",
        "ziggo.nl",
        "kpnmail.nl",
    }
)
# A forward's subject, after any reply's prefix: "Fwd:", "Fw:", "Enc:", "RV:",
# "WG:", "TR:", "I:", "Doorst:".
_FORWARD_SUBJECT_RE = re.compile(
    r"^\s*(?:(?:re|res|aw|sv|r|rif|antw)\s*:\s*)*(?:fwd?|enc|rv|wg|tr|i|doorst)\s*:",
    re.IGNORECASE,
)
# A forwarded message's divider alone on its line, folded: recipients.py's
# list without a reply's "Original Message".
_FORWARD_DIVIDER_RE = re.compile(
    r"^[\s\-_=*>]*(?:begin )?(?:forwarded message|mensagem (?:re)?encaminhada"
    r"|mensaje reenviado|weitergeleitete nachricht|message transfere"
    r"|messaggio inoltrato|doorgestuurd bericht)[\s\-_=*:]*$"
)
# A sign-off, folded as fold_aligned does: its closing words ("Abraço", "Kind
# regards", "Viele Grüße", "Cordialement", "Groetjes"...), then the name, on
# its line or the next.
_SIGN_OFF_RE = re.compile(
    r"^(?:(?:um|uma|un|une|uno|una|mit|met|many|kind|best|warm|warmest|all the"
    r"|viele|liebe|beste|herzliche|freundlichen|cordiali|distinti|tanti|muitos"
    r"|muito|grande|fuerte|gran|vriendelijke|hartelijke|bien)\s+){0,3}"
    r"(?:abracos?|beijinhos?|beijos?|bjs?|cumprimentos|obrigad[oa]s?|saudacoes"
    r"|atenciosamente|ate ja|saludos?|abrazos?|besos?|gracias|atentamente"
    r"|cordialmente|regards|best|cheers|thanks|thank you|love|sincerely|wishes"
    r"|gru(?:ss|ß)(?:e|en)?|danke|lg|vg|cordialement|bises|bisous|merci"
    r"|amities|salutations|a bientot|saluti|abbracci|abbraccio|grazie|ciao"
    r"|baci|groeten|groetjes|groet|bedankt|liefs)"
    r"(?![^\W\d_])[\s,.!:;\-]*(?P<tail>.*)$"
)
_NAME_WORD_RE = re.compile(r"[^\W\d_]+(?:['\u2019.\-][^\W\d_]+)*\.?")
_PARTICLES = frozenset(
    {"da", "das", "de", "del", "della", "der", "di", "do", "dos", "du", "e"}
    | {"la", "le", "van", "von", "y"}
)
_LONG_DIGITS_RE = re.compile(r"(?<![0-9A-Za-z])\d{6,}(?![0-9A-Za-z])")
_URL_RE = re.compile(r"https?://[^\s\"'<>()\]]+", re.IGNORECASE)
_IMG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
_CSS_URL_RE = re.compile(r"url\(\s*[^)]*\)", re.IGNORECASE)
_SRC_RE = re.compile(
    r"\s(?:src|background|srcset)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", re.IGNORECASE
)
_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{8,}")
# A link's path segment that is words ("rastreio-de-encomendas",
# "TrackParcel", "pt-PT"): kept. Any other of 8 characters or more is a token,
# made up, also without a digit, as base64 is ("YWxleEBleGFtcGxlLmNvbQ").
_WORD_PART = r"(?:[A-Z]?[a-z]+|[A-Z]{2,}(?![a-z]))"
_WORD_SEGMENT_RE = re.compile(rf"{_WORD_PART}(?:[-_.]?{_WORD_PART})*")
# A link's value that names no one: a word ("utm_source=shop_email",
# "modo=nacional"), not a token, a number or an address.
_PLAIN_VALUE_RE = re.compile(r"[A-Za-z_.-]{0,15}")
# A link's values that are secrets, made up whatever they hold: GLS's Flex
# link "key", tokens, signatures.
SECRET_PARAMS = frozenset(
    {"key", "token", "access_token", "auth", "secret", "sig", "signature", "hash"}
    | {"otp", "pin", "code"}
)
_ALT_RE = re.compile(r"""\salt\s*=\s*("[^"]*"|'[^']*')""", re.IGNORECASE)
# Headers that name a platform, not a person, and that readers use.
_KEPT_HEADERS = ("content-language", "list-id", "x-mailer")
# Labels of a delivery address, folded: the rest of its line, and the lines
# after it, are its address.
_ADDRESS_LABELS = tuple(
    sorted(
        (
            "delivery address",
            "shipping address",
            "address",
            "deliver to",
            "ship to",
            "shipping to",
            "morada de entrega",
            "morada",
            "endereco de entrega",
            "entregar a",
            "enviar para",
            "direccion de entrega",
            "direccion de envio",
            "enviar a",
            "lieferadresse",
            "lieferanschrift",
            "lieferung an",
            "adresse de livraison",
            "livrer a",
            "livraison a",
            "indirizzo di consegna",
            "indirizzo di spedizione",
            "consegna a",
            "bezorgadres",
            "afleveradres",
            "bezorgen aan",
        ),
        key=len,
        reverse=True,
    )
)
_ADDRESS_LINES = 4
# A line that opens with a label and a colon, or is a heading with one: an
# address ends before it ("Data prevista de entrega: 14/12/2026").
_LABEL_LINE_RE = re.compile(r"^[^\W\d_][^:\n]{0,40}:(?:\s|$)")
# Words that open a pickup point's name and say what it is, folded: kept, so
# the sample reads as the original ("Ponto CTT", "Cacifo", "DPD Pickup",
# "Relais Pickup", "Packstation", "Fermopoint").
_POINT_WORDS = frozenset(
    {
        "ponto",
        "loja",
        "cacifo",
        "ctt",
        "locker",
        "pickup",
        "pick-up",
        "point",
        "punto",
        "pack",
        "oficina",
        "correos",
        "citypaq",
        "relais",
        "fermopoint",
        "packstation",
        "paketshop",
        "filiale",
        "parcelshop",
        "gls",
        "dpd",
        "ups",
        "access",
        "pudo",
        "inpost",
        "servicepunt",
        "pakketpunt",
        "postnl",
        "brt",
        "poste",
        "seur",
        "mrw",
        "nacex",
        "dhl",
        "mondial",
        "relay",
        "shop",
    }
)


@dataclass(slots=True)
class Known:
    """What Parcels knows that may name someone: people's names, mailboxes."""

    names: list[str] = field(default_factory=list)
    addresses: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Replaced:
    """What a sample replaced of one kind: how many, and the numbers' formats."""

    kind: str
    count: int = 0
    formats: list[dict[str, str]] = field(default_factory=list)


@dataclass(slots=True)
class Sample:
    """An anonymised sample, or why there's none."""

    ok: bool
    reason: str | None = None
    eml: bytes | None = None
    original_text: str = ""
    sample_text: str = ""
    replaced: list[Replaced] = field(default_factory=list)
    # How the e-mail was sent, part by part, when Parcels can't read it so.
    parts: list[dict[str, str | int | bool | None]] = field(default_factory=list)


def _fold(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)
    ).casefold()


_WORD_RE = re.compile(r"[^\W_]+")


def _words(text: str) -> set[str]:
    """Return a text's words, folded."""
    return set(_WORD_RE.findall(_fold(text)))


class _Vocabulary:
    """The made-up words of one sample: none is a word of ``avoid``."""

    def __init__(self, avoid: set[str], known: set[str]) -> None:
        def free(values: tuple[str, ...], words: set[str]) -> list[str]:
            return [value for value in values if not _words(value) & words]

        self.first = free(_FIRST_NAMES, avoid) or list(_FIRST_NAMES)
        self.last = free(_SURNAMES, avoid) or list(_SURNAMES)
        self.streets = free(_STREETS, avoid) or list(_STREETS)
        # The domain only needs to be no one's: the e-mail's words don't count.
        self.domain = (free(_DOMAINS, known) or ["sample.invalid"])[0]

    def name(self, index: int) -> str:
        return (
            f"{self.first[index % len(self.first)]} {self.last[index % len(self.last)]}"
        )

    def street(self, index: int) -> str:
        return f"{self.streets[index % len(self.streets)]} {index + 1}"

    def place(self, index: int) -> str:
        return self.last[(index + len(self.last) // 2) % len(self.last)]

    def address(self, index: int) -> str:
        return f"customer{index}@{self.domain}"


class _Map:
    """The replacements of one sample: the same original, the same made-up value."""

    def __init__(self, rng: random.Random, vocabulary: _Vocabulary) -> None:
        self.rng = rng
        self.vocabulary = vocabulary
        self.values: dict[str, tuple[str, str]] = {}
        self.numbers: dict[str, str] = {}
        self.counts: dict[str, Replaced] = {}
        # The shop's own name, address and domain: kept where written whole,
        # a person's word in them too (see _replace_all).
        self.protected: list[str] = []
        self._made: dict[str, int] = {}

    def add(self, original: str, made: str, kind: str, fmt: str | None = None) -> str:
        original = original.strip()
        if not original or original in self.values:
            return self.values.get(original, (made, kind))[0]
        self.values[original] = (made, kind)
        entry = self.counts.setdefault(kind, Replaced(kind))
        entry.count += 1
        if fmt is not None:
            entry.formats.append({"before": fmt, "after": fmt})
        return made

    def next(self, kind: str) -> int:
        self._made[kind] = self._made.get(kind, 0) + 1
        return self._made[kind]

    def number(self, number: str, carrier: str | None, kind: str) -> bool:
        """Map a number to a made-up one of its format; False when none reads alike."""
        key = normalize_tracking_number(number)
        if not key or key in self.numbers:
            return True
        if kind == KIND_TRACKING:
            found = made_up_number(key, carrier, self.rng, self.numbers)
            if found is None:
                return False
            made, fmt = found.number, found.format
        else:
            made, fmt = same_shape(key, self.rng), None
        self.numbers[key] = made
        self.add(key, made, kind, fmt)
        written = number.strip()
        if written != key:
            self.values[written] = (made, kind)
        # Each part of a number written in parts, as Nacex's agency and
        # number, is a link's value of its own.
        parts = re.split(r"[ /-]+", written)
        if len(parts) > 1:
            made_parts = re.split(r"[ /-]+", _overlay(written, made))
            for part, made_part in zip(parts, made_parts, strict=False):
                part_key = normalize_tracking_number(part)
                if len(part_key) >= 3 and part_key not in self.numbers:
                    self.numbers[part_key] = normalize_tracking_number(made_part)
        return True

    def count(self, kind: str) -> None:
        self.counts.setdefault(kind, Replaced(kind)).count += 1


# A quotation cut short: its start, then an ellipsis.
_CUT_QUOTE_RE = re.compile(r"[\"“«']([^\"“”«»'\n]{6,}?)\s*(?:\.\.\.|…)")


def _alnum(text: str) -> str:
    return "".join(c for c in _fold(text) if c.isalnum())


# What may stand between a number's characters: spaces, dashes, dots,
# slashes, no-break and zero-width spaces, soft hyphens; in HTML also their
# entities, and tags ("0998&nbsp;1234", "48<b>2193</b>").
_GAP_CHARS = r"[ \-./_\u00a0\u200b\u200c\u200d\u2060\u00ad]"
_MARKUP_GAP = (
    r"(?:[ \-./_\u00a0\u200b\u200c\u200d\u2060\u00ad]|&nbsp;|&shy;|&#0*160;"
    r"|&#0*173;|&#0*8203;|&#x0*a0;|&#x0*ad;|&#x0*200b;|<[^<>]{0,200}>)*"
)
# An entity or a tag inside a written number, kept as it is.
_GAP_TOKEN_RE = re.compile(r"&#?[0-9A-Za-z]+;|<[^<>]*>")


def _number_re(original: str, *, markup: bool = False) -> re.Pattern[str]:
    """Match a number as written: spaces, dashes, dots or slashes between its
    characters ("07210/0517364", MRW's agency and number), in HTML also
    entities and tags.
    """
    chars = [_char_re(c, markup=markup) for c in original if c.isalnum()]
    gap = _MARKUP_GAP if markup else f"{_GAP_CHARS}{{0,3}}"
    return re.compile(
        r"(?<![0-9A-Za-z])" + gap.join(chars) + r"(?![0-9A-Za-z])", re.IGNORECASE
    )


def _overlay(written: str, made: str) -> str:
    """Return ``made`` written as ``written`` is: its separators and case kept."""
    out: list[str] = []
    chars = iter(c for c in made if c.isalnum())
    pos = 0
    while pos < len(written):
        if token := _GAP_TOKEN_RE.match(written, pos):
            pos = token.end()
            # An entity of one of the number's characters ("RR&#49;23…").
            decoded = html.unescape(token.group(0)) if token.group(0)[0] == "&" else ""
            if len(decoded) == 1 and decoded.isalnum():
                made_char = next(chars, "")
                out.append(made_char.lower() if decoded.islower() else made_char)
            else:
                out.append(token.group(0))
            continue
        char = written[pos]
        pos += 1
        if not char.isalnum():
            out.append(char)
            continue
        made_char = next(chars, "")  # its own letters and digits only
        out.append(made_char.lower() if char.islower() else made_char)
    out.extend(chars)
    return "".join(out)


@cache
def _accented(letter: str) -> frozenset[str]:
    """Return the Latin letters that fold to ``letter`` ("a": "àáâãäå…ÀÁ…")."""
    return frozenset(
        chr(code)
        for code in (*range(0xC0, 0x250), *range(0x1E00, 0x1F00))
        if _fold(chr(code)) == letter
    )


def _char_re(char: str, *, markup: bool, accents: bool = False) -> str:
    """Match a character as written, in HTML also as an entity ("&atilde;", "&#97;").

    With ``accents``, a letter matches with or without its accents, also as
    combining marks, as the leak check folds them ("Sám" for "Sam").
    """
    chars = [char]
    if accents and len(base := _fold(char)) == 1 and base.isalpha():
        chars = sorted({char, base, *_accented(base)})
    forms = [
        re.escape(char)
        if len(chars) == 1
        else "[" + "".join(re.escape(c) for c in chars) + "]"
    ]
    if markup and not char.isspace():
        codes = [ord(c) for c in chars]
        forms.append("&#0*(?:" + "|".join(str(code) for code in codes) + ");")
        forms.append("&#x0*(?:" + "|".join(f"{code:x}" for code in codes) + ");")
        if names := [name for code in codes if (name := codepoint2name.get(code))]:
            forms.append("&(?:" + "|".join(names) + ");")
    body = forms[0] if len(forms) == 1 else "(?:" + "|".join(forms) + ")"
    return body + ("[\u0300-\u036f]*" if len(chars) > 1 else "")


def _text_re(value: str, *, markup: bool, words: bool) -> re.Pattern[str]:
    """Match a text as written: with or without accents, in HTML its characters
    may be entities, and tags or no-break spaces may split it ("Alex
    Exam<span>ple</span>", "Jo&atilde;o", "Sám" for "Sam")."""
    space = (
        r"(?:\s|&nbsp;|&#0*160;|&#x0*a0;|<[^<>]{0,200}>)+" if markup else r"[\s\u00a0]+"
    )
    tags = r"(?:<[^<>]{0,200}>)*" if markup else ""
    parts = [
        space if char.isspace() else _char_re(char, markup=markup, accents=True)
        for char in " ".join(value.split())
    ]
    body = ""
    for index, part in enumerate(parts):
        body += part
        if index + 1 < len(parts) and part != space and parts[index + 1] != space:
            body += tags
    edges = (r"(?<!\w)", r"(?!\w)") if words else ("", "")
    return re.compile(edges[0] + body + edges[1], re.IGNORECASE)


_NUMBER_KINDS_SET = frozenset(
    {KIND_TRACKING, KIND_ORDER, KIND_REFERENCE, KIND_CODE, KIND_NUMBER}
)


# Marks a span kept as written while names are replaced, then its index.
_KEEP_MARK = "\U0010fffd"
_KEPT_RE = re.compile(_KEEP_MARK + "([\U00100000-\U0010fffc])")


def _replace_all(text: str, mapping: _Map, *, markup: bool) -> str:
    """Replace every mapped value in ``text``, longest first.

    Names last, as whole words, and never inside the shop's own name, address
    and domain where they're written whole: in Alex Store's e-mail "Olá
    Alex," is replaced, "Alex Store" stays, and "Loja Samarra" holds no Sam.
    """
    ordered = sorted(
        mapping.values.items(), key=lambda pair: len(pair[0]), reverse=True
    )
    for original, (made, kind) in ordered:
        if kind == KIND_NAME:
            continue
        if kind in _NUMBER_KINDS_SET:
            text = _number_re(original, markup=markup).sub(
                lambda m, made=made: _overlay(m.group(0), made), text
            )
            continue
        written = html.escape(made, quote=False) if markup else made
        text = _text_re(original, markup=markup, words=False).sub(
            lambda _m, written=written: written, text
        )
    kept: list[str] = []

    def keep(match: re.Match[str]) -> str:
        kept.append(match.group(0))
        return _KEEP_MARK + chr(0x100000 + len(kept) - 1)

    for value in sorted(mapping.protected, key=len, reverse=True):
        text = _text_re(value, markup=markup, words=True).sub(keep, text)
    for original, (made, kind) in ordered:
        if kind != KIND_NAME:
            continue
        written = html.escape(made, quote=False) if markup else made
        text = _text_re(original, markup=markup, words=True).sub(
            lambda _m, written=written: written, text
        )

    def restore(match: re.Match[str]) -> str:
        index = ord(match.group(1)) - 0x100000
        return kept[index] if index < len(kept) else match.group(0)

    return _KEPT_RE.sub(restore, text)


def _clean_url(url: str, mapping: _Map) -> str:
    """Keep a link's scheme, host and path's shape: its tokens made up, no query values."""
    trailing = ""
    while url and url[-1] in ".,;:!?":
        trailing, url = url[-1] + trailing, url[:-1]
    try:
        parts = urlsplit(url)
    except ValueError:
        return trailing
    segments = []
    for segment in parts.path.split("/"):
        key = normalize_tracking_number(segment)
        if key in mapping.numbers:
            segments.append(_overlay(segment, mapping.numbers[key]))
        elif len(segment) >= 8 and not _WORD_SEGMENT_RE.fullmatch(segment):
            segments.append(same_shape(segment, mapping.rng))
        else:
            segments.append(segment)
    query = []
    for name, value in parse_qsl(parts.query, keep_blank_values=True):
        key = normalize_tracking_number(value)
        if made := mapping.numbers.get(key):
            value = _overlay(value, made)
        elif _URL_RE.fullmatch(value):
            # A redirect's target, as Amazon's links carry the tracking page.
            value = _clean_url(value, mapping)
        elif name.lower() in SECRET_PARAMS or not _PLAIN_VALUE_RE.fullmatch(value):
            value = same_shape(value, mapping.rng)
        query.append((name, value))
    mapping.count(KIND_LINK)
    clean = urlunsplit(
        (parts.scheme, parts.hostname or "", "/".join(segments), urlencode(query), "")
    )
    return clean + trailing


def _clean_text(text: str, mapping: _Map, *, markup: bool) -> str:
    """Return a part's text with its personal data and its links' tokens replaced."""
    if markup:
        found = len(_IMG_RE.findall(text))
        if found:
            mapping.counts.setdefault(KIND_IMAGE, Replaced(KIND_IMAGE)).count += found
        # An image's alt text stays, as a link's text may be it.
        text = _IMG_RE.sub(
            lambda m: alt.group(1)[1:-1] if (alt := _ALT_RE.search(m.group(0))) else "",
            text,
        )
        text = _SRC_RE.sub("", text)
        text = _CSS_URL_RE.sub("url()", text)
    if markup:
        text = _URL_RE.sub(
            lambda m: html.escape(_clean_url(html.unescape(m.group(0)), mapping)), text
        )
    else:
        text = _URL_RE.sub(lambda m: _clean_url(m.group(0), mapping), text)
    return _replace_all(text, mapping, markup=markup)


def _address_lines(text: str) -> list[str]:
    """Return the lines of the delivery addresses an e-mail's text gives.

    After a label: the rest of its line, with or without a colon ("Morada de
    entrega Alex Example, Rua Exemplo 12, 1000-001 Lisboa"); after a label
    alone, the lines that follow, up to a blank line or the next label
    ("Data prevista de entrega: 14/12/2026").
    """
    lines = [line.strip() for line in text.splitlines()]
    found: list[str] = []
    for index, line in enumerate(lines):
        folded = fold_aligned(line)
        label = next(
            (
                label
                for label in _ADDRESS_LABELS
                if folded.startswith(label)
                and (len(folded) == len(label) or folded[len(label)] in " :")
            ),
            None,
        )
        if label is None:
            continue
        after = line[len(label) :].strip()
        if rest := after.lstrip(":").strip():
            # On the label's line, the whole address; without a colon, only
            # after a label of words, and with what an address has.
            if after.startswith(":") or (
                " " in label and any(c.isdigit() or c == "," for c in rest)
            ):
                found.append(rest)
            continue
        taken = 0
        for following in lines[index + 1 : index + 1 + _ADDRESS_LINES]:
            if not following:
                if taken:
                    break
                continue
            if _LABEL_LINE_RE.match(following):
                break
            found.append(following)
            taken += 1
    return found


def _point_name(name: str, mapping: _Map) -> str:
    """Return a made-up pickup point's name: what it is kept, the rest made up
    ("Ponto CTT Papelaria Inventada" becomes "Ponto CTT Quintela")."""
    words = name.split()
    kept = 0
    while kept < len(words) and _fold(words[kept]).strip(".,") in _POINT_WORDS:
        kept += 1
    index = mapping.next(KIND_PICKUP)
    if not kept:
        return f"Point {index}"
    return " ".join([*words[:kept], mapping.vocabulary.place(index)])


def _part_texts(original: EmailMessage) -> list[str]:
    """Return every text part's words: the plain text as it is, HTML as read."""
    texts: list[str] = []
    for part in original.walk():
        if part.get_content_maintype() != "text" or part.is_attachment():
            continue
        try:
            content = part.get_content()
        except LookupError, ValueError:
            continue
        if not isinstance(content, str):
            continue
        texts.append(
            html_to_text(content)[0]
            if part.get_content_subtype() == "html"
            else content
        )
    return texts


def _person_sender(name: str, address: str, known: Known) -> bool:
    """Return True when an e-mail's From is a person, as a forward's is.

    A mailbox Parcels reads, a name holding a person's or user's whole name
    (one word only when it's all of it: a shop "Example Store" isn't Alex
    Example), or an address at a mail service people have their own
    addresses at.
    """
    address = address.casefold()
    if address in {known.casefold() for known in known.addresses}:
        return True
    words = _words(name)
    for person in known.names:
        whole = _words(person)
        if whole and (whole == words or (len(whole) >= 2 and whole <= words)):
            return True
    return address.rpartition("@")[2] in _PERSONAL_DOMAINS


def _forwarded(subject: str, texts: Iterable[str]) -> bool:
    """Return True when the e-mail is a forward: by its subject's prefix, or a
    forwarded message's divider. Its From is then who forwarded it, a person."""
    if _FORWARD_SUBJECT_RE.match(subject or ""):
        return True
    return any(
        _FORWARD_DIVIDER_RE.match(_fold(line))
        for text in texts
        for line in text.splitlines()
    )


def _sign_off_name(text: str) -> str | None:
    """Return a sign-off's name: one to three capitalised words, as "Rui Silva"."""
    words = text.strip(" ,.!;:").split()
    if not 1 <= len(words) <= 3 or not words[0][:1].isupper():
        return None
    if all(
        _NAME_WORD_RE.fullmatch(word)
        and (word[:1].isupper() or word.casefold() in _PARTICLES)
        for word in words
    ):
        return " ".join(words)
    return None


def _sign_offs(text: str) -> list[str]:
    """Return the names a forward's own words sign off with, above what it
    forwards: "Abraço, Rui", "Kind regards,\nRui Silva"."""
    own = own_words(text)
    if own == text:
        return []
    lines = own.splitlines()
    found: list[str] = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        if (match := _SIGN_OFF_RE.match(fold_aligned(stripped))) is None:
            continue
        tail = stripped[match.start("tail") :]
        if not tail.strip():
            tail = next((after for after in lines[index + 1 :] if after.strip()), "")
        if name := _sign_off_name(tail):
            found.append(name)
    return found


def _domains(domain: str) -> list[str]:
    """Return a domain and the parents it's under: "mail.shop.example", "shop.example"."""
    labels = domain.split(".")
    return [
        ".".join(labels[index:])
        for index in range(len(labels) - 1)
        if index == 0 or len(labels[index]) >= 3
    ]


def _signers(text: str) -> list[str]:
    """Return the names of who signed for or received a parcel."""
    folded = fold_aligned(text)
    found: list[str] = []
    for match in _SIGNED_RE.finditer(folded):
        value = " ".join(text[match.start("value") : match.end("value")].split())
        words = value.strip(" .:").split()
        if not 1 <= len(words) <= 5 or not any(w[:1].isupper() for w in words):
            continue
        if any(_fold(word).strip(".") in _NOT_SIGNERS for word in words):
            continue
        if all(
            re.fullmatch(r"[^\W\d_]+(?:['\u2019.\-][^\W\d_]+)*\.?", w) for w in words
        ):
            found.append(" ".join(words))
    return found


def _collect(
    original: EmailMessage,
    message: MailMessage,
    result: ParseResult,
    known: Known,
    mapping: _Map,
    numbers: Iterable[tuple[str, str]] = (),
) -> bool:
    """Map what the e-mail and Parcels know that's personal; False on a number.

    From every text part, the plain text too. ``numbers`` are what Parcels
    noted of the e-mail, or the local AI read in it, as (value, kind).
    """
    shipments = result.shipments
    for shipment in shipments:
        if shipment.tracking_number and not mapping.number(
            shipment.tracking_number, shipment.carrier, KIND_TRACKING
        ):
            return False
        for value, kind in (
            (shipment.reference, KIND_REFERENCE),
            (shipment.amazon_shipment_id, KIND_REFERENCE),
            (shipment.pickup_code, KIND_CODE),
        ):
            if value:
                mapping.number(value, None, kind)
        for order in shipment.order_numbers:
            mapping.number(order, None, KIND_ORDER)
    for order in result.order_numbers:
        mapping.number(order, None, KIND_ORDER)
    # Numbers no reader of this sample reads: what Parcels noted, or the AI
    # read; one in no carrier's format keeps its shape.
    for value, kind in numbers:
        if value and value.strip() and not mapping.number(value, None, kind):
            mapping.number(value, None, KIND_ORDER)
    texts = [message.subject, message.text, *_part_texts(original)]
    for text in texts:
        folded = fold_aligned(text)
        for found in _ORDER_FIELD_RE.finditer(folded):
            value = text[found.start("value") : found.end("value")]
            if any(c.isdigit() for c in value):
                mapping.number(value, None, KIND_ORDER)
    items = [*result.items, *(item for s in shipments for item in s.items)]
    for item in dict.fromkeys(items):
        made = mapping.add(item, f"Item {mapping.next(KIND_ITEM)}", KIND_ITEM)
        # A subject quotes an item shortened: its name before the first comma,
        # or its start and an ellipsis ("Exemplo Frigideira Origem 24...").
        head = item.split(",")[0].strip()
        if len(head) >= 12 and head != item:
            mapping.add(head, made, KIND_ITEM)
        whole = _alnum(item)
        for text in texts:
            for quoted in _CUT_QUOTE_RE.finditer(text):
                cut = quoted.group(1).strip()
                if len(_alnum(cut)) >= 6 and whole.startswith(_alnum(cut)):
                    mapping.add(cut, made, KIND_ITEM)
    for shipment in shipments:
        if shipment.pickup_point:
            for line in re.split(r"[\n,]", shipment.pickup_point):
                if line.strip():
                    mapping.add(
                        line.strip(), _point_name(line.strip(), mapping), KIND_PICKUP
                    )
    # Who it's to, copied, answered and delivered to, and who sent it when a
    # person did, as a forward is: every word of their names too.
    names = list(known.names)
    for header in ("to", "cc", "bcc", "delivered-to", "reply-to"):
        for display, address in getaddresses(
            [str(value) for value in original.get_all(header, [])]
        ):
            if display:
                names.append(display)
            if address:
                known.addresses.append(address)
    sender_name, sender = parseaddr(str(original.get("From", "")))
    forwarded = _forwarded(message.subject, texts[1:])
    # Who sent it, behind Apple's private relay when it came through it.
    person_from = bool(sender) and (
        forwarded
        or _person_sender(
            sender_name, sender_address(sender) if message.relayed else sender, known
        )
    )
    if person_from:
        if sender_name:
            names.append(sender_name)
        known.addresses.append(sender)
    elif (relay := relay_parts(sender)) is not None:
        # A relay's address, made up with the same sender: read alike, and
        # the real address's random groups never leave Home Assistant.
        random, domain = relay
        made = relay_address(
            sender_address(sender), same_shape(random, mapping.rng), domain
        )
        mapping.add(sender, made, KIND_EMAIL)
    for text in texts:
        # Who it's for, as its recipient fields name them (see recipients.py),
        # and who signed for it or received it.
        names.extend(recipient_fields(text))
        names.extend(_signers(text))
        if forwarded:
            names.extend(_sign_offs(text))
    names = list(dict.fromkeys(" ".join(n.split()) for n in names if n and n.strip()))
    # The shop's own name, address and domain stay where they're written
    # whole, even when a person shares a word of them, unless that's all
    # they hold; not a person's who sent it, also when it's read as the
    # shop's name.
    merchant = result.merchant or ""
    if person_from and _fold(merchant) == _fold(sender_name):
        merchant = ""
    shop = [merchant]
    if not person_from:
        shop += [
            message.sender_name,
            message.original_sender,
            *_domains(message.sender_domain),
        ]
    name_words = {word for name in names for word in _words(name)}
    mapping.protected = [
        value
        for value in dict.fromkeys(value.strip() for value in shop)
        if value and _words(value) - name_words
    ]
    protected = {_fold(value) for value in mapping.protected}
    for name in sorted(names, key=len, reverse=True):
        if _fold(name) in protected:
            continue
        made = mapping.vocabulary.name(mapping.next(KIND_NAME) - 1)
        mapping.add(name, made, KIND_NAME)
        for word, made_word in zip(name.split(), made.split() * 3, strict=False):
            if len(word) >= 3 and word not in mapping.values:
                mapping.add(word, made_word, KIND_NAME)
    for text in texts:
        for line in _address_lines(text):
            made = mapping.vocabulary.street(mapping.next(KIND_ADDRESS) - 1)
            mapping.add(line, made, KIND_ADDRESS)
    sender_domain = "" if person_from else message.sender_domain
    found = [address for text in texts for address in _EMAIL_RE.findall(text)]
    for address in [*known.addresses, *found]:
        domain = address.rpartition("@")[2].lower()
        if sender_domain and (
            domain == sender_domain or domain.endswith(f".{sender_domain}")
        ):
            continue
        mapping.add(
            address, mapping.vocabulary.address(mapping.next(KIND_EMAIL)), KIND_EMAIL
        )
    for text in texts:
        for found_phone in _PHONE_RE.findall(text):
            if sum(c.isdigit() for c in found_phone) >= 9:
                mapping.add(
                    found_phone.strip(),
                    same_shape(found_phone.strip(), mapping.rng),
                    KIND_PHONE,
                )
        for postcode in _POSTCODE_RE.findall(text):
            mapping.add(postcode, same_shape(postcode, mapping.rng), KIND_POSTCODE)
        for digits in _LONG_DIGITS_RE.findall(text):
            # Not a part of a number already made up, as an order's.
            if not any(digits in number for number in mapping.numbers):
                mapping.number(digits, None, KIND_NUMBER)
    return True


def _rebuild(part: EmailMessage, mapping: _Map) -> EmailMessage | None:
    """Return a part made again with its text cleaned; None for what's dropped."""
    ctype = part.get_content_type()
    if part.is_multipart():
        children = [
            child
            for sub in part.iter_parts()
            if (child := _rebuild(sub, mapping)) is not None  # type: ignore[arg-type]
        ]
        if not children:
            return None
        if len(children) == 1 and part.get_content_subtype() != "alternative":
            return children[0]
        new = EmailMessage(policy=policy.default)
        new.set_type(ctype)
        for child in children:
            new.attach(child)
        return new
    if ctype == "message/rfc822":
        inner = part.get_content()
        rebuilt = _rebuild(inner, mapping) if isinstance(inner, EmailMessage) else None
        if rebuilt is None:
            return None
        new = EmailMessage(policy=policy.default)
        new.set_content(rebuilt)
        return new
    if ctype in ("text/plain", "text/html") and not part.is_attachment():
        text = part.get_content()
        new = EmailMessage(policy=policy.default)
        new.set_content(
            _clean_text(text, mapping, markup=ctype == "text/html"),
            subtype=part.get_content_subtype(),
            charset="utf-8",
            cte="quoted-printable",
        )
        return new
    kind = KIND_IMAGE if part.get_content_maintype() == "image" else KIND_ATTACHMENT
    mapping.count(kind)
    return None


def _finish(original: EmailMessage, body: EmailMessage, mapping: _Map) -> EmailMessage:
    """Return the sample: its body under the headers parsing needs, first.

    From keeps its address, a shop's or a carrier's, unless it's a person's,
    as a forward's is: then it's made up, as the name is.
    """
    name, address = parseaddr(str(original.get("From", "")))
    address = mapping.values.get(address, (address, ""))[0]
    token = same_shape("sample0000000000", mapping.rng)
    vocabulary = mapping.vocabulary
    headers = [
        ("From", formataddr((_replace_all(name, mapping, markup=False), address))),
        ("To", formataddr((vocabulary.name(7), vocabulary.address(0)))),
        (
            "Subject",
            _replace_all(str(original.get("Subject", "")), mapping, markup=False),
        ),
        ("Date", str(original.get("Date", ""))),
        ("Message-ID", f"<{token}@{vocabulary.domain}>"),
        ("MIME-Version", "1.0"),
        *(
            (key, _replace_all(str(value), mapping, markup=False))
            for key, value in original.items()
            if key.lower() in _KEPT_HEADERS or key.lower().startswith("x-shopify-")
        ),
    ]
    kept = [
        (key, value) for key, value in body.items() if key.lower() != "mime-version"
    ]
    for key in list(body.keys()):
        del body[key]
    for key, value in [*headers, *kept]:
        if value:
            body[key] = value
    return body


def _dates(result: ParseResult) -> list[tuple[object, ...]]:
    return [
        (
            s.eta.start if s.eta else None,
            s.eta.end if s.eta else None,
            s.eta.window_start if s.eta else None,
            s.eta.window_end if s.eta else None,
            s.event_time,
            s.collect_by,
            s.next_attempt,
            s.available_from,
        )
        for s in result.shipments
    ]


def _link_shape(url: str | None) -> tuple[str, str] | None:
    if not url:
        return None
    parts = urlsplit(url)
    return (parts.hostname or "", re.sub(r"[0-9A-Za-z]", "x", parts.path))


def same_reading(
    original: ParseResult,
    sample: ParseResult,
    numbers: dict[str, str],
    names: dict[str, str] | None = None,
) -> bool:
    """Return True when the sample reads as the original, its numbers mapped.

    The kind, the reader, the shop, every shipment's carrier and kind, its
    days and windows, the shape of its link and its pickup point's presence,
    and how many items: all must be equal. A shop's name that is a person's,
    as a forward's sender may be read, is the name made up for it.
    """
    merchant = original.merchant
    if names and merchant in names:
        merchant = names[merchant]

    def mapped(value: str | None) -> str | None:
        if value is None:
            return None
        return numbers.get(
            normalize_tracking_number(value), normalize_tracking_number(value)
        )

    if (
        original.kind is not sample.kind
        or original.parser != sample.parser
        or merchant != sample.merchant
        or len(original.shipments) != len(sample.shipments)
        or _dates(original) != _dates(sample)
    ):
        return False
    if sorted(mapped(n) or "" for n in original.order_numbers) != sorted(
        normalize_tracking_number(n) for n in sample.order_numbers
    ):
        return False
    count = len(original.items) + sum(len(s.items) for s in original.shipments)
    if count != len(sample.items) + sum(len(s.items) for s in sample.shipments):
        return False
    for first, second in zip(original.shipments, sample.shipments, strict=True):
        if (
            first.carrier != second.carrier
            or first.kind is not second.kind
            or mapped(first.tracking_number)
            != (
                normalize_tracking_number(second.tracking_number)
                if second.tracking_number
                else None
            )
            or bool(first.pickup_point) != bool(second.pickup_point)
            or bool(first.pickup_code) != bool(second.pickup_code)
            or _link_shape(first.tracking_url) != _link_shape(second.tracking_url)
        ):
            return False
    return True


def _forms(value: str) -> set[str]:
    """Return how a value may be written: as is, escaped, URL-encoded, folded."""
    return {
        _fold(form)
        for form in (
            value,
            html.escape(value),
            html.escape(value, quote=False),
            quote(value),
            quote_plus(value),
        )
        if form
    }


# Kinds of text that count only as whole words when scanned for.
_WORD_KINDS = frozenset({KIND_NAME, KIND_ITEM, KIND_PICKUP, KIND_ADDRESS})
_NUMBER_KINDS = frozenset(
    {KIND_TRACKING, KIND_ORDER, KIND_REFERENCE, KIND_CODE, KIND_NUMBER}
)


_TAG_RE = re.compile(r"<[^<>]*>")
_SEGMENT_RE = re.compile(r"/([A-Za-z0-9_+=%-]{8,})")


def _decoded_tokens(text: str) -> list[str]:
    """Return what links' path segments hold in base64 ("…/u/YWxleEBleGFtcGxlLmNvbQ")."""
    found: list[str] = []
    for segment in _SEGMENT_RE.findall(text):
        value = segment.replace("%3D", "=").replace("%3d", "=")
        for decode in (base64.urlsafe_b64decode, base64.b64decode):
            try:
                raw = decode(value + "=" * (-len(value.rstrip("=")) % 4))
                plain = raw.decode("utf-8")
            except binascii.Error, ValueError:
                continue
            if plain and all(c.isprintable() for c in plain):
                found.append(plain)
                break
    return found


def leaks(sample: bytes, mapping: _Map, known: Known) -> bool:
    """Return True when the sample still holds a value it should have lost.

    The serialised sample and every decoded part are scanned, as written,
    without tags (a name split by one, "Exam<span>ple</span>") and with the
    base64 its links' segments hold, for each replaced value, folded,
    HTML-escaped and URL-encoded, and for the names and mailboxes Parcels
    knows, every word of 3 letters or more of a person's or user's name
    too. Names count as whole words, outside the shop's own name, address
    and domain (Alex Store's "Alex"); numbers and the rest anywhere.
    """
    message = BytesParser(policy=policy.default).parsebytes(sample)
    # Quoted-printable's soft line breaks split no word.
    texts = [re.sub(r"=\r?\n", "", sample.decode("utf-8", "replace"))]
    for part in message.walk():
        if part.get_content_maintype() == "text":
            try:
                content = part.get_content()
            except LookupError, ValueError:
                continue
            texts.append(content)
            texts.append(html.unescape(content))
            if part.get_content_subtype() == "html":
                texts.append(html.unescape(_TAG_RE.sub("", content)))
                texts.append(html.unescape(_TAG_RE.sub(" ", content)))
    texts.append(str(message.get("Subject", "")))
    texts.extend(_decoded_tokens("\n".join(texts)))
    haystack = _fold("\n".join(texts))
    shop = [
        _text_re(value, markup=True, words=True)
        for value in sorted(mapping.protected, key=len, reverse=True)
    ]
    outside: list[str] = []
    for text in texts:
        for pattern in shop:
            text = pattern.sub(" ", text)
        outside.append(text)
    names_haystack = _fold("\n".join(outside))
    # What the sample made up isn't scanned: a made-up value may happen to
    # hold an original word. Never one with a word of a person's or user's
    # name, which would hide that person.
    persons = {word for name in known.names for word in _words(name) if len(word) >= 3}
    vocabulary = mapping.vocabulary
    made_up = {made for made, _kind in mapping.values.values()}
    made_up |= set(mapping.numbers.values())
    made_up |= {
        vocabulary.address(0),
        vocabulary.name(7),
        str(message.get("Message-ID", "")),
    }
    for made in sorted(
        (_fold(m) for m in made_up if m and not _words(m) & persons),
        key=len,
        reverse=True,
    ):
        haystack = haystack.replace(made, " ")
        names_haystack = names_haystack.replace(made, " ")
    values = {
        **dict.fromkeys(
            (w for name in known.names for w in _WORD_RE.findall(name)), KIND_NAME
        ),
        **{value: kind for value, (_made, kind) in mapping.values.items()},
        **dict.fromkeys(known.names, KIND_NAME),
        **dict.fromkeys(known.addresses, KIND_EMAIL),
    }
    for value, kind in values.items():
        if len(value.strip()) < 3:
            continue
        for form in _forms(value.strip()):
            if kind in _WORD_KINDS:
                found = names_haystack if kind == KIND_NAME else haystack
                if re.search(r"(?<!\w)" + re.escape(form) + r"(?!\w)", found):
                    return True
            elif kind in _NUMBER_KINDS:
                # Not inside a longer token, as a VAT number holding a phone's digits.
                if re.search(
                    r"(?<![0-9a-z])" + re.escape(form) + r"(?![0-9a-z])", haystack
                ):
                    return True
            elif form in haystack:
                return True
    return False


def _borrow_sender_facts(sample: MailMessage, original: MailMessage) -> None:
    """Give the sample the original's sender facts for its comparison read.

    In memory only, as a test's override: the sample carries no
    authentication of its own, but readers route by it (Shopify's DKIM).
    """
    sample.auth = original.auth
    sample.auth_headers = original.auth_headers
    sample.auth_originals = original.auth_originals
    for name in ("authentication-results", "return-path"):
        if name in original.headers:
            sample.headers[name] = original.headers[name]


def mime_parts(raw: bytes) -> list[dict[str, str | int | bool | None]]:
    """Return how an e-mail was sent, part by part: each part's type, size,
    transfer encoding and charset, and whether it's a file. Never what a
    part holds, nor its file's name: an administrator sees why Parcels reads
    no text in it.
    """
    try:
        message = BytesParser(policy=policy.default).parsebytes(raw)
    except Exception:
        return []
    found: list[dict[str, str | int | bool | None]] = []
    for part in message.walk():
        if len(found) >= _MAX_PARTS:
            break
        entry: dict[str, str | int | bool | None] = {
            "type": part.get_content_type()[:80],
            "bytes": None,
            "encoding": None,
            "charset": None,
            "file": False,
        }
        if not part.is_multipart():
            try:
                payload = part.get_payload(decode=True)
            except Exception:
                payload = None
            entry["bytes"] = len(payload) if isinstance(payload, bytes) else 0
            encoding = str(part.get("Content-Transfer-Encoding", "") or "")
            entry["encoding"] = encoding.strip().lower()[:40] or None
            charset = part.get_param("charset")
            entry["charset"] = str(charset).strip().lower()[:40] if charset else None
            entry["file"] = part.is_attachment()
        found.append(entry)
    return found


def _not_as_sent(text: str, fetched: str | None) -> bool:
    """Return True when an e-mail as it was sent reads no text, or much less
    than its mailbox shows of it (``fetched``): a sample of it would read
    the same as nothing, whatever the e-mail holds."""
    words = len(_WORD_RE.findall(text))
    if not words:
        return True
    if fetched is None:
        return False
    shown = len(_WORD_RE.findall(fetched))
    return shown >= _AS_SENT_MIN_WORDS and words < shown * _AS_SENT_SHARE


def _readable(raw: bytes, provider: str = "sample") -> MailMessage:
    return message_from_bytes(raw, mailbox="", provider_id="sample", provider=provider)


def _vocabulary(raw: bytes, original: EmailMessage, known: Known) -> _Vocabulary:
    """Return the made-up words of a sample of this e-mail (see _Vocabulary)."""
    persons = {
        word
        for value in (*known.names, *known.addresses)
        for word in _words(value)
        if len(word) >= 2
    }
    email = _words(raw.decode("utf-8", "replace"))
    for text in _part_texts(original):
        email |= _words(text)
    return _Vocabulary(email | persons, persons)


def make_sample(
    raw: bytes,
    trusted: tuple[str, ...],
    known: Known,
    tz: tzinfo,
    holidays: frozenset[date] = frozenset(),
    *,
    provider: str = "sample",
    seed: int | None = None,
    numbers: Iterable[tuple[str, str]] = (),
    fetched_text: str | None = None,
) -> Sample:
    """Make an anonymised sample of an e-mail, or say why there's none.

    The original and the sample are read with the original's sender check,
    as its mailbox's ``provider`` makes it, with ``trusted`` the domains the
    user trusts: the sample carries none of its own. ``numbers`` are numbers
    to replace that no reader may read: what Parcels noted of the e-mail, or
    the local AI read in it, as (value, kind). ``fetched_text`` is the text
    Parcels read of it from its mailbox: none when the e-mail as it was sent
    reads no text, or much less, with an outline of its parts.
    """
    try:
        original = BytesParser(policy=policy.default).parsebytes(raw)
        message = _readable(raw, provider)
        verdict = verify_sender(message, trusted)
        result = parse_message(message, verdict, tz, holidays)
    except Exception:
        return Sample(ok=False, reason=REASON_UNREADABLE)
    if _not_as_sent(message.text, fetched_text):
        return Sample(
            ok=False,
            reason=REASON_NOT_AS_SENT,
            original_text=message.text,
            parts=mime_parts(raw),
        )
    rng = random.Random(seed)
    reason = REASON_LEAK
    vocabulary = _vocabulary(raw, original, known)
    numbers = list(numbers)
    for _ in range(_ATTEMPTS):
        mapping = _Map(random.Random(rng.random()), vocabulary)
        names = Known(list(known.names), list(known.addresses))
        if not _collect(original, message, result, names, mapping, numbers):
            return Sample(ok=False, reason=REASON_NUMBER, original_text=message.text)
        body = _rebuild(original, mapping)  # type: ignore[arg-type]
        if body is None:
            return Sample(
                ok=False, reason=REASON_UNREADABLE, original_text=message.text
            )
        eml = _finish(original, body, mapping).as_bytes(policy=policy.SMTP)
        try:
            readable = _readable(eml)
            _borrow_sender_facts(readable, message)
            reading = parse_message(readable, verdict, tz, holidays)
        except Exception:
            return Sample(
                ok=False, reason=REASON_UNREADABLE, original_text=message.text
            )
        made_names = {
            value: made
            for value, (made, kind) in mapping.values.items()
            if kind == KIND_NAME
        }
        if not same_reading(result, reading, mapping.numbers, made_names):
            return Sample(ok=False, reason=REASON_DIFFERENT, original_text=message.text)
        if leaks(eml, mapping, names):
            reason = REASON_LEAK
            continue
        return Sample(
            ok=True,
            eml=eml,
            original_text=message.text,
            sample_text=readable.text,
            replaced=sorted(mapping.counts.values(), key=lambda r: r.kind),
        )
    return Sample(ok=False, reason=reason, original_text=message.text)


def sample_filename(day: date | datetime) -> str:
    """Return the name of a sample's file: parcels-sample-YYYY-MM-DD.eml."""
    return f"parcels-sample-{day.isoformat()[:10]}.eml"
