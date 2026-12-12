"""What a carrier's customs notice says is due, read from its own e-mail.

Carriers hold a parcel from outside the EU until its duties, import VAT and
fees are paid. Only the carriers below are read, and only from their own
e-mails: parsers run for every sender, and the engine applies a result only
when the sender's DKIM or DMARC passes for the carrier's own domain (see
:mod:`.auth`), so a look-alike domain never counts. The sources, keyed as in
the research behind 0.5.0 (December 2026), are the carriers' own pages:

- CTT-C1 https://www.ctt.pt/particulares/receber/desalfandegar/desalfandegar-encomendas
  (read): CTT's clearance portal is p1.appserver.ctt.pt/ProcessoAduaneiro/;
  CTT sends no payment data by e-mail or text message.
- CTT-P https://www.ctt.pt/transversais/alertas-de-phishing (read): fake
  CTT Expresso customs-fee messages, and look-alike domains such as
  pt-ctt[.]top or ctt-portalexpresso[.]com.
- DHL-X2 https://www.dhl.com/pt-pt/home/footer/fraud-awareness.html (read):
  the only payments DHL asks for by e-mail are duties and taxes, through a
  DHL payment platform. DHL-X3 (read, Malaysia): its payment links start
  https://del.dhl.com/.
- FDX-C2 https://www.fedex.com/en-mf/trust-center/report-fraud.html
  (snippet): FedEx's links point to www.fedex.com.
- UPS-C3 (snippet), DPD-C1 (read): no payment page documented for Portugal.
- GLS-C1 https://gls-group.com/PT/pt/informacao-gls/conselhos-seguranca/
  (read): GLS never asks for payment online.

A payment link is kept only from a carrier's own notice, on a host its
pages document, and never for CTT, whose portal is fixed (see
:mod:`..links`). Nothing here fetches a link.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, tzinfo
import re
from typing import Final
from urllib.parse import urlsplit

from .base import CustomsDue, Link
from .eta import find_pay_by
from .lang import fold

# The carriers whose customs notices are read.
CUSTOMS_CARRIERS: Final = frozenset(
    {"ctt", "ctt_expresso", "dhl", "ups", "fedex", "dpd", "gls"}
)
# The hosts of the payment pages a carrier's notice may link (see above).
# CTT's portal is fixed, so a link from its e-mail is never needed.
PAYMENT_HOSTS: Final[dict[str, frozenset[str]]] = {
    "dhl": frozenset({"del.dhl.com"}),
    "fedex": frozenset({"www.fedex.com"}),
}
# GLS never asks for payment online (GLS-C1): such a request isn't GLS's.
NO_ONLINE_PAYMENT: Final = frozenset({"gls"})
MAX_URL_CHARS = 2048

_NUMBER = (
    r"[0-9]{1,3}(?:[.,\u00a0\u202f ][0-9]{3})+(?:[.,][0-9]{1,2})?"
    r"|[0-9]+(?:[.,][0-9]{1,2})?"
)
_SYMBOLS: Final = {"€": "EUR", "£": "GBP", "$": "USD"}
_AMOUNT_RE: Final = re.compile(
    rf"(?:(?P<pre>[€£$]|\b(?:EUR|GBP|USD|CHF)\b)\s?(?P<lead>{_NUMBER})"
    rf"|(?<![0-9.,])(?P<trail>{_NUMBER})\s?(?P<post>[€£$]|(?:EUR|GBP|USD|CHF|euros?)\b))",
    re.IGNORECASE,
)
# Labels of the total to pay, folded, strongest first: the amount on their
# line, or on the next one, is the total.
_DUE_LABELS: Final = (
    "total a pagar",
    "valor a pagar",
    "montante a pagar",
    "importe a pagar",
    "importe total a pagar",
    "amount due",
    "total due",
    "amount to pay",
    "balance due",
    "zu zahlen",
    "zahlbetrag",
    "offener betrag",
    "montant a payer",
    "total a payer",
    "importo da pagare",
    "totale da pagare",
    "te betalen",
    "openstaand bedrag",
)
_TOTAL_LABELS: Final = (
    "total",
    "montante total",
    "valor total",
    "importe total",
    "gesamtbetrag",
    "gesamt",
    "summe",
    "montant total",
    "importo totale",
    "totale",
    "totaalbedrag",
    "totaal",
)
# The goods' value isn't what's due.
_VALUE_LABELS: Final = (
    "valor declarado",
    "valor da mercadoria",
    "valor do artigo",
    "valor da encomenda",
    "declared value",
    "value of goods",
    "goods value",
    "item value",
    "valor de la mercancia",
    "valor del articulo",
    "warenwert",
    "deklarierter wert",
    "valeur declaree",
    "valeur de la marchandise",
    "valore dichiarato",
    "valore della merce",
    "aangegeven waarde",
    "waarde van de goederen",
)
# Asking to pay, folded.
_PAY_RE: Final = re.compile(
    r"(?<![a-z])(?:pag(?:ar|amento|ue|o)|liquid(?:ar|e)"
    r"|pay(?:ment|able)?|be paid|(?:is|are) due|amount due|abon(?:ar|e)"
    r"|(?:be)?zahl(?:en|ung)|begleichen|fallig|payer|paiement|regl(?:er|ez)"
    r"|pagare|betal(?:en|ing)|betaal)(?![a-z])"
)
# Saying nothing needs paying, folded.
_NOTHING_DUE_RE: Final = re.compile(
    r"(?<![a-z])(?:nao (?:e|sera) necessario (?:efetuar |fazer )?(?:qualquer |nenhum )?pagamento"
    r"|nao (?:tem|precisa) (?:de |que )?pagar|nada a pagar|sem custos"
    r"|no payment (?:is )?(?:required|needed|due)|nothing to pay|no charges? (?:is |are )?due"
    r"|no (?:tiene|tienes|es necesario) (?:que )?(?:realizar )?(?:ningun )?pag(?:ar|o)"
    r"|nada que pagar|keine zahlung|nichts zu (?:be)?zahlen|aucun paiement|rien a payer"
    r"|nessun pagamento|nulla da pagare|geen betaling|niets te betalen)(?![a-z])"
)
# A link a notice gives for something else.
_OTHER_LINK_WORDS: Final = (
    "unsubscribe",
    "privacy",
    "privacidade",
    "privacidad",
    "datenschutz",
    "confidentialite",
    "cookie",
    "help",
    "ajuda",
    "ayuda",
    "hilfe",
    "aide",
    "aiuto",
    "fraud",
    "phishing",
)


def _amount(match: re.Match[str]) -> tuple[str, str] | None:
    """Return a matched amount as ("6.75", "EUR")."""
    number = match.group("lead") or match.group("trail")
    unit = (match.group("pre") or match.group("post") or "").strip()
    currency = _SYMBOLS.get(unit) or unit.upper()
    if currency.startswith("EURO"):
        currency = "EUR"
    if not number or len(currency) != 3:
        return None
    digits = re.sub(r"[\u00a0\u202f ]", "", number)
    last = max(digits.rfind(","), digits.rfind("."))
    if last != -1 and len(digits) - last - 1 in (1, 2):
        whole, cents = digits[:last], digits[last + 1 :]
    else:
        whole, cents = digits, ""
    whole = re.sub(r"[.,]", "", whole) or "0"
    value = f"{int(whole)}.{cents.ljust(2, '0')}" if cents else f"{int(whole)}"
    return value, currency


def _labelled(folded: str, labels: Iterable[str]) -> bool:
    return any(
        re.search(rf"(?<![a-z]){re.escape(label)}(?![a-z])", folded) for label in labels
    )


def find_amount_due(text: str) -> tuple[str, str] | None:
    """Return the total a customs notice says is due, as ("6.75", "EUR").

    The amount after a label of the total to pay ("Total a pagar: 6,75 €",
    "Amount due EUR 12.40"), on its line or the next; else the notice's only
    amount, when it isn't the goods' value. None when it's unclear.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    for labels in (_DUE_LABELS, _TOTAL_LABELS):
        for index, line in enumerate(lines):
            folded = fold(line)
            if not _labelled(folded, labels) or _labelled(folded, _VALUE_LABELS):
                continue
            for candidate in (line, lines[index + 1] if index + 1 < len(lines) else ""):
                found = [a for m in _AMOUNT_RE.finditer(candidate) if (a := _amount(m))]
                if found:
                    return found[-1]
    amounts = {
        a
        for line in lines
        if not _labelled(fold(line), _VALUE_LABELS)
        for m in _AMOUNT_RE.finditer(line)
        if (a := _amount(m))
    }
    return amounts.pop() if len(amounts) == 1 else None


def payment_link(links: Iterable[Link], carrier: str) -> str | None:
    """Return the payment page a carrier's notice links, on a host it documents.

    A link on one of the carrier's payment hosts (``PAYMENT_HOSTS``): the
    one whose words or address speak of paying, else the only one; never a
    help, privacy or unsubscribe link. Hosts match exactly.
    """
    hosts = PAYMENT_HOSTS.get(carrier)
    if not hosts:
        return None
    found: list[tuple[bool, str]] = []
    for link in links:
        url = link.url.strip()
        if len(url) > MAX_URL_CHARS:
            continue
        try:
            parts = urlsplit(url)
        except ValueError:
            continue
        if (
            parts.scheme != "https"
            or (parts.hostname or "").lower() not in hosts
            or parts.username is not None
            or parts.password is not None
            or parts.port is not None
        ):
            continue
        words = fold(f"{link.text} {parts.path} {parts.query}")
        if any(word in words for word in _OTHER_LINK_WORDS):
            continue
        found.append((bool(_PAY_RE.search(words)), url))
    paying = [url for pays, url in found if pays]
    if paying:
        return paying[0]
    urls = list(dict.fromkeys(url for _, url in found))
    return urls[0] if len(urls) == 1 else None


def read_customs(
    text: str,
    subject: str,
    links: Iterable[Link],
    reference: datetime,
    tz: tzinfo,
    lang: str | None,
    carrier: str,
) -> CustomsDue | None:
    """Return what a carrier's customs notice says is due; None for others.

    It asks for payment when it gives an amount or asks to pay, unless it
    says nothing is due. The amount, the last day to pay and the payment
    link are kept only when it asks for payment.
    """
    if carrier not in CUSTOMS_CARRIERS:
        return None
    whole = f"{subject}\n{text}"
    folded = fold(whole)
    if _NOTHING_DUE_RE.search(folded):
        return CustomsDue()
    amount = find_amount_due(whole)
    if amount is None and not _PAY_RE.search(folded):
        return CustomsDue()
    return CustomsDue(
        payment=True,
        amount=amount[0] if amount else None,
        currency=amount[1] if amount else None,
        pay_by=find_pay_by(text, reference, tz, lang),
        url=payment_link(links, carrier),
    )
