"""Known sender domains of merchants, carriers and platforms.

``KNOWN_SENDERS`` is a security boundary: an e-mail whose From domain is
listed here and passes DKIM or DMARC is applied automatically. Only list
domains that belong to the company, never shared or free mail domains.

Apple's private relay (Hide My Email, Sign in with Apple) forwards an
e-mail from a relay address that writes the sender's (see
``relayed_sender``). Only Apple's servers send from the relay's domains,
and Apple checks SPF and DKIM of all incoming mail and honours the
sender's DMARC policy, so a relayed e-mail is authenticated by the relay's
own DMARC or DKIM pass, and known by the original sender's domain (see
``auth.verify_sender``). Only when its From header is the relay's own,
one address and nothing else that may read as one (see
``normalize.relay_from``): Apple signed for the address it read, and an
iCloud user may write another beside it. Parcels can't see the original's
own results: a sender whose DMARC policy is "none" asks Apple to deliver
even an e-mail that fails them.
"""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True, slots=True)
class SenderInfo:
    """A merchant, carrier or platform that sends shipping e-mails."""

    domain: str
    name: str
    kind: str
    carrier: str | None = None
    parser: str | None = None


# Multi-label public suffixes under which companies register domains.
PUBLIC_SUFFIXES: frozenset[str] = frozenset(
    {
        "ac.uk",
        "co.uk",
        "gov.uk",
        "ltd.uk",
        "me.uk",
        "net.uk",
        "org.uk",
        "plc.uk",
        "com.pt",
        "edu.pt",
        "gov.pt",
        "org.pt",
        "com.es",
        "edu.es",
        "gob.es",
        "nom.es",
        "org.es",
        "co.at",
        "or.at",
        "com.be",
        "com.br",
        "net.br",
        "org.br",
        "com.au",
        "net.au",
        "org.au",
        "co.jp",
        "ne.jp",
        "or.jp",
        "com.mx",
        "com.tr",
        "co.nz",
        "co.za",
        "com.cn",
        "net.cn",
        "org.cn",
        "com.hk",
        "com.sg",
        "co.in",
        "com.ar",
        "com.co",
        "com.pe",
        "com.pl",
        "net.pl",
        "co.il",
        "co.kr",
        "com.tw",
        "com.my",
        "co.id",
        "co.th",
        "com.ph",
        "com.vn",
        "com.gr",
        "com.cy",
        "com.mt",
        "com.ua",
        "com.ru",
        "com.sa",
        "com.eg",
        "com.uy",
        "com.ec",
        "com.ve",
    }
)


def _entries(
    domains: tuple[str, ...],
    name: str,
    kind: str,
    carrier: str | None = None,
    parser: str | None = None,
) -> dict[str, SenderInfo]:
    return {d: SenderInfo(d, name, kind, carrier, parser) for d in domains}


# Keyed by organizational domain. Domains marked "unverified" could not be
# confirmed as the company's own sending or web domain.
KNOWN_SENDERS: dict[str, SenderInfo] = {
    # Merchants
    **_entries(
        (
            "amazon.es",
            "amazon.com",
            "amazon.co.uk",
            "amazon.de",
            "amazon.fr",
            "amazon.it",
            "amazon.nl",
        ),
        "Amazon",
        "merchant",
        "amazon",
        "amazon",
    ),
    # Its carriers' notices come from its own domain, under the carrier's name.
    **_entries(("leroymerlin.pt",), "Leroy Merlin", "merchant", None, "leroymerlin"),
    **_entries(("zara.com",), "Zara", "merchant", None, "zara"),
    # Platforms
    **_entries(("shop.app",), "Shop", "platform", None, "shop"),
    **_entries(("shopify.com",), "Shopify", "platform", None, "shopify"),
    **_entries(
        (
            "vintedgo.com",  # unverified as a sender (its tracking site)
            "vinted.pt",  # unverified that it sends the locker e-mails
            "vinted.es",  # unverified that it sends the locker e-mails
            "vinted.fr",  # unverified that it sends the locker e-mails
            "vinted.de",  # unverified that it sends the locker e-mails
            "vinted.it",  # unverified that it sends the locker e-mails
            "vinted.nl",  # unverified that it sends the locker e-mails
            "vinted.be",  # unverified that it sends the locker e-mails
            "vinted.co.uk",  # unverified that it sends the locker e-mails
            "vinted.com",  # unverified that it sends the locker e-mails
        ),
        "Vinted Go",
        "platform",
        "vinted_go",
        "vinted_go",
    ),
    # Carriers with a dedicated parser
    **_entries(("ctt.pt",), "CTT", "carrier", "ctt", "ctt"),
    **_entries(("fedex.com",), "FedEx", "carrier", "fedex", "fedex"),
    # CTT Expresso moved its notifications from no-reply@cttexpresso.pt to
    # no-reply@notifications.cttexpress.com.
    **_entries(
        ("cttexpresso.pt", "cttexpress.com"),
        "CTT Expresso",
        "carrier",
        "ctt_expresso",
        "ctt_expresso",
    ),
    **_entries(
        (
            "dpd.com",
            "dpd.pt",  # unverified (DPD Portugal uses dpd.com/pt)
            "dpd.de",
            "dpd.fr",
            "dpd.nl",
            "dpd.be",
            "dpd.at",
            "dpd.co.uk",
            "dpdgroup.com",
        ),
        "DPD",
        "carrier",
        "dpd",
        "dpd",
    ),
    # GLS's countries send from the domains their security pages list (TEXT):
    # PT https://gls-group.com/PT/en/gls-informs/security-advice/, ES
    # https://gls-group.com/ES/es/gls-informa/consejos-de-seguridad/ (also
    # comunicaciones.gls-spain.com and mail.gls-spain.es), FR
    # https://gls-group.com/FR/fr/actualites/conseil-securite/, IT
    # https://gls-group.com/IT/it/gls-informa/sicurezza/, NL
    # https://gls-group.com/NL/en/about-us/gls-up-to-date/security/fake-websites/phishing-emails/
    # (research-071-gls).
    **_entries(
        (
            "gls-group.eu",
            "gls-group.com",
            "gls-portugal.pt",
            "gls-portugal.com",
            "gls-spain.es",
            "gls-spain.com",
            "gls-france.com",
            "gls-italy.com",
            "gls-netherlands.com",
            "gls.nl",
            "gls-pakete.de",  # unverified as a sender: GLS Germany's website
        ),
        "GLS",
        "carrier",
        "gls",
        "gls",
    ),
    **_entries(("seur.com",), "SEUR", "carrier", "seur", "seur"),
    **_entries(("ups.com",), "UPS", "carrier", "ups", "ups"),
    # DHL sends from dhl.com, its country domains and dpdhl.com.
    **_entries(
        (
            "dhl.com",
            "dhl.pt",
            "dhl.es",
            "dhl.de",
            "dhl.fr",
            "dhl.it",
            "dhl.nl",
            "dhl.be",
            "dhl.at",
            "dhl.co.uk",
            "dhlparcel.nl",
            "dpdhl.com",
        ),
        "DHL",
        "carrier",
        "dhl",
        "dhl",
    ),
    **_entries(
        ("correosexpress.com", "correosexpress.es", "correosexpress.pt"),
        "Correos Express",
        "carrier",
        "correos_express",
        "correos_express",
    ),
    **_entries(("mrw.es", "mrw.pt"), "MRW", "carrier", "mrw", "mrw"),
    **_entries(
        (
            "nacex.es",
            "nacex.com",  # unverified
            "nacex.pt",  # unverified
        ),
        "Nacex",
        "carrier",
        "nacex",
        "nacex",
    ),
    **_entries(("paack.co", "paack.app"), "Paack", "carrier", "paack", "paack"),
    **_entries(
        (
            "inpost.pt",
            "inpost.es",
            "inpost-spain.com",
            "inpost.pl",
            "inpost.co.uk",
            "inpost.eu",  # unverified
            "inpost.it",  # unverified
        ),
        "InPost",
        "carrier",
        "inpost",
        "inpost",
    ),
    # Carriers read by the generic parser
    **_entries(("correos.es",), "Correos", "carrier", "correos", None),
    **_entries(("tnt.com",), "TNT", "carrier", "tnt", None),
    **_entries(("postnl.nl",), "PostNL", "carrier", "postnl", None),
    **_entries(("usps.com",), "USPS", "carrier", "usps", None),
    **_entries(("royalmail.com",), "Royal Mail", "carrier", "royal_mail", None),
    **_entries(("laposte.fr",), "La Poste", "carrier", "la_poste", None),
    **_entries(("colissimo.fr",), "Colissimo", "carrier", "colissimo", None),
    **_entries(("chronopost.fr",), "Chronopost", "carrier", "chronopost", None),
    **_entries(("deutschepost.de",), "Deutsche Post", "carrier", "deutsche_post", None),
    **_entries(
        ("poste.it", "posteitaliane.it"),
        "Poste Italiane",
        "carrier",
        "poste_italiane",
        None,
    ),
    **_entries(("bpost.be",), "bpost", "carrier", "bpost", None),
    **_entries(("brt.it",), "BRT", "carrier", "brt", None),
    **_entries(("evri.com",), "Evri", "carrier", "evri", None),
    **_entries(("myhermes.de", "hermesworld.com"), "Hermes", "carrier", "hermes", None),
    **_entries(
        ("mondialrelay.fr", "mondialrelay.es", "mondialrelay.com"),
        "Mondial Relay",
        "carrier",
        "mondial_relay",
        None,
    ),
    **_entries(("cainiao.com",), "Cainiao", "carrier", "cainiao", None),
    **_entries(("yunexpress.com",), "YunExpress", "carrier", "yunexpress", None),
    **_entries(("asendia.com",), "Asendia", "carrier", "asendia", None),
}


def organizational_domain(domain: str) -> str:
    """Return the registrable domain, e.g. ``amazon.co.uk``.

    The last two labels, or three when the last two form a known
    multi-label public suffix such as ``co.uk`` or ``com.pt``.
    """
    labels = [label for label in domain.strip().lower().rstrip(".").split(".") if label]
    if len(labels) <= 2:
        return ".".join(labels)
    if ".".join(labels[-2:]) in PUBLIC_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def lookup(domain: str) -> SenderInfo | None:
    """Return the known sender for a domain or any of its subdomains."""
    if not domain:
        return None
    return KNOWN_SENDERS.get(organizational_domain(domain.rpartition("@")[2]))


def ships_with_many(domain: str) -> bool:
    """Return True for a shop whose parcels go with several carriers.

    Its own carrier delivers only some of them, so one of its e-mails doesn't
    tell who delivers the next.
    """
    return (info := lookup(domain)) is not None and info.kind == "merchant"


# Shops that send their carriers' notices from their own domain.
_RELAYING_PARSERS = frozenset({"leroymerlin"})
# Shops whose "delivered" for an order tells that it came, minutes after the
# doorbell rang.
_ORDER_CAME_PARSERS = frozenset({"zara"})


def tells_order_came(domain: str) -> bool:
    """Return True for a shop whose "delivered" may close its order's only
    package on the day that package is out for delivery (see
    dedup.order_came_now())."""
    return (info := lookup(domain)) is not None and info.parser in _ORDER_CAME_PARSERS


def relays_carrier_mail(domain: str) -> bool:
    """Return True for a shop whose e-mails also relay its carriers' notices.

    Such a shop's e-mail about a package is about the carrier's delivery, as
    much as a carrier's own e-mail would be.
    """
    return (info := lookup(domain)) is not None and info.parser in _RELAYING_PARSERS


# Free mail providers: anyone can send from them, so they can't be trusted
# or ignored as a whole. Matched on the registrable domain or its first label.
FREE_MAIL_NAMES = frozenset(
    {
        "aol",
        "fastmail",
        "freenet",
        "gmail",
        "gmx",
        "googlemail",
        "hotmail",
        "icloud",
        "laposte",
        "libero",
        "live",
        "msn",
        "orange",
        "outlook",
        "proton",
        "protonmail",
        "sapo",
        "tuta",
        "tutanota",
        "wanadoo",
        "yahoo",
        "yandex",
        "ymail",
        "zoho",
    }
)
FREE_MAIL_DOMAINS = frozenset(
    {
        "free.fr",
        "mac.com",
        "mail.com",
        "mail.ru",
        "me.com",
        "pm.me",
        "t-online.de",
        "web.de",
    }
)


def is_free_mail(domain: str) -> bool:
    """Return True for a free mail provider, or for an empty domain."""
    org = organizational_domain(domain)
    if not org:
        return True
    return org in FREE_MAIL_DOMAINS or org.split(".", 1)[0] in FREE_MAIL_NAMES


def is_shop_domain(domain: str) -> bool:
    """Return True for a shop that delivers through carriers it doesn't name.

    Unknown senders that aren't free mail count, and known shops and
    platforms without a carrier of their own. Carriers don't, nor do Amazon
    and Vinted: their e-mails come with their own tracking.
    """
    if is_free_mail(domain):
        return False
    info = lookup(domain)
    return info is None or (info.kind != "carrier" and info.carrier is None)


# Shopify's own domains: their DKIM signature makes a store's e-mail known
# (see ``auth.verify_sender``).
SHOPIFY_DOMAINS: frozenset[str] = frozenset({"shopify.com", "shopifyemail.com"})

# Apple's private relay: Hide My Email (iCloud+) and Sign in with Apple
# forward an e-mail from an address that writes the sender's,
# "sales@example.com" as "sales_at_example_com_<random>@icloud.com" (Apple,
# "Communicating using the private email relay service"). The domain's dots
# are underscores and its hyphens stay; two random groups of 14 and 8
# lowercase letters and digits end it. The local part may hold "_at_" too,
# and the domain may end in ".at": the groups' fixed shape tells them apart.
RELAY_DOMAINS: frozenset[str] = frozenset({"icloud.com", "privaterelay.appleid.com"})
_RELAY_LOCAL_RE = re.compile(
    r"(?P<local>.+)_at_(?P<domain>[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?)"
    r"_(?P<random>[a-z0-9]{14}_[a-z0-9]{8})"
)
_DOMAIN_LABEL_RE = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")
# A "+" is a Shopify store's own ("store+12345678901" at Shopify's
# domains): any other may tag an iCloud user's own address,
# "ana+notifications_at_paack_co_<14>_<8>@icloud.com".
_SHOPIFY_STORE_RE = re.compile(r"store\+[0-9]{1,20}")
# The longest address there is (RFC 5321). The pattern is tried before any
# check, several times per e-mail, and takes longer on a longer one.
MAX_ADDRESS_CHARS = 320


def _relayed(address: str) -> tuple[str, str, str] | None:
    """Return the original address, its random groups and the relay's domain."""
    address = address.strip().strip("<>")
    if len(address) > MAX_ADDRESS_CHARS:
        return None
    local, at, domain = address.lower().rpartition("@")
    domain = domain.rstrip(".")
    if not at or domain not in RELAY_DOMAINS:
        return None
    found = _RELAY_LOCAL_RE.fullmatch(local)
    if found is None:
        return None
    labels = found.group("domain").split("_")
    if (
        len(labels) < 2
        or not all(_DOMAIN_LABEL_RE.fullmatch(label) for label in labels)
        or not labels[-1].isalpha()
    ):
        return None
    local, host = found.group("local"), ".".join(labels)
    if "+" in local and not (
        _SHOPIFY_STORE_RE.fullmatch(local)
        and organizational_domain(host) in SHOPIFY_DOMAINS
    ):
        return None
    return f"{local}@{host}", found.group("random"), domain


def relayed_sender(address: str) -> str | None:
    """Return the address behind Apple's private relay, lowercased, or None.

    "notifications_at_paack_co_<14>_<8>@icloud.com" came from
    "notifications@paack.co". An ordinary iCloud address is a person's own:
    None, and it stays free mail. Only the address: whether an e-mail came
    through the relay also depends on its From header (see
    ``MailMessage.relayed``).
    """
    relayed = _relayed(address)
    return relayed[0] if relayed else None


def relay_parts(address: str) -> tuple[str, str] | None:
    """Return a relay address's random groups and its domain, or None.

    They stay in Home Assistant: a sample's relay address is made up (see
    ``sample.py``).
    """
    relayed = _relayed(address)
    return (relayed[1], relayed[2]) if relayed else None


def relay_address(original: str, random: str, domain: str) -> str:
    """Return the relay address Apple writes for ``original``."""
    local, _, host = original.lower().rpartition("@")
    return f"{local}_at_{host.replace('.', '_')}_{random}@{domain}"


def sender_address(address: str) -> str:
    """Return who sent an e-mail, by its address alone: the address behind
    Apple's relay, else the address as it came. Only to pick the e-mails
    to download and skip ignored senders; a downloaded e-mail goes by
    ``MailMessage.original_sender``."""
    return relayed_sender(address) or address
