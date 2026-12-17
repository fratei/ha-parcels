"""Tests for the made-up numbers of anonymised samples (synthetic.py)."""

from __future__ import annotations

import random
import string

import pytest

from custom_components.parcels.parsers.tracking import (
    check_digit_ok,
    detect_carrier,
    is_s10,
    ups_check_digit_ok,
    validate_tracking_number,
)
from custom_components.parcels.synthetic import _dpd, made_up_number, same_shape

_CHARS = string.digits + string.ascii_uppercase


def _iso7064_37_36(body: str) -> str:
    """ISO/IEC 7064 MOD 37,36, as the standard writes it."""
    product = 36
    for char in body:
        total = (product + _CHARS.index(char)) % 36 or 36
        product = (2 * total) % 37
    return _CHARS[(37 - product) % 36]


def _gs1(body: str) -> str:
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(body[::-1]))
    return str(-total % 10)


def test_dpds_check_character_is_iso_7064_mod_37_36() -> None:
    """DPD's check character, as the standard computes it."""
    rng = random.Random(3)
    for _ in range(200):
        body = "".join(rng.choice(string.digits) for _ in range(14))
        assert _dpd(body) == _iso7064_37_36(body)


@pytest.mark.parametrize(
    ("number", "carrier", "fmt"),
    [
        ("RR123456785PT", "ctt", "S10"),
        ("1Z999AA10123456784", "ups", "UPS 1Z"),
        ("1234567891", "dhl", "DHL Express"),
        ("123456789012", "fedex", "FedEx 12"),
    ],
)
def test_a_number_with_a_check_digit_gets_another_valid_one(
    number: str, carrier: str, fmt: str
) -> None:
    """Of the same format, valid, and read as its original is."""
    rng = random.Random(1)
    for _ in range(20):
        made = made_up_number(number, carrier, rng)
        assert made is not None
        assert (made.format, made.checked) == (fmt, True)
        assert made.number != number
        assert len(made.number) == len(number)
        assert check_digit_ok(made.number, carrier)
        assert validate_tracking_number(made.number, carrier)
        assert detect_carrier(made.number) == detect_carrier(number)
    assert is_s10(made_up_number("RR123456785PT", "ctt", rng).number)  # type: ignore[union-attr]
    assert ups_check_digit_ok(
        made_up_number("1Z999AA10123456784", "ups", rng).number  # type: ignore[union-attr]
    )


def test_gs1_numbers_keep_their_prefix_and_check_digit() -> None:
    """An SSCC keeps its extension digit and company prefix (DHL Paket's
    00340434), and a Correos Express label holds its shipment's digits.
    """
    rng = random.Random(2)
    digits = "34043416" + "123456789"
    sscc = f"00{digits}{_gs1(digits)}"
    assert detect_carrier(sscc) == "dhl"
    made = made_up_number(sscc, "dhl", rng)
    assert made is not None
    assert made.format == "SSCC"
    assert made.number.startswith("0034043416")
    assert made.number[-1] == _gs1(made.number[2:19])
    assert detect_carrier(made.number) == "dhl"

    shipment = "9" + "12345678901234"
    shipment += _gs1(shipment)
    label = "6" + shipment[1:15] + "0182820"
    label += _gs1(label)
    taken: dict[str, str] = {}
    made_shipment = made_up_number(shipment, "correos_express", rng, taken)
    assert made_shipment is not None
    taken[shipment] = made_shipment.number
    made_label = made_up_number(label, "correos_express", rng, taken)
    assert made_label is not None
    assert made_label.number[1:15] == made_shipment.number[1:15]
    assert made_label.number[-1] == _gs1(made_label.number[:-1])


@pytest.mark.parametrize(
    ("number", "carrier", "kept"),
    [
        ("TBA123456789012", "amazon", "TBA"),
        ("JJD000390001234567890", "dhl", "JJD"),
        ("3SWVBX0451239", "postnl", "3S"),
        ("Qm7Rt2Kp9_2", "paack", ""),
        ("620417393436", "gls", ""),
    ],
)
def test_a_number_without_a_known_check_keeps_its_shape(
    number: str, carrier: str, kept: str
) -> None:
    """Format-compatible: its marker, digits for digits, letters for letters."""
    made = made_up_number(number, carrier, random.Random(4))
    assert made is not None
    assert (made.format, made.checked) == ("same shape", False)
    assert made.number.startswith(kept)
    assert made.number != number
    assert [c.isdigit() for c in made.number] == [c.isdigit() for c in number]
    assert validate_tracking_number(made.number, carrier) == validate_tracking_number(
        number, carrier
    )


def test_same_shape_keeps_case_and_separators() -> None:
    """Digits, upper- and lower-case letters stay what they were."""
    made = same_shape("Ab-12_cD", random.Random(5))
    assert made[2] == "-"
    assert made[5] == "_"
    assert made[0].isupper()
    assert made[1].islower()
    assert made[3:5].isdigit()
