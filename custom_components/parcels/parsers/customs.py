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

# Amounts of at most 7 digits before the cents, as no customs charge is more.
_NUMBER = (
    r"[0-9]{1,3}(?:[.,\u00a0\u202f ][0-9]{3}){1,2}(?:[.,][0-9]{1,2})?"
    r"|[0-9]{1,7}(?:[.,][0-9]{1,2})?"
)
_SYMBOLS: Final = {"€": "EUR", "£": "GBP", "$": "USD"}
_AMOUNT_RE: Final = re.compile(
    rf"(?:(?P<pre>[€£$]|\b(?:EUR|GBP|USD|CHF)\b)\s?(?P<lead>{_NUMBER})(?![0-9])"
    rf"|(?<![0-9.,])(?P<trail>{_NUMBER})\s?(?P<post>[€£$]|(?:EUR|GBP|USD|CHF|euros?)\b))",
    re.IGNORECASE,
)
# Labels of the amount to pay, folded: the first amount after one, on its
# line, or alone on the next, is what's due, whatever else the notice says.
_DUE_LABELS: Final = (
    "total a pagar",
    "valor a pagar",
    "montante a pagar",
    "importancia a pagar",
    "importe a pagar",
    "importe total a pagar",
    "amount due",
    "total due",
    "amount to pay",
    "balance due",
    "zu zahlen",
    "zu zahlender betrag",
    "zahlbetrag",
    "offener betrag",
    "montant a payer",
    "total a payer",
    "importo da pagare",
    "totale da pagare",
    "te betalen",
    "openstaand bedrag",
)
# Labels of a total, folded: its amount is what's due unless the notice
# says it was paid, or the total is of something else (see _NOT_DUE_RE).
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
# Labels of an amount paid, folded: a receipt, when it covers what's due.
_PAID_LABELS: Final = (
    "amount paid",
    "total paid",
    "sum paid",
    "valor pago",
    "montante pago",
    "total pago",
    "importe pagado",
    "total pagado",
    "bezahlter betrag",
    "bezahlt",
    "montant paye",
    "total paye",
    "importo pagato",
    "totale pagato",
    "betaald bedrag",
    "betaald",
)
# What the sender owes, after a label of what's due, isn't the recipient's
# ("Amount due by the sender: EUR 0.00"), folded.
_BY_SENDER_RE: Final = re.compile(
    r"\A[\s:]*(?:by|pelo|pela|por el|por la|vom|von der|par l'|par le|dal|dalla|door de)"
    r" (?:the )?(?:sender|shipper|seller|merchant|remetente|expedidor|vendedor"
    r"|remitente|absender|versender|verkaufer|expediteur|vendeur|mittente|venditore"
    r"|afzender|verkoper)(?![a-z])"
)
# Words right before an amount that make it part of the total, as its VAT,
# not what's due ("Amount due (incl. VAT of EUR 4.46): EUR 23.85"), folded.
_PART_BEFORE_RE: Final = re.compile(
    r"(?<![a-z])(?:vat|iva|mwst|ust|tva|btw|incl|inkl|inclui|incluid[oa]|incluso"
    r"|inclus|dont|di cui|davon|including|of which|waarvan)(?![a-z])[^0-9]{0,15}\Z"
)
# A total after the items on a label's line ("VAT EUR 4.46, duty EUR 3.00,
# total EUR 7.46"), folded.
_TOTAL_WORD_RE: Final = re.compile(
    r"(?<![a-z])(?:total[e]?|totaal|gesamt|summe)(?![a-z])"
)
_IN_PARENTHESES_RE: Final = re.compile(r"\([^()]*\)")
# Cash on delivery, paid to the driver: no customs charge, folded.
_COD: Final = (
    r"(?<![a-z])(?:cash on delivery|(?:pagamento )?a cobranca|contra ?reembolso"
    r"|nachnahme|contre[- ]remboursement|contrassegno|rembours)(?![a-z])"
)
_COD_RE: Final = re.compile(_COD)
# The goods' value, a weight or a count is no amount due, folded.
_NOT_DUE_RE: Final = re.compile(
    r"(?<![a-z])(?:valor (?:total )?(?:declarado|da mercadoria|do artigo|dos artigos"
    r"|da encomenda|de la mercancia|del articulo|del envio)|valor declarado"
    r"|declared value|(?:total|goods|item|shipment|customs|order) value"
    r"|value of (?:the )?goods|warenwert|deklarierter wert|sendungswert"
    r"|valeur (?:declaree|de la marchandise|totale|de l'envoi)"
    r"|valore (?:dichiarato|della merce|totale|della spedizione)"
    r"|aangegeven waarde|waarde van de goederen|totale waarde"
    r"|peso|weight|gewicht|poids|volumes?|volumi|pacotes|packages|parcels|pakete"
    r"|colis|pacchi|pakketten|artigos|items|artikel|articles|articoli)(?![a-z])"
    rf"|{_COD}"
)
# Asking to pay, folded.
_PAY_RE: Final = re.compile(
    r"(?<![a-z])(?:pag(?:ar|amento|ue|o|a)|liquid(?:ar|e)"
    r"|pay(?:ment|able)?|be paid|(?:is|are) due|amount due|abon(?:ar|e)"
    r"|(?:be)?zahl(?:en|ung)|begleichen|fallig|payer|paiement|regl(?:er|ez)"
    r"|pagare|betal(?:en|ing)|betaal)(?![a-z])"
)
# A sentence that says it was paid, folded: a receipt ("Thank you for your
# payment", "Pagamento recebido", "Amount due: EUR 23.85 (paid on 9
# December)").
_RECEIPT_RE: Final = re.compile(
    r"(?<![a-z])(?:"
    r"thank(?:s| you) for (?:your )?pay[a-z]*"
    r"|pay(?:ment)? (?:has been |was |is )?(?:received|processed|confirmed|completed"
    r"|successful)|received your payment"
    r"|pagamento (?:foi )?(?:efetuado|recebido|confirmado|concluido|processado|realizado)"
    r"|recebemos o (?:seu )?pagamento"
    r"|recibido (?:su|tu|el) pago|pago (?:recibido|realizado|confirmado|completado)"
    r"|dank(?:e)? fur (?:ihre|deine) zahlung"
    r"|zahlung (?:ist )?(?:eingegangen|erhalten|bestatigt)"
    r"|merci (?:pour|de) (?:votre|ton) paiement"
    r"|paiement (?:a ete )?(?:recu|confirme|effectue|valide)"
    r"|grazie (?:per|del) (?:il )?pagamento"
    r"|pagamento (?:e stato )?(?:ricevuto|effettuato|confermato)"
    r"|bedankt voor (?:uw|je) betaling"
    r"|betaling (?:is )?(?:ontvangen|voldaan|bevestigd)"
    r"|paid on|pago (?:em|a|no dia)|pagado el|bezahlt am|paye le|pagato il|betaald op"
    r"|(?:payment|pagamento|pago|paiement) (?:confirmation|receipt)"
    r"|(?:confirmation|receipt|confirmacao|comprovativo|recibo|confirmacion"
    r"|conferma|ricevuta) (?:of|de|do|del|di) (?:your )?(?:pay|pag|paie)[a-z]*"
    r"|zahlungsbestatigung|zahlungseingang bestatigt|confirmation de paiement"
    r"|betalingsbevestiging"
    r")(?![a-z])"
)
# A sentence that says nothing is due, folded: duties the shipper or the
# seller (IOSS) paid, or nothing owed.
_NOTHING_RE: Final = re.compile(
    r"(?<![a-z])(?:"
    r"(?:has|have) been (?:pre)?paid|(?:was|were) (?:pre)?paid|already paid|prepaid"
    r"|(?:foi|foram) (?:pag[oa]s?|cobrad[oa]s?|liquidad[oa]s?)"
    r"|(?:fue|fueron|ha sido|han sido) (?:pagad[oa]s?|abonad[oa]s?|realizad[oa]s?"
    r"|cobrad[oa]s?)|ya (?:fue|ha sido|esta) (?:pagad|abonad|realizad)[a-z]*"
    r"|(?:wurden?|ist|sind) (?:bereits |schon )?(?:bezahlt|beglichen|entrichtet)"
    r"|(?:a|ont) ete (?:payes?|regles?|acquittes?)"
    r"|(?:e|sono) (?:gia )?stat[oaie] pagat[oaie]"
    r"|(?:is|zijn) (?:al |reeds )?(?:betaald|voldaan)"
    r"|nothing (?:for you )?to pay|nothing (?:is )?due"
    r"|no (?:further |additional |more )?payment"
    r"|(?:do not|don't|dont|won't|will not) (?:need|have) to pay"
    r"|(?:won't|will not) be charged"
    r"|no (?:duties|taxes|charges|fees|costs)(?: or (?:duties|taxes|charges|fees))?"
    r" (?:are|is) (?:due|payable)"
    r"|nao (?:ha|existem?) [a-z ]{0,25}a pagar"
    r"|nao (?:precisa|tem|tera|e necessario)[a-z ]{0,30} pag[a-z]*"
    r"|isent[oa]s? de pagamento|sem (?:custos|encargos|valores)|nada a pagar"
    r"|no (?:hay|tiene|tienes|tendra|debera|es necesario)[a-z ]{0,30} pag[a-z]*"
    r"|nada que pagar|sin (?:coste|costes|cargos)"
    r"|keine (?:zahlung|kosten|gebuhren|abgaben)|nichts (?:zu )?(?:be)?zahlen"
    r"|(?:zahlung|bezahlung) (?:ist )?nicht (?:erforderlich|notig)"
    r"|aucune? (?:droit|frais|paiement|montant|taxe)s?|rien a payer"
    r"|(?:pas|plus) besoin de payer"
    r"|(?:nessun|alcun) pagamento|non (?:ci sono|c'e)[a-z ]{0,25} da pagare"
    r"|non (?:devi|deve|dovete|e necessario|occorre|serve) (?:[a-z]+ )?pagare"
    r"|nulla da pagare"
    r"|niets (?:te )?betalen|geen (?:kosten|betaling|heffingen)"
    r"|hoeft (?:niets|niet) te betalen"
    r")(?![a-z])"
)
# Words that make a sentence about paying a condition or a promise, folded:
# "once payment has been received, we will deliver", "if you have already
# paid, please disregard this message". Not the pronoun of "Solicita-se",
# "Si prega di pagare" or "Se requiere el pago".
_LATER_RE: Final = re.compile(
    r"(?<![a-z-])(?:"
    r"if|once|when|whenever|as soon as|after|until|unless|in case|should you"
    r"|caso|assim que|logo que|uma vez|quando|depois d[aeo]s?|apos|ate que"
    r"|se (?:ja|o|a|os|as|tiver|tiverem|efetuou|efectuou|pagou|voce|ainda)"
    r"|una vez|cuando|en cuanto|tan pronto|despues de|tras|hasta que|en caso"
    r"|si (?:ya|el|la|los|las|usted|ha|han|ud)"
    r"|sobald|wenn|falls|nachdem|sofern|bevor"
    r"|une fois|des que|lorsque|quand|apres|si (?:le|la|les|vous|votre)|s'il"
    r"|dopo|appena|una volta|qualora|nel caso"
    r"|se (?:il|lo|la|i|gli|le|hai|ha|avete|gia)"
    r"|zodra|indien|wanneer|nadat|als (?:u|de|het|je|uw)"
    r")(?![a-z])"
)
# Nothing to pay the driver, as a request says once paid online, folded.
_AT_DOOR_RE: Final = re.compile(
    r"(?<![a-z])(?:at (?:the )?(?:time of )?delivery|on delivery|upon delivery"
    r"|to the (?:driver|courier)|ao (?:estafeta|carteiro|motorista)|na entrega"
    r"|no (?:momento|ato) da entrega|al (?:repartidor|mensajero|transportista)"
    r"|en la entrega|a la entrega|bei (?:der )?(?:zustellung|lieferung|ubergabe)"
    r"|(?:dem|beim) (?:zusteller|fahrer)|a la livraison|au livreur"
    r"|lors de la livraison|alla consegna|al (?:corriere|fattorino)"
    r"|al momento della consegna|bij (?:de )?(?:bezorging|levering|aflevering)"
    r"|aan de (?:bezorger|koerier))(?![a-z])"
)
# Duties that may apply, which asks for nothing yet ("We will contact you
# if duties are due", "Caso haja taxas a pagar"), folded. Not a condition
# on receiving the parcel, with a request: "If you want to receive your
# shipment, please pay".
_MAY_APPLY_RE: Final = re.compile(
    r"(?<![a-z])(?:"
    r"(?:if|should|when) (?:any )?(?:customs |import )?(?:duties|charges|taxes|fees"
    r"|costs|vat)(?: (?:or|and) (?:duties|charges|taxes|fees))?"
    r" (?:are|is|apply|become|may|should|be)"
    r"|(?:if|where|when|as) applicable"
    r"|caso (?:haja|existam?|sejam? devid|se apliquem|venham a ser)"
    r"|se (?:houver|existirem?|forem devid|for devid|aplicavel)|quando aplicavel"
    r"|si (?:hay|existen?|corresponden?|se aplican?|procede|fuera necesario)"
    r"|cuando (?:proceda|corresponda)|en su caso"
    r"|(?:falls|wenn|sofern|soweit) [a-z ]{0,30}(?:anfallen|fallig werden)"
    r"|gegebenenfalls|ggf"
    r"|s'il y a (?:des |lieu)|si des (?:droits|frais|taxes)|le cas echeant"
    r"|se (?:ci sono|sono previsti|sono dovuti|dovessero)|qualora|ove (?:previst|applicabil|dovut)"
    r"|(?:als|indien) er (?:invoerrechten|kosten|heffingen|douanekosten|btw)"
    r"|(?:indien|waar|wanneer) van toepassing"
    r")"
)
_DIGIT_RE: Final = re.compile(r"[0-9]")
# Where a sentence ends.
_SENTENCE_RE: Final = re.compile(r"(?<=[.!?;])\s+|\n+")
# A link a notice gives for something else, by its words or its path.
_OTHER_LINK_RE: Final = re.compile(
    r"(?<![a-z])(?:unsubscribe|privacy|privacidade|privacidad|datenschutz"
    r"|confidentialite|cookies?|help|ajuda|ayuda|hilfe|aide|aiuto|fraud|phishing)(?![a-z])"
)
_UNSAFE_URL_RE: Final = re.compile(r"[\s\x00-\x1f\x7f]")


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


def _label_end(folded: str, labels: Iterable[str]) -> int | None:
    """Return where the first of ``labels`` in a folded line ends, or None."""
    ends = [
        match.end()
        for label in labels
        if (match := re.search(rf"(?<![a-z]){re.escape(label)}(?![a-z])", folded))
    ]
    return min(ends) if ends else None


def _first_amount(text: str) -> tuple[str, str] | None:
    for match in _AMOUNT_RE.finditer(text):
        if (found := _amount(match)) is not None:
            return found
    return None


def _due_amount(rest: str) -> tuple[str, str] | None:
    """Return the amount a label's line says is due, after the label.

    Not one in parentheses or after its VAT ("(inclui IVA de 1,26 €): 6,75
    €"), and the total after "=" or a total's word ("VAT EUR 4.46 + duty EUR
    3.00 = EUR 7.46"); in parentheses only when nothing is outside them.
    """
    outside = _IN_PARENTHESES_RE.sub(lambda m: " " * len(m.group(0)), rest)
    totals = [m.end() for m in _TOTAL_WORD_RE.finditer(fold(outside))]
    if "=" in outside:
        cut = outside.rindex("=") + 1
        outside = " " * cut + outside[cut:]
    elif totals:
        outside = " " * totals[-1] + outside[totals[-1] :]
    for text in (outside, rest):
        for match in _AMOUNT_RE.finditer(text):
            if _PART_BEFORE_RE.search(fold(text[: match.start()])):
                continue
            if (found := _amount(match)) is not None:
                return found
    return None


def _labelled_amount(lines: list[str], labels: Iterable[str]) -> tuple[str, str] | None:
    """Return the first amount after one of ``labels``.

    On the label's line, else alone at the start of the next line, as a
    table's cell under its heading. Not what the sender owes.
    """
    for index, line in enumerate(lines):
        folded = fold(line)
        end = _label_end(folded, labels)
        if end is None or (labels is _TOTAL_LABELS and _NOT_DUE_RE.search(folded)):
            continue
        if labels is _DUE_LABELS and _BY_SENDER_RE.search(folded[end:]):
            continue
        if (found := _due_amount(line[end:])) is not None:
            return found
        rest = folded[end:].strip(" :.-")
        if not rest and index + 1 < len(lines):
            following = lines[index + 1]
            match = _AMOUNT_RE.match(following.strip())
            if match is not None and (found := _amount(match)) is not None:
                return found
    return None


# What follows a label, as a label: a colon, its amount, or nothing.
_AS_LABEL_RE: Final = re.compile(
    r"\s*(?:[:\-\u2013(]|[€£$0-9]|(?:eur|usd|gbp|chf)\b|\Z)"
)


def _due_label(lines: list[str]) -> bool:
    """Return True when a line has a label of what the recipient owes.

    As a label ("Amount due:"), not words of a sentence ("Er zijn geen
    kosten te betalen").
    """
    for line in lines:
        folded = fold(line)
        end = _label_end(folded, _DUE_LABELS)
        if (
            end is not None
            and _AS_LABEL_RE.match(folded, end)
            and not _BY_SENDER_RE.search(folded[end:])
        ):
            return True
    return False


def _due(lines: list[str]) -> tuple[tuple[str, str] | None, bool]:
    """Return the amount due and whether a label of what's due names it."""
    if (found := _labelled_amount(lines, _DUE_LABELS)) is not None:
        return found, True
    if (found := _labelled_amount(lines, _TOTAL_LABELS)) is not None:
        return found, False
    amounts = {
        a
        for line in lines
        if not _NOT_DUE_RE.search(fold(line))
        for m in _AMOUNT_RE.finditer(line)
        if (a := _amount(m))
    }
    return (amounts.pop() if len(amounts) == 1 else None), False


def find_amount_due(text: str) -> tuple[str, str] | None:
    """Return the total a customs notice says is due, as ("6.75", "EUR").

    The first amount after a label of what's due ("Total a pagar: 6,75 €
    (IVA incluído 1,26 €)", "Amount due EUR 12.40"), else after a label of
    a total that isn't of the goods' value, a weight or a count, else the
    notice's only amount that isn't one of those. None when it's unclear.
    """
    return _due([line for line in text.splitlines() if line.strip()])[0]


def _safe(url: str) -> bool:
    return len(url) <= MAX_URL_CHARS and not _UNSAFE_URL_RE.search(url)


def payment_link(links: Iterable[Link], carrier: str) -> str | None:
    """Return the payment page a carrier's notice links, on a host it documents.

    A link on one of the carrier's payment hosts (``PAYMENT_HOSTS``) whose
    words or path speak of paying; never a help, privacy or unsubscribe
    link, nor one with spaces or control characters. Hosts match exactly.
    """
    hosts = PAYMENT_HOSTS.get(carrier)
    if not hosts:
        return None
    for link in links:
        url = link.url.strip()
        if not _safe(url):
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
        # The query, a token, says nothing of what the page is for.
        words = fold(f"{link.text} {parts.path}".replace("/", " "))
        if not _OTHER_LINK_RE.search(words) and _PAY_RE.search(words):
            return url
    return None


_LABELS_LONGEST_FIRST: Final = tuple(
    sorted({*_DUE_LABELS, *_TOTAL_LABELS, *_PAID_LABELS}, key=len, reverse=True)
)


def _outright(part: str) -> bool:
    """Return True for a sentence that states something outright.

    Not a question ("Pagamento confirmado?"), and not a condition or a
    promise ("Once payment has been received, we will deliver").
    """
    return not part.rstrip().endswith("?") and not _LATER_RE.search(fold(part))


def _receipt(part: str) -> bool:
    """Return True when a sentence says it was paid."""
    return bool(_RECEIPT_RE.search(fold(part))) and _outright(part)


def _nothing(part: str) -> bool:
    """Return True when a sentence says nothing is due.

    Not that nothing more is paid to the driver, as a request says.
    """
    folded = fold(part)
    return (
        bool(_NOTHING_RE.search(folded))
        and not _AT_DOOR_RE.search(folded)
        and _outright(part)
    )


def _asks(part: str) -> bool:
    """Return True when a sentence asks to pay customs, or may.

    A label of what's due with its amount isn't a request of its own, and
    duties that may apply ask for nothing yet ("We will contact you if
    duties are due"). In doubt, it asks.
    """
    folded = fold(part)
    for label in _LABELS_LONGEST_FIRST:
        folded = re.sub(rf"(?<![a-z]){re.escape(label)}(?![a-z])", " ", folded)
    if (
        not _PAY_RE.search(folded)
        or _receipt(part)
        or _nothing(part)
        or _COD_RE.search(folded)
    ):
        return False
    return not (_MAY_APPLY_RE.search(folded) and not _DIGIT_RE.search(folded))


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

    A receipt said outright, or an amount paid that covers what's due,
    settles the hold unless a sentence still asks for payment. Else an
    amount after a label of what's due asks for payment, unless it's
    nothing; a request, or such a label without a readable amount, asks; a
    notice that says outright that nothing is due asks for nothing; and an
    amount alone asks. In doubt, it asks: a false request only sends you to
    the carrier's site, while a false receipt can lose the parcel. The
    amount, the last day to pay and the payment link are kept only when it
    asks for payment.
    """
    if carrier not in CUSTOMS_CARRIERS:
        return None
    whole = f"{subject}\n{text}"
    lines = [line for line in whole.splitlines() if line.strip()]
    amount, labelled = _due(lines)
    parts = [part for part in _SENTENCE_RE.split(whole) if part.strip()]
    asks = any(_asks(part) for part in parts)
    paid = _labelled_amount(lines, _PAID_LABELS)
    covered = paid is not None and (
        not labelled or amount is None or float(paid[0]) >= float(amount[0])
    )
    if not asks and (covered or any(_receipt(part) for part in parts)):
        return CustomsDue(settled=True)
    if labelled and amount is not None:
        if float(amount[0]) <= 0:
            return CustomsDue(settled=True)
        payment = True
    elif asks or _due_label(lines):
        payment = True
    elif any(_nothing(part) for part in parts):
        return CustomsDue(settled=True)
    else:
        payment = amount is not None and float(amount[0]) > 0
    if not payment:
        return CustomsDue()
    return CustomsDue(
        payment=True,
        amount=amount[0] if amount else None,
        currency=amount[1] if amount else None,
        pay_by=find_pay_by(text, reference, tz, lang),
        url=payment_link(links, carrier),
    )
