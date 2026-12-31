"""Tests for anonymised samples (sample.py)."""

from __future__ import annotations

from datetime import date
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import parseaddr
import re
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from custom_components.parcels.parsers import parse_message
from custom_components.parcels.parsers.auth import verify_sender
from custom_components.parcels.parsers.normalize import message_from_bytes
from custom_components.parcels.parsers.senders import relayed_sender
from custom_components.parcels.sample import (
    KIND_ATTACHMENT,
    KIND_IMAGE,
    KIND_TRACKING,
    REASON_LEAK,
    REASON_NOT_AS_SENT,
    REASON_NUMBER,
    Known,
    make_sample,
    sample_filename,
)

from .common import ADDRESS, EMAIL_FIXTURES
from .parsers.test_carriers_paack import NEWER_NOTICES

LISBON = ZoneInfo("Europe/Lisbon")
FIXTURES = sorted(
    p.relative_to(EMAIL_FIXTURES).as_posix() for p in EMAIL_FIXTURES.rglob("*.eml")
)
KNOWN = Known(names=["Alex Example"], addresses=[ADDRESS])
DROPPED = (
    "received",
    "return-path",
    "references",
    "in-reply-to",
    "dkim-signature",
    "arc-seal",
    "arc-message-signature",
    "arc-authentication-results",
    "authentication-results",
    "list-unsubscribe",
)


@pytest.mark.parametrize("fixture", FIXTURES)
def test_every_fixture_has_a_sample_that_reads_alike(fixture: str) -> None:
    """The fixtures, all made up, each give a sample: read alike, without
    the headers that tell where it went, its numbers made up.
    """
    raw = (EMAIL_FIXTURES / fixture).read_bytes()
    sample = make_sample(raw, (), KNOWN, LISBON, seed=1)

    assert sample.ok, sample.reason
    assert sample.eml is not None
    headers = BytesParser(policy=policy.default).parsebytes(sample.eml)
    assert not {key.lower() for key in headers} & set(DROPPED)
    # Made up, of no one: the mailbox is at example.com.
    assert headers["To"].addresses[0].addr_spec == "customer0@sample.invalid"
    assert headers["Message-ID"].endswith("@sample.invalid>")
    text = sample.eml.decode("ascii")
    assert ADDRESS not in text.lower()
    message = message_from_bytes(
        raw, mailbox=ADDRESS, provider_id="x", provider="google"
    )
    result = parse_message(message, verify_sender(message, ()), LISBON)
    for shipment in result.shipments:
        if shipment.tracking_number and len(shipment.tracking_number) >= 6:
            assert shipment.tracking_number not in text


def _email(body: str, html: str | None = None) -> EmailMessage:
    message = EmailMessage()
    message["From"] = "CTT <notificacoes@ctt.pt>"
    message["To"] = f"Alex Example <{ADDRESS}>"
    message["Subject"] = "O seu objeto RR123456785PT"
    message["Date"] = "Tue, 17 Nov 2026 09:12:00 +0000"
    message["Message-ID"] = "<abc123@ctt.pt>"
    message["Received"] = "from mx.example.net by mx.example.com"
    message.set_content(body)
    if html is not None:
        message.add_alternative(html, subtype="html")
    return message


BODY = (
    "Olá Alex Example,\n\nO seu objeto RR123456785PT está em trânsito.\n\n"
    "Data prevista de entrega: 19/11/2026\n\nContacto: +351 912 345 678\n"
)


def test_images_and_attachments_are_dropped() -> None:
    """Inline images, tracking pixels and attachments leave; the rest is told."""
    message = _email(
        BODY,
        "<p>Olá Alex Example,</p><p>O seu objeto RR123456785PT está em trânsito.</p>"
        "<p>Data prevista de entrega: 19/11/2026</p>"
        '<img src="https://track.example.net/pixel.gif?u=alex" width="1">'
        '<img src="cid:logo" alt="CTT">',
    )
    message.get_payload()[1].add_related(  # type: ignore[union-attr]
        b"GIF89a", maintype="image", subtype="gif", cid="<logo>"
    )
    message.add_attachment(
        b"%PDF-1.4", maintype="application", subtype="pdf", filename="fatura-alex.pdf"
    )

    sample = make_sample(message.as_bytes(), (), KNOWN, LISBON, seed=2)

    assert sample.ok, sample.reason
    assert sample.eml is not None
    text = sample.eml.decode("ascii")
    assert "fatura-alex" not in text
    assert "pixel.gif" not in text
    assert "GIF89a" not in text
    kinds = {entry.kind: entry for entry in sample.replaced}
    assert kinds[KIND_ATTACHMENT].count == 1
    assert kinds[KIND_IMAGE].count >= 2
    assert kinds[KIND_TRACKING].count == 1
    assert kinds[KIND_TRACKING].formats == [{"before": "S10", "after": "S10"}]
    assert "Alex" not in sample.sample_text
    assert "912 345 678" not in sample.sample_text
    assert "RR123456785PT" in sample.original_text


def test_a_name_written_with_entities_or_split_by_a_tag_is_replaced() -> None:
    """ "Al&#101;x Example", "Jo&atilde;o" and "Exam<span>ple</span>" are the
    names they spell (#28)."""
    known = Known(names=["Alex Example", "João Exemplo"], addresses=[ADDRESS])
    message = _email(
        BODY,
        "<p>Ol&aacute; Al&#101;x Example, e Jo&atilde;o Exemplo,</p>"
        "<p>Cliente: Alex Exam<span>ple</span></p>"
        "<p>O seu objeto RR123456785PT est&aacute; em tr&acirc;nsito.</p>"
        "<p>Data prevista de entrega: 19/11/2026</p>",
    )

    sample = make_sample(message.as_bytes(), (), known, LISBON, seed=3)

    assert sample.ok, sample.reason
    assert sample.eml is not None
    text = sample.eml.decode("ascii")
    for spelled in ("Al&#101;x", "Jo&atilde;o", "Exam<span>"):
        assert spelled not in text


def test_a_name_written_with_other_accents_is_replaced() -> None:
    """ "Sám Example" and "&Agrave;lex" are the names "Sam Example" and "Alex"
    with accents, also in the plain text only and as combining marks (#28)."""
    known = Known(names=["Alex Example", "Sam Example"], addresses=[ADDRESS])
    message = _email(
        BODY + "\nPara: Sám Example\nCópia: Sa\u0301m Example\n",
        "<p>Ol&aacute; &Agrave;lex Example,</p>"
        "<p>O seu objeto RR123456785PT est&aacute; em tr&acirc;nsito.</p>"
        "<p>Data prevista de entrega: 19/11/2026</p>",
    )

    sample = make_sample(message.as_bytes(), (), known, LISBON, seed=3)

    assert sample.ok, sample.reason
    assert sample.eml is not None
    assert sample.sample_text
    for spelled in ("Sám", "Sa\u0301m", "Àlex", "Example"):
        assert spelled not in sample.sample_text
    assert "&Agrave;lex" not in sample.eml.decode("ascii")


def test_a_leak_refuses_the_sample() -> None:
    """A name no replacement finds and the scan does, folded: no sample."""
    message = _email(
        BODY,
        "<p>Ol&aacute; \uff21\uff4c\uff45\uff58 Example,</p>"
        "<p>O seu objeto RR123456785PT est&aacute; em tr&acirc;nsito.</p>"
        "<p>Data prevista de entrega: 19/11/2026</p>",
    )

    sample = make_sample(message.as_bytes(), (), KNOWN, LISBON, seed=3)

    assert not sample.ok
    assert sample.reason == REASON_LEAK
    assert sample.eml is None
    assert sample.sample_text == ""


COUNTDOWN = (
    "Que comece a contagem decrescente! Temos o seu envio 123456789011 de "
    "Exemplostore.com para entregar nos próximos dias."
)
# What the mailbox shows of it: GLS's notice, with its estimated day.
SHOWN = (
    f"GLS\n{COUNTDOWN}\nData de entrega prevista: 18/12/2026\nRemetente: "
    "Exemplostore.com\nPode acompanhar o seu envio no site da GLS a qualquer "
    "momento, ou alterar a entrega com o FlexDeliveryService."
)


def _as_sent(html: str) -> bytes:
    """GLS's countdown notice as its mailbox may give it as sent: an HTML part,
    and the e-mail's body in a file Parcels doesn't read (#35)."""
    message = EmailMessage()
    message["From"] = "GLS PT Informa <noreply@gls-portugal.com>"
    message["To"] = f"Alex Example <{ADDRESS}>"
    message["Subject"] = COUNTDOWN
    message["Date"] = "Wed, 16 Dec 2026 14:21:22 +0100"
    message["Message-ID"] = "<abc123@gls-portugal.com>"
    message.set_content(html, subtype="html")
    message.add_attachment(
        b"\x78\x9f\x3e\x22",
        maintype="application",
        subtype="ms-tnef",
        filename="winmail.dat",
    )
    return message.as_bytes()


def test_an_email_that_reads_no_text_as_sent_gets_no_sample() -> None:
    """Its text as sent is empty while its mailbox shows GLS's notice: no
    sample, but an outline of its parts, never what they hold (#35)."""
    raw = _as_sent("")
    for fetched in (SHOWN, None):
        sample = make_sample(raw, (), KNOWN, LISBON, seed=1, fetched_text=fetched)
        assert (sample.ok, sample.reason, sample.eml) == (
            False,
            REASON_NOT_AS_SENT,
            None,
        )
        assert sample.original_text == ""
        assert [(p["type"], p["bytes"], p["file"]) for p in sample.parts] == [
            ("multipart/mixed", None, False),
            ("text/html", 1, False),
            ("application/ms-tnef", 4, True),
        ]
        assert "winmail" not in str(sample.parts)


def test_an_email_that_reads_much_less_as_sent_gets_no_sample() -> None:
    """Its text as sent is a fraction of what its mailbox shows (#35)."""
    raw = _as_sent(f"<p>{COUNTDOWN}</p>")
    less = make_sample(raw, (), KNOWN, LISBON, seed=1, fetched_text=SHOWN * 2)
    assert (less.ok, less.reason) == (False, REASON_NOT_AS_SENT)
    alike = make_sample(raw, (), KNOWN, LISBON, seed=1, fetched_text=COUNTDOWN)
    assert alike.reason != REASON_NOT_AS_SENT


def test_a_links_secret_is_made_up() -> None:
    """GLS's Flex link "key", a token: made up even when only letters (#35)."""
    message = _email(
        BODY,
        "<p>Olá Alex Example,</p><p>O seu objeto RR123456785PT está em trânsito.</p>"
        '<p><a href="https://gls-group.eu/fdf?unitno=RR123456785PT&key=AbCdEfGh">'
        "Alterar a entrega</a></p>",
    )
    sample = make_sample(message.as_bytes(), (), KNOWN, LISBON, seed=2)
    assert sample.ok, sample.reason
    assert sample.eml is not None
    assert "AbCdEfGh" not in sample.eml.decode("ascii")
    assert "key=" in sample.eml.decode("ascii")


def test_a_number_without_a_made_up_twin_refuses_the_sample() -> None:
    """When no made-up number reads as the original does, there's no sample."""
    with patch("custom_components.parcels.sample.made_up_number", return_value=None):
        sample = make_sample(_email(BODY).as_bytes(), (), KNOWN, LISBON, seed=4)
    assert (sample.ok, sample.reason) == (False, REASON_NUMBER)


def test_the_samples_file_name() -> None:
    """Named after the day it's made."""
    assert sample_filename(date(2026, 12, 17)) == "parcels-sample-2026-12-17.eml"


def _made(
    html: str,
    *,
    known: Known = KNOWN,
    headers: dict[str, str] | None = None,
    numbers: tuple[tuple[str, str], ...] = (),
    plain: str = BODY,
) -> str:
    """Return the sample of CTT's e-mail with ``html``, as text; it must be made."""
    message = _email(plain, html)
    for name, value in (headers or {}).items():
        del message[name]
        message[name] = value
    sample = make_sample(message.as_bytes(), (), known, LISBON, seed=5, numbers=numbers)
    assert sample.ok, sample.reason
    assert sample.eml is not None
    parsed = BytesParser(policy=policy.default).parsebytes(sample.eml)
    parts = [
        part.get_content()
        for part in parsed.walk()
        if part.get_content_maintype() == "text"
    ]
    return "\n".join([str(parsed), *parts])


TRANSIT = (
    "<p>O seu objeto RR123456785PT está em trânsito.</p>"
    "<p>Data prevista de entrega: 19/11/2026</p>"
)


def test_the_headers_names_are_replaced_every_word() -> None:
    """To, Cc, Reply-To and Delivered-To name people Home Assistant may not
    know: their names, every word of them, and their addresses go (#28)."""
    text = _made(
        "<p>Olá Teo Inventado,</p><p><img alt='Para Teo Inventado'></p>"
        f"<p>Cópia para Noa Ficticia</p><p>Olá Teo,</p>{TRANSIT}",
        headers={
            "To": "Teo Inventado <teo@example.org>",
            "Cc": "Noa Ficticia <noa@example.org>",
            "Reply-To": "Ana Suposta <ana@example.org>",
            "Delivered-To": "teo@example.org",
        },
        plain="Olá Teo Inventado, Ana Suposta,\n\nO seu objeto RR123456785PT está "
        "em trânsito.\n\nData prevista de entrega: 19/11/2026\n",
    )
    for value in ("Teo", "Inventado", "Noa", "Ficticia", "Ana Suposta", "example.org"):
        assert value not in text


def test_a_forward_from_a_person_replaces_who_sent_it() -> None:
    """An e-mail a person forwarded: From is theirs, not the shop's (#28)."""
    known = Known(names=["Sam Example"], addresses=[ADDRESS, "sam@example.org"])
    text = _made(
        f"<p>Sam Example encaminhou:</p>{TRANSIT}",
        known=known,
        headers={"From": "Sam Example <sam@example.org>"},
    )
    assert "Sam" not in text
    assert "sam@example.org" not in text


def test_a_shop_sharing_a_word_with_a_person_stays_the_shop() -> None:
    """ "Example Store" isn't Alex Example: its name and address stay, and the
    sample reads as the original, its shop included (#28)."""
    raw = (EMAIL_FIXTURES / "common/order_confirmation.eml").read_bytes()
    sample = make_sample(raw, (), KNOWN, LISBON, seed=1)
    assert sample.ok, sample.reason
    assert sample.eml is not None
    sender = BytesParser(policy=policy.default).parsebytes(sample.eml)["From"]
    assert sender == "Example Store <orders@example-store.example>"


def _signed(sender: str, subject: str, body: str) -> bytes:
    """Return an e-mail whose sender's domain signed it, as raw bytes."""
    domain = parseaddr(sender)[1].rpartition("@")[2]
    return (
        "Authentication-Results: mx.example.net;\n"
        f" dkim=pass header.i=@{domain} header.s=s1;\n"
        f" spf=pass smtp.mailfrom={parseaddr(sender)[1]};\n"
        f" dmarc=pass header.from={domain}\n"
        f"From: {sender}\nTo: Alex Doe <{ADDRESS}>\nSubject: {subject}\n"
        f"Date: Thu, 17 Dec 2026 10:10:00 +0000\nMessage-ID: <t-1@{domain}>\n"
        "MIME-Version: 1.0\nContent-Type: text/plain; charset=UTF-8\n\n" + body
    ).encode()


def test_a_relayed_sender_stays_who_sent_it() -> None:
    """Paack's e-mail through Apple's private relay: the sample's From is a
    made-up relay address of the same sender, read alike, and the real
    address's random groups never leave Home Assistant (#55)."""
    groups = "ab12cd34ef56gh_k7m9p2q4"
    subject, body = NEWER_NOTICES["today"]
    raw = _signed(
        f"Paack <notifications_at_paack_co_{groups}@icloud.com>", subject, body
    )

    sample = make_sample(raw, (), KNOWN, LISBON, seed=1)

    assert sample.ok, sample.reason
    assert sample.eml is not None
    name, address = parseaddr(
        str(BytesParser(policy=policy.default).parsebytes(sample.eml)["From"])
    )
    assert (name, relayed_sender(address)) == ("Paack", "notifications@paack.co")
    assert address.endswith("@icloud.com")
    for group in groups.split("_"):
        assert group not in sample.eml.decode()


def _shop(shop: str, address: str, greeting: str) -> bytes:
    domain = address.rpartition("@")[2]
    return _signed(
        f"{shop} <{address}>",
        "Encomenda AS-55121 enviada",
        f"{greeting}\nA sua encomenda AS-55121 foi enviada pelos CTT.\n"
        "Número de seguimento: RR123456785PT\n"
        f"Obrigado pela sua compra,\n{shop}\nhttps://www.{domain}/conta\n",
    )


@pytest.mark.parametrize(
    ("shop", "address", "person", "greeting"),
    [
        ("Alex Store", "encomendas@alex-store.example", "Alex Example", "Olá Alex,"),
        ("Loja Samarra", "envios@loja-samarra.example", "Sam Example", "Olá Sam,"),
        ("Loja Banana", "envios@loja-banana.example", "Ana Example", "Olá Ana,"),
        (
            "Example Store",
            "loja@example-store.example",
            "Alex Example",
            "Caro Example,",
        ),
        ("Kim Store", "encomendas@kim-store.example", "Kim", "Olá Kim,"),
    ],
)
def test_a_persons_name_is_replaced_outside_the_shops_own(
    shop: str, address: str, person: str, greeting: str
) -> None:
    """A person's word stays only inside the shop's own name, address and
    domain, where they're written whole: "Olá Alex," is replaced in Alex
    Store's e-mail, and "Loja Samarra" holds no Sam (#28)."""
    known = Known(names=[person], addresses=[ADDRESS])
    sample = make_sample(_shop(shop, address, greeting), (), known, LISBON, seed=1)

    assert sample.ok, sample.reason
    assert sample.eml is not None
    word = greeting.split()[-1].strip(",")
    assert not re.search(rf"\b{word}\b", sample.sample_text.splitlines()[0])
    assert f"\n{shop}\n" in sample.sample_text
    assert f"https://www.{address.rpartition('@')[2]}/conta" in sample.sample_text
    sender = BytesParser(policy=policy.default).parsebytes(sample.eml)["From"]
    assert sender == f"{shop} <{address}>"


def test_a_persons_word_left_outside_the_shops_name_refuses_the_sample() -> None:
    """The scan looks for each word of a person's name, outside the shop's
    own: "Alex" in full-width letters, which no replacement finds, refuses
    Alex Store's (#28)."""
    raw = _shop(
        "Alex Store", "encomendas@alex-store.example", "Olá \uff21\uff4c\uff45\uff58,"
    )
    sample = make_sample(raw, (), KNOWN, LISBON, seed=1)
    assert (sample.ok, sample.reason) == (False, REASON_LEAK)


FORWARDED = (
    "Vê isto.\n\n{sign_off}\n\n{divider}\n"
    "De: Loja Desconhecida <envios@loja-desconhecida.example>\n"
    "Assunto: Encomenda 4713-2026 a caminho\n\n"
    "A sua encomenda segue com a transportadora.\n"
    "Número de seguimento: RR123456785PT\n"
)
DIVIDER = "---------- Mensagem encaminhada ---------"


def _forwarded_by_rui(sender: str, subject: str, body: str) -> str:
    """Return the sample of a forward as its text and From; it must be made."""
    sample = make_sample(_signed(sender, subject, body), (), KNOWN, LISBON, seed=1)
    assert sample.ok, sample.reason
    assert sample.eml is not None
    made = BytesParser(policy=policy.default).parsebytes(sample.eml)["From"]
    return f"{made}\n{sample.sample_text}\n{sample.eml.decode('ascii')}"


@pytest.mark.parametrize(
    ("sender", "sign_off"),
    [
        ("Rui Silva <rui@familia-silva.example>", "Abraço, Rui"),
        ("rui@familia-silva.example", "Abraço, Rui"),
        ("rui@familia-silva.example", "Kind regards,\nRui Silva"),
    ],
)
def test_a_forward_from_someone_parcels_doesnt_know_replaces_them(
    sender: str, sign_off: str
) -> None:
    """A forward's From is who forwarded it, a person, also at their own
    domain: their name, address and sign-off are replaced (#28)."""
    body = FORWARDED.format(sign_off=sign_off, divider=DIVIDER)
    text = _forwarded_by_rui(sender, "Fwd: Encomenda 4713-2026 a caminho", body)
    for value in ("Rui", "Silva", "familia-silva"):
        assert value not in text


@pytest.mark.parametrize(
    ("subject", "divider"),
    [
        *((f"{prefix} Encomenda 4713", "") for prefix in ("Fw:", "ENC:", "RV:")),
        *((f"{prefix} Encomenda 4713", "") for prefix in ("WG:", "TR :", "I:")),
        *((f"{prefix} Encomenda 4713", "") for prefix in ("Doorst:", "Re: Fwd:")),
        *(
            ("Encomenda 4713", divider)
            for divider in (
                "---------- Forwarded message ---------",
                "Begin forwarded message:",
                "-------- Message transféré --------",
                "---------- Weitergeleitete Nachricht ---------",
                "---------- Messaggio inoltrato ---------",
                "---------- Doorgestuurd bericht ---------",
                "---------- Mensaje reenviado ---------",
            )
        ),
    ],
)
def test_a_forward_is_known_by_its_subject_or_its_divider(
    subject: str, divider: str
) -> None:
    """Outlook's prefixes in 7 languages, or a forwarded message's divider."""
    body = FORWARDED.format(sign_off="", divider=divider)
    text = _forwarded_by_rui("Rui Silva <rui@familia-silva.example>", subject, body)
    for value in ("Rui", "Silva", "familia-silva"):
        assert value not in text


def test_a_shops_reply_quoting_an_earlier_message_keeps_its_from() -> None:
    """A reply's "Original Message" isn't a forward: the shop stays."""
    raw = _signed(
        "Loja Exemplo <apoio@loja-exemplo.example>",
        "Re: Encomenda AS-55121",
        "Olá Alex,\nA sua encomenda AS-55121 foi enviada pelos CTT.\n"
        "Número de seguimento: RR123456785PT\nLoja Exemplo\n\n"
        "-----Original Message-----\nFrom: Alex Doe\nQuando chega?\n",
    )
    sample = make_sample(raw, (), KNOWN, LISBON, seed=1)
    assert sample.ok, sample.reason
    assert sample.eml is not None
    sender = BytesParser(policy=policy.default).parsebytes(sample.eml)["From"]
    assert sender == "Loja Exemplo <apoio@loja-exemplo.example>"
    assert "Alex" not in sample.sample_text


@pytest.mark.parametrize("person", ["Bruna Quintela", "Ivone Arganil", "Caio"])
def test_made_up_words_are_never_a_persons(person: str) -> None:
    """A person named like a made-up word stays found: the vocabulary avoids
    their words, and the scan never strips them (#28)."""
    known = Known(names=[person, "Alex Example"], addresses=[ADDRESS])
    text = _made(f"<p>Olá {person}, Alex Example,</p>{TRANSIT}", known=known)
    for word in person.split():
        assert word not in text
    message = _email(BODY, f"<p>Olá {person.upper()}&shy;,</p>{TRANSIT}")
    hidden = make_sample(message.as_bytes(), (), known, LISBON, seed=5)
    assert not hidden.ok or person.split()[0].upper() not in (hidden.eml or b"").decode(
        "ascii", "replace"
    )


def test_streets_on_the_labels_line_and_after_it_are_replaced() -> None:
    """Amazon's "Morada de entrega Name, Street, Postcode City" on one line,
    "Entregar a:" and a label's line followed by another label (#28)."""
    text = _made(
        "<p>Morada de entrega Alex Example, Rua das Flores 12, 1000-001 Lisboa</p>"
        "<p>Entregar a: Alex Example, Avenida Central 7, 4000-123 Porto</p>"
        f"{TRANSIT}",
    )
    for value in ("Rua das Flores", "Avenida Central", "1000-001", "4000-123"):
        assert value not in text
    assert "19/11/2026" in text


def test_labelled_and_stored_order_numbers_are_replaced() -> None:
    """Order numbers in labelled fields, whichever reader runs, and those
    Parcels noted or the local AI read (#28)."""
    text = _made(
        "<p>Encomenda n.º EX-48213</p><p>N.º de pedido: 7731-ABC</p>"
        f"<p>Order #A55219</p><p>Bestellnummer 99120</p><p>Ref. QZ4471</p>{TRANSIT}",
        numbers=(("QZ4471", "order_number"),),
    )
    for value in ("48213", "7731", "A55219", "99120", "QZ4471"):
        assert value not in text


@pytest.mark.parametrize(
    "phone",
    ["06 12 34 56 78", "06.12.34.56.78", "612 34 56 78", "347 123 4567"],
)
def test_french_spanish_and_italian_phones_are_replaced(phone: str) -> None:
    text = _made(f"<p>Téléphone : {phone}</p>{TRANSIT}")
    assert phone not in text


def test_a_postcode_before_a_place_is_replaced() -> None:
    text = _made(f"<p>Llegará a Calle Ejemplo 5, 28001 Madrid.</p>{TRANSIT}")
    assert "28001" not in text


def test_numbers_and_codes_written_in_pieces_are_replaced() -> None:
    """Entities, no-break and zero-width spaces, soft hyphens and tags inside
    a number or a code don't keep it (#28)."""
    text = _made(
        "<p>Objeto: RR&#49;23456785PT</p><p>RR&nbsp;123&nbsp;456&nbsp;785&nbsp;PT</p>"
        "<p>RR12345\u200b6785PT</p><p>RR123&shy;456785PT</p>"
        "<p>Código de levantamento: 48<b>2193</b></p>"
        "<p>RR123<span>456785</span>PT</p>"
        f"{TRANSIT}",
    )
    flat = text.replace("&nbsp;", "").replace("\u200b", "").replace("&shy;", "")
    flat = re.sub(r"<[^>]*>", "", flat)
    assert "123456785" not in flat
    assert "RR&#49;23" not in text
    assert "482193" not in flat


def test_a_links_base64_token_is_made_up() -> None:
    """A path segment without a digit, base64 of a mailbox, isn't kept (#28)."""
    text = _made(
        '<p><a href="https://track.example.net/u/YWxleEBleGFtcGxlLmNvbQ/t">'
        f"Seguir</a></p>{TRANSIT}"
    )
    assert "YWxleEBleGFtcGxlLmNvbQ" not in text


def test_who_signed_for_it_and_what_only_the_plain_text_says_are_replaced() -> None:
    """A neighbour who signed for it, and a phone or a postcode the plain text
    alone gives (#28)."""
    text = _made(
        f"<p>Recebido por: Rita Gomes</p>{TRANSIT}",
        plain="Recebido por: Rita Gomes\nTelefone: 913 456 789\n1100-148 Lisboa\n\n"
        "O seu objeto RR123456785PT está em trânsito.\n",
    )
    for value in ("Rita", "Gomes", "913 456 789", "1100-148"):
        assert value not in text


def test_a_pickup_point_in_a_sentence_keeps_what_it_is() -> None:
    """ "…no Ponto CTT Papelaria Inventada." stays a CTT point, renamed (#28)."""
    message = _email(
        "O seu objeto RR123456785PT está disponível para levantamento no Ponto CTT "
        "Papelaria Inventada.\n",
        "<p>O seu objeto RR123456785PT está disponível para levantamento no Ponto CTT "
        "Papelaria Inventada.</p>",
    )
    sample = make_sample(message.as_bytes(), (), KNOWN, LISBON, seed=5)
    assert sample.ok, sample.reason
    assert sample.eml is not None
    assert b"Papelaria" not in sample.eml
    assert "Ponto CTT" in sample.sample_text
