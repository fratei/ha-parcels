"""Zara's own e-mails, end to end (#56).

Each e-mail is read as it comes, with the local AI on: Zara's template is
added by itself, its "delivered" closes the order's only package out for
delivery that day, nothing waits in Needs review, and none of Zara's
e-mails waits for the AI. All values are made up; the wording of Zara's
template is real.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import async_capture_events

from custom_components.parcels.const import (
    DOMAIN,
    EVENT_DELIVERED,
    EVENT_STATUS_CHANGED,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.dedup import apply_contribution
from custom_components.parcels.engine import ParcelsEngine
from custom_components.parcels.models import Parcel
from custom_components.parcels.parsers.base import Eta, MailMessage
from custom_components.parcels.parsers.normalize import message_from_bytes
from custom_components.parcels.views import SYSTEM_VIEWER, parcel_json

from .common import (
    ADDRESS,
    FakeMailClient,
    add_hub,
    add_mailbox,
    async_setup_parcels,
    patch_mail_clients,
)
from .factories import contribution
from .parsers.test_carriers_paack import NEW_NUMBER, NEW_SHOP, NEWER_NOTICES
from .test_paack_shops import relayed
from .test_returns import async_sync

ORDER = "50000000001"
ZARA = "ZARA <noreply@zara.com>"
GLS = "GLS Portugal <noreply@gls-portugal.com>"
PAACK = "Paack <notifications@paack.co>"
PASSED = {
    "zara.com": "dkim=pass header.i=@zara.com header.s=sel1;"
    " dmarc=pass (p=REJECT sp=REJECT dis=NONE) header.from=zara.com",
    "gls-portugal.com": "dkim=pass header.i=@gls-portugal.com header.s=sel1;"
    " dmarc=pass (p=REJECT sp=REJECT dis=NONE) header.from=gls-portugal.com",
    # Apple's servers relayed it.
    "icloud.com": "dkim=pass header.i=@icloud.com header.s=1a1hai;"
    " dmarc=pass (p=QUARANTINE sp=QUARANTINE dis=NONE) header.from=icloud.com",
}
HOME_PT = "Envio normal ao domicílio\nRua do Exemplo, 1 , 1000-001 , Exemplo , LISBOA , Portugal\n"
HOME_EN = "Standard home delivery\nRua do Exemplo, 1 , 1000-001 , Exemplo , LISBOA , Portugal\n"
ITEMS_PT = "2 artigos\nS\n29,95 EUR\nM\n39,95 EUR\n"
ITEMS_EN = "1 item\nM\n29.95 EUR\n"
RECEIPT_PT = (
    "Talão eletrónico\nAnexamos o ticket em formato eletrónico. Com ele poderá "
    "realizar trocas ou devoluções.\n"
)
RECEIPT_EN = (
    "E-receipt\nPlease find attached the electronic receipt that you can use for "
    "any exchanges and returns at our stores.\n"
)
FOOT_PT = "Ajuda\nCondições de compra\nPolítica de privacidade\n"
FOOT_EN = "Help\nPurchase conditions\nPrivacy policy\n"
DUE_PT = (
    "Receberá o seu envio:\nquarta-feira 30 de dezembro - segunda-feira 4 de janeiro\n"
)
DUE_SENT_PT = (
    "Receberás a tua entrega:\nQuarta-feira 30, Dezembro - Segunda-feira 04, Janeiro\n"
)
DUE_EN = "You will receive your delivery:\nMonday 4 January - Tuesday 5 January\n"
STEPS_PT = "COMPRADO\nENVIADO\nENTREGUE\n"
STEPS_EN = "PURCHASED\nSENT\nDELIVERED\n"


def received(order: str = ORDER) -> tuple[str, str]:
    return (
        "Recebemos a sua encomenda",
        f"RECEBEMOS A SUA ENCOMENDA\nENCOMENDA N.º {order}\nNote que pode confirmar "
        "o estado atual da sua encomenda a partir da sua conta.\nVER ENCOMENDA\n"
        + ITEMS_PT
        + FOOT_PT,
    )


def pending(order: str = ORDER) -> tuple[str, str]:
    return (
        "A sua encomenda está pendente de pagamento",
        f"A SUA ENCOMENDA ESTÁ PENDENTE DE PAGAMENTO\nENCOMENDA N.º {order}\nO seu "
        "pagamento não foi processado corretamente. Lembre-se que tem 24 horas para "
        "finalizar a encomenda antes da mesma ser cancelada. Obrigado.\nTERMINAR "
        "PAGAMENTO\n" + HOME_PT + ITEMS_PT + FOOT_PT,
    )


def bought(order: str = ORDER) -> tuple[str, str]:
    return (
        "Obrigado pela sua compra",
        f"Obrigado pela sua compra\nEncomenda N.º {order}\n{STEPS_PT}Enviar-lhe-emos "
        "um novo email quando estiver a caminho.\n"
        + DUE_PT
        + "Seguimento da encomenda\n"
        + HOME_PT
        + ITEMS_PT
        + FOOT_PT,
    )


def sent(order: str = ORDER) -> tuple[str, str]:
    return (
        "O seu pedido foi enviado",
        f"O seu pedido foi enviado.\nPedido Nº {order}\n{STEPS_PT}{DUE_SENT_PT}"
        "Faça o seguimento aqui\n" + HOME_PT + RECEIPT_PT + ITEMS_PT + FOOT_PT,
    )


def on_its_way(order: str = ORDER) -> tuple[str, str]:
    return (
        "A sua encomenda está a caminho",
        f"A sua encomenda já está a caminho\nPedido Nº {order}\nEm breve receberá a "
        f"sua entrega\n{DUE_SENT_PT}Faça o seguimento aqui\n"
        + HOME_PT
        + RECEIPT_PT
        + ITEMS_PT
        + FOOT_PT,
    )


def thanks_en(order: str) -> tuple[str, str]:
    return (
        "Thank you for your purchase",
        f"Thank you for your purchase\nOrder No. {order}\n{STEPS_EN}We will send you "
        "another email when it is in transit.\n"
        + DUE_EN
        + "Order tracking\n"
        + HOME_EN
        + ITEMS_EN
        + FOOT_EN,
    )


def shipped_en(order: str) -> tuple[str, str]:
    return (
        "Your order has been shipped",
        f"Your order has been shipped\nORDER NO. {order}\n{STEPS_EN}{DUE_EN}"
        "Order tracking\n" + HOME_EN + RECEIPT_EN + ITEMS_EN + FOOT_EN,
    )


def delivered_en(order: str = ORDER) -> tuple[str, str]:
    return (
        "Your order was delivered",
        f"YOUR ORDER WAS DELIVERED\nORDER NO. {order}\n{STEPS_EN}Thanks again for "
        "your purchase!\nView order\n" + HOME_EN + RECEIPT_EN + ITEMS_EN + FOOT_EN,
    )


# GLS Portugal's notices name the shop, and its own number for the order.
GLS_ORDER = "123456789011"
GLS_NUMBER = "1234567890"
GLS_COUNTDOWN = (
    f"Que comece a contagem decrescente! Temos o seu envio {GLS_ORDER} de ZARA "
    "para entregar nos próximos dias.",
    f"Olá Alex Exemplo!\nJá temos o seu pedido {GLS_ORDER} de ZARA com o N.º de "
    f"seguimento GLS {GLS_NUMBER}.\nPlaneamos entregá-lo a 30/12/2026 na seguinte "
    "morada :\nRua do Exemplo, 1, 1000-001, Exemplo.\n",
)
GLS_OUT = (
    "Encomenda em distribuição!",
    f"Olá, Alex Exemplo!\nA sua encomenda {GLS_ORDER} da ZARA, com o número de "
    f"seguimento GLS {GLS_NUMBER}, já está em distribuição.\nA que horas chega a "
    "minha encomenda?\n",
)
GLS_DELIVERED = (
    "Envio entregue. Até breve!",
    f"Olá Alex Exemplo!\nO seu pedido {GLS_ORDER} de ZARA com o N.º de seguimento "
    f"GLS {GLS_NUMBER} , já foi entregue.\n",
)
# Paack's newer notices (#55), for Zara's parcel.
PAACK_NOTICES = {
    name: tuple(part.replace(NEW_SHOP, "ZARA") for part in notice)
    for name, notice in NEWER_NOTICES.items()
}


def mail(
    provider_id: str, sender: str, content: tuple[str, str], at: datetime
) -> MailMessage:
    """Return an e-mail as Gmail gets it."""
    subject, body = content
    domain = sender.rpartition("@")[2].rstrip(">")
    raw = (
        f"Authentication-Results: mx.google.com; {PASSED[domain]}\n"
        f"From: {sender}\nTo: {ADDRESS}\nSubject: {subject}\n"
        f"Date: {at.strftime('%a, %d %b %Y %H:%M:%S +0000')}\n"
        f"Message-ID: <{provider_id}@mail.example.com>\nMIME-Version: 1.0\n"
        f"Content-Type: text/plain; charset=UTF-8\n\n{body}"
    ).encode()
    return message_from_bytes(
        raw, mailbox=ADDRESS, provider_id=provider_id, provider="google"
    )


def at(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC)


async def read_each(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    local_ai: str,
    mails: list[MailMessage],
) -> ParcelsEngine:
    """Read each e-mail as it comes: nothing waits for the user, and none of
    Zara's e-mails for the AI, to read or to fill in."""
    freezer.move_to(mails[0].date - timedelta(minutes=1))
    client = FakeMailClient()
    add_hub(hass, ai_task_entity=local_ai, ai_mode="suggest")
    add_mailbox(hass)
    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        for message in mails:
            freezer.move_to(message.date + timedelta(minutes=1))
            client.add(message)
            await async_sync(hass, engine)
            assert not engine.data.review, message.provider_id
            assert not engine.suggestions, message.provider_id
            zara = {
                key
                for key, record in engine.data.messages.items()
                if record.sender_domain == "zara.com"
            }
            assert not zara & {entry["hash"] for entry in engine.ai.queue}
    assert len(zara) == sum(m.sender.endswith("@zara.com") for m in mails)
    return engine


async def test_zara_s_delivered_after_gls_s(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, local_ai: str
) -> None:
    """Bought, sent and on its way from Zara; GLS's notices; Zara's
    "delivered" four minutes after GLS's: one parcel, delivered at GLS's
    time."""
    engine = await read_each(
        hass,
        freezer,
        local_ai,
        [
            mail("bought", ZARA, bought(), at(27, 5, 47)),
            mail("sent", ZARA, sent(), at(29, 10, 4)),
            mail("on-its-way", ZARA, on_its_way(), at(29, 15, 18)),
            mail("gls-countdown", GLS, GLS_COUNTDOWN, at(29, 15, 21)),
            mail("gls-out", GLS, GLS_OUT, at(30, 10, 23)),
            mail("gls-delivered", GLS, GLS_DELIVERED, at(30, 12, 42)),
            mail("zara-delivered", ZARA, delivered_en(), at(30, 12, 46)),
        ],
    )

    [parcel] = engine.data.parcels.values()
    state = parcel.state
    assert (state.status, state.delivered_at) == (
        ParcelStatus.DELIVERED,
        at(30, 12, 42),
    )
    assert (state.carrier, state.tracking_number) == ("gls", GLS_NUMBER)
    assert ORDER in state.order_numbers


async def test_zara_s_delivered_closes_paack_s_package(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, local_ai: str
) -> None:
    """Paack's notices through Apple's relay (#55), which never says it
    delivered, and Zara's "delivered" while Paack has the package out for
    delivery: one parcel, delivered at Zara's time."""
    order = "50000000002"
    paack = relayed("notifications@paack.co")
    engine = await read_each(
        hass,
        freezer,
        local_ai,
        [
            mail("thanks", ZARA, thanks_en(order), at(30, 10, 19)),
            mail("details", paack, PAACK_NOTICES["details"], at(30, 13, 52)),
            mail("shipped", ZARA, shipped_en(order), at(30, 18, 2)),
            mail("next-days", paack, PAACK_NOTICES["next_days"], at(30, 20, 49)),
            mail("today", paack, PAACK_NOTICES["today"], at(31, 8, 57)),
            mail("delivered", ZARA, delivered_en(order), at(31, 13, 4)),
        ],
    )

    [parcel] = engine.data.parcels.values()
    state = parcel.state
    assert (state.status, state.delivered_at) == (
        ParcelStatus.DELIVERED,
        at(31, 13, 4),
    )
    assert (state.carrier, state.tracking_number) == ("paack", NEW_NUMBER)
    assert state.order_numbers == (order,)


async def test_zara_s_delivered_without_a_carrier(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, local_ai: str
) -> None:
    """No carrier's e-mails: Zara's own say the order came."""
    engine = await read_each(
        hass,
        freezer,
        local_ai,
        [
            mail("bought", ZARA, bought(), at(27, 5, 47)),
            mail("sent", ZARA, sent(), at(29, 10, 4)),
            mail("delivered", ZARA, delivered_en(), at(30, 12, 46)),
        ],
    )

    [parcel] = engine.data.parcels.values()
    assert (parcel.state.status, parcel.state.delivered_at) == (
        ParcelStatus.DELIVERED,
        at(30, 12, 46),
    )


async def test_zara_s_order_pending_payment_is_one_order(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, local_ai: str
) -> None:
    """Received, pending payment, then bought: one order, never cancelled."""
    engine = await read_each(
        hass,
        freezer,
        local_ai,
        [
            mail("received", ZARA, received(), at(26, 22, 9)),
            mail("pending", ZARA, pending(), at(26, 23, 9)),
            mail("bought", ZARA, bought(), at(27, 5, 47)),
        ],
    )

    [parcel] = engine.data.parcels.values()
    state = parcel.state
    assert (state.status, state.merchant, state.order_numbers) == (
        ParcelStatus.ORDERED,
        "Zara",
        (ORDER,),
    )
    assert state.eta == Eta(date(2026, 12, 30), date(2027, 1, 4))
    assert len(engine.data.orders) == 1


# --- Zara's "delivered" taken back (#56) ---------------------------------------
# What each e-mail says, without its wording, read as a mail check would.

TODAY = Eta(date(2026, 12, 30), date(2026, 12, 30))


def _read(
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    origin_id: str,
    kind: MailKind,
    time: datetime,
    read: datetime | None = None,
    **kwargs: Any,
) -> None:
    """Read what an e-mail says, a minute after it came unless ``read``."""
    now = read or time + timedelta(minutes=1)
    freezer.move_to(now)
    mail = contribution(origin_id, kind=kind, time=time, **kwargs)
    apply_contribution(engine.data, mail, now)
    engine.async_changed()


def _zara_read(
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    index: int,
    kind: MailKind,
    time: datetime,
    **kwargs: Any,
) -> None:
    """Read Zara's e-mail about its order."""
    _read(
        engine,
        freezer,
        f"msg:z{index}#0",
        kind,
        time,
        orders=(ORDER,),
        merchant="Zara",
        label="zara.com",
        **kwargs,
    )


def _paack_read(
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    index: int,
    kind: MailKind,
    time: datetime,
    **kwargs: Any,
) -> None:
    """Read Paack's notice about its package, which names the shop."""
    _read(
        engine,
        freezer,
        f"msg:p{index}#0",
        kind,
        time,
        carrier="paack",
        number=NEW_NUMBER,
        merchant="ZARA",
        label="paack.co",
        **kwargs,
    )


def _package(engine: ParcelsEngine) -> Parcel:
    return next(p for p in engine.data.parcels.values() if "msg:p1#0" in p.origins)


async def _out_for_delivery(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> ParcelsEngine:
    """Return the hub with Zara's order in Paack's package, out for delivery
    on the 30th."""
    freezer.move_to(at(28, 9))
    await hass.config.async_set_time_zone("Europe/Lisbon")
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    due = Eta(date(2026, 12, 30), date(2026, 12, 31))
    _zara_read(engine, freezer, 1, MailKind.ORDER, at(28, 10))
    _paack_read(engine, freezer, 1, MailKind.SHIPPED, at(29, 14))
    _zara_read(engine, freezer, 2, MailKind.SHIPPED, at(29, 18), eta=due)
    _paack_read(engine, freezer, 2, MailKind.OUT_FOR_DELIVERY, at(30, 9), eta=TODAY)
    return engine


async def test_automations_hear_when_zara_s_delivered_is_taken_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Automations heard that Zara's "delivered" closed the package. Once
    later news says it hasn't come, here the order's second "sent" read the
    next day, they hear of the status it goes back to, however old, and of
    the package's delivery when it comes."""
    engine = await _out_for_delivery(hass, freezer)
    changed, delivered = (
        async_capture_events(hass, event)
        for event in (EVENT_STATUS_CHANGED, EVENT_DELIVERED)
    )

    _zara_read(engine, freezer, 9, MailKind.DELIVERED, at(30, 13, 4))
    _zara_read(engine, freezer, 3, MailKind.SHIPPED, at(29, 19), read=at(31, 10))
    assert _package(engine).state.status is ParcelStatus.OUT_FOR_DELIVERY
    _paack_read(engine, freezer, 3, MailKind.DELIVERED, at(31, 11))

    package = _package(engine)
    assert (package.state.status, package.state.delivered_at) == (
        ParcelStatus.DELIVERED,
        at(31, 11),
    )
    assert [
        (event.data["parcel_id"], event.data["status"], event.data["previous_status"])
        for event in changed
    ] == [
        (package.id, "delivered", "out_for_delivery"),
        (package.id, "out_for_delivery", "delivered"),
        (package.id, "delivered", "out_for_delivery"),
    ]
    assert [event.data["parcel_id"] for event in delivered] == [package.id] * 2


async def test_he_says_zara_s_delivered_didn_t_come(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The details offer Undo while only Zara's news says the package came.
    Undo takes that back: automations hear that it's out for delivery
    again, and of its delivery when the carrier tells it the next day."""
    engine = await _out_for_delivery(hass, freezer)
    _zara_read(engine, freezer, 9, MailKind.DELIVERED, at(30, 13, 4))
    package = _package(engine)
    assert parcel_json(package, SYSTEM_VIEWER)["delivered_by_shop"] == "Zara"
    changed, delivered = (
        async_capture_events(hass, event)
        for event in (EVENT_STATUS_CHANGED, EVENT_DELIVERED)
    )

    freezer.move_to(at(30, 14))
    await hass.services.async_call(
        DOMAIN, "undo_delivery", {"parcel_id": package.id}, blocking=True
    )

    assert package.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert parcel_json(package, SYSTEM_VIEWER)["delivered_by_shop"] is None
    _paack_read(engine, freezer, 3, MailKind.DELIVERED, at(31, 11))
    assert parcel_json(package, SYSTEM_VIEWER)["delivered_by_shop"] is None
    assert [
        (event.data["status"], event.data["previous_status"]) for event in changed
    ] == [("out_for_delivery", "delivered"), ("delivered", "out_for_delivery")]
    assert [event.data["parcel_id"] for event in delivered] == [package.id]
