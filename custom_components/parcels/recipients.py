"""Who a parcel is for: the recipient an e-mail names, among Home Assistant's people.

Evidence is only an explicit recipient field (research-070-recipient-anon.md,
A): the name opening the delivery address block, or after a recipient label
("Recipient:", "Destinatário:", "Empfänger:", "Destinataire :"…). Greetings
never count, a shop's nor a carrier's: CTT Expresso writes to the sender as
well as the recipient, and Shopify templates greet either the buyer or the
addressee. Nor do the To header, the sender, the seller, who signed or
received it ("Recebido por", "Entregue a"), a neighbour, a pickup point or
locker, the driver, a company alone or "c/o": none of them is read. Nor
FedEx's English "To", too common a word to tell a field. Fields giving
different names, in one e-mail or across a parcel's e-mails, name no one.

A field's name follows its label after a colon, or on the next line; or,
as Amazon, UPS and FedEx write it, right after the label on the same line,
then as two to five capitalised words, which a sentence seldom is.

Matching, against each person's name and the name of the person's user:

* automatic only when the field's full name equals exactly one person's full
  name of at least two words, after Unicode NFC, collapsing white space and
  folding case, accents kept;
* a question, "For Alex?", when the full name matches only with accents
  folded, or exactly one person matches by first name (a one-word person
  name equal to the recipient's first name counts as one). Nothing is
  assigned until Yes; No is remembered for the parcel;
* several candidates: nothing, and no question.

Only the e-mail's own words count: never what it quotes or forwards of an
earlier e-mail, which names that e-mail's recipient. Its HTML blockquotes are
left out when it's read (``MailMessage.own_text``), "> " lines are no
fields, and the words stop at a forwarded message's divider or a reply's
header, "From:" then "Sent:", as Outlook writes it (:func:`own_words`).

Names stay in memory while an e-mail is read: an e-mail's origins keep only
the outcome, as a code (:func:`outcome`), and diagnostics only counts.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
import re
from typing import TYPE_CHECKING
import unicodedata

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

PERSON_DOMAIN = "person"

# Outcome codes stored on an e-mail's origins; FULL and ASK name a person.
FULL = "full"
ASK = "ask"
AMBIGUOUS = "ambiguous"
OTHER = "other"
CONFLICT = "conflict"

MAX_NAME_CHARS = 60
MAX_NAME_WORDS = 5
# Lines after an address block's heading or a label alone where its name may be.
_NEXT_LINES = 2
# Lines after a reply header's "From:" where its "Sent:" may be.
_REPLY_HEADER_LINES = 4

# Labels and headings of explicit recipient fields, by language.
_FIELDS = (
    # English
    "recipient",
    "recipient name",
    "recipient's name",
    "addressee",
    "consignee",
    "deliver to",
    "delivery to",
    "ship to",
    "shipping to",
    "delivering to",
    "shipping address",
    "delivery address",
    "your delivery address",
    # Portuguese
    "destinatário",
    "destinatária",
    "nome do destinatário",
    "entregar a",
    "enviar para",
    "morada de entrega",
    "endereço de entrega",
    "morada de envio",
    "endereço de envio",
    # Spanish
    "destinatario",
    "destinataria",
    "nombre del destinatario",
    "enviar a",
    "dirección de envío",
    "dirección de entrega",
    # German
    "empfänger",
    "empfängerin",
    "empfängername",
    "name des empfängers",
    "lieferung an",
    "zustellung an",
    "lieferadresse",
    "lieferanschrift",
    "versandadresse",
    "zustelladresse",
    "ihre lieferadresse",
    # French
    "destinataire",
    "nom du destinataire",
    "livrer à",
    "livraison à",
    "adresse de livraison",
    # Italian
    "nome del destinatario",
    "consegna a",
    "indirizzo di spedizione",
    "indirizzo di consegna",
    # Dutch
    "ontvanger",
    "naam ontvanger",
    "geadresseerde",
    "bezorgen aan",
    "bezorgadres",
    "afleveradres",
    "verzendadres",
)
_FIELD_RE = re.compile(
    r"^\s*(?:"
    + "|".join(re.escape(label) for label in sorted(_FIELDS, key=len, reverse=True))
    + r")(?:\s*:\s*(?P<value>.*?)|\s+(?P<bare>\S.*?))?\s*$",
    re.IGNORECASE,
)
# Lower-case words inside names: "Maria da Silva", "Jan van Dijk".
_PARTICLES = frozenset(
    [
        "da",
        "das",
        "de",
        "del",
        "della",
        "di",
        "do",
        "dos",
        "du",
        "e",
        "la",
        "le",
        "ten",
        "ter",
        "van",
        "von",
        "y",
        "zu",
    ]
)
# Words a status or a sentence has, never a name.
_NOT_NAME_WORDS = frozenset(
    {
        "absent",
        "abwesend",
        "address",
        "afwezig",
        "assente",
        "ausente",
        "available",
        "desconhecido",
        "desconocido",
        "details",
        "disponible",
        "disponível",
        "information",
        "inconnu",
        "missing",
        "name",
        "nicht",
        "niet",
        "non",
        "not",
        "não",
        "onbekend",
        "required",
        "sconosciuto",
        "signature",
        "unavailable",
        "unbekannt",
        "unknown",
    }
)
# Words of a label, a street or a delivery service, without accents: never a
# name's ("Home Delivery", "Entrega ao domicílio", "Rua da Liberdade").
_NOT_NAME_PLAIN = frozenset(
    {
        # Labels' own words.
        "recipient",
        "addressee",
        "consignee",
        "deliver",
        "delivery",
        "deliveries",
        "shipping",
        "ship",
        "destinatario",
        "destinataria",
        "morada",
        "endereco",
        "envio",
        "entrega",
        "direccion",
        "empfanger",
        "empfangerin",
        "lieferung",
        "lieferadresse",
        "lieferanschrift",
        "versandadresse",
        "zustelladresse",
        "adresse",
        "livraison",
        "destinataire",
        "indirizzo",
        "spedizione",
        "consegna",
        "ontvanger",
        "geadresseerde",
        "bezorgadres",
        "afleveradres",
        "verzendadres",
        # Streets.
        "rua",
        "avenida",
        "av",
        "travessa",
        "largo",
        "praca",
        "estrada",
        "alameda",
        "calle",
        "avda",
        "plaza",
        "paseo",
        "carrer",
        "street",
        "st",
        "road",
        "rd",
        "avenue",
        "ave",
        "lane",
        "drive",
        "strasse",
        "str",
        "weg",
        "platz",
        "allee",
        "gasse",
        "rue",
        "boulevard",
        "bd",
        "chemin",
        "impasse",
        "viale",
        "piazza",
        "corso",
        "vicolo",
        "straat",
        "laan",
        "plein",
        "gracht",
        "kade",
        "singel",
        # Delivery services.
        "home",
        "domicilio",
        "standard",
        "express",
        "premium",
        "service",
        "servico",
        "servicio",
        "reparto",
        "zustellung",
        "consegne",
        "bezorging",
        "levering",
    }
)
# A name's word: letters, with apostrophes, dots or dashes inside or a dot after.
_WORD_RE = re.compile(r"[^\W\d_]+(?:['\u2019.\-][^\W\d_]+)*\.?")
# Words that make a field no person's: a company, a shop, a pickup point or
# locker, or someone else's care.
_NOT_A_PERSON = frozenset(
    {
        "ag",
        "b.v.",
        "bv",
        "co",
        "company",
        "gmbh",
        "inc",
        "inc.",
        "kg",
        "lda",
        "lda.",
        "limited",
        "llc",
        "ltd",
        "ltd.",
        "nv",
        "plc",
        "s.a.",
        "s.l.",
        "s.p.a.",
        "s.r.l.",
        "sa",
        "sarl",
        "sas",
        "sl",
        "spa",
        "srl",
        "unipessoal",
        "boutique",
        "loja",
        "negozio",
        "shop",
        "store",
        "tienda",
        "winkel",
        "afhaalpunt",
        "cacifo",
        "correos",
        "filiale",
        "inpost",
        "locker",
        "oficina",
        "packstation",
        "pakketpunt",
        "paketshop",
        "paketstation",
        "pickup",
        "point",
        "ponto",
        "postkantoor",
        "punto",
        "relais",
        "cuidados",
        "zhd",
        "z.hd.",
    }
)


# A forwarded message's divider alone on its line, folded: "---------- Forwarded
# message ---------", "Begin forwarded message:", "-----Original Message-----",
# "Mensagem encaminhada", "Mensaje reenviado", "Weitergeleitete Nachricht",
# "Message transféré", "Messaggio inoltrato", "Doorgestuurd bericht".
_FORWARDED_RE = re.compile(
    r"^[\s\-_=*>]*(?:begin )?(?:forwarded message|original message"
    r"|mensagem (?:re)?encaminhada|mensagem original|mensaje reenviado"
    r"|mensaje original|weitergeleitete nachricht|ursprungliche nachricht"
    r"|original-nachricht|message transfere|message d'origine|message original"
    r"|messaggio inoltrato|messaggio originale|doorgestuurd bericht"
    r"|oorspronkelijk bericht|origineel bericht)[\s\-_=*:]*$"
)
# A reply's header as Outlook writes it, folded: "From:" (De, Von, Da, Van),
# then "Sent:" (Enviada, Enviado, Gesendet, Envoyé, Inviato, Verzonden).
_REPLY_FROM_RE = re.compile(r"^[\s*>]*(?:from|de|von|da|van)[\s*]*:")
_REPLY_SENT_RE = re.compile(
    r"^[\s*>]*(?:sent|enviada|enviado|gesendet|envoye|inviato|verzonden)[\s*]*:"
)


@dataclass(frozen=True, slots=True)
class Person:
    """A person of Home Assistant: the entity, and the names to match, folded."""

    entity_id: str
    names: tuple[str, ...]


def normal(text: str) -> str:
    """Return a name as compared: Unicode NFC, white space collapsed, case folded."""
    return " ".join(unicodedata.normalize("NFC", text).split()).casefold()


def folded(text: str) -> str:
    """Return a name compared without accents."""
    decomposed = unicodedata.normalize("NFD", normal(text))
    return unicodedata.normalize(
        "NFC", "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    )


def names_a_person(value: str, people: Sequence[Person]) -> bool:
    """Return whether a text is a person's full name, of two words or more,
    accents folded: what an e-mail names as its shop never is (#42 round 1)."""
    name = folded(value)
    return len(name.split()) > 1 and any(
        folded(known) == name for person in people for known in person.names
    )


async def async_people(hass: HomeAssistant) -> list[Person]:
    """Return Home Assistant's people, with their names and their users' names."""
    people: list[Person] = []
    for state in hass.states.async_all(PERSON_DOMAIN):
        names = [str(state.attributes.get("friendly_name") or state.name)]
        user_id = state.attributes.get("user_id")
        user = await hass.auth.async_get_user(user_id) if user_id else None
        if user is not None and user.name:
            names.append(user.name)
        people.append(
            Person(
                state.entity_id,
                tuple(dict.fromkeys(normal(n) for n in names if n.strip())),
            )
        )
    return people


def _name(value: str, *, bare: bool = False) -> str | None:
    """Return the name a field gives, or None when it gives none of a person.

    ``bare``: the value follows its label without a colon, so it must look
    like a name: two to five words, each capitalised or a name's particle.
    Never a label's own words, a street's or a delivery service's ("Ship to
    Home Delivery", "Rua da Liberdade" after an address heading): a stray
    field gives nothing, rather than someone else (see ``_NOT_NAME_PLAIN``).
    """
    value = re.split(r"[,;|(]|\s[-\u2013\u2014]\s", value, maxsplit=1)[0]
    value = " ".join(value.split()).strip(" .:")
    words = value.split()
    if not words or len(words) > MAX_NAME_WORDS or len(value) > MAX_NAME_CHARS:
        return None
    if not all(_WORD_RE.fullmatch(word) for word in words):
        return None
    folded_words = [word.casefold() for word in words]
    if any(
        word in _NOT_A_PERSON
        or word in _NOT_NAME_WORDS
        or folded(word).strip(".") in _NOT_NAME_PLAIN
        for word in folded_words
    ):
        return None
    if bare and (
        len(words) < 2
        or not all(
            word[0].isupper() or folded in _PARTICLES
            for word, folded in zip(words, folded_words, strict=True)
        )
    ):
        return None
    return value


def _fold_line(line: str) -> str:
    decomposed = unicodedata.normalize("NFD", line.casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def own_words(text: str) -> str:
    """Return an e-mail's own words: before a forwarded message or a reply's header.

    What follows is an earlier e-mail, whose recipient isn't this one's.
    """
    lines = text.splitlines()
    for index, line in enumerate(lines):
        plain = _fold_line(line)
        if _FORWARDED_RE.match(plain) or (
            _REPLY_FROM_RE.match(plain)
            and any(
                _REPLY_SENT_RE.match(_fold_line(after))
                for after in lines[index + 1 : index + 1 + _REPLY_HEADER_LINES]
            )
        ):
            return "\n".join(lines[:index])
    return text


def recipient_fields(text: str) -> list[str]:
    """Return the names the e-mail's recipient fields give, in order."""
    lines = text.splitlines()
    names: list[str] = []
    for index, line in enumerate(lines):
        if (match := _FIELD_RE.match(line)) is None:
            continue
        if bare := match.group("bare"):
            name = _name(bare, bare=True)
        elif value := match.group("value"):
            name = _name(value)
        else:
            # A heading or a label alone: the name opens the next lines.
            following = [
                text
                for text in lines[index + 1 : index + 1 + _NEXT_LINES]
                if text.strip()
            ]
            name = _name(following[0]) if following else None
        if name is not None:
            names.append(name)
    return names


def _one_name(names: Sequence[str]) -> str | bool | None:
    """Return the one name the fields agree on, None for none, False on a conflict.

    A shorter name whose words open a longer one agrees with it: "Alex" and
    "Alex Example".
    """
    longest: list[str] = []
    for name in names:
        words = normal(name).split()
        shorter, longer = sorted((words, longest), key=len)
        if longer[: len(shorter)] != shorter:
            return False
        longest = longer
    return " ".join(longest) if longest else None


def match(name: str, people: Iterable[Person]) -> str:
    """Return the outcome of matching a recipient's name with the people."""
    people = list(people)
    full = normal(name)

    def matching(test: object) -> set[str]:
        return {
            person.entity_id
            for person in people
            for known in person.names
            if test(known)  # type: ignore[operator]
        }

    def single(found: set[str], kind: str) -> str | None:
        if len(found) == 1:
            return f"{kind}:{next(iter(found))}"
        return AMBIGUOUS if found else None

    exact = matching(lambda known: len(known.split()) >= 2 and known == full)
    if (code := single(exact, FULL)) is not None:
        return code
    plain = folded(full)
    accents = matching(lambda known: len(known.split()) >= 2 and folded(known) == plain)
    if (code := single(accents, ASK)) is not None:
        return code
    first = plain.split()[0]
    if len(first.rstrip(".")) <= 1:
        # An initial tells nothing.
        return AMBIGUOUS
    firsts = matching(lambda known: folded(known).split()[0] == first)
    if (code := single(firsts, ASK)) is not None:
        return code
    return OTHER


def outcome(text: str, people: Iterable[Person]) -> str | None:
    """Return what an e-mail's recipient fields say, as a code; None without any.

    ``text`` is the e-mail's text without its HTML quotes
    (``MailMessage.own_text``); only its own words count (:func:`own_words`).
    """
    name = _one_name(recipient_fields(own_words(text)))
    if name is False:
        return CONFLICT
    if not name:
        return None
    return match(name, people)


def person_of(code: str | None) -> str | None:
    """Return the person an outcome names, if any."""
    if code and code.startswith((f"{FULL}:", f"{ASK}:")):
        return code.split(":", 1)[1] or None
    return None


@dataclass(frozen=True, slots=True)
class Recipient:
    """Who a parcel is for, and how it's known; or whom to ask about."""

    person: str | None = None
    automatic: bool = False
    question: str | None = None


def resolve(
    codes: Iterable[str | None], yes: str | None, no: Iterable[str]
) -> Recipient:
    """Return who a parcel is for, from its e-mails' outcomes and the user's answers.

    The user's Yes stands; a person he said No to is never assigned nor asked
    about again. Otherwise the e-mails must agree on one person: a conflict, a
    name of someone else beside a person's, or two people, give no one.
    """
    declined = set(no)
    if yes and yes not in declined:
        return Recipient(yes)
    found = [code for code in codes if code]
    if not found or CONFLICT in found:
        return Recipient()
    persons = {person for code in found if (person := person_of(code))}
    if len(persons) != 1 or OTHER in found:
        return Recipient()
    (person,) = persons
    if person in declined:
        return Recipient()
    if f"{FULL}:{person}" in found:
        return Recipient(person, automatic=True)
    return Recipient(question=person)
