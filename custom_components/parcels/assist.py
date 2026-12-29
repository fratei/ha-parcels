"""Assist's answers about deliveries, in Parcels' 7 languages.

"What arrives today?", "What's coming tomorrow?", "Is my parcel out for
delivery?", "Is my parcel on its way?": sentence triggers of the
conversation integration, so they answer in any Assist pipeline, before
its conversation agent (the default one, or an LLM's), on phones, voice
satellites and Siri's "Assist" prompt.
Each answers in the language of the sentence matched, for the user who asks
(see :mod:`.deliveries`): private parcels are only counted, item names and
PINs never said.

The conversation integration registers sentence triggers for its
``conversation`` trigger platform; Parcels uses the same registry, which
isn't a stable API: when it's missing, Parcels logs it once and goes on
without sentences. The LLM tool (see :mod:`.llm`) and the get_deliveries
action don't depend on it.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import date, time, timedelta
import logging
from typing import Any, Final
import unicodedata

from homeassistant.const import EVENT_COMPONENT_LOADED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.setup import ATTR_COMPONENT
from homeassistant.util import dt as dt_util

from .deliveries import (
    DAY_TODAY,
    DAY_TOMORROW,
    DAY_UPCOMING,
    KIND_ATTEMPT,
    KIND_DELIVERED,
    KIND_EXPECTED,
    KIND_OUT,
    KIND_PICKUP,
    KIND_WAY,
    OUT_NOW,
    Answer,
    Line,
    answer,
    spoken_name,
)
from .engine import get_engine
from .views import async_viewer

_LOGGER = logging.getLogger(__name__)

CONVERSATION: Final = "conversation"
# How many names an answer lists before "and N more".
MAX_LISTED: Final = 4
MAX_NAME: Final = 30

# Sentence templates (hassil), by language: those of a day ("{day}" is the
# day's word) and those about what's out for delivery now. A generic
# question needs a word for a parcel or a delivery, or a verb of arriving:
# "What's due today?" may be about bills, so it's left to the agent.
_DAY_WORDS: Final[dict[str, dict[str, str]]] = {
    "en": {DAY_TODAY: "today", DAY_TOMORROW: "tomorrow"},
    "pt": {DAY_TODAY: "hoje", DAY_TOMORROW: "amanhã"},
    "es": {DAY_TODAY: "hoy", DAY_TOMORROW: "mañana"},
    "de": {DAY_TODAY: "heute", DAY_TOMORROW: "morgen"},
    "fr": {DAY_TODAY: "aujourd'hui", DAY_TOMORROW: "demain"},
    "it": {DAY_TODAY: "oggi", DAY_TOMORROW: "domani"},
    "nl": {DAY_TODAY: "vandaag", DAY_TOMORROW: "morgen"},
}
_DAY_SENTENCES: Final[dict[str, list[str]]] = {
    "en": [
        "what['s| is] (arriving|coming|being delivered) {day}",
        "what['s| is] (due|expected|going|supposed|set) to (arrive|be delivered|come)"
        " {day}",
        "what (arrives|is delivered|gets delivered|will arrive|will be delivered)"
        " {day}",
        "(what|which) (parcels|packages|deliveries|orders) (arrive|are arriving|are"
        " coming|are expected|are due|come|will arrive|are being delivered) {day}",
        "(what|which) (parcels|packages|deliveries) (do I have|am I getting|will I"
        " get|do I get|am I expecting) [arriving|coming] {day}",
        "(are there|do I have|have I got|is there|will there be|will I get|am I"
        " getting|do I get|am I expecting|should I expect|will I receive|do I"
        " receive) [a|an|any|some] (parcel|parcels|package|packages|delivery|"
        "deliveries) [for me] [arriving|coming|expected|due] {day}",
        "[are there] any (parcels|packages|deliveries) [for me] [arriving|coming|"
        "expected|due] {day}",
        "what are [my|the] deliveries [for] {day}",
        "(is|are) (my|any|a|the) (parcel|parcels|package|packages|delivery|"
        "deliveries|order|orders) (arriving|coming|due|expected|being delivered)"
        " {day}",
        "[is [there]] (anything|something) (arriving|being delivered) {day}",
    ],
    "pt": [
        "o que [é que] (chega|vai chegar|me chega|me vai chegar|é entregue|vai ser"
        " entregue) {day}",
        "(que|quais) (encomendas|pacotes|entregas) (chegam|vão chegar|estão"
        " previstas|estão previstos|são entregues|vão ser entregues|recebo|vou"
        " receber|tenho) [para] {day}",
        "(há|tenho|existem|vou ter) [alguma|algumas|algum|alguns|uma|um] (encomenda|"
        "encomendas|pacote|pacotes|entrega|entregas) [para mim] [para] {day}",
        "(recebo|vou receber) [alguma|algumas|algum|alguns|uma|um] (encomenda|"
        "encomendas|pacote|pacotes|entrega|entregas) {day}",
        "quais [são] as [minhas] entregas [de|para] {day}",
        "(chega|chegam|vem|vêm|vai chegar|vão chegar) [alguma|algumas|algum|alguns|"
        "uma|um] (encomenda|encomendas|pacote|pacotes) {day}",
        "(chega|vem|vai chegar) (alguma coisa|algo) {day}",
    ],
    "es": [
        "(qué|que) (llega|me llega|va a llegar|me va a llegar|se entrega|me"
        " entregan|van a entregar) {day}",
        "(qué|que|cuáles|cuales) (paquetes|pedidos|envíos|entregas) (llegan|me"
        " llegan|van a llegar|se entregan|están previstos|están previstas|tengo|"
        "recibo) [para] {day}",
        "(hay|tengo|voy a tener) [algún|alguna|algunos|algunas|un|una] (paquete|"
        "paquetes|pedido|pedidos|envío|envíos|entrega|entregas) [para mí] [para]"
        " {day}",
        "(llega|llegan|me llega|me llegan|va a llegar|van a llegar) [algún|alguna|"
        "algunos|un|una] (paquete|paquetes|pedido|pedidos|envío|envíos) {day}",
        "[me] (llega|va a llegar) algo {day}",
        "(recibo|voy a recibir) (algún|un) (paquete|pedido|envío) {day}",
    ],
    "de": [
        "was kommt {day} [für mich] [an]",
        "was wird {day} [für mich] (geliefert|zugestellt)",
        "(welche|was für) (Pakete|Lieferungen|Sendungen) (kommen|werden) {day} [an|"
        "geliefert|zugestellt]",
        "(kommt|kommen) {day} [ein|eine] (Paket|Pakete|Lieferung|Lieferungen|"
        "Sendung|Sendungen) [an]",
        "(kommt|kommen) {day} (etwas|was) [an]",
        "(gibt es|habe ich|hab ich|bekomme ich|kriege ich|krieg ich|erwarte ich|"
        "erwarten wir) {day} [ein|eine] (Paket|Pakete|Lieferung|Lieferungen|Sendung|"
        "Sendungen)",
        "(gibt es|habe ich) (Pakete|Lieferungen|Sendungen) für {day}",
        "wird {day} (etwas|ein Paket|eine Lieferung) (geliefert|zugestellt)",
    ],
    "fr": [
        "qu'est-ce qui (arrive|est livré|sera livré|va arriver|va être livré) {day}",
        "(quels|quelles) (colis|livraisons|commandes) (arrivent|vont arriver|sont"
        " prévus|sont prévues|sont attendus|sont attendues|sont livrés|sont"
        " livrées|seront livrés|seront livrées) {day}",
        "(est-ce que j'ai|ai-je|y a-t-il|est-ce qu'il y a|il y a|j'ai|est-ce que je"
        " reçois|je reçois|vais-je recevoir|est-ce que je vais recevoir|je vais"
        " recevoir) (un colis|des colis|une livraison|des livraisons) [pour moi]"
        " {day}",
        "(un colis|des colis|une livraison) (arrive|arrivent) {day}",
        "est-ce qu'(un colis|une livraison) arrive {day}",
        "est-ce que des colis arrivent {day}",
        "(quels colis|quelles livraisons) [pour] {day}",
    ],
    "it": [
        "[che] cosa (arriva|mi arriva|viene consegnato|verrà consegnato|arriverà|mi"
        " arriverà) {day}",
        "(quali|che) (pacchi|consegne|spedizioni|ordini) (arrivano|mi arrivano|"
        "arriveranno|sono previsti|sono previste|vengono consegnati|verranno"
        " consegnati|ho|ricevo) [per] {day}",
        "(ci sono|ho) [dei|delle] (pacchi|consegne|spedizioni) [in arrivo] [per] {day}",
        "[mi] (arriva|arrivano|arriverà|arriveranno) (qualcosa|qualche pacco|un"
        " pacco|dei pacchi|pacchi|una consegna|qualche consegna) {day}",
        "c'è (un pacco|una consegna|qualche pacco|qualche consegna) [per me] [per]"
        " {day}",
        "(ricevo|riceverò) (un pacco|dei pacchi|qualche pacco|una consegna) {day}",
    ],
    "nl": [
        "wat komt [er] {day} [binnen]",
        "wat wordt [er] {day} (bezorgd|geleverd)",
        "(welke|wat voor) (pakketten|pakjes|pakketjes|bezorgingen|leveringen|"
        "bestellingen) (komen|worden) [er] {day} [bezorgd|binnen|geleverd]",
        "(komt|komen) er {day} (een pakket|pakketten|een pakje|pakjes|een pakketje|"
        "pakketjes|iets)",
        "(heb ik|zijn er|krijg ik|verwacht ik) {day} (een pakket|pakketten|een pakje|"
        "pakjes|een pakketje|pakketjes|een bezorging|bezorgingen|een levering|"
        "leveringen)",
        "(heb ik|zijn er) (pakketten|pakjes|pakketjes|bezorgingen) voor {day}",
        "wordt er {day} (iets|een pakket|een pakje|een pakketje) bezorgd",
        "worden er {day} (pakketten|pakjes|pakketjes) (bezorgd|geleverd)",
    ],
}
# Sentences of one day only.
_ONE_DAY_SENTENCES: Final[dict[str, dict[str, list[str]]]] = {
    "fr": {
        DAY_TODAY: [
            "quelles sont [les|mes] livraisons (d'aujourd'hui|pour aujourd'hui)"
        ],
        DAY_TOMORROW: ["quelles sont [les|mes] livraisons (de|pour) demain"],
    },
}
_OUT_SENTENCES: Final[dict[str, list[str]]] = {
    "en": [
        "(is|are) (my|any|the) (parcel|parcels|package|packages|delivery|deliveries|"
        "order|orders) out for delivery [today]",
        "what['s| is] out for delivery [today]",
        "(what|which) (parcels|packages|deliveries) are out for delivery [today]",
        "[is] (there anything|anything|something) out for delivery [today]",
    ],
    "pt": [
        "[a|as|o|os] (minha encomenda|minhas encomendas|meu pacote|meus pacotes)"
        " (está|estão) (em distribuição|em rota de entrega)",
        "(alguma encomenda|algum pacote|alguma entrega) está em (distribuição|rota de"
        " entrega)",
        "(há|tenho) [alguma|algumas|algum|alguns] (encomenda|encomendas|pacote|"
        "pacotes) em (distribuição|rota de entrega)",
        "o que [é que] está em (distribuição|rota de entrega)",
        "(que|quais) (encomendas|pacotes) estão em (distribuição|rota de entrega)",
        "(a [minha] encomenda|o [meu] pacote|as [minhas] encomendas|os [meus]"
        " pacotes) já (saiu|saíram) para [a] (entrega|distribuição)",
    ],
    "es": [
        "(está|están) (mi paquete|mis paquetes|mi pedido|mis pedidos|mi envío|mis"
        " envíos) en reparto",
        "(mi paquete|mis paquetes|mi pedido|mis pedidos|mi envío|mis envíos) (está|"
        "están|va|van) en reparto",
        "(qué|que|cuáles|cuales) (paquetes|pedidos|envíos) (está|están) en reparto",
        "(hay|tengo) [algún] (paquete|pedido|envío|algo) en reparto",
        "(qué|que) está en reparto",
        "(mi|mis) (paquete|paquetes|pedido|pedidos|envío|envíos) (ha|han) salido (a|"
        "para) [el] reparto",
    ],
    "de": [
        "(ist|sind) (mein Paket|meine Pakete|meine Sendung|meine Sendungen|meine"
        " Lieferung|meine Lieferungen|meine Bestellung) in [der] Zustellung",
        "was ist [heute] in [der] Zustellung",
        "(welche|was für) (Pakete|Sendungen|Lieferungen) sind [heute] in [der]"
        " Zustellung",
        "ist (ein Paket|eine Sendung|etwas) [heute] in [der] Zustellung",
    ],
    "fr": [
        "(mon colis|mes colis|ma livraison|mes livraisons|ma commande|mes commandes)"
        " (est|sont) en [cours de] livraison",
        "(mon colis est-il|mes colis sont-ils|ma livraison est-elle|ma commande"
        " est-elle) en [cours de] livraison",
        "(est-ce qu'il y a|y a-t-il|il y a) (un colis|des colis|quelque chose) en"
        " [cours de] livraison",
        "qu'est-ce qui est en [cours de] livraison",
        "(quels colis|quelles livraisons) sont en [cours de] livraison",
    ],
    "it": [
        "(il mio pacco|i miei pacchi|la mia spedizione|le mie spedizioni|il mio"
        " ordine|i miei ordini) (è|sono) in consegna",
        "[che] cosa è in consegna",
        "(quali|che) (pacchi|spedizioni) sono in consegna",
        "(c'è|ci sono) (un pacco|pacchi|qualcosa) in consegna",
        "qualcosa è in consegna",
    ],
    "nl": [
        "(is|zijn) (mijn pakket|mijn pakketten|mijn pakje|mijn pakjes|mijn pakketje|"
        "mijn pakketjes|mijn bestelling|mijn bestellingen) in bezorging",
        "wat is er in bezorging",
        "(welke|wat voor) (pakketten|pakjes|pakketjes) (zijn|is) in bezorging",
        "is er (een pakket|een pakje|een pakketje|iets) in bezorging",
    ],
}
# "Is my parcel on its way?": what's still to come, not only what's out for
# delivery today.
_WAY_SENTENCES: Final[dict[str, list[str]]] = {
    "en": [
        "(is|are) (my|the|any) (parcel|parcels|package|packages|delivery|deliveries|"
        "order|orders) on (its|their|the) way",
        "[is] (there anything|anything|something) on (its|the) way",
        "(what|which) (parcels|packages|orders) are on (their|the) way",
    ],
    "pt": [
        "[a|as|o|os] (minha encomenda|minhas encomendas|meu pacote|meus pacotes|"
        "encomenda|encomendas) (está|estão|vem|vêm) a caminho",
        "(há|tenho|vem) [alguma|algumas|algum|alguns] (encomenda|encomendas|pacote|"
        "pacotes|coisa|algo) a caminho",
        "(que|quais) (encomendas|pacotes) (estão|vêm) a caminho",
    ],
    "es": [
        "(está|están) (mi paquete|mis paquetes|mi pedido|mis pedidos|mi envío|mis"
        " envíos) en camino",
        "(mi paquete|mis paquetes|mi pedido|mis pedidos|mi envío|mis envíos) (está|"
        "están|va|van|viene|vienen) en camino",
        "(hay|tengo) [algún|algunos] (paquete|paquetes|pedido|pedidos|envío|envíos|"
        "algo) en camino",
        "(qué|que|cuáles|cuales) (paquetes|pedidos|envíos) (están|vienen) en camino",
    ],
    "de": [
        "(ist|sind) (mein Paket|meine Pakete|meine Sendung|meine Sendungen|meine"
        " Lieferung|meine Lieferungen|meine Bestellung|meine Bestellungen)"
        " unterwegs",
        "(ist|sind) (ein Paket|Pakete|etwas) [für mich] unterwegs",
        "(welche|was für) (Pakete|Sendungen|Lieferungen) sind unterwegs",
    ],
    "fr": [
        "(mon colis|mes colis|ma livraison|mes livraisons|ma commande|mes commandes)"
        " (est|sont) en (route|chemin)",
        "(mon colis est-il|mes colis sont-ils|ma livraison est-elle|ma commande"
        " est-elle) en (route|chemin)",
        "(est-ce qu'il y a|y a-t-il|il y a) (un colis|des colis|quelque chose) en"
        " (route|chemin)",
        "(quels colis|quelles commandes) sont en (route|chemin)",
    ],
    "it": [
        "(il mio pacco|i miei pacchi|la mia spedizione|le mie spedizioni|il mio"
        " ordine|i miei ordini) (è|sono) in arrivo",
        "(c'è|ci sono) (un pacco|pacchi|qualcosa) in arrivo",
        "(quali|che) (pacchi|spedizioni|ordini) sono in arrivo",
    ],
    "nl": [
        "(is|zijn) (mijn pakket|mijn pakketten|mijn pakje|mijn pakjes|mijn pakketje|"
        "mijn pakketjes|mijn bestelling|mijn bestellingen) onderweg [naar mij|naar"
        " me]",
        "is er (een pakket|een pakje|een pakketje|iets) onderweg [naar mij|naar me]",
        "(welke|wat voor) (pakketten|pakjes|pakketjes) zijn onderweg",
    ],
}
# Words around a question that don't change it: "Hey, what's arriving today,
# please?". Before it, and after it.
_FILLERS: Final[dict[str, tuple[str, str]]] = {
    "en": (
        "hey|hi|ok|okay|so|please|tell me|can you tell me|do you know",
        "please|thanks|thank you",
    ),
    "pt": (
        "olá|ei|então|diz-me|diga-me|sabes|sabe|por favor",
        "por favor|obrigado|obrigada",
    ),
    "es": ("oye|hola|dime|sabes|por favor", "por favor|gracias"),
    "de": ("hey|hallo|sag mal|sag mir|weißt du|bitte", "bitte|danke"),
    "fr": (
        "dis|dis-moi|dites-moi|salut|s'il te plaît",
        "s'il te plaît|s'il vous plaît|merci",
    ),
    "it": ("ehi|ciao|dimmi|senti|sai|per favore", "per favore|grazie"),
    "nl": ("hé|hey|hoi|zeg|vertel me|weet je", "alsjeblieft|alstublieft|graag|bedankt"),
}


def _sentences() -> dict[str, dict[str, list[str]]]:
    """Return the templates by language and question."""
    found: dict[str, dict[str, list[str]]] = {}
    for lang, words in _DAY_WORDS.items():
        questions = found.setdefault(lang, {})
        for ask, word in words.items():
            questions[ask] = [
                *(sentence.replace("{day}", word) for sentence in _DAY_SENTENCES[lang]),
                *_ONE_DAY_SENTENCES.get(lang, {}).get(ask, ()),
            ]
        questions[OUT_NOW] = list(_OUT_SENTENCES[lang])
        questions[DAY_UPCOMING] = list(_WAY_SENTENCES[lang])
    return found


SENTENCES: Final[dict[str, dict[str, list[str]]]] = _sentences()


def _plain(text: str) -> str:
    """Return text without accents, as speech-to-text may give it: "amanha"."""
    return "".join(
        char
        for char in unicodedata.normalize("NFD", text)
        if not unicodedata.combining(char)
    )


def _triggers() -> dict[str, dict[str, list[str]]]:
    """Return what Assist matches: each template with its fillers, and
    without accents too.
    """
    found: dict[str, dict[str, list[str]]] = {}
    for lang, questions in SENTENCES.items():
        before, after = _FILLERS[lang]
        for ask, sentences in questions.items():
            templates = [f"[{before}] {sentence} [{after}]" for sentence in sentences]
            plain = [_plain(template) for template in templates]
            found.setdefault(lang, {})[ask] = [
                *templates,
                *(text for text in plain if text not in templates),
            ]
    return found


TRIGGERS: Final[dict[str, dict[str, list[str]]]] = _triggers()


@dataclass(frozen=True, slots=True)
class Phrases:
    """What an answer says, in one language."""

    and_: str
    out: str
    expected_today: str
    also_today: str
    delivered: str
    pickup: str
    expected_tomorrow: str
    nothing_today: str
    nothing_tomorrow: str
    nothing_out: str
    # What's still to come: after today and tomorrow, in {n} days.
    expected_in: str
    on_way: str
    also_on_way: str
    nothing_coming: str
    # Before Parcels has read its parcels after a start.
    starting: str
    window: str
    by: str
    from_: str
    attempt: str
    packages: str
    private_one: str
    private_many: str
    more: str
    unnamed: str
    at: str
    # A parcel waiting for pickup that can be collected only from a later
    # day: tomorrow, a weekday within a week, else a weekday and its day.
    from_tomorrow: str
    from_day: str
    from_date: str
    weekdays: tuple[str, str, str, str, str, str, str]


PHRASES: Final[dict[str, Phrases]] = {
    "en": Phrases(
        and_=" and ",
        out="Out for delivery: {list}.",
        expected_today="Expected today: {list}.",
        also_today="Also expected today: {list}.",
        delivered="Already delivered: {list}.",
        pickup="Waiting for pickup: {list}.",
        expected_tomorrow="Expected tomorrow: {list}.",
        nothing_today="Nothing is expected today.",
        nothing_tomorrow="Nothing is expected tomorrow.",
        nothing_out="No parcel is out for delivery.",
        expected_in="Expected in {n} days: {list}.",
        on_way="On the way: {list}.",
        also_on_way="Also on the way: {list}.",
        nothing_coming="No parcel is on its way.",
        starting="Parcels is still starting.",
        window="{start} to {end}",
        by="by {end}",
        from_="from {start}",
        attempt="next attempt",
        packages="{n} packages",
        private_one="1 private parcel",
        private_many="{n} private parcels",
        more="{n} more",
        unnamed="a parcel",
        at="{name} at {place}",
        from_tomorrow="from tomorrow",
        from_day="from {day}",
        from_date="from {day} {n}",
        weekdays=(
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ),
    ),
    "pt": Phrases(
        and_=" e ",
        out="Em distribuição: {list}.",
        expected_today="Previstas para hoje: {list}.",
        also_today="Também previstas para hoje: {list}.",
        delivered="Já entregues: {list}.",
        pickup="À espera de levantamento: {list}.",
        expected_tomorrow="Previstas para amanhã: {list}.",
        nothing_today="Não há entregas previstas para hoje.",
        nothing_tomorrow="Não há entregas previstas para amanhã.",
        nothing_out="Nenhuma encomenda está em distribuição.",
        expected_in="Previstas daqui a {n} dias: {list}.",
        on_way="A caminho: {list}.",
        also_on_way="Ainda a caminho: {list}.",
        nothing_coming="Nenhuma encomenda está a caminho.",
        starting="O Parcels ainda está a iniciar.",
        window="das {start} às {end}",
        by="até às {end}",
        from_="a partir das {start}",
        attempt="nova tentativa",
        packages="{n} volumes",
        private_one="1 encomenda privada",
        private_many="{n} encomendas privadas",
        more="mais {n}",
        unnamed="uma encomenda",
        at="{name} em {place}",
        from_tomorrow="a partir de amanhã",
        from_day="a partir de {day}",
        from_date="a partir de {day}, dia {n}",
        weekdays=(
            "segunda-feira",
            "terça-feira",
            "quarta-feira",
            "quinta-feira",
            "sexta-feira",
            "sábado",
            "domingo",
        ),
    ),
    "es": Phrases(
        and_=" y ",
        out="En reparto: {list}.",
        expected_today="Previstos para hoy: {list}.",
        also_today="También previstos para hoy: {list}.",
        delivered="Ya entregados: {list}.",
        pickup="Pendientes de recoger: {list}.",
        expected_tomorrow="Previstos para mañana: {list}.",
        nothing_today="No hay entregas previstas para hoy.",
        nothing_tomorrow="No hay entregas previstas para mañana.",
        nothing_out="Ningún paquete está en reparto.",
        expected_in="Previstos dentro de {n} días: {list}.",
        on_way="En camino: {list}.",
        also_on_way="Además, en camino: {list}.",
        nothing_coming="Ningún paquete está en camino.",
        starting="Parcels todavía se está iniciando.",
        window="de {start} a {end}",
        by="antes de las {end}",
        from_="desde las {start}",
        attempt="nuevo intento",
        packages="{n} bultos",
        private_one="1 paquete privado",
        private_many="{n} paquetes privados",
        more="{n} más",
        unnamed="un paquete",
        at="{name} en {place}",
        from_tomorrow="a partir de mañana",
        from_day="a partir del {day}",
        from_date="a partir del {day} {n}",
        weekdays=(
            "lunes",
            "martes",
            "miércoles",
            "jueves",
            "viernes",
            "sábado",
            "domingo",
        ),
    ),
    "de": Phrases(
        and_=" und ",
        out="In Zustellung: {list}.",
        expected_today="Heute erwartet: {list}.",
        also_today="Außerdem heute erwartet: {list}.",
        delivered="Bereits zugestellt: {list}.",
        pickup="Zur Abholung bereit: {list}.",
        expected_tomorrow="Morgen erwartet: {list}.",
        nothing_today="Für heute wird nichts erwartet.",
        nothing_tomorrow="Für morgen wird nichts erwartet.",
        nothing_out="Kein Paket ist in Zustellung.",
        expected_in="In {n} Tagen erwartet: {list}.",
        on_way="Unterwegs: {list}.",
        also_on_way="Ebenfalls unterwegs: {list}.",
        nothing_coming="Kein Paket ist unterwegs.",
        starting="Parcels startet noch.",
        window="{start} bis {end} Uhr",
        by="bis {end} Uhr",
        from_="ab {start} Uhr",
        attempt="neuer Zustellversuch",
        packages="{n} Pakete",
        private_one="1 privates Paket",
        private_many="{n} private Pakete",
        more="{n} weitere",
        unnamed="ein Paket",
        at="{name} bei {place}",
        from_tomorrow="ab morgen",
        from_day="ab {day}",
        from_date="ab {day}, dem {n}.",
        weekdays=(
            "Montag",
            "Dienstag",
            "Mittwoch",
            "Donnerstag",
            "Freitag",
            "Samstag",
            "Sonntag",
        ),
    ),
    "fr": Phrases(
        and_=" et ",
        out="En cours de livraison : {list}.",
        expected_today="Attendus aujourd'hui : {list}.",
        also_today="Également attendus aujourd'hui : {list}.",
        delivered="Déjà livrés : {list}.",
        pickup="À retirer : {list}.",
        expected_tomorrow="Attendus demain : {list}.",
        nothing_today="Aucune livraison n'est prévue aujourd'hui.",
        nothing_tomorrow="Aucune livraison n'est prévue demain.",
        nothing_out="Aucun colis n'est en cours de livraison.",
        expected_in="Attendus dans {n} jours : {list}.",
        on_way="En route : {list}.",
        also_on_way="En route également : {list}.",
        nothing_coming="Aucun colis n'est en route.",
        starting="Parcels est encore en train de démarrer.",
        window="de {start} à {end}",
        by="avant {end}",
        from_="à partir de {start}",
        attempt="nouvelle tentative",
        packages="{n} colis",
        private_one="1 colis privé",
        private_many="{n} colis privés",
        more="{n} autres",
        unnamed="un colis",
        at="{name} à {place}",
        from_tomorrow="à partir de demain",
        from_day="à partir de {day}",
        from_date="à partir du {day} {n}",
        weekdays=(
            "lundi",
            "mardi",
            "mercredi",
            "jeudi",
            "vendredi",
            "samedi",
            "dimanche",
        ),
    ),
    "it": Phrases(
        and_=" e ",
        out="In consegna: {list}.",
        expected_today="Previsti per oggi: {list}.",
        also_today="Previsti anche per oggi: {list}.",
        delivered="Già consegnati: {list}.",
        pickup="Da ritirare: {list}.",
        expected_tomorrow="Previsti per domani: {list}.",
        nothing_today="Per oggi non è prevista nessuna consegna.",
        nothing_tomorrow="Per domani non è prevista nessuna consegna.",
        nothing_out="Nessun pacco è in consegna.",
        expected_in="Previsti tra {n} giorni: {list}.",
        on_way="In arrivo: {list}.",
        also_on_way="Inoltre in arrivo: {list}.",
        nothing_coming="Nessun pacco è in arrivo.",
        starting="Parcels si sta ancora avviando.",
        window="dalle {start} alle {end}",
        by="entro le {end}",
        from_="dalle {start}",
        attempt="nuovo tentativo",
        packages="{n} colli",
        private_one="1 pacco privato",
        private_many="{n} pacchi privati",
        more="altri {n}",
        unnamed="un pacco",
        at="{name} presso {place}",
        from_tomorrow="da domani",
        from_day="da {day}",
        from_date="da {day} {n}",
        weekdays=(
            "lunedì",
            "martedì",
            "mercoledì",
            "giovedì",
            "venerdì",
            "sabato",
            "domenica",
        ),
    ),
    "nl": Phrases(
        and_=" en ",
        out="In bezorging: {list}.",
        expected_today="Vandaag verwacht: {list}.",
        also_today="Ook vandaag verwacht: {list}.",
        delivered="Al bezorgd: {list}.",
        pickup="Klaar om op te halen: {list}.",
        expected_tomorrow="Morgen verwacht: {list}.",
        nothing_today="Er wordt vandaag niets verwacht.",
        nothing_tomorrow="Er wordt morgen niets verwacht.",
        nothing_out="Er is geen pakket in bezorging.",
        expected_in="Over {n} dagen verwacht: {list}.",
        on_way="Onderweg: {list}.",
        also_on_way="Verder onderweg: {list}.",
        nothing_coming="Er is geen pakket onderweg.",
        starting="Parcels wordt nog gestart.",
        window="{start} tot {end}",
        by="voor {end}",
        from_="vanaf {start}",
        attempt="nieuwe poging",
        packages="{n} pakketten",
        private_one="1 privépakket",
        private_many="{n} privépakketten",
        more="nog {n}",
        unnamed="een pakket",
        at="{name} bij {place}",
        from_tomorrow="vanaf morgen",
        from_day="vanaf {day}",
        from_date="vanaf {day} {n}",
        weekdays=(
            "maandag",
            "dinsdag",
            "woensdag",
            "donderdag",
            "vrijdag",
            "zaterdag",
            "zondag",
        ),
    ),
}


def _clip(text: str) -> str:
    """Return a name short enough to say, cut between words with one "…"."""
    text = " ".join(text.split())
    if len(text) <= MAX_NAME:
        return text
    cut = text[: MAX_NAME - 1]
    if (space := cut.rfind(" ")) >= MAX_NAME // 2:
        cut = cut[:space]
    return cut.rstrip(" ,;:.-\u2013\u2014\u00b7|(") + "…"


def _hm(value: time) -> str:
    return f"{value.hour:02d}:{value.minute:02d}"


def _when(line: Line, phrases: Phrases) -> str | None:
    """Return a line's time window as words, or None without one."""
    start, end = line.window_start, line.window_end
    if start and end and end > start:
        return phrases.window.format(start=_hm(start), end=_hm(end))
    if end:
        return phrases.by.format(end=_hm(end))
    if start:
        return phrases.from_.format(start=_hm(start))
    return None


def _from(day: date | None, today: date | None, phrases: Phrases) -> str | None:
    """Return from when a parcel waiting for pickup can be collected, or None.

    Only for a day later than ``today``: "from tomorrow", "from Monday"
    within a week, else "from Monday 28".
    """
    if day is None or today is None or day <= today:
        return None
    weekday = phrases.weekdays[day.weekday()]
    if day == today + timedelta(days=1):
        return phrases.from_tomorrow
    if day < today + timedelta(days=7):
        return phrases.from_day.format(day=weekday)
    return phrases.from_date.format(day=weekday, n=day.day)


def _labels(
    lines: list[Line],
    phrases: Phrases,
    *,
    windows: bool = True,
    today: date | None = None,
) -> list[str]:
    """Return what to call each line; alike lines are one, with their packages.

    Without ``windows``, as for parcels of several days, no time windows. A
    parcel waiting for pickup that can be collected only from a day later
    than ``today`` says from when.
    """
    keys: list[tuple[str, str | None, bool, str | None, str | None]] = []
    packages: dict[tuple[str, str | None, bool, str | None, str | None], int] = {}
    for line in lines:
        name = _clip(spoken_name(line.parcel) or phrases.unnamed)
        place = None
        if line.kind == KIND_PICKUP and line.parcel.state.pickup_point:
            place = _clip(line.parcel.state.pickup_point.split(",", 1)[0])
        when = _when(line, phrases) if windows else None
        since = _from(line.available_from, today, phrases)
        key = (name, when, line.kind == KIND_ATTEMPT, place, since)
        if key not in packages:
            keys.append(key)
            packages[key] = 0
        packages[key] += line.packages
    labels: list[str] = []
    for key in keys:
        name, when, attempt, place, since = key
        label = phrases.at.format(name=name, place=place) if place else name
        details = []
        if packages[key] > 1:
            details.append(phrases.packages.format(n=packages[key]))
        if when:
            details.append(when)
        if attempt:
            details.append(phrases.attempt)
        if since:
            details.append(since)
        if details:
            label = f"{label} ({', '.join(details)})"
        labels.append(label)
    return labels


def _join(items: list[str], phrases: Phrases, lang: str) -> str:
    """Join "A, B and C" in a language."""
    if len(items) == 1:
        return items[0]
    conjunction = phrases.and_
    # Spanish "y" becomes "e" before an "i" sound: "Zalando e IKEA".
    last = items[-1].casefold()
    if lang == "es" and (
        last.startswith("i")
        or (last.startswith("hi") and not last.startswith(("hia", "hie", "hio")))
    ):
        conjunction = " e "
    return f"{', '.join(items[:-1])}{conjunction}{items[-1]}"


def _listing(
    lines: list[Line],
    private: int,
    phrases: Phrases,
    lang: str,
    *,
    windows: bool = True,
    today: date | None = None,
) -> str | None:
    """Return the names of some lines and the private parcels, or None for none."""
    labels = _labels(lines, phrases, windows=windows, today=today)
    more = len(labels) - MAX_LISTED
    # "and 1 more" would take the room of the name it stands for.
    if more > 1:
        labels = [*labels[:MAX_LISTED], phrases.more.format(n=more)]
    if private == 1:
        labels.append(phrases.private_one)
    elif private > 1:
        labels.append(phrases.private_many.format(n=private))
    return _join(labels, phrases, lang) if labels else None


def _sentence(template: str, listing: str, **values: Any) -> str:
    """Return a sentence; a clipped name ends it with its "…" alone."""
    return template.format(list=listing, **values).replace("….", "…")


def _coming(found: Answer, phrases: Phrases, lang: str) -> str:
    """Return what's still to come: what's out for delivery today, what's
    expected next, the rest on its way, and what waits for pickup.

    Private parcels other than those out or waiting count with the rest:
    their day isn't told.
    """
    parts: list[str] = []
    if listing := _listing(
        found.of(KIND_OUT), found.private_of(KIND_OUT), phrases, lang
    ):
        parts.append(_sentence(phrases.out, listing))
    # A late parcel's day is past: it's on its way, not next.
    days = [
        line.day
        for line in found.of(KIND_EXPECTED, KIND_ATTEMPT)
        if line.day is not None and line.day >= found.today
    ]
    day = min(days, default=None)
    rest = [
        line
        for line in found.of(KIND_EXPECTED, KIND_ATTEMPT, KIND_WAY)
        if day is None or line.day != day
    ]
    if day is not None:
        if day == found.today:
            template = phrases.also_today if parts else phrases.expected_today
        elif day == found.today + timedelta(days=1):
            template = phrases.expected_tomorrow
        else:
            template = phrases.expected_in
        listing = _listing(
            [line for line in found.of(KIND_EXPECTED, KIND_ATTEMPT) if line.day == day],
            0,
            phrases,
            lang,
        )
        parts.append(_sentence(template, listing or "", n=(day - found.today).days))
    private = found.private_of(KIND_EXPECTED, KIND_ATTEMPT, KIND_WAY)
    if listing := _listing(rest, private, phrases, lang, windows=False):
        parts.append(
            _sentence(phrases.also_on_way if parts else phrases.on_way, listing)
        )
    if listing := _listing(
        found.of(KIND_PICKUP),
        found.private_of(KIND_PICKUP),
        phrases,
        lang,
        today=found.today,
    ):
        parts.append(_sentence(phrases.pickup, listing))
    return " ".join(parts) or phrases.nothing_coming


def spoken_answer(found: Answer, lang: str) -> str:
    """Return the answer to say, in a language of Parcels (English otherwise)."""
    phrases = PHRASES.get(lang, PHRASES["en"])

    def part(template: str, *kinds: str) -> str | None:
        listing = _listing(
            found.of(*kinds),
            found.private_of(*kinds),
            phrases,
            lang,
            today=found.today,
        )
        return _sentence(template, listing) if listing else None

    if found.ask == DAY_UPCOMING:
        return _coming(found, phrases, lang)
    if found.ask == OUT_NOW:
        return part(phrases.out, KIND_OUT) or phrases.nothing_out
    if found.ask == DAY_TOMORROW:
        expected = part(phrases.expected_tomorrow, KIND_EXPECTED, KIND_ATTEMPT)
        return expected or phrases.nothing_tomorrow
    parts: list[str] = []
    if out := part(phrases.out, KIND_OUT):
        parts.append(out)
    template = phrases.also_today if parts else phrases.expected_today
    if expected := part(template, KIND_EXPECTED, KIND_ATTEMPT):
        parts.append(expected)
    if delivered := part(phrases.delivered, KIND_DELIVERED):
        parts.append(delivered)
    if not parts:
        parts.append(phrases.nothing_today)
    if pickup := part(phrases.pickup, KIND_PICKUP):
        parts.append(pickup)
    return " ".join(parts)


type TriggerCallback = Callable[[Any, Any], Awaitable[str | None]]


def _trigger(hass: HomeAssistant, ask: str, lang: str) -> TriggerCallback:
    """Return the callback that answers one question in one language."""

    async def answer_sentence(user_input: Any, _result: Any) -> str | None:
        engine = get_engine(hass)
        if engine is None or not engine.started:
            return PHRASES.get(lang, PHRASES["en"]).starting
        context = getattr(user_input, "context", None)
        viewer = await async_viewer(hass, getattr(context, "user_id", None))
        found = answer(
            engine.data.parcels.values(),
            viewer,
            ask,
            dt_util.now(),
            data=engine.data,
        )
        return spoken_answer(found, lang)

    return answer_sentence


def _register(hass: HomeAssistant) -> list[CALLBACK_TYPE]:
    """Register the sentences; return how to unregister them."""
    try:
        from homeassistant.components.conversation.agent_manager import (
            get_agent_manager,
        )

        manager = get_agent_manager(hass)
        register = manager.register_trigger
    except Exception as err:  # the registry isn't a stable API
        _LOGGER.warning(
            "Assist sentences are unavailable in this Home Assistant: %s",
            type(err).__name__,
        )
        return []
    return [
        register(sentences, _trigger(hass, ask, lang))
        for lang, questions in TRIGGERS.items()
        for ask, sentences in questions.items()
    ]


@callback
def async_setup_sentences(hass: HomeAssistant) -> CALLBACK_TYPE:
    """Answer Parcels' sentences while the hub is loaded; return how to stop.

    When the conversation integration isn't loaded yet, the sentences are
    registered once it is.
    """
    unregister: list[CALLBACK_TYPE] = []

    @callback
    def _loaded(event: Event[Any]) -> None:
        if event.data.get(ATTR_COMPONENT) == CONVERSATION and not unregister:
            unregister.extend(_register(hass))

    unsub_loaded = hass.bus.async_listen(EVENT_COMPONENT_LOADED, _loaded)
    if CONVERSATION in hass.config.components:
        unregister.extend(_register(hass))

    @callback
    def _stop() -> None:
        unsub_loaded()
        while unregister:
            unregister.pop()()

    return _stop
