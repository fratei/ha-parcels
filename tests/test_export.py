"""Tests for the export's CSV (export.py)."""

from __future__ import annotations

import csv
import io
from typing import Any

import pytest

from custom_components.parcels.export import BOM, FIELDS, to_csv


def _row(**values: Any) -> dict[str, Any]:
    row: dict[str, Any] = dict.fromkeys(FIELDS)
    row.update(values)
    return row


def _read(text: str, separator: str = ",") -> list[list[str]]:
    return list(csv.reader(io.StringIO(text, newline=""), delimiter=separator))


@pytest.mark.parametrize(
    "start",
    [
        "=",
        "+",
        "-",
        "@",
        "\t",
        "\r",
        "\n",
        "\uff1d",
        "\uff0b",
        "\uff0d",
        "\uff20",
        "\ufe66",
        "\u2212",
    ],
)
def test_a_cell_that_starts_as_a_formula_gets_an_apostrophe(start: str) -> None:
    """A formula's first character, a tab or a line break, or their full-width
    forms, can't start a cell: a spreadsheet would run it (OWASP).
    """
    shop = f'{start}HYPERLINK("https://example.com/x","Loja")'
    [_, row] = _read(to_csv([_row(shop=shop)], ",", bom=False))
    assert row[FIELDS.index("shop")] == f"'{shop}"


def test_cells_are_quoted_and_read_back() -> None:
    """Every cell is quoted, with quotes doubled: separators, quotes and line
    breaks inside a cell read back as they were; lists, booleans and empty
    values as text.
    """
    row = _row(
        id="p_1",
        shop='Loja "Exemplo", Lda; Porto',
        tracking_numbers=["RR123456785PT", "JJD000390001234567890"],
        items=["Vela azul", "Caneca, grande"],
        private=True,
        archived=False,
    )
    for separator in (",", ";"):
        text = to_csv([row], separator, bom=False)
        assert text.endswith("\r\n")
        assert text.count("\r\n") == 2
        header, read = _read(text, separator)
        assert header == list(FIELDS)
        values = dict(zip(FIELDS, read, strict=True))
        assert values["shop"] == 'Loja "Exemplo", Lda; Porto'
        assert values["tracking_numbers"] == "RR123456785PT JJD000390001234567890"
        assert values["items"] == "Vela azul | Caneca, grande"
        assert (values["private"], values["archived"]) == ("true", "false")
        assert values["delivered"] == ""


def test_the_byte_order_mark_comes_first_only_when_asked() -> None:
    """Excel needs it to read UTF-8; an automation's text doesn't."""
    row = _row(shop="Loja Ação")
    assert to_csv([row], ",", bom=True).startswith(BOM + '"id"')
    assert to_csv([row], ",", bom=False).startswith('"id"')
