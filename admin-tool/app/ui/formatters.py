"""Utilidades de formato numérico (ARS) y parseo seguro de decimales para formularios."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


def format_ars(value: Any, decimals: int = 0) -> str:
    if value is None or value == "":
        return "—"
    try:
        dec = Decimal(str(value))
    except InvalidOperation:
        return str(value)
    fmt = f"{dec:,.{decimals}f}"
    # Estilo argentino: separador de miles '.', decimal ','
    return "$" + fmt.replace(",", "_").replace(".", ",").replace("_", ".")


def format_number(value: Any, decimals: int = 2) -> str:
    if value is None or value == "":
        return "—"
    try:
        dec = Decimal(str(value))
    except InvalidOperation:
        return str(value)
    fmt = f"{dec:,.{decimals}f}"
    return fmt.replace(",", "_").replace(".", ",").replace("_", ".")


def parse_optional_decimal(raw: str) -> Decimal | None:
    text = (raw or "").strip().replace("$", "").replace(" ", "")
    if not text:
        return None
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Valor numérico inválido: '{raw}'") from exc
