"""Tests for the recipient check: who a parcel is for."""

from __future__ import annotations

from collections.abc import AsyncIterator
import dataclasses
from datetime import UTC, datetime
import json
from typing import Any
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.auth.models import User
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant.common import MockUser
from pytest_homeassistant.typing import (
    MockHAClientWebSocket,
    WebSocketGenerator,
)

from custom_components.parcels.engine import ParcelsEngine, _parse_with_recipient
from custom_components.parcels.matching import ParcelFilter
from custom_components.parcels.models import Parcel
from custom_components.parcels.parsers import parse_message
from custom_components.parcels.parsers.base import MailMessage, SenderVerdict
from custom_components.parcels.parsers.normalize import message_from_bytes
from custom_components.parcels.recipients import (
    AMBIGUOUS,
    CONFLICT,
    OTHER,
    Person,
    Recipient,
    match,
    names_a_person,
    normal,
    outcome,
    recipient_fields,
    resolve,
)
from custom_components.parcels.views import Viewer, snapshot

from .common import (
    FakeMailClient,
    add_hub,
    add_mailbox,
    async_setup_parcels,
    load_message,
    patch_mail_clients,
)

NOW = "2026-11-17 10:00:00+00:00"
LISBON = ZoneInfo("Europe/Lisbon")
CTT = "carriers/ctt_in_transit_pt.eml"
# The people's entities, named after them.
ALEX_ID = "person.alex_example"
INES_ID = "person.ines_exemplo"
SAM_ID = "person.sam"


def people(*entries: tuple[str, str]) -> list[Person]:
    """Return people by entity and name."""
    return [Person(entity, (normal(name),)) for entity, name in entries]


ALEX = ("person.alex", "Alex Example")
SAM = ("person.sam", "Sam")
INES = ("person.ines", "Inês Exemplo")


# -- Reading the fields ---------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Recipient: Alex Example",
        "Shipping address\nAlex Example\n1 Example Road\nLondon",
        "Ship To Alex Example, Lisbon, PT",
        "Destinatário: Alex Example",
        "Morada de entrega Alex Example, Rua Exemplo 1, 1000-001 Lisboa",
        "Morada de envio\n\nAlex Example\nRua Exemplo 1",
        "Enviar para Alex Example, Lisboa, PT",
        "Destinatario: Alex Example",
        "Dirección de envío\nAlex Example\nCalle Ejemplo 1",
        "Empfänger: Alex Example",
        "Lieferadresse\nAlex Example\nBeispielstraße 1",
        "Destinataire : Alex Example",
        "Adresse de livraison Alex Example, 1 rue Exemple, Paris",
        "Destinatario Alex Example, Roma, IT",
        "Indirizzo di spedizione\nAlex Example\nVia Esempio 1",
        "Ontvanger: Alex Example",
        "Bezorgadres\nAlex Example\nVoorbeeldstraat 1",
    ],
)
def test_a_recipient_field_names_who_its_for(text: str) -> None:
    """Labels and address blocks in seven languages, as carriers and shops write them."""
    assert recipient_fields(f"Olá,\n{text}\nObrigado.") == ["Alex Example"]


@pytest.mark.parametrize(
    "text",
    [
        # Greetings, a shop's or a carrier's.
        "Hi Alex Example,\nYour order has shipped.",
        "Olá Alex Example, a sua encomenda está a caminho.",
        "Hola, Alex Example: tu pedido está en camino.",
        "Gentile Alex Example,\nil tuo pacco arriva domani.",
        # Who signed or received it, and the driver.
        "Recebido por Alex Example",
        "Entregue a Alex Example",
        "Driver: Sam Example",
        # A company, a pickup point or locker, someone else's care.
        "Destinatário: Example Lda",
        "Recipient: Example Store",
        "Morada de entrega\nCacifo InPost Lisboa\nRua Exemplo 1",
        "Recipient: Alex Example c/o Sam Example",
        # An address without a name; a sentence; a status.
        "Morada de entrega: Rua Exemplo 1, 1000-001 Lisboa",
        "Destinatário ausente na morada",
        "Recipient Not Available",
        "Recipient unavailable",
        # A label inside a sentence.
        "O destinatário não estava em casa.",
        # A label's, a street's or a delivery service's words.
        "Ship to Home Delivery",
        "Your delivery address\nRua da Liberdade\n1250-001 Lisboa",
        "Morada de entrega\nAvenida Central 12",
        "Dirección de entrega:\nCalle Mayor 5",
        "Destinatário: Entrega ao domicílio",
        "Delivery address: Delivery Address",
    ],
)
def test_nothing_else_names_who_its_for(text: str) -> None:
    assert recipient_fields(text) == []


def test_a_stray_field_doesnt_undo_a_full_match() -> None:
    """ "Ship to Home Delivery" in one of a parcel's e-mails gives nothing, so
    another e-mail's full name still says who it's for (#25)."""
    crowd = people(ALEX, SAM)
    codes = [
        outcome("Recipient: Alex Example", crowd),
        outcome("Ship to Home Delivery", crowd),
    ]
    assert codes == ["full:person.alex", None]
    assert resolve(codes, None, ()) == Recipient("person.alex", automatic=True)


def test_fields_must_agree() -> None:
    """A shorter name opening a longer one agrees with it; another name conflicts."""
    crowd = people(ALEX, SAM)
    agreeing = "Destinatário: Alex\nMorada de entrega\nAlex Example\nRua Exemplo 1"
    assert outcome(agreeing, crowd) == "full:person.alex"
    other = "Destinatário: Alex Example\nMorada de entrega\nSam Example\nRua Exemplo 1"
    assert outcome(other, crowd) == CONFLICT
    assert outcome("Olá Alex Example,", crowd) is None


@pytest.mark.parametrize(
    "earlier",
    [
        "---------- Forwarded message ---------\nFrom: DPD <noreply@dpd.com>",
        "Begin forwarded message:\n\nFrom: DPD <noreply@dpd.com>",
        "-----Original Message-----\nFrom: DPD",
        "-------- Mensagem encaminhada --------\nDe: CTT",
        "---------- Mensaje reenviado ---------\nDe: SEUR",
        "---------- Weitergeleitete Nachricht ---------\nVon: DHL",
        "-------- Message transféré --------\nDe : DPD",
        "---------- Messaggio inoltrato ---------\nDa: BRT",
        "---------- Doorgestuurd bericht ---------\nVan: PostNL",
        "De: Loja Exemplo\nEnviada: 9 de dezembro de 2026\nAssunto: A sua encomenda",
        "From: Example Store\nSent: Wednesday, 9 December 2026 10:00\nTo: Alex",
        "Von: Beispiel Shop\nGesendet: Mittwoch, 9. Dezember 2026\nBetreff: Ihre Bestellung",
        "De : Boutique Exemple\nEnvoyé : mercredi 9 décembre 2026\nObjet : Commande",
        "Da: Negozio Esempio\nInviato: mercoledì 9 dicembre 2026\nOggetto: Ordine",
        "Van: Voorbeeld Winkel\nVerzonden: woensdag 9 december 2026\nOnderwerp: Bestelling",
        "De: Tienda Ejemplo\nEnviado: miércoles, 9 de diciembre de 2026",
    ],
)
def test_a_forwarded_or_quoted_email_names_no_one(earlier: str) -> None:
    """What a forward or a reply holds of an earlier e-mail names that e-mail's
    recipient, never this one's: only the e-mail's own words count.
    """
    crowd = people(ALEX, SAM)
    text = f"Please see below.\n\n{earlier}\n\nRecipient: Alex Example\nRua Exemplo 1"
    assert outcome(text, crowd) is None
    own = f"Recipient: Alex Example\n\n{earlier}\n\nRecipient: Alex Example"
    assert outcome(own, crowd) == "full:person.alex"


def test_an_html_blockquote_names_no_one() -> None:
    """A recipient field an HTML blockquote holds, as replies quote an earlier
    e-mail, isn't read; the e-mail's own fields are.
    """
    crowd = people(ALEX, SAM)
    html = (
        "<p>Obrigado pelo seu contacto.</p><blockquote><p>Destinatário: Alex Example"
        "</p><blockquote><p>Recipient: Sam Example</p></blockquote></blockquote>"
        "<p>Tracking number: RR123456785PT</p>"
    )
    raw = (
        "From: Loja Exemplo <loja@example.com>\nTo: alex@example.com\n"
        "Subject: Re: encomenda\nMessage-ID: <q1@example.com>\n"
        "Date: Thu, 10 Dec 2026 10:00:00 +0000\nMIME-Version: 1.0\n"
        f"Content-Type: text/html; charset=utf-8\n\n{html}"
    ).encode()
    message = message_from_bytes(
        raw, mailbox="alex@example.com", provider_id="q1", provider="google"
    )
    assert "Destinatário: Alex Example" in message.text
    assert "Alex" not in message.own_text
    assert "Tracking number: RR123456785PT" in message.own_text
    assert outcome(message.own_text, crowd) is None
    own = raw.replace(
        b"<p>Tracking", b"<p>Destinat\xc3\xa1rio: Alex Example</p><p>Tracking"
    )
    message = message_from_bytes(
        own, mailbox="alex@example.com", provider_id="q2", provider="google"
    )
    assert outcome(message.own_text, crowd) == "full:person.alex"


# -- Matching the people ----------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "crowd", "expected"),
    [
        # The full name, of two words at least: automatic, accents kept.
        ("Alex Example", [ALEX, SAM], "full:person.alex"),
        ("ALEX  EXAMPLE", [ALEX], "full:person.alex"),
        # Only with accents folded: asked.
        ("Ines Exemplo", [INES], "ask:person.ines"),
        # The first name of one person, or a one-word person name: asked.
        ("Alex Other", [ALEX, SAM], "ask:person.alex"),
        ("Alex", [ALEX], "ask:person.alex"),
        ("Sam Example", [ALEX, SAM], "ask:person.sam"),
        # Several candidates: nothing.
        ("Alex Jones", [ALEX, ("person.alex_2", "Alex Smith")], AMBIGUOUS),
        ("Alex Example", [ALEX, ("person.twin", "Alex Example")], AMBIGUOUS),
        # An initial tells nothing; a stranger is someone else.
        ("A. Example", [ALEX], AMBIGUOUS),
        ("Jordan Other", [ALEX, SAM], OTHER),
    ],
)
def test_matching_a_name_with_the_people(
    name: str, crowd: list[tuple[str, str]], expected: str
) -> None:
    assert match(name, people(*crowd)) == expected


def test_a_shop_is_never_a_person_of_the_home() -> None:
    """A sender line naming someone of the home, as on a return they send,
    names no shop (#42 round 1)."""
    message = MailMessage(
        message_id="<cex-return@example.com>",
        provider_id="cex-return",
        provider="graph",
        mailbox="alex@example.com",
        sender="notificaciones@correosexpress.com",
        sender_name="Correos Express",
        subject="Tu envío está en reparto",
        date=datetime(2026, 11, 17, 9, tzinfo=UTC),
        text=(
            "Hola,\nTu envío 3230009955071001 está en reparto y lo recibirás hoy.\n"
            "De: ALEX EXAMPLE\nPara: TIENDA EJEMPLO S.L.\n"
        ),
    )
    verdict = SenderVerdict(domain="correosexpress.com", authenticated=True, known=True)
    crowd = people(ALEX, SAM)
    assert parse_message(message, verdict, LISBON).merchant == "ALEX EXAMPLE"

    result = _parse_with_recipient(message, verdict, LISBON, frozenset(), crowd)

    assert result.is_parcel
    assert result.merchant is None
    assert not names_a_person("Sam", crowd)
    assert not names_a_person("Tienda Ejemplo", crowd)


def test_a_persons_user_name_counts() -> None:
    """A one-word person whose user has the full name."""
    alex = Person("person.alex", (normal("Alex"), normal("Alex Example")))
    assert match("Alex Example", [alex]) == "full:person.alex"


@pytest.mark.parametrize(
    ("codes", "yes", "no", "expected"),
    [
        (["full:person.alex"], None, (), Recipient("person.alex", automatic=True)),
        (["ask:person.alex"], None, (), Recipient(question="person.alex")),
        (
            ["ask:person.alex", "full:person.alex"],
            None,
            (),
            Recipient("person.alex", True),
        ),
        (
            ["full:person.alex", AMBIGUOUS, None],
            None,
            (),
            Recipient("person.alex", True),
        ),
        (["ask:person.alex"], "person.alex", (), Recipient("person.alex")),
        # The user's No: never assigned nor asked again.
        (["full:person.alex"], None, ("person.alex",), Recipient()),
        (["ask:person.alex"], None, ("person.alex",), Recipient()),
        # E-mails that disagree name no one.
        (["full:person.alex", OTHER], None, (), Recipient()),
        (["full:person.alex", "full:person.sam"], None, (), Recipient()),
        (["full:person.alex", CONFLICT], None, (), Recipient()),
        # The user's Yes stands.
        (["full:person.sam", CONFLICT], "person.alex", (), Recipient("person.alex")),
        ([], None, (), Recipient()),
    ],
)
def test_resolving_who_a_parcel_is_for(
    codes: list[str | None], yes: str | None, no: tuple[str, ...], expected: Recipient
) -> None:
    assert resolve(codes, yes, no) == expected


# -- In Home Assistant --------------------------------------------------------------


@pytest.fixture(autouse=True)
async def lisbon(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Run the tests on 17 November 2026, in Lisbon."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Lisbon")


@pytest.fixture
async def sam(hass: HomeAssistant) -> User:
    """Return Sam, who is not an administrator."""
    return await hass.auth.async_create_user("Sam")


@pytest.fixture
async def persons(hass: HomeAssistant, hass_admin_user: MockUser, sam: User) -> None:
    """Alex, the administrator, with a full name; Sam with one word; Inês."""
    assert await async_setup_component(
        hass,
        "person",
        {
            "person": [
                {"id": "alex", "name": "Alex Example", "user_id": hass_admin_user.id},
                {"id": "sam", "name": "Sam", "user_id": sam.id},
                {"id": "ines", "name": "Inês Exemplo"},
            ]
        },
    )


def ctt(field: str, number: int = 1) -> MailMessage:
    """Return CTT's e-mail with ``field`` after its text, under its own Message-ID."""
    message = load_message(CTT)
    return dataclasses.replace(
        message,
        message_id=f"<recipient-{number}@ctt.example>",
        provider_id=f"recipient-{number}",
        text=f"{message.text}\n{field}\n",
    )


@pytest.fixture
async def setup(
    hass: HomeAssistant, persons: None
) -> AsyncIterator[tuple[FakeMailClient, Any]]:
    """Return Alex's mailbox client and a loader of the hub with it."""
    client = FakeMailClient()

    async def load(*messages: MailMessage, private: bool = False) -> ParcelsEngine:
        for message in messages:
            client.add(message)
        add_hub(hass)
        add_mailbox(hass, owner=ALEX_ID)
        engine = await async_setup_parcels(hass)
        if private:
            for parcel in engine.data.parcels.values():
                parcel.private = True
                parcel.touch(parcel.updated)
        return engine

    with patch_mail_clients(client):
        yield client, load


def only(engine: ParcelsEngine) -> Parcel:
    (parcel,) = engine.data.parcels.values()
    return parcel


async def test_a_full_name_assigns_the_recipient(setup: Any) -> None:
    """Only the outcome is stored: never the name."""
    _client, load = setup
    engine = await load(ctt("Destinatário: Alex Example"))

    state = only(engine).state
    assert (state.recipient, state.recipient_automatic) == (ALEX_ID, True)
    assert state.recipient_question is None
    stored = json.dumps(engine.data.as_dict())
    assert f"full:{ALEX_ID}" in stored
    assert "Alex Example" not in stored
    assert engine.recipient_counts() == {
        "automatic": 1,
        "asked": 0,
        "confirmed": 0,
        "declined": 0,
    }


async def test_greetings_never_assign_anyone(setup: Any) -> None:
    _client, load = setup
    engine = await load(ctt("Olá Alex Example,"))
    state = only(engine).state
    assert (state.recipient, state.recipient_question) == (None, None)


async def test_an_accent_folded_name_is_asked_about(setup: Any) -> None:
    _client, load = setup
    engine = await load(ctt("Destinatário: Ines Exemplo"))
    state = only(engine).state
    assert (state.recipient, state.recipient_question) == (None, INES_ID)


async def test_emails_that_disagree_name_no_one(setup: Any) -> None:
    _client, load = setup
    engine = await load(
        ctt("Destinatário: Alex Example"), ctt("Destinatário: Jordan Other", 2)
    )
    state = only(engine).state
    assert (state.recipient, state.recipient_question) == (None, None)


async def test_a_private_parcel_stays_its_owners_after_yes(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    setup: Any,
    sam: User,
    hass_admin_user: MockUser,
) -> None:
    """Asked about Sam, by first name, of a private parcel in Alex's mailbox,
    as a gift: only Alex answers and sees "For Sam". Sam neither sees it, nor
    is asked, nor exports it, nor finds it with triggers, conditions or
    get_deliveries, nor may change it: private wins over who it's for (#25).
    Once Alex makes it not private, it's Sam's too.
    """
    _client, load = setup
    engine = await load(ctt("Destinatário: Sam Example"), private=True)
    parcel = only(engine)
    sam_viewer = Viewer(is_admin=False, persons=frozenset({SAM_ID}))
    sams = ParcelFilter(persons=frozenset({SAM_ID}))
    assert parcel.state.recipient_question == SAM_ID
    refresh = await hass.auth.async_create_refresh_token(sam, "https://example.com/")
    sam_ws = await hass_ws_client(
        hass, access_token=hass.auth.async_create_access_token(refresh)
    )

    async def as_sam(**command: Any) -> dict[str, Any]:
        await sam_ws.send_json_auto_id(command)
        return await sam_ws.receive_json()

    answer = {"parcel_id": parcel.id, "person_id": SAM_ID, "answer": "yes"}
    refused = await as_sam(type="parcels/recipient", **answer)
    assert refused["error"]["translation_key"] == "not_allowed"
    admin = await hass_ws_client(hass)
    shown = (await _list(admin))[0]
    assert shown["recipient_question"] == SAM_ID
    assert "recipient" not in shown

    await admin.send_json_auto_id({"type": "parcels/recipient", **answer})
    assert (await admin.receive_json())["success"]

    state = parcel.state
    assert (state.recipient, state.recipient_automatic) == (SAM_ID, False)
    assert state.owners == parcel.people == (ALEX_ID,)
    assert (await _list(admin))[0]["recipient"] == SAM_ID
    assert not sam_viewer.can_see(parcel)
    assert not sams.matches(parcel)
    sams_view = snapshot(engine, sam_viewer)["parcels"][0]
    assert sams_view["restricted"] is True
    assert "recipient" not in sams_view
    assert "recipient_question" not in sams_view
    exported = await as_sam(type="parcels/export", format="json")
    assert json.loads(exported["result"]["content"]) == {"parcels": []}
    response = await hass.services.async_call(
        "parcels",
        "export",
        {},
        blocking=True,
        return_response=True,
        context=Context(user_id=sam.id),
    )
    assert response["total"] == 0
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "parcels",
            "update",
            {"parcel_id": parcel.id, "private": False},
            blocking=True,
            context=Context(user_id=sam.id),
        )
    assert parcel.private
    refused = await as_sam(
        type="parcels/recipient", parcel_id=parcel.id, person_id=SAM_ID, answer="no"
    )
    assert refused["error"]["translation_key"] == "not_allowed"
    assert engine.recipient_counts()["confirmed"] == 1

    await hass.services.async_call(
        "parcels",
        "update",
        {"parcel_id": parcel.id, "private": False},
        blocking=True,
        context=Context(user_id=hass_admin_user.id),
    )
    assert not parcel.private
    assert parcel.people == (ALEX_ID, SAM_ID)
    assert sams.matches(parcel)
    assert snapshot(engine, sam_viewer)["parcels"][0]["recipient"] == SAM_ID


async def test_someone_elses_parcel_isnt_answered_by_others(
    hass: HomeAssistant, setup: Any, hass_ws_client: WebSocketGenerator, sam: User
) -> None:
    """Who a parcel that isn't private is for is its people's or an
    administrator's to say: Sam, neither, is told so, not that it's private."""
    _client, load = setup
    engine = await load(ctt("Destinatário: Alex"))
    parcel = only(engine)
    assert parcel.state.recipient_question == ALEX_ID
    refresh = await hass.auth.async_create_refresh_token(sam, "https://example.com/")
    sam_ws = await hass_ws_client(
        hass, access_token=hass.auth.async_create_access_token(refresh)
    )
    await sam_ws.send_json_auto_id(
        {
            "type": "parcels/recipient",
            "parcel_id": parcel.id,
            "person_id": ALEX_ID,
            "answer": "yes",
        }
    )
    answer = await sam_ws.receive_json()
    assert answer["error"]["translation_key"] == "not_answerable"


async def test_no_is_remembered_against_later_emails(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, setup: Any
) -> None:
    client, load = setup
    engine = await load(ctt("Destinatário: Sam Example"))
    parcel = only(engine)
    admin = await hass_ws_client(hass)

    await admin.send_json_auto_id(
        {
            "type": "parcels/recipient",
            "parcel_id": parcel.id,
            "person_id": ALEX_ID,
            "answer": "yes",
        }
    )
    assert (await admin.receive_json())["error"]["translation_key"] == "not_asked"
    await admin.send_json_auto_id(
        {
            "type": "parcels/recipient",
            "parcel_id": parcel.id,
            "person_id": "person.sam",
            "answer": "no",
        }
    )
    assert (await admin.receive_json())["success"]
    assert parcel.state.recipient_question is None

    client.add(ctt("Destinatário: Sam Example", 2))
    mailbox = next(
        entry
        for entry in hass.config_entries.async_entries("parcels")
        if entry.runtime_data is not engine
    )
    await mailbox.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()

    assert len(parcel.origins) == 2
    state = parcel.state
    assert (state.recipient, state.recipient_question) == (None, None)
    assert engine.recipient_counts()["declined"] == 1


async def _list(ws: MockHAClientWebSocket) -> list[dict[str, Any]]:
    await ws.send_json_auto_id({"type": "parcels/list"})
    answer = await ws.receive_json()
    assert answer["success"], answer
    return answer["result"]["parcels"]
