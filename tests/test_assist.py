"""Tests for Assist's answers about deliveries and the LLM tool."""

from __future__ import annotations

from datetime import date

from freezegun.api import FrozenDateTimeFactory
from hassil import Intents, recognize_all
from homeassistant.auth.models import User
from homeassistant.components import conversation
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import llm
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant.common import MockUser

from custom_components.parcels.assist import SENTENCES, TRIGGERS, spoken_answer
from custom_components.parcels.const import CONF_ITEM_NAMES, ParcelStatus
from custom_components.parcels.deliveries import DAY_TODAY, DAY_UPCOMING, answer
from custom_components.parcels.engine import ParcelsEngine
from custom_components.parcels.llm import async_get_tools
from custom_components.parcels.models import Parcel
from custom_components.parcels.parsers.base import Eta
from custom_components.parcels.views import SYSTEM_VIEWER

from .common import OTHER_OWNER, add_hub, async_setup_parcels
from .test_deliveries import TODAY, TOMORROW, nov, on, parcel

S = ParcelStatus
NOW = "2026-11-17 10:00:00+00:00"
PICKUP = "Cacifo Saldanha, Avenida Exemplo 1, 1050-001 Lisboa"


@pytest.fixture(autouse=True)
async def lisbon(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Run the tests on Tuesday 17 November 2026 at 10:00, in Lisbon."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Lisbon")


@pytest.fixture
async def sam(hass: HomeAssistant) -> User:
    """Return Sam, who is not an administrator."""
    return await hass.auth.async_create_user("Sam")


@pytest.fixture
async def engine(
    hass: HomeAssistant, hass_admin_user: MockUser, sam: User
) -> ParcelsEngine:
    """Load Assist, then the hub, with the day's parcels.

    Alex, the administrator, is person.alex; Sam is person.sam, and owns a
    private parcel expected today.
    """
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "conversation", {})
    assert await async_setup_component(
        hass,
        "person",
        {
            "person": [
                {"id": "alex", "name": "Alex", "user_id": hass_admin_user.id},
                {"id": "sam", "name": "Sam", "user_id": sam.id},
            ]
        },
    )
    add_hub(hass)
    loaded = await async_setup_parcels(hass)
    for item in (
        parcel("out", S.OUT_FOR_DELIVERY, on(TODAY, 13, 14), when=nov(17, 7)),
        parcel("ikea", eta=on(TODAY), merchant="IKEA", carrier="gls"),
        parcel(
            "secret",
            eta=on(TODAY),
            merchant="Secret Shop",
            private=True,
            owners=(OTHER_OWNER,),
        ),
        parcel("done", S.DELIVERED, when=nov(17, 8), merchant="Fnac"),
        parcel(
            "ready",
            S.READY_FOR_PICKUP,
            merchant=None,
            carrier="ctt",
            pickup_point=PICKUP,
        ),
        parcel("amazon1", eta=on(TOMORROW, 9, 12), merchant="Amazon", carrier="amazon"),
        parcel("amazon2", eta=on(TOMORROW, 9, 12), merchant="Amazon", carrier="amazon"),
        parcel(
            "retry",
            S.ATTEMPTED,
            when=nov(17, 9),
            merchant="Leroy Merlin",
            next_attempt=TOMORROW,
        ),
    ):
        loaded.data.parcels[item.id] = item
    return loaded


async def ask(
    hass: HomeAssistant, text: str, language: str, user: User | None = None
) -> str:
    """Ask Assist's default agent, as ``user`` or as a voice satellite."""
    result = await conversation.async_converse(
        hass,
        text,
        None,
        Context(user_id=user.id if user else None),
        language,
    )
    return str(result.response.speech["plain"]["speech"])


TODAY_ANSWERS = {
    "en": (
        "What's arriving today?",
        "Out for delivery: Zalando (13:00 to 14:00). Also expected today: IKEA."
        " Already delivered: Fnac. Waiting for pickup: CTT at Cacifo Saldanha.",
    ),
    "pt": (
        "O que chega hoje?",
        "Em distribuição: Zalando (das 13:00 às 14:00). Também previstas para hoje:"
        " IKEA. Já entregues: Fnac. À espera de levantamento: CTT em Cacifo"
        " Saldanha.",
    ),
    "es": (
        "¿Qué llega hoy?",
        "En reparto: Zalando (de 13:00 a 14:00). También previstos para hoy: IKEA."
        " Ya entregados: Fnac. Pendientes de recoger: CTT en Cacifo Saldanha.",
    ),
    "de": (
        "Was kommt heute?",
        "In Zustellung: Zalando (13:00 bis 14:00 Uhr). Außerdem heute erwartet:"
        " IKEA. Bereits zugestellt: Fnac. Zur Abholung bereit: CTT bei Cacifo"
        " Saldanha.",
    ),
    "fr": (
        "Qu'est-ce qui arrive aujourd'hui ?",
        "En cours de livraison : Zalando (de 13:00 à 14:00). Également attendus"
        " aujourd'hui : IKEA. Déjà livrés : Fnac. À retirer : CTT à Cacifo"
        " Saldanha.",
    ),
    "it": (
        "Cosa arriva oggi?",
        "In consegna: Zalando (dalle 13:00 alle 14:00). Previsti anche per oggi:"
        " IKEA. Già consegnati: Fnac. Da ritirare: CTT presso Cacifo Saldanha.",
    ),
    "nl": (
        "Wat komt er vandaag?",
        "In bezorging: Zalando (13:00 tot 14:00). Ook vandaag verwacht: IKEA. Al"
        " bezorgd: Fnac. Klaar om op te halen: CTT bij Cacifo Saldanha.",
    ),
}


@pytest.mark.parametrize("language", list(TODAY_ANSWERS))
async def test_what_arrives_today_in_each_language(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, language: str
) -> None:
    """Out for delivery, expected, delivered and waiting, in the question's
    language: Sam's private parcel isn't Alex's to hear of.
    """
    question, expected = TODAY_ANSWERS[language]
    assert await ask(hass, question, language, hass_admin_user) == expected


ON_ITS_WAY = {
    "en": (
        "Is my package on its way?",
        "Out for delivery: Zalando (13:00 to 14:00). Also expected today: IKEA. Also on"
        " the way: Amazon (2 packages) and Leroy Merlin (next attempt). Waiting for"
        " pickup: CTT at Cacifo Saldanha.",
    ),
    "pt": (
        "A minha encomenda está a caminho?",
        "Em distribuição: Zalando (das 13:00 às 14:00). Também previstas para hoje:"
        " IKEA. Ainda a caminho: Amazon (2 volumes) e Leroy Merlin (nova tentativa)."
        " À espera de levantamento: CTT em Cacifo Saldanha.",
    ),
    "es": (
        "¿Está mi paquete en camino?",
        "En reparto: Zalando (de 13:00 a 14:00). También previstos para hoy: IKEA."
        " Además, en camino: Amazon (2 bultos) y Leroy Merlin (nuevo intento)."
        " Pendientes de recoger: CTT en Cacifo Saldanha.",
    ),
    "de": (
        "Ist mein Paket unterwegs?",
        "In Zustellung: Zalando (13:00 bis 14:00 Uhr). Außerdem heute erwartet: IKEA."
        " Ebenfalls unterwegs: Amazon (2 Pakete) und Leroy Merlin (neuer"
        " Zustellversuch). Zur Abholung bereit: CTT bei Cacifo Saldanha.",
    ),
    "fr": (
        "Mon colis est-il en route ?",
        "En cours de livraison : Zalando (de 13:00 à 14:00). Également attendus"
        " aujourd'hui : IKEA. En route également : Amazon (2 colis) et Leroy Merlin"
        " (nouvelle tentative). À retirer : CTT à Cacifo Saldanha.",
    ),
    "it": (
        "Il mio pacco è in arrivo?",
        "In consegna: Zalando (dalle 13:00 alle 14:00). Previsti anche per oggi: IKEA."
        " Inoltre in arrivo: Amazon (2 colli) e Leroy Merlin (nuovo tentativo). Da"
        " ritirare: CTT presso Cacifo Saldanha.",
    ),
    "nl": (
        "Is mijn pakket onderweg?",
        "In bezorging: Zalando (13:00 tot 14:00). Ook vandaag verwacht: IKEA. Verder"
        " onderweg: Amazon (2 pakketten) en Leroy Merlin (nieuwe poging). Klaar om op"
        " te halen: CTT bij Cacifo Saldanha.",
    ),
}


@pytest.mark.parametrize("language", sorted(ON_ITS_WAY))
async def test_whats_on_its_way_in_each_language(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, language: str
) -> None:
    """Whether a parcel is on its way asks what's still to come: what's out
    for delivery today, what's expected next, the rest on its way and what
    waits for pickup, not only what's out for delivery.
    """
    question, expected = ON_ITS_WAY[language]
    assert await ask(hass, question, language, hass_admin_user) == expected


async def test_answers_for_who_asks(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, sam: User
) -> None:
    """Sam hears his private parcel counted; a voice satellite, without a
    user, doesn't hear of it. Tomorrow: Amazon's two parcels are one, then
    the next attempt.
    """
    assert await ask(hass, "Is my parcel out for delivery?", "en", sam) == (
        "Out for delivery: Zalando (13:00 to 14:00)."
    )
    assert (await ask(hass, "What arrives today?", "en", sam)).startswith(
        "Out for delivery: Zalando (13:00 to 14:00). Also expected today: IKEA and"
        " 1 private parcel."
    )
    assert "private" not in await ask(hass, "What arrives today?", "en")
    assert await ask(hass, "What's coming tomorrow?", "en", sam) == (
        "Expected tomorrow: Amazon (2 packages, 09:00 to 12:00) and Leroy Merlin"
        " (next attempt)."
    )
    for parcel_id in ("out", "ikea", "secret", "done"):
        del engine.data.parcels[parcel_id]
    assert await ask(hass, "Is anything out for delivery?", "en", sam) == (
        "No parcel is out for delivery."
    )
    assert await ask(hass, "Was kommt heute?", "de", sam) == (
        "Für heute wird nichts erwartet. Zur Abholung bereit: CTT bei Cacifo Saldanha."
    )


async def test_what_assist_hears_and_says(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser
) -> None:
    """Words around a question and missing accents don't change it, and a
    code kept in a pickup point's name isn't said. Before Parcels has read
    its parcels, Assist says it's starting, rather than "Done".
    """
    for language, question in (
        ("en", "Hey, what's arriving today, please?"),
        ("pt", "Diz-me, o que chega hoje?"),
        ("es", "Que llega hoy"),
    ):
        assert (
            await ask(hass, question, language, hass_admin_user)
            == (TODAY_ANSWERS[language][1])
        )
    assert await ask(hass, "O que chega amanha?", "pt", hass_admin_user) == (
        "Previstas para amanhã: Amazon (2 volumes, das 09:00 às 12:00) e Leroy"
        " Merlin (nova tentativa)."
    )
    ready = engine.data.parcels["ready"]
    ready.origins["o1"].pickup_point = "Cacifo Sol PIN 4829"
    ready.touch(nov(17, 10))
    spoken = await ask(hass, "What's arriving today?", "en", hass_admin_user)
    assert spoken.endswith("Waiting for pickup: CTT at Cacifo Sol.")
    engine._started = False
    assert await ask(hass, "What's arriving today?", "en") == (
        "Parcels is still starting."
    )
    assert await ask(hass, "O que chega hoje?", "pt") == (
        "O Parcels ainda está a iniciar."
    )


async def test_sentences_end_with_the_hub(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser
) -> None:
    """Unloaded, the hub stops answering."""
    assert await hass.config_entries.async_unload(engine.entry.entry_id)
    assert "Zalando" not in await ask(
        hass, "What's arriving today?", "en", hass_admin_user
    )


async def test_the_llm_tool(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, sam: User
) -> None:
    """The Assist API offers the tool, which answers for who the agent talks
    to; item names only with the option, and never tracking numbers.
    """

    def context(user: User | None) -> llm.LLMContext:
        return llm.LLMContext(
            platform="test",
            context=Context(user_id=user.id if user else None),
            language="en",
            assistant=conversation.DOMAIN,
            device_id=None,
        )

    api = await llm.async_get_api(hass, llm.LLM_API_ASSIST, context(sam))
    (tool,) = (tool for tool in api.tools if tool.name == "parcels__get_deliveries")
    assert tool.integration == "parcels"
    assert tool.annotations.read_only
    result = await api.async_call_tool(
        llm.ToolInput("parcels__get_deliveries", {"day": "today"})
    )
    assert not result.error
    data = result.data
    assert [item["id"] for item in data["parcels"]] == [
        "out",
        "ikea",
        "done",
        "ready",
    ]
    assert data["private_parcels"] == 1
    assert "items" not in data["parcels"][0]
    assert not any(
        key.startswith("tracking") for item in data["parcels"] for key in item
    )

    admin = await llm.async_get_api(hass, llm.LLM_API_ASSIST, context(hass_admin_user))
    result = await admin.async_call_tool(llm.ToolInput("parcels__get_deliveries", {}))
    assert result.data["day"] == "upcoming"
    assert result.data["private_parcels"] == 0

    hass.config_entries.async_update_entry(
        engine.entry, options={**engine.entry.options, CONF_ITEM_NAMES: True}
    )
    result = await admin.async_call_tool(
        llm.ToolInput("parcels__get_deliveries", {"day": "tomorrow"})
    )
    assert result.data["parcels"][0]["items"] == []
    assert not any(key.startswith("tracking") for key in result.data["parcels"][0])
    assert async_get_tools(hass, context(sam), llm.LLM_API_HOME_ASSISTANT) is None


# Questions that must be answered as a question of their language, and no other.
SAMPLES: dict[str, dict[str, list[str]]] = {
    "en": {
        "today": [
            "What's arriving today?",
            "What arrives today?",
            "Which parcels are arriving today?",
            "Do I have any deliveries today?",
            "Are there any packages coming today?",
            "Any parcels today?",
            "What are my deliveries today?",
            "Is my parcel arriving today?",
            "What is being delivered today?",
            "Do I have a delivery today?",
            "Is anything arriving today?",
            "Is there a parcel for me today?",
            "Anything arriving today?",
            "What deliveries do I have today?",
            "Will I get a package today?",
            "Am I getting any parcels today?",
            "What is due to arrive today?",
            "Hey, what's arriving today?",
            "What's arriving today please?",
            "Tell me what's arriving today",
        ],
        "tomorrow": [
            "What's coming tomorrow?",
            "What arrives tomorrow?",
            "Do I have any parcels tomorrow?",
            "Which packages are expected tomorrow?",
            "What are the deliveries for tomorrow?",
            "Is anything arriving tomorrow?",
        ],
        "out_now": [
            "Is my parcel out for delivery?",
            "What's out for delivery?",
            "Are any packages out for delivery?",
            "Which parcels are out for delivery?",
            "Is anything out for delivery?",
            "Is anything out for delivery today?",
        ],
        "upcoming": [
            "Is my package on its way?",
            "Are my parcels on their way?",
            "Is anything on its way?",
            "Which parcels are on their way?",
        ],
    },
    "pt": {
        "today": [
            "O que chega hoje?",
            "Que encomendas chegam hoje?",
            "Há alguma encomenda para hoje?",
            "Tenho entregas hoje?",
            "Quais são as entregas de hoje?",
            "Chega alguma encomenda hoje?",
            "Quais pacotes chegam hoje?",
            "O que é que chega hoje?",
            "Recebo alguma encomenda hoje?",
            "Vou receber alguma encomenda hoje?",
            "Diz-me, o que chega hoje?",
            "O que chega hoje, por favor?",
        ],
        "tomorrow": [
            "O que chega amanhã?",
            "Que encomendas chegam amanhã?",
            "Há entregas para amanhã?",
            "Quais são as minhas entregas para amanhã?",
            "O que é que chega amanhã?",
            "O que chega amanha?",
        ],
        "out_now": [
            "A minha encomenda está em distribuição?",
            "Há alguma encomenda em distribuição?",
            "O que está em distribuição?",
            "Quais encomendas estão em distribuição?",
            "Meu pacote está em rota de entrega?",
            "Alguma encomenda está em distribuição?",
            "A encomenda já saiu para entrega?",
            "A minha encomenda esta em distribuicao?",
        ],
        "upcoming": [
            "A minha encomenda está a caminho?",
            "Tenho alguma encomenda a caminho?",
            "Quais encomendas estão a caminho?",
        ],
    },
    "es": {
        "today": [
            "¿Qué llega hoy?",
            "¿Qué paquetes llegan hoy?",
            "¿Hay algún paquete para hoy?",
            "¿Tengo entregas hoy?",
            "¿Llega algún pedido hoy?",
            "que llega hoy",
            "¿Me llega algo hoy?",
            "¿Llega algo hoy?",
            "Oye, ¿qué llega hoy?",
        ],
        "tomorrow": [
            "¿Qué llega mañana?",
            "¿Qué pedidos llegan mañana?",
            "¿Hay entregas para mañana?",
            "¿Me llega algo mañana?",
            "Que llega manana",
        ],
        "out_now": [
            "¿Está mi paquete en reparto?",
            "¿Mi pedido está en reparto?",
            "¿Qué paquetes están en reparto?",
            "¿Hay algo en reparto?",
            "¿Qué está en reparto?",
            "¿Mi pedido ha salido para reparto?",
            "Esta mi paquete en reparto",
        ],
        "upcoming": [
            "¿Está mi paquete en camino?",
            "¿Mi pedido viene en camino?",
            "¿Hay algo en camino?",
        ],
    },
    "de": {
        "today": [
            "Was kommt heute?",
            "Was kommt heute an?",
            "Was wird heute geliefert?",
            "Welche Pakete kommen heute?",
            "Kommt heute ein Paket?",
            "Habe ich heute Pakete?",
            "Gibt es Lieferungen für heute?",
            "Bekomme ich heute ein Paket?",
            "Kommt heute etwas?",
            "Was kommt heute für mich?",
            "Erwarte ich heute ein Paket?",
            "Sag mal, was kommt heute an?",
        ],
        "tomorrow": [
            "Kommt morgen etwas?",
            "Was wird morgen zugestellt?",
            "Welche Sendungen kommen morgen an?",
            "Kommen morgen Pakete?",
        ],
        "out_now": [
            "Ist mein Paket in Zustellung?",
            "Ist mein Paket in der Zustellung?",
            "Was ist in Zustellung?",
            "Welche Pakete sind in Zustellung?",
            "Ist etwas in Zustellung?",
            "Was ist heute in Zustellung?",
        ],
        "upcoming": [
            "Ist mein Paket unterwegs?",
            "Ist etwas für mich unterwegs?",
            "Welche Pakete sind unterwegs?",
        ],
    },
    "fr": {
        "today": [
            "Qu'est-ce qui arrive aujourd'hui ?",
            "Quels colis arrivent aujourd'hui ?",
            "Est-ce que je reçois un colis aujourd'hui ?",
            "Est-ce qu'un colis arrive aujourd'hui ?",
            "Quelles livraisons aujourd'hui ?",
            "Il y a un colis aujourd'hui ?",
            "Dis-moi, qu'est-ce qui arrive aujourd'hui ?",
            "Est-ce que j'ai un colis aujourd'hui ?",
            "Y a-t-il des livraisons aujourd'hui ?",
            "Quelles sont les livraisons d'aujourd'hui ?",
            "Des colis arrivent aujourd'hui ?",
        ],
        "tomorrow": [
            "Quels colis arrivent demain ?",
            "Ai-je une livraison demain ?",
            "Quelles sont mes livraisons pour demain ?",
        ],
        "out_now": [
            "Mon colis est en cours de livraison ?",
            "Mes colis sont en livraison ?",
            "Y a-t-il un colis en cours de livraison ?",
            "Qu'est-ce qui est en cours de livraison ?",
            "Quels colis sont en cours de livraison ?",
            "Mon colis est-il en cours de livraison ?",
            "Qu'est-ce qui est en livraison ?",
        ],
        "upcoming": [
            "Mon colis est en route ?",
            "Mon colis est-il en route ?",
            "Y a-t-il des colis en route ?",
        ],
    },
    "it": {
        "today": [
            "Cosa arriva oggi?",
            "Che cosa mi arriva oggi?",
            "Quali pacchi arrivano oggi?",
            "Ci sono consegne per oggi?",
            "Arriva qualcosa oggi?",
            "C'è un pacco per oggi?",
            "Ho pacchi in arrivo oggi?",
            "C'è qualche consegna oggi?",
            "Mi arriva un pacco oggi?",
        ],
        "tomorrow": [
            "Cosa arriva domani?",
            "Quali consegne sono previste domani?",
            "Ho dei pacchi domani?",
            "Mi arriva un pacco domani?",
        ],
        "out_now": [
            "Il mio pacco è in consegna?",
            "I miei pacchi sono in consegna?",
            "Cosa è in consegna?",
            "Quali pacchi sono in consegna?",
            "C'è qualcosa in consegna?",
            "Qualcosa è in consegna?",
            "Il mio pacco e in consegna",
        ],
        "upcoming": [
            "Il mio pacco è in arrivo?",
            "Ci sono pacchi in arrivo?",
            "Quali pacchi sono in arrivo?",
        ],
    },
    "nl": {
        "today": [
            "Wat komt er vandaag?",
            "Wat wordt er vandaag bezorgd?",
            "Welke pakketten komen vandaag?",
            "Komt er vandaag een pakket?",
            "Heb ik vandaag pakketten?",
            "Zijn er pakjes voor vandaag?",
            "Wordt er vandaag iets bezorgd?",
            "Krijg ik vandaag een pakketje?",
            "Worden er vandaag pakketten bezorgd?",
            "Heb ik vandaag een bezorging?",
            "Hé, wat komt er vandaag binnen?",
        ],
        "tomorrow": [
            "Welke pakjes worden morgen bezorgd?",
            "Komen er morgen pakketten?",
        ],
        "out_now": [
            "Is mijn pakket in bezorging?",
            "Wat is er in bezorging?",
            "Welke pakketten zijn in bezorging?",
            "Is er een pakket in bezorging?",
        ],
        "upcoming": [
            "Is mijn pakket onderweg?",
            "Is mijn pakket onderweg naar mij?",
            "Is mijn pakketje onderweg naar mij?",
            "Is er iets onderweg?",
            "Welke pakketten zijn onderweg?",
        ],
    },
}
# Questions that aren't about parcels, or may not be: none is taken. Most
# are the sources campaign's list on 0.3.0's first build.
UNRELATED = [
    "What's the weather today?",
    "Turn on the lights",
    "What time is it?",
    "Was kommt heute im Fernsehen?",
    "What is on my calendar today?",
    "Que horas são?",
    "Is the door locked?",
    "Wat is het weer vandaag?",
    # en
    "What's on today?",
    "Is it going to rain tomorrow?",
    "Who is coming today?",
    "What time does the delivery van come?",
    "Turn on the delivery light",
    "What's on my calendar today?",
    "What arrives in my calendar today?",
    "What's due today?",
    "What is due tomorrow?",
    "What's coming up today?",
    "What's expected today?",
    "What is expected tomorrow?",
    "What comes today?",
    "What's coming tomorrow on TV?",
    "Are there any meetings today?",
    "What's for dinner today?",
    "Any news today?",
    "Any reminders today?",
    "What's being delivered to the neighbours today?",
    "Is the pizza delivery coming?",
    "What's the delivery fee?",
    # pt
    "O que há hoje?",
    "Como está o tempo hoje?",
    "Vai chover amanhã?",
    "Quem vem hoje?",
    "O que tenho hoje na agenda?",
    "O que recebo hoje?",
    "O que vou receber hoje?",
    "Acende a luz da entrada",
    "O que é entregue hoje no mercado?",
    "Tenho reuniões hoje?",
    "O que chega hoje ao cinema?",
    "Há novidades hoje?",
    "Quanto recebo hoje?",
    # es
    "¿Qué hay hoy?",
    "¿Qué tiempo hace hoy?",
    "¿Va a llover mañana?",
    "¿Quién viene hoy?",
    "¿Qué tengo hoy en el calendario?",
    "¿Qué recibo hoy?",
    "Enciende la luz de la entrada",
    "¿Qué llega hoy al cine?",
    "¿Tengo reuniones hoy?",
    "¿Qué me llega hoy por correo?",
    # de
    "Was ist heute los?",
    "Wie wird das Wetter heute?",
    "Regnet es morgen?",
    "Wer kommt heute?",
    "Was steht heute im Kalender?",
    "Was wird heute?",
    "Was wird morgen?",
    "Was kommt heute zum Abendessen?",
    "Mach das Licht im Flur an",
    "Habe ich heute Termine?",
    "Was kommt heute im Radio?",
    "Was wird heute gegessen?",
    # fr
    "Qu'est-ce qu'il y a aujourd'hui ?",
    "Quel temps fait-il aujourd'hui ?",
    "Est-ce qu'il va pleuvoir demain ?",
    "Qui vient aujourd'hui ?",
    "Qu'est-ce qui arrive aujourd'hui dans l'actualité ?",
    "Qu'est-ce que j'ai aujourd'hui dans mon agenda ?",
    "Allume la lumière de l'entrée",
    "Qu'est-ce qui se passe aujourd'hui ?",
    "Qu'est-ce que je reçois aujourd'hui comme salaire ?",
    "Qu'est-ce que je reçois aujourd'hui ?",
    # it
    "Cosa c'è oggi?",
    "Che tempo fa oggi?",
    "Pioverà domani?",
    "Chi viene oggi?",
    "C'è qualcosa oggi?",
    "C'è qualcosa per oggi?",
    "C'è qualcosa per domani?",
    "Cosa ho in agenda oggi?",
    "Accendi la luce dell'ingresso",
    "Cosa arriva oggi in edicola?",
    "Ho impegni oggi?",
    "Cosa ricevo oggi?",
    # nl
    "Wat is er vandaag?",
    "Wat voor weer wordt het vandaag?",
    "Gaat het morgen regenen?",
    "Wie komt er vandaag?",
    "Wat komt er vandaag op tv?",
    "Wat staat er vandaag in mijn agenda?",
    "Zet het licht in de gang aan",
    "Wat wordt het vandaag?",
    "Komt er vandaag iets op tv?",
    "Heb ik vandaag afspraken?",
]
# Taken as about parcels, though they may be about television or the day:
# a Known limit, kept for the people who ask so.
AMBIGUOUS = {
    "Was kommt morgen?": "de:tomorrow",
    "Qu'est-ce qui arrive demain ?": "fr:tomorrow",
    "Wat komt er morgen?": "nl:tomorrow",
}


def test_sentences_answer_their_question_only() -> None:
    """Each sample is one question of its language, as Assist matches them;
    other questions aren't.
    """
    parsed = Intents.from_dict(
        {
            "language": "en",
            "intents": {
                f"{lang}:{ask_id}": {"data": [{"sentences": sentences}]}
                for lang, questions in TRIGGERS.items()
                for ask_id, sentences in questions.items()
            },
        }
    )
    assert set(SAMPLES) == set(SENTENCES) == set(TRIGGERS)
    for lang, questions in SAMPLES.items():
        for ask_id, texts in questions.items():
            for text in texts:
                found = {result.intent.name for result in recognize_all(text, parsed)}
                assert found == {f"{lang}:{ask_id}"}, text
    for text, question in AMBIGUOUS.items():
        assert {result.intent.name for result in recognize_all(text, parsed)} == {
            question
        }, text
    for text in UNRELATED:
        assert not list(recognize_all(text, parsed)), text


def test_long_answers_and_names() -> None:
    """More than five names: four and how many more. A parcel without a shop
    or carrier is "a parcel"; Spanish says "e" before an "i" sound.
    """
    shops = ["Zalando", "Fnac", "Worten", "Decathlon", "Mango", "Primark"]
    parcels = [
        parcel(f"p{index}", eta=on(TODAY), merchant=shop, carrier=None)
        for index, shop in enumerate(shops)
    ]
    found = answer(parcels, SYSTEM_VIEWER, DAY_TODAY, nov(17, 10))
    assert spoken_answer(found, "en") == (
        "Expected today: Decathlon, Fnac, Mango, Primark and 2 more."
    )
    two: list[Parcel] = [
        parcel("x", eta=on(TODAY), merchant=None, carrier=None, number="AB1234567"),
        parcel("y", eta=Eta(date(2026, 11, 16), TODAY), merchant="IKEA"),
    ]
    found = answer(two, SYSTEM_VIEWER, DAY_TODAY, nov(17, 10))
    assert spoken_answer(found, "en") == "Expected today: a parcel and IKEA."
    assert spoken_answer(found, "es") == "Previstos para hoy: un paquete e IKEA."
    assert spoken_answer(found, "sv") == spoken_answer(found, "en")
    long_name = "Loja de Artigos de Decoração e Iluminação Exemplo Lda"
    found = answer(
        [parcel("l", eta=on(TODAY), merchant=long_name, carrier=None)],
        SYSTEM_VIEWER,
        DAY_TODAY,
        nov(17, 10),
    )
    # Cut between words, with one "…" and no full stop after it.
    assert spoken_answer(found, "en") == (
        "Expected today: Loja de Artigos de Decoração…"
    )


def test_whats_still_to_come() -> None:
    """The next day comes first, in some days when it isn't tomorrow; a late
    parcel and those without a day are on their way, and private parcels
    count with them, without their day.
    """
    parcels = [
        parcel(
            "friday",
            eta=Eta(date(2026, 11, 19), date(2026, 11, 20)),
            merchant="Decathlon",
        ),
        parcel("late", eta=on(date(2026, 11, 13)), merchant="Fnac"),
        parcel("way", S.SHIPPED, merchant="Worten"),
        parcel("hidden", eta=on(TOMORROW), private=True),
    ]
    found = answer(parcels, SYSTEM_VIEWER, DAY_UPCOMING, nov(17, 10))
    assert spoken_answer(found, "en") == (
        "Expected in 3 days: Decathlon. Also on the way: Fnac, Worten and 1 private"
        " parcel."
    )
    assert spoken_answer(found, "nl") == (
        "Over 3 dagen verwacht: Decathlon. Verder onderweg: Fnac, Worten en 1"
        " privépakket."
    )
    found = answer(parcels[1:3], SYSTEM_VIEWER, DAY_UPCOMING, nov(17, 10))
    assert spoken_answer(found, "en") == "On the way: Fnac and Worten."
    found = answer([], SYSTEM_VIEWER, DAY_UPCOMING, nov(17, 10))
    assert spoken_answer(found, "de") == "Kein Paket ist unterwegs."
