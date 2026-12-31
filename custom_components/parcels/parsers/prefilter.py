"""Cheap check on headers before an e-mail body is downloaded.

The mail coordinator calls ``is_candidate`` with the sender, the subject
and the provider's short preview (Graph ``bodyPreview``, Gmail
``snippet``). Known senders (``senders.KNOWN_SENDERS``) always pass. Other
e-mails pass when their subject or preview has shipping or order words in
one of the seven supported languages:

* ``STRONG_KEYWORDS`` (status phrases such as "out for delivery",
  "foi entregue", "zugestellt", tracking and order-number labels, and
  delivery or pickup code labels such as "código de entrega" or
  "Zustellcode") always pass; a one-time password without a delivery word
  is a login or bank code and doesn't count;
* ``WEAK_KEYWORDS`` (generic words such as "parcel", "your order",
  "envio", "Lieferung" or a carrier name) pass unless the text also has
  advertising markers (``MARKETING_WORDS``, or a "%" sign).

Advertising phrases such as "free shipping" or "order now"
(``MARKETING_PHRASES``) are removed first, so they never count, and when
the subject has one, weak keywords don't count either. Keywords
are folded (lowercase, no accents), matched as whole words, and may hold
small regular expressions; a space matches any whitespace and an
apostrophe matches ' or its typographic form.

``has_shipping_words`` applies the strong keywords to a downloaded body,
for the parser dispatcher's safety net. There an order-number label alone
("Order number", "Número de encomenda") doesn't count: invoices and
account e-mails name the order too. Nor does a link to follow the order in
the shop's account pages ("Acompanhe a sua encomenda na área de cliente").

``known_sender_subject`` checks the subject of a known sender's e-mail
that its parser couldn't read. There carrier names don't count, and
neither do subjects about something else (``not_shipping_topic``):
requests for feedback and surveys (``FEEDBACK_TOPICS``), invoices
(``INVOICE_TOPICS``), service notices such as opening hours, fraud
warnings and terms (``NOTICE_TOPICS``), and the sender's app or offers to
send parcels (``PROMOTION_TOPICS``), even when they name an order. A
status in the same subject wins: a strong keyword, a kind the parsers'
own wording finds there (``generic.detect_kind``), as in "Entrega
concluída: avalie a entrega", or a parcel collected, delivered or
waiting that their wording may not read (``SUBJECT_STATUSES``: "Encomenda
levantada", "Zustellung abgeschlossen"). The parsers' wording also
counts like a weak keyword. A product's name in quotes ('Ordered:
"Customer Feedback Board"') is neither a topic nor a status.

The parser dispatcher gates what a parser read with ``feedback_topic``
(a request for feedback or a rating, "How likely are you to recommend
us?" too), ``sent_receipt`` (a carrier's receipt for a parcel handed in,
``SENT_RECEIPT_TOPICS``), ``message_topic`` (a marketplace's notice of a
seller's message, or a prompt to complain, ``MESSAGE_TOPICS``; anyone
but a carrier) and ``invoice_topic``: those e-mails name a parcel and its
last status, but may bring no news about it. In each, a status in the
same subject wins; a receipt's subject with a status ("Recibo do seu
envio: em trânsito", ``receipt_topic``) still names a parcel the user
sends, so its reading waits in Needs review. ``survey_request`` finds a
survey by its body when the subject has neither a status nor a request
for feedback ("A sua entrega de 4 de novembro"): an invitation to answer
questions or a survey, a rating scale, a question whether you'd
recommend the sender or a request for feedback that says how long it
takes (``SURVEY_ACTIONS``), not a bare request for a rating, which
delivery e-mails may have in their footers. ``survey_sentence`` tells a
body's sentences that ask for feedback or to answer a survey, so the dates in
them count as the survey's, not the parcel's. A survey's opening
question counts as its topic only at the subject's end ("Tem um minuto?",
not "Tem um minuto? Levante a sua encomenda"). A message from whoever
brings the parcel ("Nova mensagem do seu estafeta") isn't a seller's.
An invoice can still bring news ("Your package is out for delivery today"):
``has_news_words`` is ``has_shipping_words`` without the words any
invoice has, such as tracking-number labels, links to follow the parcel,
thanks for the order and refunds.
"""

from __future__ import annotations

from collections.abc import Iterable
import re

from .generic import detect_kind
from .lang import fold, fold_aligned
from .senders import lookup, organizational_domain, sender_address

# Only this much of subject + preview is looked at.
MAX_CHARS = 2000
# And this much of a body, by has_shipping_words.
BODY_CHARS = 20_000

MARKETING_PHRASES: dict[str, tuple[str, ...]] = {
    "en": (
        r"free (?:standard |express |next[- ]day |uk |eu )?(?:shipping|delivery|returns?)",
        r"ships free",
        r"shipping (?:is )?(?:free|included)",
        r"(?:fast|express|next[- ]day|same[- ]day) (?:shipping|delivery)",
        r"order now",
        r"pre[- ]?orders?",
        r"order by",
        r"(?:shop|buy) now",
        r"delivered (?:to|straight to) your (?:door|inbox)",
        r"get it delivered",
    ),
    "pt": (
        r"(?:portes|envios?|entregas?|devolucoes) (?:gratis|gratuit[oa]s?|gratuit[oa])",
        r"encomende (?:ja|agora|hoje)",
        r"compre (?:ja|agora)",
        r"pre[- ]?venda",
        r"pre[- ]?reserva",
    ),
    "es": (
        r"(?:envios?|entregas?|devoluci(?:on|ones)) (?:gratis|gratuit[oa]s?)",
        r"pide(?:lo)? (?:ya|ahora)",
        r"compra (?:ya|ahora)",
        r"reserva ya",
        r"pre[- ]?venta",
    ),
    "de": (
        r"(?:kostenlose[rn]?|gratis) (?:versand|lieferung|ruecksendung|rucksendung|retoure)",
        r"(?:versand|lieferung) (?:gratis|kostenlos)",
        r"versandkostenfrei",
        r"jetzt (?:bestellen|kaufen|vorbestellen|shoppen)",
        r"vorbestell\w*",
    ),
    "fr": (
        r"livraison (?:gratuite|offerte)",
        r"frais de port (?:offerts|gratuits)",
        r"retours? (?:gratuits?|offerts?)",
        r"commandez (?:maintenant|des maintenant|vite|aujourd'hui)",
        r"achetez (?:maintenant|vite)",
        r"pre[- ]?commande\w*",
    ),
    "it": (
        r"(?:spedizion[ei]|consegna|resi) (?:gratuit[aei]|gratis)",
        r"(?:ordina|acquista) (?:ora|subito|adesso)",
        r"preordin\w*",
    ),
    "nl": (
        r"gratis (?:verzending|verzonden|bezorging|levering|retour\w*)",
        r"(?:bestel|koop) (?:nu|vandaag|snel)",
        r"voorbestel\w*",
        r"pre[- ]?order",
    ),
}

MARKETING_WORDS: dict[str, tuple[str, ...]] = {
    "en": (
        r"sales?",
        r"deals?",
        r"discounts?",
        r"promo\w*",
        r"offers?",
        r"coupons?",
        r"vouchers?",
        "black friday",
        "cyber monday",
        "newsletter",
        "new arrivals",
        "new in",
        "save",
        "last chance",
        "limited time",
        "exclusive",
        r"(?:un)?subscribe",
        "webinar",
        r"best ?sellers",
        "clearance",
    ),
    "pt": (
        r"promoc(?:ao|oes)",
        r"descontos?",
        r"ofertas?",
        "saldos",
        "campanha",
        "novidades",
        "cupao",
        "cupom",
        "poupe",
        "aproveite",
        "imperdivel",
        r"exclusiv[oa]s?",
    ),
    "es": (
        r"ofertas?",
        r"descuentos?",
        "rebajas",
        r"promoci(?:on|ones)",
        "novedades",
        "cupon",
        "ahorra",
        "aprovecha",
        r"chollos?",
        "liquidacion",
        r"suscribete",
    ),
    "de": (
        r"angebote?",
        r"rabatte?",
        "gutschein",
        r"aktion(?:en)?",
        "sparen",
        "spare",
        "neuheiten",
        r"schnappchen",
        r"exklusiv\w*",
        "abmelden",
        "reduziert",
    ),
    "fr": (
        "soldes",
        r"remises?",
        r"offres?",
        r"reductions?",
        r"bons? plans?",
        "nouveautes",
        "economisez",
        "code promo",
        r"ventes? privees?",
        r"exclusi(?:f|ve|fs|ves)",
        "desabonner",
    ),
    "it": (
        r"scont[oi]",
        "saldi",
        r"offert[ae]",
        r"promozion[ei]",
        "novita",
        "risparmia",
        "codice sconto",
        r"esclusiv[oaei]",
        "imperdibile",
    ),
    "nl": (
        r"kortingen?",
        r"aanbieding(?:en)?",
        "uitverkoop",
        r"acties?",
        "nieuw binnen",
        "bespaar",
        r"exclusie[fv]e?",
        "uitschrijven",
        "nieuwsbrief",
    ),
}

STRONG_KEYWORDS: dict[str, tuple[str, ...]] = {
    "en": (
        r"order (?:confirmation|confirmed|received|number|no|nr)",
        r"thanks? (?:you )?for your (?:order|purchase)",
        r"received your order",
        r"(?:has|have|has been|have been|was|were) (?:shipped|dispatched)",
        r"(?:shipped|dispatched|delivered):",
        r"(?:shipping|shipment|dispatch) (?:confirmation|notification|update)",
        r"delivery (?:notification|update)",
        r"(?:order|parcel|package|shipment|delivery|purchase|items?) (?:is|are) on (?:its|the|their) way",
        "in transit",
        "out for delivery",
        r"(?:has|have) been delivered",
        r"(?:was|were) delivered",
        r"(?:package|parcel|order|shipment) delivered",
        r"(?:parcel|package|order|delivery|shipment) (?:is here|has arrived)",
        r"(?:attempted|missed|failed) delivery",
        r"delivery (?:attempt|was attempted)",
        r"we missed you",
        r"(?:unable to|could not|couldn't) deliver",
        r"could not be delivered",
        r"ready (?:for|to) (?:pick[- ]?up|collection|collect|be collected)",
        r"(?:available|awaiting) (?:for )?(?:pick[- ]?up|collection)",
        r"tracking (?:number|code|id|information|info|details|update|link)",
        r"track (?:your|my) (?:order|parcel|package|shipment|delivery)",
        r"track (?:order|parcel|package|shipment)",
        r"(?:delivery|shipment|order|package|parcel) (?:is )?delayed",
        "delayed delivery",
        "customs clearance",
        "held at customs",
        r"customs (?:charges|fees?|duty|duties)",
        r"import (?:duties|taxes)",
        r"returns? (?:label|request|confirmation|(?:has been |was )?(?:received|processed|accepted|approved))",
        r"refund (?:issued|processed|confirmation)",
        "your refund",
        r"order (?:has been )?(?:cancell?ed)",
        r"estimated (?:delivery|arrival)",
        "expected delivery",
        r"(?:arriving|arrives) (?:today|tomorrow)",
        "will be delivered",
        r"(?:scheduled|delivery) (?:delivery|window|scheduled)",
        r"(?:pick[- ]?up|collection) (?:code|pin)",
        r"delivery (?:code|pin|passcode|otp)",
        "proof of delivery",
    ),
    "pt": (
        r"confirmacao (?:de|da|do) (?:encomenda|pedido)",
        r"(?:encomenda|pedido) (?:confirmad[oa]|recebid[oa])",
        r"recebemos (?:a sua|a tua|o seu|o teu) (?:encomenda|pedido)",
        r"obrigad[oa] (?:pela|pelo) (?:sua|tua|seu|teu) (?:encomenda|compra|pedido)",
        r"numero (?:de|da|do) (?:encomenda|pedido)",
        r"n\.? ?[o\u00b0]\.? ?(?:de |da |do )?(?:encomenda|pedido)",
        r"(?:foi|foram) (?:enviad[oa]s?|expedid[oa]s?|entregues?)",
        r"(?:encomenda|pedido|objeto|objecto) (?:enviad[oa]|expedid[oa]|entregue)",
        r"(?:encomenda|pedido|objeto|envio|remessa) (?:esta|segue|vai) a caminho",
        r"em (?:transito|distribuicao|entrega)",
        r"saiu para (?:entrega|distribuicao)",
        r"sera entregue",
        r"entrega prevista",
        r"entregue com sucesso",
        r"entregamos (?:o|a|os|as) (?:seu|sua|teu|tua|seus|suas) (?:objeto|objecto|encomenda|pedido|envio|volume)s?",
        r"(?:encomenda|objeto|objecto|pedido|envio) chegou",
        r"tentativa de entrega",
        r"nao (?:foi possivel|conseguimos) entregar",
        r"entrega (?:falhada|sem sucesso)",
        r"(?:pront[oa]|disponivel) (?:para|a) (?:levantamento|levantar|recolha)",
        r"aguarda (?:levantamento|recolha)",
        r"(?:numero|codigo) (?:de|do) (?:seguimento|rastreio|objeto|objecto)",
        r"(?:acompanhe|siga|seguir|rastrear|rastreie) (?:a sua |a tua |o seu |o teu )?(?:encomenda|pedido|envio|objeto)",
        r"(?:entrega|encomenda) atrasada",
        r"atraso na entrega",
        "desalfandegamento",
        r"alfandega",
        "direitos aduaneiros",
        r"(?:etiqueta|pedido) de devolucao",
        r"devolucao recebida",
        r"reembolso (?:emitido|processado|efetuado)",
        r"o (?:seu|teu) reembolso",
        r"(?:encomenda|pedido) cancelad[oa]",
        r"cacifos?",
        r"ponto (?:de recolha|pickup|payshop)",
        r"codigo de (?:levantamento|recolha|retirada)",
        r"(?:codigo|pin|senha) (?:de|da|para|para a) entrega",
        r"codigo de confirmacao (?:de|da) entrega",
    ),
    "es": (
        r"confirmacion (?:de|del|de tu|de su) pedido",
        r"pedido (?:confirmado|recibido)",
        r"hemos recibido (?:tu|su) pedido",
        r"gracias por (?:tu|su) (?:pedido|compra)",
        r"numero (?:de|del) pedido",
        r"n\.? ?[o\u00b0]\.? ?(?:de )?pedido",
        r"(?:ha|han) sido (?:enviad[oa]s?|entregad[oa]s?)",
        r"fue (?:enviad[oa]|entregad[oa])",
        r"(?:pedido|paquete|envio) (?:enviado|entregado)",
        r"(?:pedido|paquete|envio) (?:ya )?(?:esta|va) en camino",
        r"en (?:transito|reparto)",
        r"(?:sale|saldra|ha salido) (?:a|para) reparto",
        r"entregado con exito",
        r"(?:paquete|pedido|envio) (?:ha llegado|llego)",
        r"intento de entrega",
        r"entrega fallida",
        r"no (?:hemos podido|se ha podido|pudimos) entregar",
        r"(?:list[oa]|disponible) para (?:recoger|su recogida|recogida)",
        r"(?:pendiente|esperando) de? recogida",
        r"(?:numero|codigo) de seguimiento",
        r"(?:sigue|rastrea|seguimiento de) (?:tu |su |el |del )?(?:pedido|envio|paquete)",
        r"(?:entrega|pedido|envio) retrasad[oa]",
        r"retraso en (?:la entrega|tu pedido|el envio)",
        r"aduanas?",
        r"(?:etiqueta|solicitud) de devolucion",
        r"devolucion recibida",
        r"reembolso (?:emitido|procesado|realizado)",
        r"(?:tu|su) reembolso",
        r"pedido (?:cancelado|anulado)",
        r"punto (?:de recogida|pack)",
        r"taquillas?",
        r"codigo de (?:recogida|retirada|recoleccion)",
        r"(?:codigo|pin|clave) de entrega",
        r"codigo de confirmacion de entrega",
        r"entrega (?:prevista|estimada)",
    ),
    "de": (
        r"(?:bestell|auftrags|versand)bestatigung",
        "versandbenachrichtigung",
        r"bestellung (?:bestatigt|eingegangen|erhalten|versandt|verschickt|storniert)",
        r"(?:vielen )?dank fur (?:ihre|deine) bestellung",
        r"(?:bestell|auftrags|sendungs|paket|tracking)nummer",
        "bestellnr",
        r"(?:wurde|wurden) (?:versandt|versendet|verschickt|zugestellt|geliefert|storniert)",
        r"(?:sendung|paket|bestellung|lieferung) (?:ist|sind) (?:jetzt )?(?:unterwegs|auf dem weg)",
        r"in zustellung",
        r"(?:wird|werden) (?:heute )?zugestellt",
        r"zustellung (?:heute|verzogert)",
        "zugestellt",
        r"(?:paket|sendung|bestellung) ist (?:da|angekommen)",
        r"zustellversuch",
        r"nicht (?:zugestellt|angetroffen)",
        "benachrichtigungskarte",
        "abholbereit",
        r"(?:zur|bereit zur) abholung",
        r"abholung bereit",
        r"(?:zustell|liefer|abhol)(?:-| ?)(?:code|pin)",
        "packstation",
        "sendungsverfolgung",
        r"(?:sendung|paket) verfolgen",
        r"verfolgen sie ihre sendung",
        r"verfolge (?:dein|deine) (?:paket|sendung|bestellung)",
        r"(?:verzogert|verspatet|verspatung)",
        r"zoll(?:abfertigung|gebuhr\w*)",
        "einfuhrabgaben",
        "einfuhrumsatzsteuer",
        r"(?:zoll|import)(?:abgaben|gebuhren)",
        r"(?:beim|im|vom|durch den) zoll",
        r"(?:rucksende|retouren)(?:etikett|schein)",
        r"(?:rucksendung|retoure) (?:eingegangen|erhalten)",
        r"(?:ruck)?erstattung",
        r"stornierung\w*",
        r"voraussichtliche (?:zustellung|lieferung)",
    ),
    "fr": (
        r"confirmation de (?:votre |la )?commande",
        r"commande (?:confirmee|recue|expediee|livree|annulee)",
        r"merci (?:pour|de) votre (?:commande|achat)",
        r"nous avons bien recu votre commande",
        r"numero de commande",
        r"n\.? ?[o\u00b0]\.? ?(?:de )?commande",
        r"(?:a|ont) ete (?:expedie|livre)e?s?",
        r"colis (?:expedie|livre|retarde)",
        r"(?:colis|commande) est arrivee?",
        r"(?:est|sont) en route",
        r"en cours (?:d'acheminement|de livraison)",
        "en livraison",
        r"sera livree?",
        r"livraison (?:prevue|estimee|echouee|retardee)",
        r"livrees?",
        r"tentative de livraison",
        "avis de passage",
        r"n'a pas pu etre livree?",
        r"nous n'avons pas pu (?:vous )?livrer",
        r"disponible (?:en (?:point )?relais|au retrait|en consigne)",
        r"pret a etre retire",
        r"en attente de retrait",
        r"code (?:de )?(?:retrait|livraison)",
        r"code de confirmation de livraison",
        r"numero de suivi",
        r"suivi de (?:colis|commande|livraison)",
        r"suivre (?:mon|votre|le) (?:colis|commande)",
        r"retard de livraison",
        "dedouanement",
        r"(?:frais|droits) de douane",
        r"(?:etiquette|demande) de retour",
        r"retour recu",
        r"remboursement effectue",
        "votre remboursement",
        r"annulation de (?:votre )?commande",
    ),
    "it": (
        r"conferma (?:d'|dell')?ordine",
        r"ordine (?:confermato|ricevuto|spedito|consegnato|annullato)",
        r"abbiamo ricevuto il tuo ordine",
        r"grazie per (?:il tuo |l')(?:ordine|acquisto)",
        r"numero (?:d'|dell')?ordine",
        r"n\. ordine",
        r"(?:e|sono) (?:stat[oaie] )?(?:spedit[oaie]|consegnat[oaie])",
        r"pacco (?:spedito|consegnato)",
        r"(?:pacco|ordine|spedizione) e arrivat[oa]",
        r"(?:conferma di )?spedizione confermata",
        "conferma di spedizione",
        "in viaggio",
        "in transito",
        r"in consegna",
        r"sara consegnat[oa]",
        r"consegna (?:prevista|stimata|ritardata|non riuscita)",
        r"consegnat[oa]",
        "tentativo di consegna",
        "mancata consegna",
        r"non e stato possibile consegnare",
        r"(?:pronto|disponibile) per (?:il ritiro|essere ritirato)",
        r"in attesa di ritiro",
        r"(?:codice|punto) di ritiro",
        r"(?:codice|pin) (?:di )?consegna",
        "fermopoint",
        r"(?:codice|numero) di (?:tracciamento|spedizione|tracking)",
        r"(?:traccia|segui) (?:il tuo ordine|la (?:tua )?spedizione|il tuo pacco)",
        "in ritardo",
        r"ritardo nella consegna",
        "sdoganamento",
        "dogana",
        r"dazi doganali",
        r"(?:etichetta|richiesta) di reso",
        "reso ricevuto",
        "rimborso emesso",
        r"il tuo rimborso",
        r"annullamento (?:dell')?ordine",
    ),
    "nl": (
        r"(?:order|bestel)bevestiging",
        r"bestelling (?:bevestigd|ontvangen|verzonden|bezorgd|geannuleerd)",
        r"bedankt voor (?:je|uw) (?:bestelling|aankoop)",
        r"(?:bestel|order|zending)nummer",
        r"(?:is|zijn|wordt|worden) (?:verzonden|bezorgd|afgeleverd)",
        r"(?:pakket|pakketje|bestelling|zending) (?:is|zijn) (?:nu )?onderweg",
        r"(?:wordt )?vandaag bezorgd",
        r"bezorger is onderweg",
        r"verwachte (?:bezorging|levering)",
        r"bezorg(?:moment|venster|poging)",
        r"pakket (?:verzonden|bezorgd)",
        r"(?:pakket|pakketje|bestelling|zending) is (?:er|aangekomen)(?! nog niet)",
        r"succesvol bezorgd",
        "niet thuis",
        r"kon niet (?:worden )?bezorgd",
        "niet bezorgd",
        "klaar om op te halen",
        "ligt klaar",
        r"kan (?:worden )?opgehaald",
        "af te halen",
        r"(?:ophaal|afhaal|bezorg) ?(?:pin)?code",
        r"track\s*(?:&|en)\s*trace",
        r"volg (?:je|uw) (?:pakket|bestelling|zending)",
        r"tracking(?:nummer|code)",
        r"vertraa?g\w*",
        "douane",
        "inklaring",
        "invoerrechten",
        "retourlabel",
        r"(?:retourzending|retour) ontvangen",
        r"terugbetaling",
        r"annulering",
        r"(?:pakket|afhaal|ophaal)punt",
        r"pakket(?:automaat|kluis)",
    ),
}

WEAK_KEYWORDS: dict[str, tuple[str, ...]] = {
    "en": (
        r"(?:your|my) (?:order|purchase|parcel|package|shipment|delivery|items?|returns?)",
        r"parcels?",
        r"shipments?",
        "shipped",
        "dispatched",
        "delivered",
        r"tracking",
        "courier",
        "customs",
        r"refund(?:ed)?",
        r"(?:pick[- ]?up|collection) (?:point|date)",
        r"(?:parcel )?lockers?",
        r"arriv(?:ing|es)",
        "delayed",
    ),
    "pt": (
        r"(?:a sua|a tua) encomenda",
        r"(?:o seu|o teu) pedido",
        r"encomendas?",
        r"obje(?:c)?to",
        r"remessas?",
        "envio",
        r"enviad[oa]s?",
        r"expedid[oa]s?",
        "entrega",
        r"entregues?",
        "levantamento",
        "seguimento",
        "rastreio",
        "devolucao",
        r"(?:data|dia) (?:de|da) recolha",
        r"recolha (?:agendada|prevista|marcada)",
        "reembolso",
        r"atrasad[oa]s?",
        "transportadora",
        "estafeta",
    ),
    "es": (
        r"(?:tu|su) pedido",
        r"pedidos?",
        r"envios?",
        r"enviad[oa]s?",
        r"paquetes?",
        "entrega",
        r"entregad[oa]s?",
        "reparto",
        "recogida",
        "seguimiento",
        "devolucion",
        "reembolso",
        r"retras(?:o|ad[oa]s?)",
        r"llega(?:ra)?",
        "transportista",
        "mensajero",
    ),
    "de": (
        r"(?:ihre|deine) bestellung",
        "bestellung",
        r"(?:ihr|dein) paket",
        r"pakete?",
        r"sendung(?:en)?",
        "lieferung",
        "zustellung",
        "versand",
        "versandt",
        "verschickt",
        "abholung",
        r"abhol(?:datum|termin)",
        "zoll",
        "retoure",
        "rucksendung",
        "lieferdatum",
        "paketshop",
        "filiale",
        "paketbote",
        "zusteller",
    ),
    "fr": (
        r"(?:votre|ta) commande",
        "commande",
        r"(?:votre|ton) colis",
        "colis",
        "livraison",
        r"expediee?s?",
        "expedition",
        "envoi",
        "suivi",
        "retrait",
        r"date d'(?:enlevement|collecte)",
        r"(?:point )?relais",
        "douane",
        "retour",
        "remboursement",
        r"retardee?s?",
        "consigne",
        "transporteur",
        "livreur",
    ),
    "it": (
        r"(?:il tuo|il suo) ordine",
        "ordine",
        r"(?:il tuo|il suo) pacco",
        "pacco",
        "pacchi",
        "spedizione",
        r"spedit[oa]",
        "consegna",
        "ritiro",
        "reso",
        "rimborso",
        "tracciamento",
        "corriere",
    ),
    "nl": (
        r"(?:je|uw) bestelling",
        "bestelling",
        r"(?:je|uw) pakket",
        r"pakket(?:je)?",
        "zending",
        "bezorging",
        "bezorgd",
        "levering",
        "verzending",
        "verzonden",
        "retour",
        "afhalen",
        "ophalen",
        "ophaaldatum",
        "opgehaald",
        "bezorger",
    ),
}

# Carrier names count as weak keywords in every language.
CARRIER_KEYWORDS: tuple[str, ...] = (
    "amazon logistics",
    "bpost",
    "brt",
    "chronopost",
    "colissimo",
    "correos",
    r"correos ?express",
    r"ctt(?: expresso?)?",
    "deutsche post",
    "dhl",
    "dpd",
    "evri",
    "fedex",
    "gls",
    "inpost",
    "la poste",
    "mondial relay",
    "mrw",
    "nacex",
    "paack",
    "postnl",
    "poste italiane",
    "royal mail",
    "seur",
    "tnt",
    "ups",
    "usps",
    "vinted go",
)

# A survey's opening question ends the subject, maybe after a name ("Tem
# um minuto, Alex?"): "Tem um minuto? Levante a sua encomenda" and "Got a
# minute? Your parcel is waiting" are pickup reminders.
_ENDS_QUESTION = r"(?=(?:, ?[^\W\d_]+)? ?\? ?$)"

# Subjects of a known sender's e-mails about something else than a parcel,
# though they name an order or a delivery: requests for feedback, surveys,
# invoices and service notices (opening hours, fraud warnings, terms).
FEEDBACK_TOPICS: dict[str, tuple[str, ...]] = {
    "pt": (
        r"avali(?:e|a|ar|aria|arias)",
        r"avaliac(?:ao|oes)",
        # Not "classificação": customs' "classificação pautal".
        r"classifi(?:que|car|caria|carias)",
        r"opinia(?:o|oes)",
        "inquerito",
        "questionario",
        "como correu",
        r"como foi (?:a (?:sua|tua) )?(?:experiencia|entrega|compra)",
        "gostou",
        r"o que (?:achou|achaste)",
        r"(?:conte|diga)-nos (?:o que (?:achou|achaste|acha|pensa)|como correu|a (?:sua|tua) experiencia)",
        r"ajud(?:e|a)-nos a melhorar",
        r"(?:pode|podes|podera|poderas|poderia|poderias) ajudar-nos a melhorar",
        r"(?:sua|tua) experiencia com",
        "satisfacao",
        r"(?:tem|tens|dispoe de) (?:um )?(?:minuto|minutinho|momento|instante)"
        + _ENDS_QUESTION,
        r"(?:queremos|gostariamos de|adorariamos) (?:ouvi-lo|ouvi-la|ouvir-te|ouvir-vos)",
        r"recomendari(?:a|as)",
        r"(?:qual (?:e )?a )?probabilidade de (?:nos )?recomendar",
    ),
    "es": (
        r"valora(?:nos|r|rias|ria)?",
        "valoracion",
        r"opinion(?:es)?",
        "encuesta",
        r"que tal (?:fue|ha ido)",
        r"que te (?:ha parecido|parecio)",
        r"cuentanos (?:que|como|tu opinion|tu experiencia)",
        r"como (?:fue|ha sido) (?:tu|su) (?:experiencia|entrega|compra)",
        r"(?:ayudanos|ayudenos|nos ayudas|nos ayuda|nos (?:puedes|puede) ayudar) a mejorar",
        r"(?:tu|su) experiencia con",
        r"resenas?",
        r"califica(?:nos|r|rias|ria)?",
        "satisfaccion",
        r"(?:tienes|tiene|dispones de|dispone de) un (?:minuto|minutito|momento)"
        + _ENDS_QUESTION,
        r"(?:queremos|nos encantaria|nos gustaria) (?:escucharte|escucharle|saber de (?:ti|usted))",
        r"recomendari(?:a|as)",
        r"probabilidad (?:hay )?de que (?:nos )?recomiend(?:e|es|en)",
    ),
    "en": (
        # "Review your delivery options" asks for a choice, not for feedback.
        r"(?<!under\s)reviews?(?! (?:and confirm )?(?:your |the )?(?:delivery|shipping|address))",
        r"rate (?:us|your|our|the|this|it|how|my)",
        "please rate",
        "would you rate",
        r"ratings?",
        "survey",
        "feedback",
        "how did we do",
        "how did it go",
        r"how was (?:your|the)",
        "your opinion",
        "tell us what you think",
        # Not "Tell us about your delivery preferences": a carrier asks.
        r"tell us about(?! (?:your |the )?(?:delivery |shipping )?(?:preferences?|options?"
        r"|address|availability|instructions?|safe place|neighbou?r))",
        # Not "Tell us how you'd like your parcel delivered".
        r"tell us how (?:we did|it went|we're doing)",
        r"let us know how (?:we did|it went|we're doing|we are doing)",
        "help us improve",
        "your experience with",
        "questionnaire",
        "satisfaction",
        r"share your (?:thoughts|experience)",
        "meet your expectations",
        r"(?:got|have you got|do you have|have you) a (?:minute|moment|sec|second)"
        + _ENDS_QUESTION,
        r"(?:we'd|we would) (?:love|like) to hear (?:from you|your)",
        r"we want to hear (?:from you|your)",
        r"how likely (?:are you|is it)",
        "would you recommend",
        "recommend us",
    ),
    "de": (
        r"bewertung\w*",
        r"bewerten?",
        r"rezension\w*",
        "umfrage",
        "wie zufrieden",
        r"(?:ihre|deine) meinung",
        "wie gefallt",
        # Not "Helfen Sie uns bei der Zustellung".
        r"(?:helfen sie|hilf) uns,? (?:besser zu werden|(?:uns|unseren service) zu verbessern)",
        r"wie war (?:ihre|deine|die) (?:zustellung|lieferung|erfahrung)",
        "kundenzufriedenheit",
        r"(?:haben sie|hast du) (?:kurz )?(?:eine minute|einen moment|zeit)"
        + _ENDS_QUESTION,
        r"wir (?:mochten|wurden) (?:gerne? )?von (?:ihnen|dir) horen",
        "wie wahrscheinlich",
        "weiterempfehlen",
        r"(?:wurden sie|wurdest du) .{0,40}?empfehlen",
    ),
    "fr": (
        r"donnez(?:[- ]nous)? votre avis",
        # Not "avis de passage" nor "avis d'expédition", delivery notices.
        r"votre avis(?! d)",
        r"(?:laissez|deposez|partagez) (?:un|votre) avis",
        r"avis clients?",
        r"enquete (?:de satisfaction|client|qualite)",
        r"notez (?:votre|vos|nous|notre)",
        r"evalue(?:z|riez|r)",
        r"aidez-nous a (?:nous )?ameliorer",
        "votre opinion",
        "qu'en pensez-vous",
        "qu'avez-vous pense",
        r"comment s'est passee?",
        r"(?:avez-vous|as-tu|vous avez) (?:une minute|un instant|un moment|quelques minutes)"
        + _ENDS_QUESTION,
        # Not "Nous aimerions connaître votre disponibilité".
        r"nous (?:aimerions|voudrions) (?:connaitre|savoir|avoir) "
        r"(?:votre (?:experience|ressenti)|ce que vous (?:en )?pensez|de vos nouvelles)",
        r"nous aider a (?:nous )?ameliorer",
        r"recommander(?:iez|ais|ait)",
        r"probabilite (?:que vous|de) recommand\w*",
    ),
    "it": (
        r"recension\w*",
        "sondaggio",
        "questionario",
        r"valuta (?:il tuo|la tua)",
        # Not "valuta" alone: a currency.
        r"valuter(?:esti|ebbe|ai)",
        "valutaci",
        "aiutaci a migliorare",
        "opinione",
        "cosa ne pensi",
        "soddisfazione",
        "com'e andata",
        "come e andata",
        r"(?:hai|ha|avete) (?:un minuto|un momento|qualche minuto|due minuti)"
        + _ENDS_QUESTION,
        r"(?:tuo|suo|vostro) parere",
        r"(?:ci piacerebbe|vorremmo) (?:sentirti|sentirla|sentirvi)",
        r"(?:ci aiuti|ci aiuta|aiutateci) a migliorare",
        r"consiglier(?:esti|este|ebbe)",
        r"raccomander(?:esti|este|ebbe)",
        "quanto e probabile",
    ),
    "nl": (
        "beoordeel",
        r"beoordeling\w*",
        "vragenlijst",
        r"(?:vul|doe mee aan) (?:de |onze |deze )?enquete",
        r"(?:je|uw) mening",
        "hoe was",
        r"hoe vond (?:je|u)",
        "tevredenheid",
        r"wat (?:vond|vind) (?:je|u)",
        r"help(?:t|en)? (?:u |je |jij )?ons (?:te )?verbeteren",
        r"(?:heb|hebt|heeft) (?:je|jij|u) (?:even )?(?:een minuut|een minuutje|een momentje|tijd)"
        + _ENDS_QUESTION,
        r"(?:we|wij) horen graag van (?:je|jou|u)",
        # Not "Laat ons weten hoe u uw pakket wilt ontvangen".
        r"laat (?:het )?ons weten hoe (?:we|wij) (?:het )?(?:deden|doen|hebben gedaan)",
        r"laat (?:het )?ons weten hoe het (?:ging|is gegaan|was)",
        "hoe waarschijnlijk",
        "aanbevelen",
        "aanraden",
    ),
}

# A body's invitation to answer a survey: questions to answer, a survey or
# questionnaire to fill in, a rating scale ("Escolha de 1 a 5 estrelas",
# "On a scale of 0 to 10", "Que nota de 0 a 10 dá à entrega?"), a question
# how likely you are to recommend the sender, or a request for feedback that
# says how long it takes ("Tell us how we did in 2 minutes"). Not a bare
# request for a rating ("Avalie a entrega", "Rate your delivery", "Tell us
# how we did"): a carrier's delivery e-mail may have one in its footer. A
# scale needs its stars, its "scale" word or its grade ("nota", "Note",
# "voto", "cijfer", "score … from 0 to 10"): "de 1 a 5 dias úteis" is a
# delivery time.
SURVEY_ACTIONS: dict[str, tuple[str, ...]] = {
    "pt": (
        r"respond(?:a|e|er) (?:a|as|aos) (?:\d+|uma|duas|tres|quatro|cinco|algumas|umas"
        r"|poucas|estas|seguintes) (?:(?:breves|curtas|rapidas|pequenas|simples) )?perguntas?",
        r"(?:respond|particip|preench|complet)(?:a|e|er|ar)\b.{0,30}?"
        r"(?:inqueritos?|questionarios?|pesquisa de satisfacao|sondagem)",
        r"[01] a (?:5|10) estrelas",
        r"(?:numa )?escala de [01] a (?:5|10)",
        r"nota de [01] a (?:5|10)",
        r"probabilidade de (?:nos )?recomendar",
        r"(?:diga-nos|conte-nos|de-nos|partilhe|avalie|classifique)[^.!?\n]{0,60}? "
        r"(?:em|demora|leva) (?:apenas |so |menos de )?(?:\d+|um|uma|dois|duas|tres) "
        r"(?:minutos?|segundos)",
    ),
    "es": (
        r"(?:responde|responda|contesta|conteste|responder|contestar) (?:a )?(?:\d+|unas"
        r"|algunas|pocas|dos|tres|cuatro|cinco|estas) "
        r"(?:(?:breves|cortas|rapidas|sencillas) )?preguntas",
        r"(?:participa|participe|participar|completa|complete|completar|rellena|rellene"
        r"|rellenar|responde|responda|contesta|conteste) (?:en |a )?(?:nuestra |la |esta "
        r"|una )?(?:breve |corta |rapida |pequena )?(?:encuesta|cuestionario)",
        r"[01] a (?:5|10) estrellas",
        r"(?:en )?una escala (?:del?|de) [01] al? (?:5|10)",
        r"nota del? [01] al? (?:5|10)",
        r"probabilidad (?:hay )?de que (?:nos )?recomiend(?:e|es|en)",
        r"(?:cuentanos|dinos|danos|comparte|valora|valore|califica)[^.!?\n]{0,60}? "
        r"(?:en|lleva|llevara) (?:solo |apenas |menos de )?(?:\d+|un|una|dos|tres) "
        r"(?:minutos?|segundos)",
    ),
    "en": (
        r"(?:answer|take|complete|fill (?:in|out)|respond to|participate in|take part in) "
        r"(?:a |our |this |the |my )?(?:(?:short|quick|brief|\d+-minute|one-minute"
        r"|two-minute|customer|satisfaction) )*(?:survey|questionnaire)",
        r"answer (?:\d+|one|two|three|four|five|a few|some|these|a couple of) "
        r"(?:(?:short|quick|brief|simple) )?questions?",
        r"(?:[01]|one|zero) to (?:5|10|five|ten) stars?",
        r"(?:on )?a scale (?:of|from) [01] to (?:5|10)",
        r"(?:score|grade|rate) (?:us|the|your|our|this|it)\b[^.!?\n]{0,40}?"
        r"from [01] to (?:5|10)",
        r"(?:a|your) (?:score|grade|rating) (?:from|of) [01] to (?:5|10)",
        r"how likely are you to recommend",
        r"(?:tell us|let us know|share|rate|review)[^.!?\n]{0,60}? "
        r"(?:in|takes?) (?:just |only |under |less than )?(?:\d+|one|two|three|a) "
        r"(?:minutes?|mins?|seconds)",
    ),
    "de": (
        r"an (?:unserer|der|einer|dieser) (?:kurzen |kleinen )?(?:kunden)?"
        r"(?:umfrage|befragung) teil(?:nehmen|zunehmen)?",
        r"(?:fur|zu) (?:unsere|unserer|die|eine|diese) (?:kurze |kleine )?(?:kunden)?"
        r"(?:umfrage|befragung)",
        r"zur (?:kurzen )?(?:kunden)?umfrage",
        r"beantworten sie (?:\d+|ein paar|einige|wenige|zwei|drei|vier|funf) "
        r"(?:(?:kurze|kurzen) )?fragen",
        r"(?:fullen sie|beantworten sie) (?:unseren|den|einen) (?:kurzen )?fragebogen",
        r"[01] bis (?:5|10) sternen?",
        r"(?:auf )?einer skala (?:von )?[01] bis (?:5|10)",
        r"note (?:von )?[01] bis (?:5|10)",
        r"wie wahrscheinlich (?:ist es, dass )?(?:sie|du) .{0,40}?empfehlen",
        r"(?:bewerten sie|bewerte|sagen sie uns|sag uns|teilen sie uns|teile uns)"
        r"[^.!?\n]{0,60}? (?:in|dauert) (?:nur |weniger als |knapp )?"
        r"(?:\d+|einer|eine|zwei|drei) (?:minuten?|sekunden)",
    ),
    "fr": (
        r"repondez a (?:\d+|quelques|deux|trois|quatre|cinq|ces) "
        r"(?:(?:courtes|breves|petites) )?questions?",
        r"(?:participez|repondez|repondre|participer|remplissez|remplir|completez|completer) "
        r"(?:a |au )?(?:notre |cette |une |l')?(?:courte |breve |petite )?"
        r"(?:enquete|questionnaire|sondage)",
        r"[01] a (?:5|10) etoiles",
        r"(?:sur )?une echelle de [01] a (?:5|10)",
        r"note de [01] a (?:5|10)",
        r"probabilite (?:que vous|de) recommand\w*",
        r"(?:donnez|dites-nous|evaluez|notez|partagez)[^.!?\n]{0,60}? (?:en|prend) "
        r"(?:seulement |moins de |a peine |juste )?(?:\d+|une|deux|trois) "
        r"(?:minutes?|secondes)",
    ),
    "it": (
        r"rispond(?:i|a|ere) a (?:\d+|alcune|poche|due|tre|quattro|cinque|queste) "
        r"(?:(?:brevi|semplici|veloci) )?domande",
        r"(?:partecipa|partecipare|compila|compilare|rispondi|rispondere) (?:al nostro "
        r"|il nostro |al |a |il |questo |un )?(?:breve )?(?:sondaggio|questionario)",
        r"[01] a (?:5|10) stelle",
        r"(?:su )?una scala da [01] a (?:5|10)",
        r"voto da [01] a (?:5|10)",
        r"quanto e probabile che",
        r"(?:dicci|raccontaci|valuta|condividi)[^.!?\n]{0,60}? (?:in|richiede) "
        r"(?:solo |meno di |appena )?(?:\d+|un|uno|una|due|tre) (?:minut[oi]|secondi)",
    ),
    "nl": (
        r"beantwoord (?:\d+|een paar|enkele|twee|drie|vier|vijf|deze) "
        r"(?:(?:korte|snelle|eenvoudige) )?vragen",
        r"(?:vul|doe mee aan|neem deel aan) (?:de |onze |deze |een )?(?:korte )?"
        r"(?:enquete|vragenlijst)",
        r"[01] tot (?:5|10) sterren",
        r"(?:op )?een schaal (?:van )?[01] tot (?:5|10)",
        r"cijfer (?:van )?[01] tot (?:5|10)",
        r"hoe waarschijnlijk is het dat",
        r"(?:laat ons weten|vertel ons|beoordeel|deel)[^.!?\n]{0,60}? (?:in|duurt|kost) "
        r"(?:maar |slechts |minder dan )?(?:\d+|een|twee|drie) (?:minuten|minuut|seconden)",
    ),
}

# A parcel collected, in a subject ("Encomenda levantada", "Levantou a
# sua encomenda", "Paket abgeholt"): part of ``SUBJECT_STATUSES``.
SUBJECT_PICKUPS: dict[str, tuple[str, ...]] = {
    "pt": (
        r"levantad[oa]s?",
        r"levant(?:ou|aste|aram)",
        r"recolhid[oa]s?",
        r"recolh(?:eu|este|eram)",
        r"retir(?:ou|aste|aram)",
    ),
    "es": (
        r"recogid[oa]s?",
        r"retirad[oa]s?",
        r"recog(?:iste|io|isteis|ieron)",
        r"retir(?:aste|asteis|aron)",
    ),
    "en": ("picked up", "collected"),
    "de": ("abgeholt",),
    "fr": (
        r"(?:colis|commande|envoi|paquet)s? (?:(?:a|ont) (?:bien |deja )?ete )?"
        r"(?:recupere|retire)e?s?",
        r"(?:avez|as) (?:bien |deja )?(?:recupere|retire) (?:votre|vos|ton|tes) "
        r"(?:colis|commande|envoi|paquet)s?",
    ),
    "it": (r"ritirat[oaie]",),
    "nl": ("opgehaald",),
}

# Statuses in a subject that the parsers' wording may not read: a parcel
# collected (``SUBJECT_PICKUPS``) or delivered ("Zustellung
# abgeschlossen"), or waiting for its owner ("Your parcel is waiting"). A
# subject with one is news, whatever else it asks ("Paket abgeholt:
# bewerten Sie uns").
SUBJECT_STATUSES: dict[str, tuple[str, ...]] = {
    "pt": (
        *SUBJECT_PICKUPS["pt"],
        r"entrega (?:concluida|realizada|efetuada|efectuada|completa|feita)",
        r"aguarda(?:m)? (?:o (?:seu |teu )?)?levantamento",
        r"(?:encomenda|objeto|envio|pacote|artigo)s? (?:ja )?(?:aguarda|aguardam|espera"
        r"|esperam)",
        r"(?:esta|estao) a (?:sua|tua) espera",
    ),
    "es": (
        *SUBJECT_PICKUPS["es"],
        r"entrega (?:completada|realizada|efectuada|completa|finalizada)",
        r"(?:paquete|pedido|envio|encomienda)s? (?:ya )?(?:te|le|les) esperan?",
        r"(?:esta|estan) esperandote",
    ),
    "en": (
        *SUBJECT_PICKUPS["en"],
        r"delivery (?:complete|completed|done|successful)",
        r"(?:parcel|package|order|item|shipment)s? (?:is|are) (?:still )?waiting",
        "waiting for you",
    ),
    "de": (
        *SUBJECT_PICKUPS["de"],
        r"(?:zustellung|lieferung) (?:abgeschlossen|erfolgt|erfolgreich)",
        r"(?:paket|packchen|sendung|bestellung)e? (?:wartet|warten)",
        r"wartet auf (?:sie|dich)",
    ),
    "fr": (
        *SUBJECT_PICKUPS["fr"],
        r"livraison (?:effectuee|terminee|reussie)",
        r"(?:colis|commande|envoi|paquet)s? (?:vous attend|t'attend)(?:ent)?",
    ),
    "it": (
        *SUBJECT_PICKUPS["it"],
        r"consegna (?:completata|effettuata|avvenuta)",
        r"(?:pacco|ordine|spedizione|pacchi|ordini) (?:ti|la|vi) (?:aspetta|attende)(?:no)?",
    ),
    "nl": (
        *SUBJECT_PICKUPS["nl"],
        r"(?:bezorging|levering) (?:voltooid|afgerond|geslaagd)",
        r"(?:pakket|pakketje|bestelling|zending) (?:ligt|staat) (?:voor (?:je|u) )?klaar",
        r"(?:pakket|pakketje|bestelling|zending) wacht",
        r"wacht op (?:je|jou|u)",
    ),
}

INVOICE_TOPICS: tuple[str, ...] = (
    r"faturas?",
    r"facturas?",
    r"notas? de credito",
    r"invoices?",
    r"credit notes?",
    r"(?<!auf\s)rechnung\w*",
    "gutschrift",
    r"factures?",
    r"fattur[ae]",
    "nota di credito",
    r"factu(?:ur|ren)",
    "creditnota",
)

# Subjects of a carrier's receipt for a parcel handed in at its counter:
# the parcel's number and its first status, but no news.
SENT_RECEIPT_TOPICS: tuple[str, ...] = (
    r"(?:comprovativo|recibo) d[eo] (?:seu |teu |su |tu )?envio",
    r"(?:seu|teu) envio (?:[a-z0-9]+ )?foi aceite",
    r"talao de (?:envio|aceitacao)",
    r"justificante de (?:envio|admision)",
    "proof of postage",
    "postage receipt",
    r"(?:shipment|shipping) receipt",
    r"einlieferungs(?:beleg|quittung|bestatigung)",
    "preuve de depot",
    r"recu (?:de depot|d'envoi)",
    r"ricevuta di (?:spedizione|accettazione)",
    "verzendbewijs",
)

NOTICE_TOPICS: tuple[str, ...] = (
    # Opening hours.
    "horario especial",
    r"horarios? de (?:natal|navidad|verao|verano|funcionamento|apertura|abertura|atendimento|atencion)",
    r"opening (?:hours|times)",
    "holiday hours",
    "offnungszeiten",
    "horaires d'ouverture",
    r"horaires (?:des fetes|de noel|d'ete|speciaux)",
    "orari di apertura",
    r"orari (?:festivi|natalizi|estivi)",
    "openingstijden",
    # Fraud warnings.
    r"fraud\w*",
    r"scams?",
    r"(?:ph|sm)ishing",
    r"burlas?",
    r"estafas?",
    r"betrug\w*",
    r"arnaques?",
    "hameconnage",
    r"truff[ae]",
    "oplichting",
    r"(?:mensagens|sms|e-?mails) (?:falsos|falsas|fraudulent[oa]s)",
    r"fake (?:sms|messages?|e-?mails?|texts?)",
    r"gefalschte?n? (?:sms|e-?mails?|nachrichten)",
    # Terms and privacy.
    "termos e condicoes",
    r"privacidad[e]?",
    "terminos y condiciones",
    "terms and conditions",
    r"terms of (?:service|use)",
    r"privacy (?:policy|notice)",
    r"datenschutz\w*",
    "agb",
    "conditions generales",
    "confidentialite",
    "termini e condizioni",
    r"informativa (?:sulla )?privacy",
    "algemene voorwaarden",
    r"privacy(?:beleid|verklaring)",
)

# Subjects of a marketplace's notice that a seller wrote, or of a prompt to
# complain about an order: they name an order, but what the seller says is
# not the carrier's news. A carrier's own message may be news: the parser
# dispatcher leaves carriers' e-mails to their parsers.
MESSAGE_TOPICS: dict[str, tuple[str, ...]] = {
    "pt": (
        r"recebe(?:u|ste) (?:uma |\d+ )?(?:nova |novas )?mensage(?:m|ns)(?: novas?)?",
        r"(?:tem|tens) (?:uma |\d+ )?(?:nova |novas )?mensage(?:m|ns)",
        r"nova mensagem d(?:e|o|a)",
        r"mensage(?:m|ns) d[oa] (?:vendedor|comprador)",
        r"(?:abrir|abra|abre|apresentar|apresente|fazer|faca) (?:uma )?(?:reclamacao|disputa)",
    ),
    "es": (
        r"(?:ha|has) recibido (?:un |\d+ )?(?:nuevo |nuevos )?mensajes?",
        r"(?:tiene|tienes) (?:un |\d+ )?(?:nuevo |nuevos )?mensajes?",
        "nuevo mensaje de",
        r"mensajes? del (?:vendedor|comprador)",
        r"(?:abrir|abre|abra|presentar|presenta|presente) (?:una )?(?:reclamacion|disputa)",
    ),
    "en": (
        r"you(?:'ve| have) (?:received |got )?(?:a |\d+ )?(?:new )?messages?",
        "new message from",
        r"messages? from (?:the |your )?(?:seller|buyer)",
        r"(?:open|file|submit|raise) (?:a )?(?:claim|complaint|dispute)",
    ),
    "de": (
        r"(?:sie haben|du hast) (?:eine |\d+ )?(?:neue )?nachricht(?:en)?",
        r"neue nachricht (?:von|vom)",
        r"nachricht (?:vom|des) (?:verkaufer|handler|kaufer)s?",
        r"(?:eine )?reklamation (?:eroffnen|einreichen)",
        r"(?:eine )?beschwerde einreichen",
        r"(?:einen )?(?:streitfall|konflikt) eroffnen",
    ),
    "fr": (
        r"vous avez (?:recu )?(?:un |\d+ )?(?:nouveaux? )?messages?",
        r"tu as (?:recu )?(?:un )?(?:nouveau )?message",
        "nouveau message de",
        r"message (?:du vendeur|de l'acheteur)",
        r"(?:ouvrir|ouvrez|deposer|deposez) (?:une reclamation|un litige)",
    ),
    "it": (
        r"(?:hai|ha) ricevuto (?:un |\d+ )?(?:nuovo |nuovi )?messaggi(?:o)?",
        r"(?:hai|ha) (?:un |\d+ )?(?:nuovo |nuovi )messaggi(?:o)?",
        "nuovo messaggio da",
        r"messaggio (?:dal|del) venditore",
        r"(?:aprire|apri|presentare|presenta) (?:un |una )?(?:reclamo|contestazione|controversia)",
    ),
    "nl": (
        r"(?:u heeft|u hebt|je hebt) (?:een |\d+ )?(?:nieuw |nieuwe )?bericht(?:en)?",
        "nieuw bericht van",
        r"bericht van (?:de |je |uw )?verkoper",
        r"(?:een )?klacht (?:indienen|openen)",
        r"(?:dien|open) (?:een )?klacht",
        r"(?:een )?geschil (?:openen|starten)",
    ),
}

# Whoever brings the parcel: a message from them may be news.
_COURIERS: tuple[str, ...] = (
    "estafeta",
    "motorista",
    "condutor",
    "carteiro",
    "entregador",
    "transportadora",
    "repartidor",
    "transportista",
    "conductor",
    "mensajero",
    "cartero",
    "driver",
    "courier",
    "carrier",
    "postman",
    r"(?:paket|post)?(?:zusteller|bote)",
    "fahrer",
    "kurier",
    "livreur",
    "chauffeur",
    "transporteur",
    "facteur",
    "coursier",
    "corriere",
    "autista",
    "fattorino",
    "postino",
    "bezorger",
    "koerier",
    "postbode",
)

# Subjects promoting the sender's app or its offers to send parcels: not
# about a parcel, though the body may still be (see has_shipping_words).
PROMOTION_TOPICS: tuple[str, ...] = (
    r"(?:nova|nueva|new|neue|nuova|nieuwe|nouvelle) (?:app|aplicacao|aplicacion|applicazione|application)",
    r"(?:con l'|avec l'|dans l')app",
    r"(?:com a|con la|met de|mit der|with the|with our|in der|nella) app",
    r"(?:descarga|descarregue|descarrega|download|scarica|telecharge[rz]?|lade) (?:\S+ )?(?:app|aplicacao|aplicacion|applicazione|application)",
    r"envi[ae] as (?:suas|tuas) encomendas",
    "envia tus paquetes",
    r"pakete? (?:\S+ )?versenden",
    r"send (?:your )?parcels",
    "ship more",
    "envoyez vos colis",
    "spedisci",
    r"pakket(?:ten)? versturen",
)

# Reminders of a cart or a checkout left unfinished ("Complete your
# purchase", "Ihr Warenkorb wartet auf Sie"). Only phrases: order
# confirmations name the cart too ("récapitulatif de votre panier",
# "Bestellbestätigung - Ihr Warenkorb"). A cart's own words aren't a status
# ("wartet auf Sie"); see ``cart_reminder``.
CART_REMINDER_TOPICS: dict[str, tuple[str, ...]] = {
    "en": (
        r"in your (?:shopping )?(?:cart|basket|bag)",
        r"complete your (?:purchase|checkout|order)",
        r"(?:your )?(?:shopping )?(?:cart|basket) is waiting",
        r"left (?:something|items?|it) behind",
    ),
    "pt": (
        r"no (?:seu |teu )?carrinho",
        r"(?:seu |teu )?carrinho (?:esta )?a (?:sua |tua )?espera",
        r"finaliz[ea] a (?:sua|tua) compra",
        r"conclua a (?:sua|tua) compra",
    ),
    "es": (
        r"en (?:tu|su|el) carrito",
        r"(?:tu |su )?carrito te espera",
        r"(?:completa|finaliza|termina) (?:tu|su) compra",
    ),
    "de": (
        r"im warenkorb",
        r"(?:ihr |dein )?warenkorb wartet(?: auf (?:sie|dich))?",
        r"(?:einkauf|kauf|bestellung) abschliess\w*",
    ),
    "fr": (
        r"dans (?:votre|ton) panier",
        r"(?:votre |ton )?panier (?:vous|t') ?attend",
        r"finalisez votre (?:achat|commande)",
    ),
    "it": (
        r"nel (?:tuo |suo )?carrello",
        r"(?:il tuo )?carrello ti aspetta",
        r"completa il tuo (?:acquisto|ordine)",
    ),
    "nl": (
        r"in (?:je|jouw|uw) winkelwagen",
        r"(?:je |jouw )?winkelwagen wacht(?: op (?:je|jou|u))?",
        r"rond je (?:aankoop|bestelling) af",
    ),
}

# "Order #1001", "Pedido n.º 1001", "Bestellung Nr. 1001", "Commande : 123456"...
_ORDER_NUMBER_RE = re.compile(
    r"(?<![a-z0-9])(?:order|pedido|encomenda|bestellung|auftrag|commande|ordine"
    r"|bestelling)\s*(?:#\s*[a-z0-9-]*\d"
    r"|(?:n\.?\s*[o\u00b0]\.?|nr\.?|no\.?|num\.?|number|numero|nummer)\s*:?\s*#?\s*"
    r"[a-z0-9-]*\d"
    r"|:\s*#?\s*\d{3,})"
)
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
# Starts only where a run of address characters starts: linear on long runs.
_EMAIL_RE = re.compile(r"(?<![\w.+\-])[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
_OPTIONAL_SPACE_RE = re.compile(r" \?")
# The strong keywords that only label an order's number: invoices and
# account e-mails name the order too, so in a body they aren't news.
_ORDER_LABELS = (
    r"order (?:number|no|nr)",
    r"numero (?:de|da|do|del) (?:encomenda|pedido)",
    r"n\.? ?[o\u00b0]\.? ?(?:de |da |do )?(?:encomenda|pedido)",
    r"(?:bestell|auftrags)nummer",
    "bestellnr",
    r"numero de commande",
    r"n\.? ?[o\u00b0]\.? ?(?:de )?commande",
    r"numero (?:d'|dell')?ordine",
    r"n\. ordine",
    r"(?:bestel|order)nummer",
)
# Links to follow an order in the shop's account pages ("Acompanhe a sua
# encomenda na área de cliente"): account e-mails have them too.
_ACCOUNT_TRACKING = (
    r"(?:acompanhe|acompanha|siga|segue|consulte) (?:o estado d[ao] )?"
    r"(?:a sua |a tua |o seu |o teu |sua |tua |seu |teu )?(?:encomenda|pedido|envio|objeto)s? "
    r"(?:na|no|em) (?:sua |tua )?(?:area (?:de |do )?cliente|area pessoal|conta|perfil|app|aplicacao)",
    r"(?:sigue|consulta|rastrea) (?:el estado de )?(?:tu |su )?(?:pedido|envio|paquete)s? "
    r"(?:en|desde) (?:tu |su |la )?(?:cuenta|area (?:de )?cliente|perfil|app|aplicacion)",
    r"track (?:your|my) (?:order|parcel|package|shipment|delivery)s? (?:in|on|from|via) "
    r"(?:your|my|the) (?:account|app|customer area|profile)",
    r"(?:verfolge|verfolgen sie) (?:deine|ihre|dein|ihr) (?:bestellung|sendung|paket)(?:en|e)? "
    r"(?:in|im|uber) (?:deinem |ihrem |dem |der )?(?:kundenkonto|konto|app|kundenbereich)",
    r"suivez (?:votre|vos) (?:commande|colis)s? (?:dans|depuis|sur) (?:votre |l')"
    r"(?:espace client|compte|application|app)",
    r"(?:segui|traccia|monitora) (?:il tuo ordine|la (?:tua )?spedizione|il tuo pacco) "
    r"(?:nel|dal|sul|nella|dalla|sulla) (?:tuo |tua )?(?:account|area (?:clienti|personale|riservata)|profilo|app)",
    r"volg (?:je|uw) (?:bestelling|pakket|zending)(?:en)? (?:in|via|op) (?:je|uw|de) "
    r"(?:account|klantenaccount|app|mijn omgeving)",
)

# The strong keywords that any invoice or receipt has: tracking-number
# labels and links, thanks for the order, and refunds. They aren't news.
_TRACKING_LABELS = (
    r"tracking (?:number|code|id|information|info|details|link)",
    r"track (?:your|my) (?:order|parcel|package|shipment|delivery)",
    r"track (?:order|parcel|package|shipment)",
    r"(?:numero|codigo) (?:de|do) (?:seguimento|rastreio|objeto|objecto)",
    r"(?:acompanhe|siga|seguir|rastrear|rastreie) (?:a sua |a tua |o seu |o teu )?"
    r"(?:encomenda|pedido|envio|objeto)",
    r"(?:numero|codigo) de seguimiento",
    r"(?:sigue|rastrea|seguimiento de) (?:tu |su |el |del )?(?:pedido|envio|paquete)",
    r"(?:sendungs|paket|tracking)nummer",
    "sendungsverfolgung",
    r"(?:sendung|paket) verfolgen",
    r"verfolgen sie ihre sendung",
    r"verfolge (?:dein|deine) (?:paket|sendung|bestellung)",
    r"numero de suivi",
    r"suivi de (?:colis|commande|livraison)",
    r"suivre (?:mon|votre|le) (?:colis|commande)",
    r"(?:codice|numero) di (?:tracciamento|spedizione|tracking)",
    r"(?:traccia|segui) (?:il tuo ordine|la (?:tua )?spedizione|il tuo pacco)",
    "zendingnummer",
    r"track\s*(?:&|en)\s*trace",
    r"volg (?:je|uw) (?:pakket|bestelling|zending)",
    r"tracking(?:nummer|code)",
)
_ORDER_THANKS = (
    r"order (?:confirmation|confirmed|received)",
    r"thanks? (?:you )?for your (?:order|purchase)",
    r"received your order",
    r"confirmacao (?:de|da|do) (?:encomenda|pedido)",
    r"(?:encomenda|pedido) (?:confirmad[oa]|recebid[oa])",
    r"recebemos (?:a sua|a tua|o seu|o teu) (?:encomenda|pedido)",
    r"obrigad[oa] (?:pela|pelo) (?:sua|tua|seu|teu) (?:encomenda|compra|pedido)",
    r"confirmacion (?:de|del|de tu|de su) pedido",
    r"pedido (?:confirmado|recibido)",
    r"hemos recibido (?:tu|su) pedido",
    r"gracias por (?:tu|su) (?:pedido|compra)",
    r"(?:bestell|auftrags)bestatigung",
    r"bestellung (?:bestatigt|eingegangen|erhalten)",
    r"(?:vielen )?dank fur (?:ihre|deine) bestellung",
    r"confirmation de (?:votre |la )?commande",
    r"commande (?:confirmee|recue)",
    r"merci (?:pour|de) votre (?:commande|achat)",
    r"nous avons bien recu votre commande",
    r"conferma (?:d'|dell')?ordine",
    r"ordine (?:confermato|ricevuto)",
    r"abbiamo ricevuto il tuo ordine",
    r"grazie per (?:il tuo |l')(?:ordine|acquisto)",
    r"(?:order|bestel)bevestiging",
    r"bestelling (?:bevestigd|ontvangen)",
    r"bedankt voor (?:je|uw) (?:bestelling|aankoop)",
)
_REFUND_LABELS = (
    r"refund (?:issued|processed|confirmation)",
    "your refund",
    r"reembolso (?:emitido|processado|efetuado|procesado|realizado)",
    r"o (?:seu|teu) reembolso",
    r"(?:tu|su) reembolso",
    r"(?:ruck)?erstattung",
    r"remboursement effectue",
    "votre remboursement",
    "rimborso emesso",
    r"il tuo rimborso",
    r"terugbetaling",
)
# Quotes around a product's name ('Ordered: "Customer Feedback Board"'),
# up to the subject's end when it was cut.
_QUOTES = str.maketrans(dict.fromkeys("\u201c\u201d\u201e\u201f\u00ab\u00bb", '"'))
_QUOTED_RE = re.compile(r'"[^"]*(?:"|$)')


def _fragment(pattern: str) -> str:
    """Turn a keyword into a regex fragment (flexible spaces and apostrophes)."""
    pattern = _OPTIONAL_SPACE_RE.sub(r"\\s*", pattern)
    return pattern.replace(" ", r"\s+").replace("'", "['\u2019]")


def _compile(groups: Iterable[Iterable[str]]) -> re.Pattern[str]:
    """Compile keyword lists into one whole-word regex, longest first."""
    patterns = sorted({p for group in groups for p in group}, key=len, reverse=True)
    body = "|".join(_fragment(pattern) for pattern in patterns)
    return re.compile(rf"(?<![a-z0-9])(?:{body})(?![a-z0-9])")


_MARKETING_PHRASE_RE = _compile(MARKETING_PHRASES.values())
_MARKETING_RE = _compile(MARKETING_WORDS.values())
_STRONG_RE = _compile(STRONG_KEYWORDS.values())
_WEAK_RE = _compile([*WEAK_KEYWORDS.values(), CARRIER_KEYWORDS])
_WEAK_NO_CARRIER_RE = _compile(WEAK_KEYWORDS.values())
_ORDER_LABEL_RE = _compile([_ORDER_LABELS])
_BODY_LABEL_RE = _compile([_ORDER_LABELS, _ACCOUNT_TRACKING])
_TOPIC_RE = _compile(
    [*FEEDBACK_TOPICS.values(), INVOICE_TOPICS, NOTICE_TOPICS, PROMOTION_TOPICS]
)
_CART_RE = _compile(CART_REMINDER_TOPICS.values())
_FEEDBACK_RE = _compile(FEEDBACK_TOPICS.values())
_SURVEY_ACTION_RE = _compile(SURVEY_ACTIONS.values())
_SUBJECT_STATUS_RE = _compile(SUBJECT_STATUSES.values())
_SUBJECT_PICKUP_RE = _compile(SUBJECT_PICKUPS.values())
_MESSAGE_RE = _compile(MESSAGE_TOPICS.values())
_COURIER_RE = _compile([_COURIERS])
_SENT_RECEIPT_RE = _compile([SENT_RECEIPT_TOPICS])
_INVOICE_RE = _compile([INVOICE_TOPICS])
_NEWS_LABEL_RE = _compile(
    [_ORDER_LABELS, _ACCOUNT_TRACKING, _TRACKING_LABELS, _ORDER_THANKS, _REFUND_LABELS]
)


def _sender_domain(sender: str) -> str:
    """Domain of "a@b.example", "Name <a@b.example>" or a bare domain: of
    who sent it, behind Apple's private relay (see ``senders.sender_address``)."""
    address = sender.strip()
    if "<" in address:
        address = address.rpartition("<")[2].partition(">")[0]
    return sender_address(address).rpartition("@")[2].strip().strip(".").lower()


def _clean(text: str) -> str:
    """Fold text, without links, addresses and advertising phrases."""
    text = _EMAIL_RE.sub(" ", _URL_RE.sub(" ", text))
    return _MARKETING_PHRASE_RE.sub(" | ", fold(text))


def _prepare(subject: str, preview: str) -> str:
    """Fold subject and preview, without links and advertising phrases."""
    return _clean(f"{subject}\n{preview}"[:MAX_CHARS])


def has_shipping_words(text: str) -> bool:
    """Return True when an e-mail body has strong shipping keywords.

    The first ``BODY_CHARS`` are read. Order-number labels alone don't
    count, nor do links to follow the order in the shop's account pages,
    links and advertising phrases.
    """
    folded = _BODY_LABEL_RE.sub(" | ", _clean(text[:BODY_CHARS]))
    return _STRONG_RE.search(folded) is not None


def has_news_words(text: str) -> bool:
    """Return True when an e-mail body brings news about a parcel.

    Like ``has_shipping_words``, but the strong keywords that any invoice
    or receipt has don't count either: tracking-number labels and links
    to follow the parcel, thanks for the order, and refunds.
    """
    folded = _NEWS_LABEL_RE.sub(" | ", _clean(text[:BODY_CHARS]))
    return _STRONG_RE.search(folded) is not None


def _subject_text(subject: str) -> str:
    """Fold a subject without order-number labels."""
    return _ORDER_LABEL_RE.sub(" | ", _prepare(subject, ""))


def _unquoted(subject: str) -> str:
    """Return a subject without the names in quotes."""
    return _QUOTED_RE.sub(" | ", subject[:MAX_CHARS].translate(_QUOTES))


def _topic_text(subject: str) -> str:
    """Fold a subject without order-number labels and quoted names."""
    return _subject_text(_unquoted(subject))


def _kind_in_subject(subject: str) -> bool:
    """Return True when the parsers' own wording finds a kind in a subject.

    "Entrega concluída" or "Delivery complete" is a status for the parsers,
    so it is for the gate too; a product's name in quotes doesn't count.
    """
    return detect_kind(_unquoted(subject))[1] == "subject"


def _no_status(subject: str) -> bool:
    """Return True when a subject has no status or other strong keyword.

    A status is a strong keyword, a kind the parsers' wording finds, or one
    of ``SUBJECT_STATUSES`` ("Encomenda levantada", "Paket abgeholt").
    """
    text = _topic_text(subject)
    return (
        _STRONG_RE.search(text) is None
        and _SUBJECT_STATUS_RE.search(text) is None
        and not _kind_in_subject(subject)
    )


def cart_reminder(subject: str) -> bool:
    """Return True when a subject reminds of a cart or checkout left unfinished.

    A phrase of ``CART_REMINDER_TOPICS`` ("Complete your purchase", "Ainda
    tem artigos no carrinho", "Ihr Warenkorb wartet auf Sie"), with no
    status in the rest of the subject: the cart's own words ("wartet auf
    Sie") are none. A bare word for the cart isn't a reminder: order
    confirmations name it too ("récapitulatif de votre panier").
    """
    text = _topic_text(subject)
    if _CART_RE.search(text) is None:
        return False
    rest = _CART_RE.sub(" | ", text)
    return (
        _STRONG_RE.search(rest) is None
        and _SUBJECT_STATUS_RE.search(rest) is None
        and detect_kind(rest)[1] != "subject"
    )


def not_shipping_topic(subject: str) -> bool:
    """Return True when a subject is about feedback, an invoice, a notice or a cart.

    Those subjects can name an order ("Fatura da encomenda #1912"); a
    status in the same subject ("foi entregue: avalie a entrega") wins,
    and a product's name in quotes is no topic. A cart or checkout left
    unfinished is one too (``cart_reminder``).
    """
    return (
        _TOPIC_RE.search(_topic_text(subject)) is not None and _no_status(subject)
    ) or cart_reminder(subject)


def asks_feedback(subject: str) -> bool:
    """Return True when a subject asks for feedback or a review.

    A status in the same subject doesn't count against it: "Levantou a sua
    encomenda: diga-nos o que achou" asks too.
    """
    return _FEEDBACK_RE.search(_topic_text(subject)) is not None


def feedback_topic(subject: str) -> bool:
    """Return True when a subject asks for feedback or a review, no status."""
    return asks_feedback(subject) and _no_status(subject)


def pickup_spans(subject: str) -> list[tuple[int, int]]:
    """Return where a subject says that a parcel was collected.

    The spans of ``SUBJECT_PICKUPS`` ("Levantou a sua encomenda: diga-nos
    o que achou", "Paket abgeholt"), though the parsers' wording may read
    no status there, in the subject folded one character per character;
    none in a product's name in quotes. Whether one tells the pickup, or
    asks it, denies it or offers it ("Já levantou a sua encomenda?",
    "Disponível para ser levantada"), is for the parsers to read.
    """
    text = subject[:MAX_CHARS].translate(_QUOTES)
    quoted = [found.span() for found in _QUOTED_RE.finditer(text)]
    return [
        found.span()
        for found in _SUBJECT_PICKUP_RE.finditer(fold_aligned(text))
        if not any(low <= found.start() < high for low, high in quoted)
    ]


def pickup_at(folded: str, pos: int, end: int) -> int | None:
    """Return where a pickup wording that opens at ``pos`` ends, if one does.

    The wordings of ``SUBJECT_PICKUPS`` ("Levantada", "Collected",
    "Abgeholt"), as a step of a parcel's history, in text folded one
    character per character; the wording ends by ``end``.
    """
    found = _SUBJECT_PICKUP_RE.match(folded, pos, end)
    return found.end() if found else None


def survey_request(subject: str, text: str) -> bool:
    """Return True when a body invites to answer a survey, under no status.

    "Responda a 3 perguntas sobre a entrega", "Take our short survey", a
    rating scale ("Escolha de 1 a 5 estrelas", "On a scale of 0 to 10",
    "Que nota de 0 a 10 dá à entrega?") or a request for feedback that says
    how long it takes ("Tell us how we did in 2 minutes"), under a subject
    such as "A sua entrega de 4 de novembro". A bare request for a rating
    ("Avalie a entrega", "Tell us how we did") isn't one: a carrier's
    delivery e-mail may have it in its footer. The first ``BODY_CHARS`` are
    read, without links, addresses and advertising phrases.
    """
    return _no_status(subject) and (
        _SURVEY_ACTION_RE.search(_clean(text[:BODY_CHARS])) is not None
    )


def survey_sentence(text: str) -> bool:
    """Return True when a sentence asks for feedback or to answer a survey.

    "Como avalia a entrega?", "Take our 2-minute survey", "On a scale of 0
    to 10, how likely are you to recommend us?": the dates in it are the
    survey's, not the parcel's. Read without links, addresses and
    advertising phrases.
    """
    folded = _clean(text[:MAX_CHARS])
    return bool(_FEEDBACK_RE.search(folded) or _SURVEY_ACTION_RE.search(folded))


def message_topic(subject: str) -> bool:
    """Return True for a seller's message or a prompt to complain, no status.

    "Recebeu uma mensagem referente à encomenda nº ..." names an order, but
    a message from the one who brings the parcel ("Nova mensagem do seu
    estafeta") may be news, and so is a status in the same subject.
    """
    text = _topic_text(subject)
    return (
        _MESSAGE_RE.search(text) is not None
        and _COURIER_RE.search(text) is None
        and _no_status(subject)
    )


def receipt_topic(subject: str) -> bool:
    """Return True when a subject names a receipt for a parcel handed in.

    With a status or without: "Recibo do seu envio: em trânsito" names
    one too.
    """
    return _SENT_RECEIPT_RE.search(_topic_text(subject)) is not None


def sent_receipt(subject: str) -> bool:
    """Return True for a receipt for a parcel handed in, no status."""
    return receipt_topic(subject) and _no_status(subject)


def invoice_topic(subject: str) -> bool:
    """Return True when a subject is an invoice, no status nor feedback."""
    text = _topic_text(subject)
    return (
        _INVOICE_RE.search(text) is not None
        and _FEEDBACK_RE.search(text) is None
        and _no_status(subject)
    )


def known_sender_subject(subject: str) -> bool:
    """Return True when a known sender's subject is about a parcel or an order.

    Like ``is_candidate`` for other senders, but carrier names don't count
    (a carrier names itself in all its e-mails), and neither do subjects
    about something else (``not_shipping_topic``), even naming an order.
    The parsers' own wording for a status counts like a weak keyword.
    """
    if not_shipping_topic(subject):
        return False
    text = _prepare(subject, "")
    if _STRONG_RE.search(text) or _ORDER_NUMBER_RE.search(text):
        return True
    advertising = _MARKETING_PHRASE_RE.search(fold(subject[:MAX_CHARS]))
    if advertising or not (
        _WEAK_NO_CARRIER_RE.search(text) or _kind_in_subject(subject)
    ):
        return False
    return "%" not in text and not _MARKETING_RE.search(text)


def is_candidate(
    sender: str,
    subject: str,
    preview: str = "",
    *,
    trusted: Iterable[str] = (),
) -> bool:
    """Return True when an e-mail is likely about a parcel or an order.

    ``sender`` is the From address (a bare domain works too); ``trusted``
    holds extra domains the user chose to trust, which always pass like
    the known senders. Only headers and the provider's preview are used.
    """
    domain = _sender_domain(sender)
    if domain and (
        lookup(domain) is not None
        or organizational_domain(domain)
        in {organizational_domain(d) for d in trusted if d}
    ):
        return True
    if cart_reminder(subject):
        return False
    text = _prepare(subject, preview)
    if _STRONG_RE.search(text) or _ORDER_NUMBER_RE.search(text):
        return True
    advertising = _MARKETING_PHRASE_RE.search(fold(subject[:MAX_CHARS]))
    if advertising or not _WEAK_RE.search(text):
        return False
    return "%" not in text and not _MARKETING_RE.search(text)
