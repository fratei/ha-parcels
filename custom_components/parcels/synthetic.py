"""Made-up numbers for anonymised samples, in the format of the originals.

With a valid check digit where the format has a public one
(research-070-recipient-anon.md, B, "Synthetic tracking numbers"): UPU S10,
UPS 1Z, GS1 numbers (SSCC, USPS, Correos Express, FedEx 15), GLS 12, DHL Paket
12 and 20, DHL Express 10 (modulo 7), DPD's MOD 37,36 check character and
FedEx 12. Any other number keeps its shape, digit for digit and letter for
letter: "format-compatible", as for SEUR, Paack, InPost, Amazon TBA, GLS 11
and JJD. A made-up number must read as its original does: Parcels tells the
same carrier and format from it, else another is made. A valid check digit
makes a number well-formed, not unassigned: nothing here asks a carrier.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import random
import re
import string

from .parsers.tracking import (
    check_digit_ok,
    correos_express_shipment,
    detect_carrier,
    is_s10,
    normalize_tracking_number,
    s10_check_digit,
    ups_check_digit_ok,
    validate_tracking_number,
)

# A made-up number that reads alike is found within these tries.
_TRIES = 50
# What opens a number tells its format ("TBA", "JJD", PostNL's "3S", Paack's
# label "5340"): it stays.
_MARKERS = ("JVGL", "JJD", "JD", "GM", "TBA", "VGS", "3S", "LP", "YT", "5340")
_PREFIX_RE = re.compile(r"[A-Z]{2,4}(?=\d)")
_DPD_CHARS = string.digits + string.ascii_uppercase


@dataclass(frozen=True, slots=True)
class MadeUp:
    """A made-up number and the format it keeps."""

    number: str
    format: str
    # With a valid check digit; else of the same shape only.
    checked: bool


def _digits(rng: random.Random, count: int) -> str:
    return "".join(rng.choice(string.digits) for _ in range(count))


def same_shape(value: str, rng: random.Random) -> str:
    """Return ``value`` with each digit and letter made up, case kept."""
    out: list[str] = []
    for char in value:
        if char.isdigit():
            out.append(rng.choice(string.digits))
        elif char.isupper():
            out.append(rng.choice(string.ascii_uppercase))
        elif char.islower():
            out.append(rng.choice(string.ascii_lowercase))
        else:
            out.append(char)
    return "".join(out)


def _complement(total: int) -> str:
    return str((10 - total % 10) % 10)


def _gs1(body: str) -> str:
    """GS1 mod 10: weights 3, 1 from the right."""
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(body[::-1]))
    return str(-total % 10)


def _ups(body: str) -> str:
    total = 0
    for pos, char in enumerate(body, start=1):
        value = int(char) if char.isdigit() else (ord(char) - 63) % 10
        total += value * (2 if pos % 2 == 0 else 1)
    return _complement(total)


def _dhl12(body: str) -> str:
    """DHL Paket's 12 digits: the first 11 weighted 4, 9 from the left."""
    return _complement(
        sum(int(d) * (4 if i % 2 == 0 else 9) for i, d in enumerate(body))
    )


def _dhl20(body: str) -> str:
    """DHL Paket's 20 digits: the first 19 weighted 3, 1 from the left."""
    return _complement(
        sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(body))
    )


def _gls12(body: str) -> str:
    """GLS's 12 digits: the first 11 weighted 3, 1 from the right, then -sum-1."""
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(body[::-1]))
    return str((-total - 1) % 10)


def _fedex12(body: str) -> str:
    weights = (3, 1, 7)
    return str(sum(int(d) * weights[i % 3] for i, d in enumerate(body)) % 11 % 10)


def _mod7(body: str) -> str:
    return str(int(body) % 7)


def _dpd(body: str) -> str:
    """DPD's ISO 7064 MOD 37,36 check character of a 14-digit number."""
    check = 36
    for char in body:
        check += _DPD_CHARS.index(char)
        if check > 36:
            check -= 36
        check *= 2
        if check > 36:
            check -= 37
    check = 37 - check
    return _DPD_CHARS[0 if check == 36 else check]


def _digits_with(
    pattern: str, kept: int, check: Callable[[str], str], over: slice = slice(None)
) -> tuple[Callable[[str], bool], Callable[[str, random.Random], str]]:
    """A format of digits: its test, and a maker that keeps ``kept`` digits.

    The check digit is computed over ``over`` of the digits before it.
    """
    compiled = re.compile(pattern)

    def test(number: str) -> bool:
        return (
            bool(compiled.fullmatch(number)) and check(number[:-1][over]) == number[-1]
        )

    def make(number: str, rng: random.Random) -> str:
        body = number[:kept] + _digits(rng, len(number) - 1 - kept)
        return body + check(body[over])

    return test, make


def _ups_make(number: str, rng: random.Random) -> str:
    body = same_shape(number[2:17], rng)
    return f"1Z{body}{_ups(body)}"


def _s10_make(number: str, rng: random.Random) -> str:
    serial = _digits(rng, 8)
    return f"{number[:2]}{serial}{s10_check_digit(serial)}{number[-2:]}"


# The formats with a check digit, for the carriers they're of (None: any),
# tried in order: a test of the original and a maker of another.
_Format = tuple[
    str,
    frozenset[str] | None,
    Callable[[str], bool],
    Callable[[str, random.Random], str],
]
_FORMATS: tuple[_Format, ...] = (
    ("S10", None, is_s10, _s10_make),
    ("UPS 1Z", None, ups_check_digit_ok, _ups_make),
    # The extension digit and the company's GS1 prefix stay: they tell the
    # carrier, as DHL Paket's 00340434.
    ("SSCC", None, *_digits_with(r"00\d{18}", 10, _gs1, slice(2, None))),
    ("USPS", None, *_digits_with(r"9[2-5]\d{20}", 8, _gs1)),
    ("Correos Express", None, *_digits_with(r"9\d{15}", 1, _gs1)),
    ("FedEx 15", frozenset({"fedex"}), *_digits_with(r"\d{15}", 0, _gs1)),
    ("FedEx 12", frozenset({"fedex"}), *_digits_with(r"\d{12}", 0, _fedex12)),
    ("DHL Express", frozenset({"dhl"}), *_digits_with(r"\d{10}", 0, _mod7)),
    (
        "DHL Paket 12",
        frozenset({"dhl", "deutsche_post"}),
        *_digits_with(r"\d{12}", 0, _dhl12),
    ),
    (
        "DHL Paket 20",
        frozenset({"dhl", "deutsche_post"}),
        *_digits_with(r"\d{20}", 0, _dhl20),
    ),
    ("GLS 12", frozenset({"gls"}), *_digits_with(r"\d{12}", 0, _gls12)),
    ("DPD", frozenset({"dpd"}), *_digits_with(r"\d{14}[0-9A-Z]", 0, _dpd)),
)


def _prefix(number: str, keep: int) -> str:
    """Return the start of a number that tells its format, at least ``keep`` long."""
    marker = next((m for m in _MARKERS if number.startswith(m)), "")
    found = _PREFIX_RE.match(number)
    letters = found.group(0) if found and len(number) >= 10 else ""
    return max(marker, letters, number[:keep], key=len)


def _candidate(
    number: str, carrier: str | None, rng: random.Random, keep: int = 0
) -> MadeUp:
    for name, carriers, test, make in _FORMATS:
        if (carriers is None or carrier in carriers) and test(number):
            return MadeUp(make(number, rng), name, True)
    prefix = _prefix(number, keep)
    return MadeUp(prefix + same_shape(number[len(prefix) :], rng), "same shape", False)


def _reads_alike(original: str, made: str, carrier: str | None) -> bool:
    """Return True when Parcels tells both numbers' formats alike."""
    return (
        made != original
        and validate_tracking_number(made, carrier)
        == validate_tracking_number(original, carrier)
        and check_digit_ok(made, carrier) == check_digit_ok(original, carrier)
        and check_digit_ok(made) == check_digit_ok(original)
        and detect_carrier(made) == detect_carrier(original)
    )


def made_up_number(
    number: str,
    carrier: str | None,
    rng: random.Random,
    taken: dict[str, str] | None = None,
) -> MadeUp | None:
    """Return a made-up number of ``number``'s format; None when none reads alike.

    ``taken`` maps the originals already made up, by their normalised form,
    to their made-up numbers, none of which is made again: a Correos Express
    label then holds its shipment's made-up digits.
    """
    original = normalize_tracking_number(number)
    taken = taken if taken is not None else {}
    if (shipment := correos_express_shipment(original)) is not None:
        made_shipment = taken.get(shipment)
        if made_shipment is None:
            found = made_up_number(shipment, carrier, rng, taken)
            if found is None:
                return None
            made_shipment = taken[shipment] = found.number
        body = f"6{made_shipment[1:15]}0182820"
        return MadeUp(body + _gs1(body), "Correos Express label", True)
    used = set(taken.values())
    # Then with the first four characters kept, as a carrier's own marker.
    for keep in (0, 4):
        for _ in range(_TRIES):
            found = _candidate(original, carrier, rng, keep)
            if found.number not in used and _reads_alike(
                original, found.number, carrier
            ):
                return found
    return None
