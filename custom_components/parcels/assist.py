"""Assist's answers about deliveries, in Parcels' 7 languages.

"What arrives today?", "What's coming tomorrow?", "Is my parcel out for
delivery?": sentence triggers of the conversation integration, so they
answer in any Assist pipeline, before its conversation agent (the default
one, or an LLM's), on phones, voice satellites and Siri's "Assist" prompt.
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
from datetime import time
import logging
from typing import Any, Final

from homeassistant.const import EVENT_COMPONENT_LOADED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.setup import ATTR_COMPONENT
from homeassistant.util import dt as dt_util

from .deliveries import (
    DAY_TODAY,
    DAY_TOMORROW,
    KIND_ATTEMPT,
    KIND_DELIVERED,
    KIND_EXPECTED,
    KIND_OUT,
    KIND_PICKUP,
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

# Sentence templates (hassil), by language and question.
SENTENCES: Final[dict[str, dict[str, list[str]]]] = {
    "en": {
        DAY_TODAY: [
            "what['s| is] (arriving|coming|being delivered|expected|due) today",
            "what (arrives|comes|is delivered|gets delivered) today",
            "(what|which) (parcels|packages|deliveries) (arrive|are arriving|are "
            "coming|are expected|are due|come) today",
            "(are there|do I have|have I got|is there|will I get) [any] (parcel|"
            "parcels|package|packages|delivery|deliveries) [arriving|coming|"
            "expected|due] today",
            "any (parcels|packages|deliveries) today",
            "what are [my|the] deliveries [for] today",
            "(is|are) (my|any) (parcel|parcels|package|packages) (arriving|coming|"
            "due) today",
        ],
        DAY_TOMORROW: [
            "what['s| is] (arriving|coming|being delivered|expected|due) tomorrow",
            "what (arrives|comes|is delivered|gets delivered) tomorrow",
            "(what|which) (parcels|packages|deliveries) (arrive|are arriving|are "
            "coming|are expected|are due|come) tomorrow",
            "(are there|do I have|have I got|is there|will I get) [any] (parcel|"
            "parcels|package|packages|delivery|deliveries) [arriving|coming|"
            "expected|due] tomorrow",
            "any (parcels|packages|deliveries) tomorrow",
            "what are [my|the] deliveries [for] tomorrow",
            "(is|are) (my|any) (parcel|parcels|package|packages) (arriving|coming|"
            "due) tomorrow",
        ],
        OUT_NOW: [
            "(is|are) (my|any|the) (parcel|parcels|package|packages|delivery|"
            "deliveries) out for delivery",
            "what['s| is] out for delivery",
            "(what|which) (parcels|packages) are out for delivery",
            "is (there anything|anything) out for delivery",
        ],
    },
    "pt": {
        DAY_TODAY: [
            "o que (chega|vai chegar|é entregue|vai ser entregue|recebo|vou "
            "receber) hoje",
            "(que|quais) (encomendas|pacotes|entregas) (chegam|vão chegar|estão "
            "previstas|estão previstos|são entregues|vão ser entregues|recebo|vou "
            "receber) hoje",
            "(há|tenho|existem) [alguma|algumas|algum|alguns] (encomenda|"
            "encomendas|pacote|pacotes|entrega|entregas) [para] hoje",
            "quais [são] as [minhas] entregas [de|para] hoje",
            "(chega|chegam|vem|vêm) [alguma|algumas|algum|alguns] (encomenda|"
            "encomendas|pacote|pacotes) hoje",
        ],
        DAY_TOMORROW: [
            "o que (chega|vai chegar|é entregue|vai ser entregue|recebo|vou "
            "receber) amanhã",
            "(que|quais) (encomendas|pacotes|entregas) (chegam|vão chegar|estão "
            "previstas|estão previstos|são entregues|vão ser entregues|recebo|vou "
            "receber) amanhã",
            "(há|tenho|existem) [alguma|algumas|algum|alguns] (encomenda|"
            "encomendas|pacote|pacotes|entrega|entregas) [para] amanhã",
            "quais [são] as [minhas] entregas [de|para] amanhã",
            "(chega|chegam|vem|vêm) [alguma|algumas|algum|alguns] (encomenda|"
            "encomendas|pacote|pacotes) amanhã",
        ],
        OUT_NOW: [
            "[a] (minha encomenda|minhas encomendas|meu pacote|meus pacotes) "
            "(está|estão) em (distribuição|rota de entrega)",
            "[as] (minhas encomendas|meus pacotes) estão em (distribuição|rota de "
            "entrega)",
            "[o] meu pacote está em (distribuição|rota de entrega)",
            "(há|tenho) [alguma|algumas|algum|alguns] (encomenda|encomendas|"
            "pacote|pacotes) em (distribuição|rota de entrega)",
            "o que está em (distribuição|rota de entrega)",
            "(que|quais) (encomendas|pacotes) estão em (distribuição|rota de entrega)",
        ],
    },
    "es": {
        DAY_TODAY: [
            "(qué|que) (llega|me llega|va a llegar|se entrega|me entregan|recibo) hoy",
            "(qué|que|cuáles|cuales) (paquetes|pedidos|envíos|entregas) (llegan|me "
            "llegan|van a llegar|se entregan|están previstos|están previstas) hoy",
            "(hay|tengo) [algún|alguna|algunos|algunas] (paquete|paquetes|pedido|"
            "pedidos|envío|envíos|entrega|entregas) [para] hoy",
            "(llega|llegan) [algún|algunos] (paquete|paquetes|pedido|pedidos) hoy",
        ],
        DAY_TOMORROW: [
            "(qué|que) (llega|me llega|va a llegar|se entrega|me entregan|recibo) "
            "mañana",
            "(qué|que|cuáles|cuales) (paquetes|pedidos|envíos|entregas) (llegan|me "
            "llegan|van a llegar|se entregan|están previstos|están previstas) "
            "mañana",
            "(hay|tengo) [algún|alguna|algunos|algunas] (paquete|paquetes|pedido|"
            "pedidos|envío|envíos|entrega|entregas) [para] mañana",
            "(llega|llegan) [algún|algunos] (paquete|paquetes|pedido|pedidos) mañana",
        ],
        OUT_NOW: [
            "(está|están) (mi paquete|mis paquetes|mi pedido|mis pedidos|mi envío|"
            "mis envíos) en reparto",
            "(mi paquete|mis paquetes|mi pedido|mis pedidos|mi envío|mis envíos) "
            "(está|están|va|van) en reparto",
            "(qué|que|cuáles|cuales) (paquetes|pedidos|envíos) (está|están) en reparto",
            "(hay|tengo) [algún] (paquete|pedido|envío|algo) en reparto",
            "(qué|que) está en reparto",
        ],
    },
    "de": {
        DAY_TODAY: [
            "was (kommt|wird) heute [an|geliefert|zugestellt]",
            "(welche|was für) (Pakete|Lieferungen|Sendungen) (kommen|werden) heute "
            "[an|geliefert|zugestellt]",
            "(kommt|kommen) heute [ein|eine] (Paket|Pakete|Lieferung|Lieferungen|"
            "Sendung|Sendungen)",
            "(gibt es|habe ich|hab ich|bekomme ich|kriege ich) heute [ein|eine] "
            "(Paket|Pakete|Lieferung|Lieferungen|Sendung|Sendungen)",
            "(gibt es|habe ich) (Pakete|Lieferungen|Sendungen) für heute",
        ],
        DAY_TOMORROW: [
            "was (kommt|wird) morgen [an|geliefert|zugestellt]",
            "(welche|was für) (Pakete|Lieferungen|Sendungen) (kommen|werden) morgen "
            "[an|geliefert|zugestellt]",
            "(kommt|kommen) morgen [ein|eine] (Paket|Pakete|Lieferung|Lieferungen|"
            "Sendung|Sendungen)",
            "(gibt es|habe ich|hab ich|bekomme ich|kriege ich) morgen [ein|eine] "
            "(Paket|Pakete|Lieferung|Lieferungen|Sendung|Sendungen)",
            "(gibt es|habe ich) (Pakete|Lieferungen|Sendungen) für morgen",
        ],
        OUT_NOW: [
            "(ist|sind) (mein Paket|meine Pakete|meine Sendung|meine Sendungen|"
            "meine Lieferung|meine Lieferungen) in [der] Zustellung",
            "was ist in [der] Zustellung",
            "(welche|was für) (Pakete|Sendungen|Lieferungen) sind in [der] Zustellung",
            "ist (ein Paket|eine Sendung|etwas) in [der] Zustellung",
        ],
    },
    "fr": {
        DAY_TODAY: [
            "qu'est-ce qui (arrive|est livré|sera livré|va arriver) aujourd'hui",
            "qu'est-ce que (je reçois|je vais recevoir) aujourd'hui",
            "(quels|quelles) (colis|livraisons) (arrivent|vont arriver|sont "
            "prévus|sont prévues|sont attendus|sont attendues) aujourd'hui",
            "(est-ce que j'ai|ai-je|y a-t-il|est-ce qu'il y a|il y a|j'ai) (un "
            "colis|des colis|une livraison|des livraisons) aujourd'hui",
            "quelles sont [les|mes] livraisons (d'aujourd'hui|pour aujourd'hui)",
            "(un colis|des colis) (arrive|arrivent) aujourd'hui",
        ],
        DAY_TOMORROW: [
            "qu'est-ce qui (arrive|est livré|sera livré|va arriver) demain",
            "qu'est-ce que (je reçois|je vais recevoir) demain",
            "(quels|quelles) (colis|livraisons) (arrivent|vont arriver|sont "
            "prévus|sont prévues|sont attendus|sont attendues) demain",
            "(est-ce que j'ai|ai-je|y a-t-il|est-ce qu'il y a|il y a|j'ai) (un "
            "colis|des colis|une livraison|des livraisons) demain",
            "quelles sont [les|mes] livraisons (de|pour) demain",
            "(un colis|des colis) (arrive|arrivent) demain",
        ],
        OUT_NOW: [
            "(mon colis|mes colis|ma livraison|mes livraisons) (est|sont) en "
            "[cours de] livraison",
            "(est-ce qu'il y a|y a-t-il|il y a) (un colis|des colis|quelque "
            "chose) en cours de livraison",
            "qu'est-ce qui est en cours de livraison",
            "(quels colis|quelles livraisons) sont en cours de livraison",
        ],
    },
    "it": {
        DAY_TODAY: [
            "[che] cosa (arriva|mi arriva|viene consegnato|verrà consegnato|"
            "ricevo) oggi",
            "(quali|che) (pacchi|consegne|spedizioni|ordini) (arrivano|mi "
            "arrivano|arriveranno|sono previsti|sono previste|vengono consegnati) "
            "oggi",
            "(ci sono|ho) [dei|delle] (pacchi|consegne|spedizioni) [per] oggi",
            "(arriva|arrivano) (qualcosa|qualche pacco|dei pacchi|pacchi) oggi",
            "c'è (un pacco|una consegna|qualcosa) [per] oggi",
        ],
        DAY_TOMORROW: [
            "[che] cosa (arriva|mi arriva|viene consegnato|verrà consegnato|"
            "ricevo) domani",
            "(quali|che) (pacchi|consegne|spedizioni|ordini) (arrivano|mi "
            "arrivano|arriveranno|sono previsti|sono previste|vengono consegnati) "
            "domani",
            "(ci sono|ho) [dei|delle] (pacchi|consegne|spedizioni) [per] domani",
            "(arriva|arrivano) (qualcosa|qualche pacco|dei pacchi|pacchi) domani",
            "c'è (un pacco|una consegna|qualcosa) [per] domani",
        ],
        OUT_NOW: [
            "(il mio pacco|i miei pacchi|la mia spedizione|le mie spedizioni|il "
            "mio ordine|i miei ordini) (è|sono) in consegna",
            "[che] cosa è in consegna",
            "(quali|che) (pacchi|spedizioni) sono in consegna",
            "(c'è|ci sono) (un pacco|pacchi|qualcosa) in consegna",
        ],
    },
    "nl": {
        DAY_TODAY: [
            "wat (komt|wordt) [er] vandaag [bezorgd|binnen|geleverd]",
            "(welke|wat voor) (pakketten|pakjes|bezorgingen|leveringen|"
            "bestellingen) (komen|worden) [er] vandaag [bezorgd|binnen|geleverd]",
            "(komt|komen) er vandaag (een pakket|pakketten|een pakje|pakjes|iets)",
            "(heb ik|zijn er|krijg ik) vandaag (een pakket|pakketten|een pakje|"
            "pakjes|bezorgingen)",
            "(heb ik|zijn er) (pakketten|pakjes|bezorgingen) voor vandaag",
            "wordt er vandaag (iets|een pakket|een pakje) bezorgd",
        ],
        DAY_TOMORROW: [
            "wat (komt|wordt) [er] morgen [bezorgd|binnen|geleverd]",
            "(welke|wat voor) (pakketten|pakjes|bezorgingen|leveringen|"
            "bestellingen) (komen|worden) [er] morgen [bezorgd|binnen|geleverd]",
            "(komt|komen) er morgen (een pakket|pakketten|een pakje|pakjes|iets)",
            "(heb ik|zijn er|krijg ik) morgen (een pakket|pakketten|een pakje|"
            "pakjes|bezorgingen)",
            "(heb ik|zijn er) (pakketten|pakjes|bezorgingen) voor morgen",
            "wordt er morgen (iets|een pakket|een pakje) bezorgd",
        ],
        OUT_NOW: [
            "(is|zijn) (mijn pakket|mijn pakketten|mijn pakje|mijn pakjes|mijn "
            "bestelling|mijn bestellingen) (in bezorging|onderweg naar mij|"
            "onderweg naar me)",
            "wat is er in bezorging",
            "(welke|wat voor) (pakketten|pakjes) (zijn|is) in bezorging",
            "is er (een pakket|een pakje|iets) in bezorging",
        ],
    },
}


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
    ),
}


def _clip(text: str) -> str:
    text = " ".join(text.split())
    if len(text) > MAX_NAME:
        text = text[: MAX_NAME - 1].rstrip() + "…"
    return text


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


def _labels(lines: list[Line], phrases: Phrases) -> list[str]:
    """Return what to call each line; alike lines are one, with their packages."""
    keys: list[tuple[str, str | None, bool, str | None]] = []
    packages: dict[tuple[str, str | None, bool, str | None], int] = {}
    for line in lines:
        name = _clip(spoken_name(line.parcel) or phrases.unnamed)
        place = None
        if line.kind == KIND_PICKUP and line.parcel.state.pickup_point:
            place = _clip(line.parcel.state.pickup_point.split(",", 1)[0])
        key = (name, _when(line, phrases), line.kind == KIND_ATTEMPT, place)
        if key not in packages:
            keys.append(key)
            packages[key] = 0
        packages[key] += line.packages
    labels: list[str] = []
    for key in keys:
        name, when, attempt, place = key
        label = phrases.at.format(name=name, place=place) if place else name
        details = []
        if packages[key] > 1:
            details.append(phrases.packages.format(n=packages[key]))
        if when:
            details.append(when)
        if attempt:
            details.append(phrases.attempt)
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
    lines: list[Line], private: int, phrases: Phrases, lang: str
) -> str | None:
    """Return the names of some lines and the private parcels, or None for none."""
    labels = _labels(lines, phrases)
    more = len(labels) - MAX_LISTED
    # "and 1 more" would take the room of the name it stands for.
    if more > 1:
        labels = [*labels[:MAX_LISTED], phrases.more.format(n=more)]
    if private == 1:
        labels.append(phrases.private_one)
    elif private > 1:
        labels.append(phrases.private_many.format(n=private))
    return _join(labels, phrases, lang) if labels else None


def spoken_answer(found: Answer, lang: str) -> str:
    """Return the answer to say, in a language of Parcels (English otherwise)."""
    phrases = PHRASES.get(lang, PHRASES["en"])

    def part(template: str, *kinds: str) -> str | None:
        listing = _listing(found.of(*kinds), found.private_of(*kinds), phrases, lang)
        return template.format(list=listing) if listing else None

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
            return None
        context = getattr(user_input, "context", None)
        viewer = await async_viewer(hass, getattr(context, "user_id", None))
        found = answer(engine.data.parcels.values(), viewer, ask, dt_util.now())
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
        for lang, questions in SENTENCES.items()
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
