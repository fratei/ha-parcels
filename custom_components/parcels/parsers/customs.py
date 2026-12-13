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

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, tzinfo
import re
from typing import Final
from urllib.parse import urlsplit, urlunsplit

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
# A documented host's apex, read as it: fedex.com is FedEx's www.fedex.com.
_HOST_ALIASES: Final[dict[str, str]] = {"fedex.com": "www.fedex.com"}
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
    "zu zahlen",
    "zu zahlender betrag",
    "zahlbetrag",
    "montant a payer",
    "total a payer",
    "importo da pagare",
    "totale da pagare",
    "te betalen",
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
# Labels of an amount paid, folded, as labels ("Amount paid: EUR 23.85"): a
# receipt, when it covers what's due.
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
# Labels of what's left to pay after a payment, folded, as labels ("Balance
# due: EUR 4.60"): its amount is what's due, and at zero nothing is.
_BALANCE_LABELS: Final = (
    "balance due",
    "balance",
    "outstanding",
    "em falta",
    "remaining balance",
    "remaining amount",
    "amount remaining",
    "amount outstanding",
    "outstanding amount",
    "outstanding balance",
    "valor em falta",
    "valor em divida",
    "montante em falta",
    "montante em divida",
    "saldo em divida",
    "saldo devedor",
    "saldo",
    "importe pendiente",
    "cantidad pendiente",
    "saldo pendiente",
    "offener betrag",
    "restbetrag",
    "ausstehender betrag",
    "montant restant",
    "solde restant",
    "solde a payer",
    "solde du",
    "importo residuo",
    "importo restante",
    "saldo da pagare",
    "openstaand bedrag",
    "openstaand saldo",
    "resterend bedrag",
    "nog te betalen",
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
# Asking to pay, folded: "pague", "Settle the import charges", "by paying
# the duties", "Bitte überweisen Sie", "Maak de invoerrechten over".
_PAY_RE: Final = re.compile(
    r"(?<![a-z])(?:pag(?:ar|amento|ue|o|a)|liquid(?:ar|e)|regulariz(?:ar|e|em)"
    r"|pay(?:ment|able|ing)?|payez|be paid|(?:is|are) due|amount due|abon(?:ar|e)"
    r"|ingres(?:ar|e) (?:el |la )?(?:importe|cantidad|pago|monto)|sald(?:ar|e|a|are|ate)"
    r"|(?:be)?zahl(?:en|ung)|begleichen|entrichten|uberweis(?:en|ung)|fallig"
    r"|payer|paiement|regl(?:er|ez)|acquitt(?:er|ez)"
    r"|pagare|betal(?:en|ing)|betaal|voldoen?|overmaken"
    r"|maak (?!je geen|u geen)(?:[^\s.]+ ){1,4}over|settl(?:e|ing))(?![a-z])"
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
    r"|recebemos o (?:seu )?pagamento|obrigad[oa] pelo (?:seu )?pagamento"
    r"|recibido (?:su|tu|el) pago|pago (?:recibido|realizado|confirmado|completado)"
    r"|gracias por (?:su|tu) pago"
    r"|dank(?:e)? fur (?:ihre|deine) zahlung"
    r"|zahlung (?:ist )?(?:eingegangen|erhalten|bestatigt)"
    r"|merci (?:pour|de) (?:votre|ton) paiement"
    r"|paiement (?:a ete )?(?:recu|confirme|effectue|valide)"
    r"|grazie (?:per|del) (?:il )?pagamento"
    r"|pagamento (?:e stato )?(?:ricevuto|effettuato|confermato)"
    r"|bedankt voor (?:uw|je) betaling"
    r"|betaling (?:is )?(?:ontvangen|voldaan|bevestigd)"
    r"|(?:paid on|pago em|pago no dia|pagado el|bezahlt am|paye le|pagato il|betaald op)"
    r"(?=[^.;\n]{0,14}[0-9])"
    r"|(?:payment|pagamento|pago|paiement) (?:confirmation|receipt)"
    r"|(?:confirmation|receipt|confirmacao|comprovativo|recibo|confirmacion"
    r"|conferma|ricevuta) (?:of|de|do|del|di) (?:your )?(?:pay|pag|paie)[a-z]*"
    r"|zahlungsbestatigung|zahlungseingang bestatigt|confirmation de paiement"
    r"|betalingsbevestiging"
    r")(?![a-z])"
)
# Nothing received, after a receipt's label ("Payment received: none"),
# folded.
_NO_RECEIPT_AFTER_RE: Final = re.compile(
    r"\s*:\s*(?:none|no|nil|not yet|nenhum|ainda nao|ningun[oa]?|todavia no|keine"
    r"|noch nicht|aucun|pas encore|nessun[oa]?|non ancora|geen|nog niet|pending"
    r"|pendente|pendiente|offen|ausstehend|en attente|in attesa|openstaand"
    r"|0+(?:[.,]0+)?(?![0-9]))(?![a-z])"
)
# Still open, in a label's value or after "but", folded: not paid yet, or
# to pay ("Payment: none yet", "…, but customs duties of EUR 3.00 are
# payable", "…, ma i dazi doganali devono essere pagati").
_STILL_OPEN_RE: Final = re.compile(
    r"(?<![a-z])(?:yet|ainda|todavia|aun|noch|encore|ancora|nog|pending|pendentes?"
    r"|pendientes?|offen|ausstehend|en attente|in attesa|in sospeso|openstaand"
    r"|outstanding|(?<!not )due|(?<!not )payable|owed|a pagar|por pagar"
    r"|zu (?:be)?zahlen|a payer|da pagare|te betalen"
    r"|(?:must|have to|has to|need to|needs to|deve|devem|debe|deben|muss|mussen"
    r"|doit|doivent|devono|moet|moeten)(?: [a-z']+){0,4}? (?:be |ser |essere |werden )?"
    r"(?:paid|pag[a-z]*|bezahlt|zahlen|bezahlen|entrichtet|payee?s?|payer|pagat[a-z]*"
    r"|pagare|betaald|betalen|voldaan|voldoen|settled|settle))(?![a-z])"
)
# Words that make a generic charge the thing its complement says: "the
# charges for shipping", "die Kosten für den Versand", folded.
_GENERIC_CHARGES: Final = frozenset(
    {
        "charges",
        "charge",
        "fees",
        "fee",
        "costs",
        "kosten",
        "gebuhren",
        "encargos",
        "oneri",
        "tasse",
        "taxa",
        "taxas",
        "tasa",
        "tasas",
        "balance",
    }
)
# A payment of part of what's due, which leaves the rest to pay, folded.
_PARTIAL_RE: Final = re.compile(
    r"(?<![a-z])(?:partial(?:ly)?|part[- ]payment|parcia(?:l|lmente)|teilzahlung"
    r"|teilweise|anzahlung|teilbetrag|partiel(?:le)?(?:ment)?|acompte"
    r"|parzial(?:e|mente)|acconto|gedeeltelijke?|deelbetaling|aanbetaling"
    r"|instal(?:l)?ments?|prestac(?:ao|oes))(?![a-z])"
)
# What a payment can be for, folded. The duties, taxes and customs charges
# themselves (and a notice's own amount due) ...
_DUTIES_THING = (
    r"(?:customs|import) (?:duties|duty|taxes|tax|charges|fees|costs|vat)"
    r"|duties|duty|taxes|tax|vat|charges|charge|fees|fee|costs|amount due|balance"
    r"|direitos|taxas|taxa|impostos|imposto|iva|encargos|emolumentos"
    r"|aranceles|arancel|impuestos|impuesto|tasas|tasa|derechos"
    r"|gastos de aduana|gastos aduaneros"
    r"|einfuhrabgaben|abgaben|zollgebuhren|zollabgaben|zollkosten|zolle|zoll"
    r"|einfuhrumsatzsteuer|steuern|mehrwertsteuer|mwst|ust|gebuhren|kosten"
    r"|droits|tva|frais de douane|frais de dedouanement|frais d['\u2019]importation"
    r"|dazi|dazio|imposte|diritti|oneri|spese doganali|tasse"
    r"|invoerrechten|heffingen|btw|douanekosten|belastingen|rechten"
    r"|ddp|ioss"
)
# ... or something else: the shipping, the order or its goods, or another
# fee (storage, return, handling, service) ...
_OTHER_THING = (
    r"(?:shipping|delivery|postage|freight|transport|transportation)"
    r"(?: (?:costs?|charges?|fees?))?"
    r"|(?:storage|warehousing|warehouse|return|returns|handling|service"
    r"|administration|administrative|admin|redelivery|re-delivery|insurance"
    r"|packaging|packing|late payment) (?:costs?|charges?|fees?)"
    r"|armazenagem|armazenamento|devolucao|manuseamento|reentrega|servico"
    r"|almacenaje|almacenamiento|devolucion|manipulacion|gestion"
    r"|lagergebuhr(?:en)?|rucksendegebuhr(?:en)?|bearbeitungsgebuhr(?:en)?"
    r"|servicegebuhr(?:en)?|lagerkosten|rucksendekosten"
    r"|stockage|entreposage|retour|manutention|magasinage"
    r"|giacenza|magazzinaggio|reso|deposito|gestione"
    r"|opslag(?:kosten)?|retourkosten|administratiekosten|behandelingskosten"
    r"|orders?|purchases?|goods|items?|products?|subscriptions?"
    r"|portes(?: de envio)?|(?:custos?|despesas|gastos|costes?) de"
    r" (?:envio|transporte|entrega|expedicao)"
    r"|compras?|pedidos?|artigos?|produtos?|mercadorias?"
    r"|productos?|articulos?|mercancias?"
    r"|versand(?:kosten)?|porto(?:kosten)?|lieferkosten|liefergebuhr"
    r"|bestellung(?:en)?|einkauf|kauf|ware|artikel"
    r"|frais (?:de port|d['\u2019]envoi|de livraison|d['\u2019]expedition|de transport)"
    r"|commandes?|achats?|produits?|marchandises?"
    r"|spese di (?:spedizione|consegna|trasporto)|ordin[ei]|acquist[oi]"
    r"|prodott[oi]|merce|articol[oi]"
    r"|verzend(?:kosten|ing)|bezorgkosten|bestelling(?:en)?|aankopen|aankoop"
    r"|producten|product|artikelen|goederen"
)
# ... or the parcel itself ("Your prepaid shipment").
_PARCEL_THING = (
    r"shipments?|parcels?|packages?|consignments?"
    r"|encomendas?|objetos?|envios?|remessas?|paquetes?|bultos?"
    r"|sendung(?:en)?|pakete?|packchen|envois?|colis|paquets?"
    r"|spedizion[ei]|pacch[io]|pacco|plich[io]|plico"
    r"|zendingen|zending|pakketten|pakket|pakje"
)
_THING_RE: Final = re.compile(
    rf"(?<![a-z])(?:(?P<other>{_OTHER_THING})|(?P<duties>{_DUTIES_THING})"
    rf"|(?P<parcel>{_PARCEL_THING}))(?![a-z])"
)
# Between a thing and another that only says whose or which it is ("the
# taxes for your shipment", "a taxa da encomenda"), folded.
_OF_GAP_RE: Final = re.compile(
    r"\s*(?:for|of|on|to|from|with|in|at|per"
    r"|da|do|das|dos|de|del|para|por|com|em|na|no|nas|nos|al"
    r"|fur|von|vom|mit|zu|zur|zum|bei|auf|uber|du|des|pour|avec|sur"
    r"|della|dello|delle|dei|degli|di|con|su|sul|sulla|sui|dal|dalla"
    r"|van|voor|met|op|bij)"
    r"(?:\s+(?:the|a|an|your|our|this|that|these|those|its|my"
    r"|o|os|as|um|uma|seu|sua|seus|suas|este|esta|esse|essa|estes|estas"
    r"|el|la|los|las|un|una|su|sus|tu|tus"
    r"|der|die|das|den|dem|ein|eine|einen|einem|einer|ihr|ihre|ihren|ihrem"
    r"|ihrer|ihres|dieser|diese|diesem|le|les|une|votre|vos|ton|ta|tes|ce|cette"
    r"|ces|il|lo|i|gli|uno|suo|tuo|tua|questo|questa|het|een|uw|je|jouw|deze|dit)"
    r"(?![a-z])|\s*(?:l|dell|dall|all|nell|d)['\u2019])*\s*"
)
# Prepaid, said of the thing after it ("prepaid shipment"), folded.
_PREPAID_RE: Final = re.compile(
    r"(?:pre-?paid|pre paid|pre-?pag[oa]s?|prepagad[oa]s?|vorausbezahlte?[nrs]?"
    r"|prepayee?s?|prepagat[oaie]|vooruitbetaalde?)"
)
# Said to be paid, prepaid or settled, by anyone, folded: of what, the
# words before it say (see paid_for).
_PAID_FORM_RE: Final = re.compile(
    r"(?<![a-z])(?:"
    r"(?:has|have|had) (?:already |now )?been (?:already |fully )?(?:pre-?)?paid"
    r"|(?:was|were) (?:already |fully |previously )?(?:pre-?)?paid"
    r"|already (?:been )?(?:pre-?)?paid"
    r"|(?:pre-?)?paid (?:by (?:the )?(?:sender|shipper|seller|merchant|retailer"
    r"|vendor|store|shop)|in advance|at (?:the )?checkout|upfront|up front"
    r"|at (?:the time of )?purchase|when you ordered|with your order)"
    r"|pre-?paid|pre paid"
    r"|(?:has|have) (?:already )?been settled|(?:was|were) (?:already )?settled"
    r"|already settled"
    r"|(?:covered|taken care of|handled) by (?:the )?(?:sender|shipper|seller"
    r"|merchant|retailer)"
    r"|(?:sender|shipper|seller|merchant|retailer) (?:has )?(?:already )?"
    r"(?:pre-?)?paid"
    r"|:\s*(?:already )?(?:pre-?)?paid"
    r"|(?:foi|foram|esta|estao|ja|ficou|ficaram|encontra-se|encontram-se)"
    r"(?: (?:ja|totalmente|integralmente|previamente))?"
    r" (?:pre-?)?(?:pag|cobrad|liquidad|suportad|efetuad|efectuad)[oa]s?"
    r"|(?:pag|cobrad|suportad|liquidad)[oa]s? (?:pel[oa] (?:remetente|vendedor"
    r"|expedidor|loja|comerciante)|antecipadamente|na compra|no (?:ato|momento)"
    r" da compra)"
    r"|pre-?pag[oa]s?|:\s*(?:ja )?(?:pre-?)?pag[oa]s?"
    r"|(?:fue|fueron|ha sido|han sido|esta|estan|ya)"
    r"(?: (?:ya|totalmente|previamente))? (?:pre)?(?:pagad|abonad|cobrad"
    r"|liquidad|realizad|efectuad)[oa]s?"
    r"|(?:pagad|abonad|cobrad)[oa]s? (?:por (?:el |la )?(?:remitente|vendedor"
    r"|expedidor|comerciante|tienda)|anticipadamente|en la compra)"
    r"|prepagad[oa]s?|:\s*(?:ya )?(?:pre)?pagad[oa]s?"
    r"|(?:wurde|wurden|ist|sind|war|waren)(?: (?:bereits|schon|vollstandig"
    r"|vorab|im voraus))* (?:bezahlt|beglichen|entrichtet|vorausbezahlt|ubernommen)"
    r"|(?:bereits|schon|vorab) (?:bezahlt|beglichen|entrichtet|vorausbezahlt)"
    r"|vorausbezahlte?[nrs]?"
    r"|(?:vom|durch den) (?:absender|versender|verkaufer|handler|shop)"
    r"(?: (?:bereits|schon))? (?:bezahlt|ubernommen|vorausbezahlt|beglichen)"
    r"|:\s*(?:bereits )?(?:bezahlt|vorausbezahlt|beglichen)"
    r"|(?:a|ont|avait|avaient)(?: deja)? ete (?:pre)?(?:paye|regle|acquitte"
    r"|effectue)e?s?"
    r"|deja (?:pre)?(?:paye|regle|acquitte)e?s?"
    r"|(?:paye|regle|acquitte)e?s? par (?:l['\u2019]|le |la )?(?:expediteur|vendeur"
    r"|marchand|commercant)|prepayee?s?"
    r"|pris en charge par (?:l['\u2019]|le |la )?(?:expediteur|vendeur|marchand"
    r"|commercant)|:\s*(?:deja )?(?:pre)?(?:paye|regle|acquitte)e?s?"
    r"|(?:e|sono|era|erano)(?: gia)? stat[oaie] (?:pre)?(?:pagat|saldat|effettuat"
    r"|versat)[oaie]"
    r"|gia (?:pre)?(?:pagat|saldat)[oaie]"
    r"|(?:pagat|saldat)[oaie] (?:dal (?:mittente|venditore)|in anticipo)"
    r"|prepagat[oaie]|a carico del (?:mittente|venditore|fornitore)"
    r"|:\s*(?:gia )?(?:pre)?pagat[oaie]"
    r"|(?:is|zijn|werd|werden|was|waren)(?: (?:al|reeds|vooraf|volledig))*"
    r" (?:betaald|voldaan|vooruitbetaald)"
    r"|(?:al|reeds|vooraf) (?:betaald|voldaan|vooruitbetaald)|vooruitbetaalde?"
    r"|(?:betaald|voldaan) door (?:de )?(?:afzender|verkoper|verzender|webshop)"
    r"|:\s*(?:al )?(?:betaald|voldaan|vooruitbetaald)"
    r")(?![a-z])"
)
# The duties' own word, then "paid" ("IVA pago na compra"), folded.
_DUTIES_THEN_PAID_RE: Final = re.compile(
    rf"(?<![a-z])(?:{_DUTIES_THING})\s+(?:ja\s+)?pag[oa]s?(?![a-z])"
)
_NEGATION_WORDS: Final = frozenset(
    {"not", "nao", "no", "nicht", "non", "niet", "never", "nunca", "nie", "pas", "ne"}
)
_WORD_RE: Final = re.compile(r"[a-z]+")
# "But" and what follows it, folded: "the VAT was paid, but the duties were
# not".
_BUT_RE: Final = re.compile(
    r"(?<![a-z])(?:but|however|while|whereas|mas|porem|contudo|pero|sin embargo"
    r"|aber|jedoch|mais|cependant|ma|tuttavia|maar|echter)(?![a-z])"
)
_NOT_RE: Final = re.compile(
    r"(?<![a-z])(?:not|nao|no|nicht|pas|non|niet|never|nunca|nie|jamais|nooit)(?![a-z])"
)
_CLAUSE_END_RE: Final = re.compile(r"[.!?;](?=\s|\Z)|\n")
# Not paid yet, which asks to pay ("The import duties have not been paid
# yet"), folded.
_UNPAID_RE: Final = re.compile(
    r"(?<![a-z])(?:(?:not|never) (?:yet )?(?:been )?paid|unpaid"
    r"|nao (?:foram|foi|estao|esta|sao|ficaram) (?:ainda )?pag[oa]s?|nao pag[oa]s"
    r"|ainda nao (?:foram |foi )?pag[oa]s?|por pagar"
    r"|no (?:han sido|ha sido|estan|esta|fueron|fue) (?:aun |todavia )?pagad[oa]s?"
    r"|aun no (?:han sido |ha sido )?pagad[oa]s?|sin pagar"
    r"|noch nicht (?:bezahlt|beglichen|entrichtet)|nicht bezahlt|unbezahlt"
    r"|non (?:encore )?payee?s?|impayee?s?|pas (?:encore )?(?:ete )?payee?s?"
    r"|non (?:(?:sono|e) )?(?:ancora )?(?:stat[oaie] )?pagat[oaie]"
    r"|(?:nog )?niet (?:betaald|voldaan)"
    r"|onbetaald)(?![a-z])"
)
# Still owed, said of what comes before it ("die Einfuhrabgaben sind noch
# offen", "de invoerrechten moeten nog worden betaald", "Import VAT of EUR
# 4.60 is still due"), folded: of the duties, it asks (see _duties_owed).
_OWED_FORM_RE: Final = re.compile(
    r"(?<![a-z])(?:"
    r"(?:is|are|remains?) (?:still )?(?:due|outstanding|owed|unpaid|open)"
    r"|(?:esta|estao|continua|continuam|encontra-se|encontram-se|permanece"
    r"|permanecem) (?:ainda )?(?:por pagar|em divida|em aberto|pendentes?)"
    r"|(?:esta|estan|sigue|siguen|queda|quedan) (?:aun |todavia )?(?:pendientes?"
    r"(?: de pago)?|por pagar|sin pagar)"
    r"|(?:ist|sind|bleibt|bleiben) (?:noch |weiterhin )?(?:offen|ausstehend|fallig"
    r"|unbezahlt|zu (?:be)?zahlen)"
    r"|(?:reste|restent|est|sont) (?:encore )?(?:a payer|dus|due|impayee?s?"
    r"|en attente de paiement)"
    r"|(?:resta|restano|e|sono|rimane|rimangono) (?:ancora )?(?:da pagare"
    r"|dovut[oaie]|insolut[oaie]|in sospeso)"
    r"|(?:moet|moeten) (?:nog )?(?:worden |nog worden )?(?:betaald|voldaan)"
    r"|(?:staat|staan) (?:nog )?open|(?:is|zijn) (?:nog )?(?:verschuldigd|openstaand)"
    r")(?![a-z])"
)
# A subject that is none, right before what's said owed, folded: "No customs
# charges (are outstanding)", "Nessun dazio (è dovuto)", "nothing (remains
# outstanding)". English "no" only before the charges: Portuguese "no" is
# "in the". An article starts another subject: "Keine Sorge, die
# Einfuhrabgaben (sind noch offen)".
_NONE_SUBJECT_RE: Final = re.compile(
    r"(?<![a-z])(?:"
    r"no (?:(?:further|additional|other|more|extra|import|customs|outstanding) )*"
    r"(?:duties|duty|taxes|tax|charges|charge|fees|fee|costs|vat|amounts?|payments?)"
    r"|none|nothing|nenhum[a]?|nada|ningun[oa]?|kein(?:e|en|er|es)?|nichts|aucune?"
    r"|rien|nessun[oa]?|niente|nulla|geen|niets"
    r")(?: (?!(?:the|your|os|as|el|la|los|las|der|die|das|den|dem|des|le|les|il|lo"
    r"|gli|de|het|uw|je|ihre|votre|vos)(?![a-z]))[a-z'-]+){0,4}\Z"
)
# A sentence that says nothing is due, folded.
_NONE_DUE_RE: Final = re.compile(
    r"(?<![a-z])(?:"
    r"nothing (?:for you )?to pay|nothing (?:further |more )?(?:is )?(?:due|owed|payable)"
    r"|no (?:further |additional |more |extra )?payments? (?:is |are |will be )?"
    r"(?:required|needed|necessary|due)|no (?:further|additional|more|extra) payments?"
    r"|payment (?:is )?not (?:required|needed|necessary)"
    r"|(?:do not|don't|dont|won't|will not) (?:need|have) to pay"
    r"|(?:won't|will not) be charged"
    r"|no (?:import |customs )?(?:duties|taxes|charges|fees|costs|vat)"
    r"(?: (?:or|and) (?:duties|taxes|charges|fees|vat))? (?:are|is|will be) (?:due|payable|charged)"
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
# A line that labels the payment or the duties, folded: "Payment status:
# paid", "Pagamento do IVA: efetuado pelo vendedor (IOSS)", "Payment
# method: card".
_LABEL_LINE_RE: Final = re.compile(
    r"\A[\W_]*(?P<label>[^:\n]{1,48}?)\s*:\s*(?P<value>[^\n]*)\Z"
)
_PAY_NOUN_RE: Final = re.compile(
    r"(?<![a-z])(?:payments?|pagamentos?|pago|zahlung|bezahlung|zahlungs[a-z]+"
    r"|paiements?|reglement|betaling|betaal[a-z]+|status|estado|stato)(?![a-z])"
)
_METHOD_RE: Final = re.compile(
    r"(?<![a-z])(?:methods?|metodo|forma|meio|medio|modo|mode|moyen|modalita|wijze"
    r"|zahlungsart|zahlungsmethode|zahlungsweise|betaalmethode|betaalwijze|type"
    r"|tipo)(?![a-z])"
)
# A label's value that says nothing is due from you, folded: paid, by the
# sender, not required, not applicable or none.
_NOTHING_DUE_VALUE_RE: Final = re.compile(
    r"\A[\W_]*(?:"
    r"(?:already )?(?:pre-?|fully )?paid|settled|covered|not (?:required|applicable"
    r"|needed|due|payable)|n/a|n\.a\.?|none|nil|exempt|free(?: of charge)?|ddp|ioss"
    r"|(?:paid |covered )?by (?:the )?(?:sender|shipper|seller|merchant)"
    r"|(?:ja )?(?:pre-?)?(?:pag[oa]s?|efetuad[oa]s?|liquidad[oa]s?)"
    r"|nao (?:aplicavel|necessari[oa]|requerid[oa]|exigid[oa]|devid[oa])"
    r"|nenhum[a]?|isent[oa]s?|(?:a cargo|suportad[oa]s?) (?:d|pel)[oa]s? (?:remetente"
    r"|vendedor|expedidor)|pel[oa] (?:remetente|vendedor|expedidor)"
    r"|(?:ya )?(?:pre)?(?:pagad[oa]s?|abonad[oa]s?|realizad[oa]s?)"
    r"|no (?:aplicable|requerid[oa]|necesari[oa]|procede)|ningun[oa]?|exent[oa]s?"
    r"|a cargo del (?:remitente|vendedor|expedidor)|por el (?:remitente|vendedor"
    r"|expedidor)"
    r"|(?:bereits )?(?:bezahlt|beglichen|entrichtet|vorausbezahlt|ubernommen)"
    r"|nicht (?:erforderlich|notwendig|notig|zutreffend|anwendbar|fallig)|keine"
    r"|befreit|entfallt|(?:vom|durch den) (?:absender|versender|verkaufer|handler)"
    r"|(?:deja )?(?:pre)?(?:paye|regle|acquitte)e?s?|pris en charge"
    r"|non (?:applicable|requis|necessaire|due?)|neant|aucune?|exoneree?s?"
    r"|par (?:l['\u2019]|le )(?:expediteur|vendeur)"
    r"|(?:gia )?(?:pre)?(?:pagat|saldat)[oaie]|a carico del (?:mittente|venditore)"
    r"|non (?:applicabile|richiest[oa]|necessari[oa]|dovut[oa])|nessun[oa]?|esente"
    r"|dal (?:mittente|venditore)"
    r"|(?:al )?(?:betaald|voldaan|vooruitbetaald)|door de (?:afzender|verkoper"
    r"|verzender)|niet (?:van toepassing|vereist|nodig|verschuldigd)|geen"
    r"|vrijgesteld"
    r")(?![a-z])"
)
# Paid by you, the recipient, folded: terms of the shipment ("Duties and
# taxes: paid by the receiver", as with DAP), which settle nothing.
_BY_RECIPIENT_RE: Final = re.compile(
    r"\s*(?:by|pelo|pela|por|vom|von|par|dal|dalla|door|a cargo d[eo]l?|a carico d[ei]l?)"
    r"(?: (?:the|o|a|el|la|le|il|de|der|dem|den))? (?:receiver|recipient|consignee"
    r"|addressee|buyer|customer|importer|you|destinatari[oa]|consignatari[oa]"
    r"|comprador|cliente|empfanger|kaufer|kunden?|destinataire|acheteur|client"
    r"|ontvanger|geadresseerde|koper|klant|u)(?![a-z])"
)
# A deadline, or a payment not received, in a label's value, folded: still
# to pay ("Pagamento: efetuado até 18/12", "Payment: none received").
_STILL_DUE_VALUE_RE: Final = re.compile(
    r"(?<![a-z])(?:ate|until|before|hasta|antes|bis|avant|entro|uiterlijk"
    r"|receiv[a-z]*|recebid[oa]|recibid[oa]|erhalten|eingegangen|recue?|ricevut[oa]"
    r"|ontvangen)(?![a-z])"
)
# The sender or the seller pays, not you ("O vendedor paga o IVA"), folded.
# Verb first, a negation may come between: "Die Einfuhrabgaben zahlt nicht
# der Absender".
_SELLER_PAYS_RE: Final = re.compile(
    r"(?<![a-z])(?:sender|shipper|seller|merchant|retailer|vendor|store|shop"
    r"|remetente|expedidor|vendedor|loja|comerciante|remitente|tienda|absender"
    r"|versender|verkaufer|handler|expediteur|vendeur|marchand|commercant"
    r"|mittente|venditore|negozio|afzender|verkoper|verzender|webshop|winkel)"
    r" (?:already )?(?:pays|paid|has paid|paga|pagou|pagara|paie|a paye|paiera"
    r"|zahlt|bezahlt|hat bezahlt|ubernimmt|entrichtet|betaalt|heeft betaald"
    r"|betaalde)(?![a-z])"
    r"|(?<![a-z])(?:(?:los|las|lo|la|os|as|o|a|li|le|les) )?(?:paga|pagan|pagou"
    r"|pagara|abona|abonan|asume|asumen|assume|assumem|zahlt|ubernimmt|paie|paient"
    r"|betaalt) (?:(?:nicht|niet|nooit|nie|no|non|nao|pas|mai|nunca|jamais) )?"
    r"(?:el|la|o|a|der|die|das|le|il|de) (?:sender|shipper|seller|merchant"
    r"|remetente|expedidor|vendedor|loja|comerciante|remitente|tienda|absender"
    r"|versender|verkaufer|handler|expediteur|vendeur|marchand|mittente|venditore"
    r"|afzender|verkoper|verzender|webshop)(?![a-z])"
)
# A negation, after the sender paying too ("zahlt der Absender nicht",
# "betaalt de afzender nooit"), folded.
_SELLER_NOT_RE: Final = re.compile(
    r"(?<![a-z])(?:not|nao|no|nicht|pas|non|niet|never|nunca|nie|jamais|nooit|mai)"
    r"(?![a-z])"
)
# A condition or a limit after the sender paying, folded: "Los aranceles los
# paga el vendedor solo si lo indicó en el pedido", "I dazi li paga il
# venditore solo se previsto dall'ordine", "…, salvo en pedidos de fuera de
# la UE".
_SELLER_IF_WORDS: Final = (
    r"if|unless|only|except|provided"
    r"|apenas|somente|salvo|exceto|caso|desde que|a menos que"
    r"|si|solo|solamente|unicamente|excepto|siempre que"
    r"|wenn|falls|sofern|nur|ausser|es sei denn"
    r"|seulement|uniquement|sauf|a moins|pourvu"
    r"|soltanto|purche|tranne|qualora|a meno che"
    r"|als (?:u|de|het|je|uw)|indien|tenzij|alleen|mits|behalve"
)
_SELLER_IF_RE: Final = re.compile(
    rf"(?<![a-z])(?:{_SELLER_IF_WORDS}|(?<!que )(?<!che )(?<!nao )se)(?![a-z])"
)
# In Spanish, only "si" is "if": "se" is a pronoun ("…, como se indica en su
# pedido", "…, se lo confirmamos").
_SELLER_IF_ES_RE: Final = re.compile(rf"(?<![a-z])(?:{_SELLER_IF_WORDS})(?![a-z])")
# Where what's said of the sender paying ends, folded: "and" for a
# condition ("…, y si tiene dudas, llámenos"), and also its clause's
# punctuation, "but" and "or" for a negation ("Der Absender zahlt die
# Abgaben, nicht Sie", "…und nicht Sie").
_SELLER_AND_RE: Final = re.compile(r"(?<![a-z])(?:and|y|e|und|et|ed)(?![a-z])")
_SELLER_CUT_RE: Final = re.compile(
    r"[,;:]|(?<![a-z])(?:but|or|ou|oder|ma|maar|mas|pero|aber|mais|sondern|sino)"
    r"(?![a-z])"
)
# Another parcel or order than the one held, folded.
_OTHER_PARCEL_RE: Final = re.compile(
    r"(?<![a-z])(?:other|another|outr[oa]s?|otr[oa]s?|ander(?:e|en|er|es)|weitere[nr]?"
    r"|autres?|altr[oaie]|andere?) (?:[a-z]+ )?(?:shipments?|parcels?|packages?"
    r"|orders?|encomendas?|envios?|objetos?|pedidos?|paquetes?|sendung(?:en)?"
    r"|pakete?|bestellung(?:en)?|envois?|colis|commandes?|spedizion[ei]|pacch[io]"
    r"|pacco|ordin[ei]|zendingen|zending|pakket(?:ten)?|bestelling(?:en)?)(?![a-z])"
)
# A tracking number or a reference: S10, UPS, or a long run of digits.
_ID_RE: Final = re.compile(
    r"(?<![A-Za-z0-9])(?:[A-Za-z]{2}[0-9]{9}[A-Za-z]{2}|1Z[0-9A-Za-z]{16}"
    r"|[A-Za-z]{0,4}[0-9]{8,30}[A-Za-z]{0,2})(?![A-Za-z0-9])"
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
    r"|nach (?:der |ihrer |erfolgter |dem )?(?:zahlung|bezahlung|zahlungseingang"
    r"|eingang)"
    r"|zodra|indien|wanneer|nadat|als (?:u|de|het|je|uw)"
    r"|na (?:de |uw |je )?(?:betaling|ontvangst|voldoening)"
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


def _label_spans(folded: str, labels: Iterable[str]) -> list[tuple[int, int]]:
    """Return where each of ``labels`` first is in a folded line, in order."""
    return sorted(
        (match.start(), match.end())
        for label in labels
        if (match := re.search(rf"(?<![a-z]){re.escape(label)}(?![a-z])", folded))
    )


def _label_end(folded: str, labels: Iterable[str]) -> int | None:
    """Return where the first of ``labels`` in a folded line ends, or None.

    Of two that start together, the longer: "balance due", not "balance".
    """
    spans = _label_spans(folded, labels)
    if not spans:
        return None
    first = spans[0][0]
    return max(end for start, end in spans if start == first)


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


def _paid_spans(folded: str) -> list[tuple[int, int]]:
    """Return where the labels of an amount paid are on a line, as labels."""
    return [
        (start, end)
        for start, end in _label_spans(folded, _PAID_LABELS)
        if _AS_LABEL_RE.match(folded, end)
    ]


def _labelled_amount(
    lines: list[str], labels: Iterable[str], *, shaped: bool = False
) -> tuple[str, str] | None:
    """Return the first amount after one of ``labels``.

    On the label's line, before a label of an amount paid that follows it,
    as in a table's row ("Amount due EUR 9.60 Amount paid EUR 0.00"), else
    alone at the start of the next line, as a table's cell under its
    heading. Not what the sender owes, nor, for a label of what's due, an
    amount paid ("Total pago: 6,75 €"). With ``shaped``, only after a label
    followed by a colon or its amount.
    """
    for index, line in enumerate(lines):
        folded = fold(line)
        spans = _label_spans(folded, labels)
        if not spans or (labels is _TOTAL_LABELS and _NOT_DUE_RE.search(folded)):
            continue
        start = spans[0][0]
        end = max(stop for begin, stop in spans if begin == start)
        if shaped and not _AS_LABEL_RE.match(folded, end):
            continue
        stop = len(line)
        if labels is not _PAID_LABELS:
            paid = _paid_spans(folded)
            if any(begin <= start < finish for begin, finish in paid):
                continue
            stop = min((begin for begin, _ in paid if begin >= end), default=stop)
        if labels is _DUE_LABELS and _BY_SENDER_RE.search(folded[end:stop]):
            continue
        if (found := _due_amount(line[end:stop])) is not None:
            return found
        rest = folded[end:stop].strip(" :.-")
        if not rest and stop == len(line) and index + 1 < len(lines):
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

    As a label ("Amount due:", "Balance due:"), not words of a sentence
    ("Er zijn geen kosten te betalen").
    """
    for line in lines:
        folded = fold(line)
        for labels in (_DUE_LABELS, _BALANCE_LABELS):
            end = _label_end(folded, labels)
            if (
                end is not None
                and _AS_LABEL_RE.match(folded, end)
                and not _BY_SENDER_RE.search(folded[end:])
            ):
                return True
    return False


def _owed(
    lines: list[str], paid: Iterable[tuple[str, str]] = ()
) -> tuple[tuple[str, str] | None, str]:
    """Return the amount a notice says is owed, and what names it.

    "due" after a label of what's due, "total" after a label of a total,
    else "alone" for the notice's only amount that isn't the goods' value,
    a weight, a count or one of the amounts ``paid``.
    """
    if (found := _labelled_amount(lines, _DUE_LABELS)) is not None:
        return found, "due"
    if (found := _labelled_amount(lines, _TOTAL_LABELS)) is not None:
        return found, "total"
    amounts = {
        a
        for line in lines
        if not _NOT_DUE_RE.search(fold(line))
        for m in _AMOUNT_RE.finditer(line)
        if (a := _amount(m))
    } - set(paid)
    return (amounts.pop() if len(amounts) == 1 else None), "alone"


def _due(lines: list[str]) -> tuple[tuple[str, str] | None, bool]:
    """Return the amount due and whether a label of what's due names it."""
    amount, named = _owed(lines)
    return amount, named == "due"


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
    link, nor one with spaces or control characters. Hosts match exactly,
    apart from a documented host's apex, which becomes that host
    ("https://fedex.com/…" is "https://www.fedex.com/…").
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
        host = (parts.hostname or "").lower()
        alias = _HOST_ALIASES.get(host)
        if (
            parts.scheme != "https"
            or (alias or host) not in hosts
            or parts.username is not None
            or parts.password is not None
            or parts.port is not None
        ):
            continue
        # The query, a token, says nothing of what the page is for.
        words = fold(f"{link.text} {parts.path}".replace("/", " "))
        if not _OTHER_LINK_RE.search(words) and _PAY_RE.search(words):
            return urlunsplit(parts._replace(netloc=alias)) if alias else url
    return None


_LABELS_LONGEST_FIRST: Final = tuple(
    sorted(
        {*_DUE_LABELS, *_TOTAL_LABELS, *_PAID_LABELS, *_BALANCE_LABELS},
        key=len,
        reverse=True,
    )
)
_LABELS_RE: Final = re.compile(
    r"(?<![a-z])(?:"
    + "|".join(re.escape(label) for label in _LABELS_LONGEST_FIRST)
    + r")(?![a-z])"
)
# How far around a word to look for what it says was paid, in characters.
_REACH = 200
# Where a sentence's clauses part: a comma, a semicolon or a colon, and
# "but" (unfolded text).
_CLAUSE_SPLIT_RE: Final = re.compile(
    r"[,;:]\s+|\s+(?=(?:but|however|mas|porém|porem|contudo|pero|aber|jedoch|mais"
    r"|cependant|ma|tuttavia|maar|echter)\b)",
    re.IGNORECASE,
)


def _thing(match: re.Match[str]) -> str:
    return next(name for name in ("other", "duties", "parcel") if match.group(name))


def paid_for(folded: str, start: int, end: int) -> str | None:
    """Return what a folded sentence says was paid at ``start:end``.

    "duties" for the duties, taxes or customs charges themselves, "other"
    for the shipping, the order or its goods, "parcel" for the parcel
    itself, None when it doesn't say. The thing is the one "prepaid" comes
    before ("prepaid shipment"), else the last one before it in its clause,
    passing over those that only say whose or which it is ("the taxes for
    your shipment"), else the first one after it ("Foram pagos os
    direitos"). Generic charges are what they're for: "the charges for
    shipping" are the shipping.
    """
    low = max(0, start - _REACH)
    begin = max(
        (m.end() for m in _CLAUSE_END_RE.finditer(folded, low, start)), default=low
    )
    begin = max(
        (m.end() for m in _BUT_RE.finditer(folded, begin, start)), default=begin
    )
    stop_match = _CLAUSE_END_RE.search(folded, end, end + _REACH)
    stop = stop_match.start() if stop_match else min(len(folded), end + _REACH)
    if (but := _BUT_RE.search(folded, end, stop)) is not None:
        stop = but.start()
    if _PREPAID_RE.fullmatch(folded, start, end):
        after = _THING_RE.search(folded, end, stop)
        if (
            after is not None
            and len(folded[end : after.start()].split()) <= 2
            and not re.search(r"[^\w\s'\u2019-]", folded[end : after.start()])
        ):
            return _thing(after)
    last: re.Match[str] | None = None
    subject: re.Match[str] | None = None
    complements: list[re.Match[str]] = []
    for match in _THING_RE.finditer(folded, begin, start):
        if last is not None and _OF_GAP_RE.fullmatch(folded, last.end(), match.start()):
            complements.append(match)
        else:
            subject, complements = match, []
        last = match
    if subject is not None:
        if subject.group("duties") in _GENERIC_CHARGES and any(
            _thing(match) == "other" for match in complements
        ):
            return "other"
        return _thing(subject)
    after = _THING_RE.search(folded, end, stop)
    return _thing(after) if after is not None else None


def _negated_before(folded: str, start: int) -> bool:
    words = _WORD_RE.findall(folded, max(0, start - 24), start)[-2:]
    return any(word in _NEGATION_WORDS for word in words) or folded[
        max(0, start - 4) : start
    ].endswith(("n't ", "n't", "n\u2019t "))


def _unpaid_after(folded: str, end: int) -> bool:
    """Return True when a "but" after ``end`` says something is still to pay.

    "The VAT was paid by the seller, but the import duties were not", "…,
    but not the VAT", "…, but customs duties of EUR 3.00 must be paid".
    """
    stop_match = _CLAUSE_END_RE.search(folded, end, end + _REACH)
    stop = stop_match.start() if stop_match else min(len(folded), end + _REACH)
    for but in _BUT_RE.finditer(folded, end, stop):
        rest = folded[but.end() : min(stop, but.end() + _REACH)]
        thing = _THING_RE.search(rest)
        negation = _NOT_RE.search(rest)
        if (
            thing is not None
            and thing.group("duties")
            and negation is not None
            and abs(negation.start() - thing.start()) <= 40
        ):
            return True
        if _STILL_OPEN_RE.search(rest) or _UNPAID_RE.search(rest) or _clause_asks(rest):
            return True
    return False


def duties_paid(folded: str, lang: str | None = None) -> bool:
    """Return True when a folded sentence in ``lang`` says the duties
    themselves were paid (see _duties_paid).
    """
    with _language(lang or _LANGUAGE.get()):
        return _duties_paid(folded)


def _duties_paid(folded: str) -> bool:
    """Return True when a folded sentence says the duties themselves were paid.

    Paid, prepaid or settled, by anyone but you: what was paid is the
    duties, taxes or customs charges, never the shipping, the order or the
    parcel ("Your prepaid shipment", "Os portes foram pagos"); not said
    with a negation, nor of a part ("The VAT was paid by the seller, but
    the duties were not").
    """
    for match in _PAID_FORM_RE.finditer(folded):
        if (
            not _negated_before(folded, match.start())
            and not _BY_RECIPIENT_RE.match(folded, match.end())
            and paid_for(folded, match.start(), match.end()) == "duties"
            and not _unpaid_after(folded, match.end())
        ):
            return True
    return any(
        not _negated_before(folded, match.start())
        and not _BY_RECIPIENT_RE.match(folded, match.end())
        and not re.match(r"\s*(?::|[€£$0-9])", folded[match.end() :])
        and not _unpaid_after(folded, match.end())
        for match in _DUTIES_THEN_PAID_RE.finditer(folded)
    )


def _duties_owed(folded: str) -> bool:
    """Return True when a folded sentence says the duties are still owed.

    "die Einfuhrabgaben sind noch offen", "Import VAT of EUR 4.60 is still
    due": not of the shipping or a fee ("The return fee is still due"), and
    not with a negation.
    """
    return any(
        not _negated_before(folded, match.start())
        and not _none_before(folded, match.start())
        and paid_for(folded, match.start(), match.end()) == "duties"
        for match in _OWED_FORM_RE.finditer(folded)
    )


def _none_before(folded: str, start: int) -> bool:
    """Return True when what's said owed at ``start`` is none: "No customs
    charges are outstanding", "Nessun dazio è dovuto", "nothing remains
    outstanding".
    """
    begin = max((m.end() for m in _CLAUSE_END_RE.finditer(folded, 0, start)), default=0)
    return _NONE_SUBJECT_RE.search(folded[begin:start].rstrip()) is not None


def _about_other(folded: str) -> bool:
    """Return True when a sentence speaks of other things than the duties."""
    things = {_thing(match) for match in _THING_RE.finditer(folded)}
    return "other" in things and "duties" not in things


# A value that says there's none ("none", "not applicable"), folded: of a
# label of what was received or paid, or of IOSS or DDP, nothing came.
_NONE_VALUE_RE: Final = re.compile(
    r"\A[\W_]*(?:none|nil|n/a|n\.a\.?|not (?:applicable|required|needed|due|payable)"
    r"|nenhum[a]?|nao (?:aplicavel|necessari[oa]|requerid[oa]|exigid[oa]|devid[oa])"
    r"|ningun[oa]?|no (?:aplicable|requerid[oa]|necesari[oa]|procede)|keine"
    r"|nicht (?:erforderlich|notwendig|notig|zutreffend|anwendbar|fallig)|entfallt"
    r"|aucune?|neant|non (?:applicable|requis|necessaire|due?)|nessun[oa]?"
    r"|non (?:applicabile|richiest[oa]|necessari[oa]|dovut[oa])|geen"
    r"|niet (?:van toepassing|vereist|nodig|verschuldigd))(?![a-z])"
)
_RECEIVED_WORD_RE: Final = re.compile(
    r"(?<![a-z])(?:paid|pag[oa]s?|pagad[oa]s?|bezahlt|payee?s?|pagat[oaie]|betaald"
    r"|received|recebid[oa]s?|recibid[oa]s?|zahlungseingang|eingang|erhalten"
    r"|eingegangen|recue?s?|ricevut[oaie]|ontvangen)(?![a-z])"
)
_IOSS_DDP_RE: Final = re.compile(r"(?<![a-z])(?:ioss|ddp)(?![a-z])")


def _label_says(folded: str) -> str | None:
    """Return what a line labelling the payment or the duties says.

    "nothing" when its value says outright that nothing is due from you
    ("Payment status: paid", "Duties and taxes: paid by the shipper (DDP)",
    "Pagamento: não aplicável"), "info" for how one pays ("Payment method:
    card"), else None: also for a label of the shipping or the order, a
    value paid by you, in part, by a day, not yet, or with a "but", and
    "none" of what was received or paid, or of IOSS or DDP.
    """
    match = _LABEL_LINE_RE.match(folded.strip())
    if match is None:
        return None
    label, value = match.group("label"), match.group("value")
    things = list(_THING_RE.finditer(label))
    if (
        len(label.split()) > 5
        or any(not thing.group("duties") for thing in things)
        or not (_PAY_NOUN_RE.search(label) or things)
    ):
        return None
    open_ = bool(
        _STILL_DUE_VALUE_RE.search(value)
        or _STILL_OPEN_RE.search(value)
        or _UNPAID_RE.search(value)
        or _PARTIAL_RE.search(value)
        or _BUT_RE.search(value)
    )
    nothing = _NOTHING_DUE_VALUE_RE.match(value)
    if (
        nothing is not None
        and not open_
        and not _BY_RECIPIENT_RE.match(value, nothing.end())
        and not (
            _NONE_VALUE_RE.match(value)
            and (_RECEIVED_WORD_RE.search(label) or _IOSS_DDP_RE.search(label))
        )
    ):
        return "nothing"
    if _METHOD_RE.search(label) and not open_ and not _PAY_RE.search(value):
        return "info"
    return None


def _outright(part: str) -> bool:
    """Return True for a sentence that states something outright.

    Not a question ("Pagamento confirmado?"), and not a condition or a
    promise ("Once payment has been received, we will deliver").
    """
    return not part.rstrip().endswith("?") and not _LATER_RE.search(fold(part))


def _receipt(part: str) -> re.Match[str] | None:
    """Return where a sentence says the customs charges were paid, or None.

    Said outright, and of all of them: not with a negation ("We have not
    received your payment"), nor of a part ("Grazie per il pagamento
    parziale"), nor of the order, the shipping or another parcel, and not a
    receipt's label with nothing after it ("Payment received: none").
    """
    folded = fold(part)
    match = _RECEIPT_RE.search(folded)
    if (
        match is None
        or _negated_before(folded, match.start())
        or _NO_RECEIPT_AFTER_RE.match(folded, match.end())
        or not _outright(part)
        or _PARTIAL_RE.search(folded)
        or _OTHER_PARCEL_RE.search(folded)
        or _about_other(folded)
    ):
        return None
    return match


def _ids(part: str) -> set[str]:
    return {match.group(0).upper() for match in _ID_RE.finditer(part)}


def _held_ids(parts: list[str]) -> set[str]:
    """Return the numbers the notice names outside its receipts and what it
    says nothing is due for: the held parcel's.
    """
    return set().union(
        *(_ids(part) for part in parts if not _receipt(part) and not _nothing(part))
    )


def _of_another(part: str, held: set[str]) -> bool:
    """Return True for a sentence that names a number the rest doesn't, while
    the rest names some: it's about another parcel.
    """
    named = _ids(part)
    return bool(named and held and not named <= held)


def _receipts(parts: list[str], held: set[str]) -> list[tuple[str, str] | None]:
    """Return what each of the held parcel's receipts says was paid.

    None for a receipt that gives no amount. Not one for another parcel
    (see _of_another).
    """
    paid: list[tuple[str, str] | None] = []
    for part in parts:
        if (match := _receipt(part)) is None or _of_another(part, held):
            continue
        paid.append(_first_amount(fold(part)[match.end() :]))
    return paid


def _nothing(part: str) -> bool:
    """Return True when a sentence says nothing is due from you.

    That nothing is due, or that the duties themselves were paid (by the
    sender, as with DDP or IOSS), or a label that says so. Not that
    nothing more is paid to the driver, as a request says, and not of the
    shipping or the order.
    """
    folded = fold(part)
    if not _outright(part) or _AT_DOOR_RE.search(folded):
        return False
    if (says := _label_says(folded)) is not None:
        return says == "nothing"
    if _NONE_DUE_RE.search(folded):
        return not _about_other(folded)
    return _duties_paid(folded)


# The language of the notice being read, while read_customs, asks_to_pay or
# duties_paid reads it, when known: in Spanish, "se" is never "if".
_LANGUAGE: ContextVar[str | None] = ContextVar("parcels_customs_language", default=None)


@contextmanager
def _language(lang: str | None) -> Iterator[None]:
    """Read the notice as written in ``lang``, within the block."""
    token = _LANGUAGE.set(lang)
    try:
        yield
    finally:
        _LANGUAGE.reset(token)


def _condition_before(text: str, begin: int, end: int) -> bool:
    """Return True when a condition comes in ``text[begin:end]`` (see _LATER_RE).

    Not a Spanish "se", which is a pronoun there ("Como se lo indicamos, …").
    """
    spanish = _LANGUAGE.get() == "es"
    return any(
        not (spanish and found.group(0).startswith("se "))
        for found in _LATER_RE.finditer(text, begin, end)
    )


def _seller_pays_plainly(text: str, match: re.Match[str]) -> bool:
    """Return True when the sender paying at ``match`` is said plainly.

    Not negated, before it, in it or after it in its clause ("Los aranceles
    no los paga el vendedor", "Die Einfuhrabgaben zahlt nicht der Absender",
    "De invoerrechten betaalt de afzender niet"), not under a condition or
    a limit before or after it ("Si no los paga el vendedor, …", "…solo si
    lo indicó en el pedido") and not asked ("¿Los aranceles los paga el
    vendedor?"). In Spanish, "se" is no condition: only "si" is "if".
    """
    begin = max(
        (m.end() for m in _CLAUSE_END_RE.finditer(text, 0, match.start())), default=0
    )
    end = _CLAUSE_END_RE.search(text, match.end())
    stop = end.start() if end is not None else len(text)
    if (and_ := _SELLER_AND_RE.search(text, match.end(), stop)) is not None:
        stop = and_.start()
    cut = _SELLER_CUT_RE.search(text, match.end(), stop)
    condition = _SELLER_IF_ES_RE if _LANGUAGE.get() == "es" else _SELLER_IF_RE
    return not (
        _negated_before(text, match.start())
        or _SELLER_NOT_RE.search(match.group(0))
        or _SELLER_NOT_RE.search(text, match.end(), cut.start() if cut else stop)
        or _condition_before(text, begin, match.start())
        or condition.search(text, match.end(), stop)
        or (end is not None and end.group(0) == "?")
        or "\u00bf" in text[begin : match.start()]
    )


def _seller_may_not_pay(folded: str) -> bool:
    """Return True when a folded sentence says the sender may not pay.

    The sender paying, said negated, under a condition or asked (see
    ``_seller_pays_plainly``): it asks, whatever its verb ("zahlt", "betaalt").
    """
    text = _LABELS_RE.sub(" ", folded)
    return any(
        not _seller_pays_plainly(text, match)
        for match in _SELLER_PAYS_RE.finditer(text)
    )


def _without_labels(folded: str) -> str:
    """Return a folded text without its labels of amounts, nor the sender paying.

    Only the sender paying said plainly goes (see ``_seller_pays_plainly``).
    """
    text = _LABELS_RE.sub(" ", folded)
    return _SELLER_PAYS_RE.sub(
        lambda match: " " if _seller_pays_plainly(text, match) else match.group(0),
        text,
    )


def _clause_asks(clause: str) -> bool:
    """Return True when a clause asks to pay, or says the duties are still
    owed, and isn't a receipt or nothing due ("No duties or taxes are due").
    """
    folded = fold(clause)
    return (
        bool(_PAY_RE.search(_without_labels(folded)) or _duties_owed(folded))
        and not _receipt(clause)
        and not _nothing(clause)
    )


def _asks(part: str) -> bool:
    """Return True when a sentence asks to pay customs, or may.

    One of its clauses asks: a receipt or nothing due in one doesn't keep
    another from asking ("…, but customs duties of EUR 3.00 must be paid",
    "…, please pay the import VAT"). Duties not paid yet ask too, and so
    does the sender paying said negated, under a condition or asked ("Die
    Einfuhrabgaben zahlt der Absender nicht", "…solo si lo indicó en el
    pedido", "¿Los aranceles los paga el vendedor?"). A label of what's due
    with its amount isn't a request of its own, nor is a label of how one
    pays, the sender paying said plainly, cash on delivery, or duties that
    may apply ("We will contact you if duties are due"). In doubt, it asks.
    """
    folded = fold(part)
    if _label_says(folded) is not None:
        return False
    plain = _without_labels(folded)
    if _COD_RE.search(plain) or (
        _MAY_APPLY_RE.search(plain) and not _DIGIT_RE.search(plain)
    ):
        return False
    if (
        _UNPAID_RE.search(folded)
        or _unpaid_after(folded, 0)
        or _seller_may_not_pay(folded)
    ):
        return True
    if not _PAY_RE.search(plain) and not _duties_owed(folded):
        return False
    return any(_clause_asks(clause) for clause in _CLAUSE_SPLIT_RE.split(part))


def asks_to_pay(text: str, lang: str | None = None) -> bool:
    """Return True when a sentence in ``lang`` asks to pay customs, or may
    (see _asks).
    """
    with _language(lang or _LANGUAGE.get()):
        return _asks(text)


def _covered(
    paid: list[tuple[str, str] | None],
    owed: tuple[str, str] | None,
    named: str,
    unread: bool,
) -> bool:
    """Return True when what was paid covers what's owed.

    Nothing left is covered. A receipt without an amount repeats what was
    due, unless a label of what's due has no readable amount (``unread``).
    An amount paid must be more than nothing; the amount a label says is
    due, as what's due after a payment is what's left ("We received your
    payment of EUR 5.00. Amount due: EUR 4.60"), as must the notice's only
    other amount; and at least a total.
    """
    if owed is not None and float(owed[0]) <= 0:
        return True
    values = [float(amount[0]) for amount in paid if amount is not None]
    if not values:
        return owed is not None or not unread
    if max(values) <= 0:
        return False
    if owed is None:
        return not unread
    if named == "total":
        return max(values) >= float(owed[0])
    return float(owed[0]) in values


def _request(
    amount: tuple[str, str] | None,
    text: str,
    links: Iterable[Link],
    reference: datetime,
    tz: tzinfo,
    lang: str | None,
    carrier: str,
) -> CustomsDue:
    return CustomsDue(
        payment=True,
        amount=amount[0] if amount else None,
        currency=amount[1] if amount else None,
        pay_by=find_pay_by(text, reference, tz, lang),
        url=payment_link(links, carrier),
    )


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

    What's left after a label of the balance is what's due. A receipt of
    these charges said outright, or an amount paid, settles the hold when
    it covers what's due and no sentence still asks for payment; a partial
    payment asks for what's left. Else an amount after a label of what's
    due asks for payment, unless it's nothing; a request, or such a label
    without a readable amount, asks; a notice that says outright that
    nothing is due from you asks for nothing; and an amount alone asks. In
    doubt, it asks: a false request only sends you to the carrier's site,
    while a false receipt can lose the parcel. The amount, the last day to
    pay and the payment link are kept only when it asks for payment.
    """
    if carrier not in CUSTOMS_CARRIERS:
        return None
    with _language(lang):
        return _read_customs(text, subject, links, reference, tz, lang, carrier)


def _read_customs(
    text: str,
    subject: str,
    links: Iterable[Link],
    reference: datetime,
    tz: tzinfo,
    lang: str | None,
    carrier: str,
) -> CustomsDue:
    whole = f"{subject}\n{text}"
    lines = [line for line in whole.splitlines() if line.strip()]
    parts = [part for part in _SENTENCE_RE.split(whole) if part.strip()]
    asks = any(_asks(part) for part in parts)
    held = _held_ids(parts)
    paid = _receipts(parts, held)
    if (label := _labelled_amount(lines, _PAID_LABELS, shaped=True)) is not None:
        paid.append(label)
    request = (text, links, reference, tz, lang, carrier)
    balance = _labelled_amount(lines, _BALANCE_LABELS, shaped=True)
    if balance is not None:
        if float(balance[0]) <= 0:
            return CustomsDue(settled=True, nothing_due=not paid)
        return _request(balance, *request)
    owed, named = _owed(lines, [amount for amount in paid if amount is not None])
    if paid and not asks:
        if _covered(paid, owed, named, owed is None and _due_label(lines)):
            return CustomsDue(settled=True)
        return _request(owed if named == "due" else None, *request)
    if named == "due" and owed is not None:
        if float(owed[0]) <= 0:
            return CustomsDue(settled=True, nothing_due=not paid)
        return _request(owed, *request)
    if asks or _due_label(lines):
        return _request(owed, *request)
    if any(_nothing(part) and not _of_another(part, held) for part in parts):
        return CustomsDue(settled=True, nothing_due=True)
    if owed is not None and float(owed[0]) > 0:
        return _request(owed, *request)
    return CustomsDue()
