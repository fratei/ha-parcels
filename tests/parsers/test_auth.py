"""Tests for Authentication-Results parsing and sender verification."""

from __future__ import annotations

import pytest

from custom_components.parcels.parsers.auth import (
    parse_authentication_results,
    verify_sender,
)
from custom_components.parcels.parsers.base import MailMessage
from custom_components.parcels.parsers.normalize import (
    message_from_bytes,
    message_from_graph,
)

GMAIL_AMAZON = (
    "mx.google.com;\n"
    "       dkim=pass header.i=@amazon.es header.s=abc header.b=Xy12;\n"
    "       spf=pass (google.com: domain of 20261117@bounces.amazon.es designates"
    " 54.240.1.1 as permitted sender) smtp.mailfrom=20261117@bounces.amazon.es;\n"
    "       dmarc=pass (p=QUARANTINE sp=QUARANTINE dis=NONE) header.from=amazon.es"
)
OUTLOOK_AMAZON = (
    "spf=pass (sender IP is 54.240.1.1) smtp.mailfrom=bounces.amazon.es; dkim=pass"
    " (signature was verified) header.d=amazon.es;dmarc=pass action=none"
    " header.from=amazon.es;compauth=pass reason=100"
)


def _message(
    sender: str,
    *auth_headers: str,
    provider: str = "google",
    extra_headers: str = "",
    html: str = "<p>Hello</p>",
) -> MailMessage:
    """Build a message with the given Authentication-Results, topmost first."""
    lines = [f"Authentication-Results: {value}" for value in auth_headers]
    raw = (
        "\n".join(
            [
                "Return-Path: <bounce@example.net>",
                *lines,
                f"From: {sender}",
                "To: Alex Doe <alex@example.com>",
                "Subject: Your order has shipped",
                "Date: Tue, 17 Nov 2026 09:12:00 +0000",
                "Message-ID: <20261117091200.a1@mail.example.net>",
                "MIME-Version: 1.0",
            ]
        )
        + "\n"
        + extra_headers
        + "Content-Type: text/html; charset=UTF-8\n\n"
        + html
        + "\n"
    )
    return message_from_bytes(
        raw.encode(), mailbox="alex@example.com", provider_id="t", provider=provider
    )


def test_parse_gmail_style() -> None:
    """Gmail headers carry the authserv-id and comments with ``;``."""
    auth = parse_authentication_results(GMAIL_AMAZON)
    assert auth.authserv_id == "mx.google.com"
    assert auth.dkim_pass_domains == ("amazon.es",)
    assert auth.dmarc_pass
    assert auth.dmarc_domain == "amazon.es"
    assert auth.spf_pass
    assert auth.spf_domain == "bounces.amazon.es"


def test_parse_outlook_style() -> None:
    """Outlook.com headers have no authserv-id."""
    auth = parse_authentication_results(OUTLOOK_AMAZON)
    assert auth.authserv_id is None
    assert auth.dkim_pass_domains == ("amazon.es",)
    assert auth.dmarc_pass
    assert auth.dmarc_domain == "amazon.es"
    assert auth.spf_pass
    assert auth.spf_domain == "bounces.amazon.es"


def test_parse_multiple_dkim_signatures() -> None:
    """Every passing DKIM signature counts; failing ones do not."""
    auth = parse_authentication_results(
        "mx.google.com; dkim=pass header.i=@shop.example header.s=s1;"
        " dkim=pass header.d=shopifyemail.com (a; comment=with ; semicolons);"
        " dkim=fail header.d=other.example; dkim=pass header.i=user@mail.shop.example;"
        " dmarc=fail (p=REJECT) header.from=shop.example"
    )
    assert auth.dkim_pass_domains == (
        "shop.example",
        "shopifyemail.com",
        "mail.shop.example",
    )
    assert not auth.dmarc_pass
    assert auth.dmarc_domain == "shop.example"
    assert not auth.spf_pass


@pytest.mark.parametrize("value", ["", "none", ";;;", "mx.google.com; none", "x=("])
def test_parse_garbage(value: str) -> None:
    """Empty or malformed values parse to an empty result."""
    auth = parse_authentication_results(value)
    assert auth.dkim_pass_domains == ()
    assert not auth.dmarc_pass
    assert not auth.spf_pass


def test_verify_gmail_known_sender() -> None:
    """An aligned DMARC pass on an allow-listed domain is trusted."""
    verdict = verify_sender(_message("Amazon.es <envio@amazon.es>", GMAIL_AMAZON))
    assert verdict.domain == "amazon.es"
    assert verdict.authenticated
    assert verdict.known
    assert verdict.method == "dmarc"
    assert verdict.reason == "ok"
    assert not verdict.shopify


def test_verify_outlook_known_sender() -> None:
    """Outlook.com's header without authserv-id is trusted for Microsoft."""
    message = _message(
        "Amazon.es <envio@amazon.es>", OUTLOOK_AMAZON, provider="microsoft"
    )
    verdict = verify_sender(message)
    assert verdict.authenticated
    assert verdict.known
    assert verdict.reason == "ok"


def test_verify_subdomain_alignment() -> None:
    """A DKIM pass for a subdomain aligns with the organizational domain."""
    message = _message(
        "Amazon <ship-confirm@marketplace.amazon.es>",
        "mx.google.com; dkim=pass header.d=bounces.amazon.es; spf=softfail",
    )
    verdict = verify_sender(message)
    assert verdict.domain == "marketplace.amazon.es"
    assert verdict.authenticated
    assert verdict.method == "dkim"
    assert verdict.reason == "ok"


def test_verify_misaligned_dkim() -> None:
    """A DKIM pass for an e-mail service provider does not authenticate."""
    message = _message(
        "Amazon <envio@amazon.es>",
        "mx.google.com; dkim=pass header.d=sendgrid.net;"
        " spf=pass smtp.mailfrom=bounce@sendgrid.net; dmarc=fail header.from=amazon.es",
    )
    verdict = verify_sender(message)
    assert not verdict.authenticated
    assert verdict.known
    assert verdict.reason == "not_aligned"


def test_verify_dmarc_fail_with_aligned_dkim() -> None:
    """An aligned DKIM pass still authenticates when DMARC is reported failed."""
    message = _message(
        "DHL <noreply@dhl.de>",
        "mx.google.com; dkim=pass header.i=@dhl.de; dmarc=fail header.from=dhl.de",
    )
    verdict = verify_sender(message)
    assert verdict.authenticated
    assert verdict.method == "dkim"


def test_verify_dmarc_fail() -> None:
    """A DMARC fail without an aligned DKIM pass is not authenticated."""
    message = _message(
        "DHL <noreply@dhl.de>",
        "mx.google.com; dkim=fail header.d=dhl.de; spf=pass smtp.mailfrom=dhl.de;"
        " dmarc=fail (p=REJECT) header.from=dhl.de",
    )
    verdict = verify_sender(message)
    assert not verdict.authenticated
    assert verdict.reason == "not_aligned"


def test_verify_spf_alone_is_not_enough() -> None:
    """SPF is not aligned with the From header and never authenticates."""
    message = _message(
        "CTT <noreply@ctt.pt>", "mx.google.com; spf=pass smtp.mailfrom=noreply@ctt.pt"
    )
    assert not verify_sender(message).authenticated


def test_verify_spoofed_brand() -> None:
    """A look-alike domain passing DMARC for itself is authenticated, not known."""
    message = _message(
        "DHL <dhl@dhl-tracking.example>",
        "mx.google.com; dkim=pass header.d=dhl-tracking.example;"
        " dmarc=pass header.from=dhl-tracking.example",
    )
    verdict = verify_sender(message)
    assert verdict.domain == "dhl-tracking.example"
    assert verdict.authenticated
    assert not verdict.known
    assert verdict.reason == "unknown_sender"


def test_verify_ignores_forged_lower_header() -> None:
    """Only the topmost Authentication-Results header counts."""
    message = _message(
        "CTT <noreply@ctt.pt>",
        "mx.google.com; dkim=none; spf=neutral; dmarc=none header.from=ctt.pt",
        "mx.google.com; dkim=pass header.d=ctt.pt; dmarc=pass header.from=ctt.pt",
    )
    verdict = verify_sender(message)
    assert not verdict.authenticated
    assert verdict.reason == "not_aligned"


@pytest.mark.parametrize(
    ("provider", "header"),
    [
        ("google", "mx.attacker.example; dkim=pass header.d=ctt.pt"),
        ("google", "dkim=pass header.d=ctt.pt; dmarc=pass header.from=ctt.pt"),
        ("microsoft", GMAIL_AMAZON.replace("amazon.es", "ctt.pt")),
        ("imap", "mx.google.com; dkim=pass header.d=ctt.pt"),
    ],
)
def test_verify_untrusted_authserv(provider: str, header: str) -> None:
    """Headers not written by the mailbox provider are ignored."""
    verdict = verify_sender(_message("CTT <noreply@ctt.pt>", header, provider=provider))
    assert not verdict.authenticated
    assert verdict.known
    assert verdict.reason == "untrusted_authserv"


def test_verify_without_header() -> None:
    """A message without Authentication-Results is not authenticated."""
    verdict = verify_sender(_message("CTT <noreply@ctt.pt>"))
    assert not verdict.authenticated
    assert verdict.method == "none"
    assert verdict.reason == "no_auth_header"


def test_verify_trusted_domains() -> None:
    """Domains trusted by the user count as known, including subdomains."""
    message = _message(
        "Loja Exemplo <encomendas@mail.loja-exemplo.example>",
        "mx.google.com; dkim=pass header.d=loja-exemplo.example;"
        " dmarc=pass header.from=mail.loja-exemplo.example",
    )
    assert verify_sender(message).reason == "unknown_sender"
    verdict = verify_sender(message, ["Loja-Exemplo.example"])
    assert verdict.authenticated
    assert verdict.known
    assert verdict.reason == "ok"


def test_verify_shopify_store_by_dkim() -> None:
    """A store e-mail signed by Shopify's DKIM key is known."""
    message = _message(
        "Loja Exemplo <loja@loja-exemplo.example>",
        "mx.google.com; dkim=pass header.i=@loja-exemplo.example header.s=shopify;"
        " dkim=pass header.i=@shopifyemail.com header.s=s1;"
        " dmarc=pass header.from=loja-exemplo.example",
    )
    verdict = verify_sender(message)
    assert verdict.authenticated
    assert verdict.known
    assert verdict.shopify
    assert verdict.shopify_signed
    assert verdict.reason == "ok"


def test_verify_shopify_links_alone_are_not_known() -> None:
    """Shopify links and headers mark a store but never make it known."""
    message = _message(
        "Loja Exemplo <loja@loja-exemplo.example>",
        "mx.google.com; dkim=pass header.d=loja-exemplo.example;"
        " dmarc=pass header.from=loja-exemplo.example",
        extra_headers="X-Shopify-Shop-Id: 12345\n",
        html=(
            '<a href="https://loja-exemplo.myshopify.com/orders/1">Order</a>'
            '<img src="https://cdn.shopify.com/s/files/logo.png">'
        ),
    )
    verdict = verify_sender(message)
    assert verdict.authenticated
    assert verdict.shopify
    assert not verdict.shopify_signed
    assert not verdict.known
    assert verdict.reason == "unknown_sender"


def test_verify_shopify_link_only() -> None:
    """A single myshopify.com link sets the Shopify marker."""
    message = _message(
        "Loja Exemplo <loja@loja-exemplo.example>",
        "mx.google.com; dmarc=pass header.from=loja-exemplo.example",
        html='<a href="https://loja-exemplo.myshopify.com/x">Order</a>',
    )
    verdict = verify_sender(message)
    assert verdict.shopify
    assert not verdict.known


def test_verify_fixture(load_eml, verdict_for) -> None:
    """The shared fixtures produce Gmail-authenticated verdicts."""
    message = load_eml("common/small_shop_ctt.eml")
    verdict = verdict_for(message)
    assert verdict.authenticated
    assert verdict.reason == "unknown_sender"
    assert verdict_for(message, ["loja-exemplo.example"]).reason == "ok"


OUTLOOK_CTT = (
    "spf=pass (sender IP is 192.0.2.10) smtp.mailfrom=bounce.ctt.pt; dkim=pass"
    " (signature was verified) header.d=ctt.pt;dmarc=pass action=none"
    " header.from=ctt.pt;compauth=pass reason=100"
)
GRAPH_MARKER = ("X-IncomingTopHeaderMarker", "OriginalChecksum:0A1B;Count:12")


def _graph(address: str, *headers: tuple[str, str]) -> MailMessage:
    """Build a Graph message; ``headers`` are (name, value) in Graph's order."""
    return message_from_graph(
        {
            "id": "g1",
            "internetMessageId": "<20261117091200.g1@mail.example.net>",
            "from": {"emailAddress": {"name": "Sender", "address": address}},
            "subject": "Your order has shipped",
            "sentDateTime": "2026-11-17T09:12:00Z",
            "receivedDateTime": "2026-11-17T09:12:05Z",
            "body": {"contentType": "html", "content": "<p>Hello</p>"},
            "internetMessageHeaders": [
                {"name": name, "value": value} for name, value in headers
            ],
        },
        mailbox="alex@example.com",
    )


@pytest.mark.parametrize("prefix", ["", "mx.microsoft.com 1; ", "MX.Microsoft.com; "])
def test_verify_outlook_authserv_ids(prefix: str) -> None:
    """Outlook.com writes its header with or without an authserv-id."""
    message = _graph(
        "noreply@ctt.pt",
        ("Received", "from mail.example.net by mx.example.outlook.com"),
        ("Authentication-Results", prefix + OUTLOOK_CTT),
        GRAPH_MARKER,
    )
    verdict = verify_sender(message)
    assert verdict.verified
    assert verdict.method == "dmarc"
    assert verdict.check is not None
    assert verdict.check.used == 0


@pytest.mark.parametrize(
    "server",
    ["mx.microsoft.com.example.net", "protection.outlook.com", "mx.google.com"],
)
def test_verify_outlook_other_servers(server: str) -> None:
    """Only Microsoft's own authserv-id counts in an Outlook.com mailbox."""
    message = _graph(
        "noreply@ctt.pt", ("Authentication-Results", f"{server} 1; {OUTLOOK_CTT}")
    )
    verdict = verify_sender(message)
    assert not verdict.authenticated
    assert verdict.reason == "untrusted_authserv"
    assert verdict.check is not None
    assert verdict.check.servers == (server,)
    assert verdict.check.used is None


@pytest.mark.parametrize("forged_first", [True, False])
def test_verify_outlook_two_headers_fail_closed(forged_first: bool) -> None:
    """With two headers, one may be the sender's, and Graph's order can't tell."""
    provider = (
        "Authentication-Results",
        "spf=fail smtp.mailfrom=ctt.pt; dkim=none; dmarc=fail header.from=ctt.pt",
    )
    forged = (
        "Authentication-Results",
        "dkim=pass header.d=ctt.pt; dmarc=pass header.from=ctt.pt",
    )
    pair = (forged, provider) if forged_first else (provider, forged)
    verdict = verify_sender(_graph("noreply@ctt.pt", *pair, GRAPH_MARKER))
    assert not verdict.authenticated
    assert verdict.reason == "multiple_auth_results"
    assert verdict.check is not None
    assert verdict.check.headers == 2
    assert verdict.check.servers == ("", "")
    assert verdict.check.used is None


def test_verify_outlook_ignores_original_headers() -> None:
    """Microsoft renames headers from earlier hops; they're counted, not used."""
    message = _graph(
        "noreply@ctt.pt",
        ("Authentication-Results", "mx.microsoft.com 1; " + OUTLOOK_CTT),
        GRAPH_MARKER,
        ("Authentication-Results-Original", "mx.google.com; dkim=pass header.d=x.pt"),
    )
    verdict = verify_sender(message)
    assert verdict.verified
    assert verdict.check is not None
    assert verdict.check.headers == 1
    assert verdict.check.originals == 1


def test_sender_check_details() -> None:
    """The details hold server names and outcomes, never addresses."""
    message = _graph(
        "noreply@ctt.pt",
        ("Authentication-Results", "mx.microsoft.com 1; " + OUTLOOK_CTT),
    )
    check = verify_sender(message).check
    assert check is not None
    assert check.as_dict() == {
        "headers": 1,
        "servers": ["mx.microsoft.com"],
        "used": 0,
        "dkim": "pass",
        "dmarc": "pass",
        "spf": "pass",
        "originals": 0,
    }


def test_sender_check_gmail_uses_first_header() -> None:
    """Gmail's own header is the topmost one; the others are only counted."""
    message = _message(
        "CTT <noreply@ctt.pt>",
        "mx.google.com; dkim=pass header.d=ctt.pt; spf=softfail"
        " smtp.mailfrom=ctt.pt; dmarc=pass header.from=ctt.pt",
        "dkim=fail header.d=ctt.pt",
    )
    verdict = verify_sender(message)
    assert verdict.verified
    assert verdict.check is not None
    assert verdict.check.servers == ("mx.google.com", "")
    assert verdict.check.used == 0
    assert verdict.check.spf == "softfail"


@pytest.mark.parametrize("server", ["alex@example.com", "x" * 300, "bad_host!"])
def test_sender_check_hides_odd_server_names(server: str) -> None:
    """Anything that isn't a plain host name is reported as "(other)"."""
    message = _message("CTT <noreply@ctt.pt>", f"{server}; dkim=pass header.d=ctt.pt")
    check = verify_sender(message).check
    assert check is not None
    assert check.servers == ("(other)",)


def test_sender_check_without_header() -> None:
    """No header, no servers."""
    check = verify_sender(_message("CTT <noreply@ctt.pt>")).check
    assert check is not None
    assert (check.headers, check.servers, check.used) == (0, (), None)


# A made-up address of Apple's private relay (Hide My Email), and how Gmail
# finds an e-mail Apple's servers relayed (#55).
RELAY = "ab12cd34ef56gh_k7m9p2q4"
PAACK_RELAYED = f"Paack <notifications_at_paack_co_{RELAY}@icloud.com>"
SHOPIFY_RELAYED = (
    f"Loja Exemplo <store+12345678901_at_t_shopifyemail_com_{RELAY}@icloud.com>"
)
GMAIL_RELAY = {
    "pass": (
        "mx.google.com;\n"
        "       dkim=pass header.i=@icloud.com header.s=1a1hai header.b=Ab12;\n"
        "       spf=pass (google.com: domain of hme-bounce@icloud.com designates"
        " 17.57.155.1 as permitted sender) smtp.mailfrom=hme-bounce@icloud.com;\n"
        "       dmarc=pass (p=QUARANTINE sp=QUARANTINE dis=NONE) header.from=icloud.com"
    ),
    # Sent from elsewhere under a relay address: no pass of Apple's.
    "fail": (
        "mx.google.com;\n"
        "       spf=pass (google.com: domain of x@mail.example designates"
        " 192.0.2.1 as permitted sender) smtp.mailfrom=x@mail.example;\n"
        "       dmarc=fail (p=QUARANTINE sp=QUARANTINE dis=QUARANTINE)"
        " header.from=icloud.com"
    ),
}


@pytest.mark.parametrize("relay", ["pass", "fail"])
def test_verify_relayed_sender(relay: str) -> None:
    """Behind Apple's private relay, the relay's own pass authenticates the
    e-mail, and the original sender's domain makes it known: applied as
    Paack's own. Without that pass, it's neither (#55)."""
    verdict = verify_sender(_message(PAACK_RELAYED, GMAIL_RELAY[relay]))
    assert verdict.domain == "paack.co"
    assert verdict.verified is (relay == "pass")
    assert (verdict.method, verdict.reason) == (
        ("dmarc", "ok") if relay == "pass" else ("none", "not_aligned")
    )


@pytest.mark.parametrize("relay", ["pass", "fail"])
def test_verify_relayed_shopify_store(relay: str) -> None:
    """A store's e-mail from Shopify's own domain, relayed by Apple, counts
    as signed by Shopify once the relay's pass holds (#55)."""
    verdict = verify_sender(_message(SHOPIFY_RELAYED, GMAIL_RELAY[relay]))
    assert verdict.domain == "t.shopifyemail.com"
    assert (verdict.shopify_signed, verdict.known) == (relay == "pass",) * 2
    assert verdict.verified is (relay == "pass")


# Ana's own iCloud address, and the relay's address of Paack's e-mails.
ANA = "ana@icloud.com"
PAACK_RELAY = f"notifications_at_paack_co_{RELAY}@icloud.com"
OUTLOOK_RELAY = (
    "spf=pass (sender IP is 17.57.155.1) smtp.mailfrom=icloud.com; dkim=pass"
    " (signature was verified) header.d=icloud.com;dmarc=pass action=none"
    " header.from=icloud.com;compauth=pass reason=100"
)


@pytest.mark.parametrize(
    "sender",
    [
        PAACK_RELAY,
        f'"Paack" <{PAACK_RELAY}>',
        f"Paack (via Hide My Email) <{PAACK_RELAY}>",
        f"=?utf-8?q?Paack_=E2=80=93_Notifica=C3=A7=C3=B5es?= <{PAACK_RELAY}>",
        # An unquoted dot: a defect, but one address.
        f"Amazon.es <shipment-tracking_at_amazon_es_{RELAY}@icloud.com>",
    ],
)
def test_the_relay_s_own_from_header(sender: str) -> None:
    """The relay's From header: one address, the relay's, whatever its name
    (#55)."""
    message = _message(sender, GMAIL_RELAY["pass"])
    verdict = verify_sender(message)
    assert message.relayed
    assert (verdict.verified, verdict.known) == (True, True)
    assert verdict.domain != "icloud.com"


@pytest.mark.parametrize(
    ("sender", "extra"),
    [
        (f"{PAACK_RELAY} <{ANA}>", ""),
        (f'"notifications@paack.co" <{PAACK_RELAY}>', ""),
        (f"<{PAACK_RELAY}> ({ANA})", ""),
        (f"=?utf-8?b?YW5hQGljbG91ZC5jb20=?= <{PAACK_RELAY}>", ""),
        (f"{PAACK_RELAY}, {ANA}", ""),
        (f"Paack: {PAACK_RELAY};", ""),
        (f"Paack <{PAACK_RELAY}>", f"From: {ANA}\n"),
        (f"ana+notifications_at_paack_co_{RELAY}@icloud.com", ""),
    ],
    ids=[
        "relay-as-name",
        "address-in-name",
        "comment",
        "encoded-name",
        "two-addresses",
        "group",
        "two-from-lines",
        "plus-tag",
    ],
)
def test_an_icloud_user_never_passes_for_the_relay(sender: str, extra: str) -> None:
    """Apple signed for the address it read: a From header that another mail
    program may read otherwise is an iCloud user's own e-mail, free mail
    as before (#55)."""
    message = _message(sender, GMAIL_RELAY["pass"], extra_headers=extra)
    verdict = verify_sender(message)
    assert not message.relayed
    assert (verdict.domain, verdict.known) == ("icloud.com", False)


@pytest.mark.parametrize(
    ("graph_from", "headers", "relayed"),
    [
        (PAACK_RELAY, [("From", f"Paack <{PAACK_RELAY}>")], True),
        # No From header to check.
        (PAACK_RELAY, [], False),
        (PAACK_RELAY, [("From", f"{PAACK_RELAY} <{ANA}>")], False),
        (PAACK_RELAY, [("From", f"Paack <{PAACK_RELAY}>"), ("From", ANA)], False),
        # Graph's "from" isn't what the header reads.
        (ANA, [("From", f"Paack <{PAACK_RELAY}>")], False),
    ],
    ids=["relay", "no-header", "relay-as-name", "two-from-lines", "other-from"],
)
def test_outlook_goes_by_the_from_header(
    graph_from: str, headers: list[tuple[str, str]], relayed: bool
) -> None:
    """In Outlook.com, the From header among the e-mail's headers decides,
    and Graph's "from" must be its address (#55)."""
    message = _graph(
        graph_from, ("Authentication-Results", OUTLOOK_RELAY), GRAPH_MARKER, *headers
    )
    verdict = verify_sender(message)
    assert message.relayed is relayed
    assert verdict.authenticated
    assert (verdict.domain, verdict.known) == (
        ("paack.co", True) if relayed else ("icloud.com", False)
    )
