"""
Normalización de textos comerciales y generación de códigos (camelCase ASCII) y slugs (kebab-case).
Respeta siglas técnicas (LED, E14, E27, G9, PLA, 3D, etc.) y tildes en textos visibles.
"""

from __future__ import annotations

import re
import unicodedata

TECHNICAL_ACRONYMS: set[str] = {
    "LED",
    "E14",
    "E27",
    "G9",
    "GU10",
    "PLA",
    "PETG",
    "ABS",
    "TPU",
    "3D",
    "2D",
    "RGB",
    "RGBW",
    "USB",
    "USB-C",
    "AC",
    "DC",
    "IP20",
    "IP44",
    "IP65",
    "UV",
    "PVC",
    "MDF",
    "CM",  # manejado aparte como unidad minúscula
}

LOWERCASE_WORDS: set[str] = {
    "de",
    "del",
    "la",
    "las",
    "el",
    "los",
    "en",
    "con",
    "sin",
    "para",
    "por",
    "y",
    "o",
    "a",
    "al",
    "x",
    "cm",
    "mm",
    "m",
    "g",
    "kg",
    "h",
    "hs",
    "un",
    "w",
}

UPPERCASE_ACRONYMS: set[str] = TECHNICAL_ACRONYMS - {"CM"}

RE_CODIGO = re.compile(r"^[a-z][a-zA-Z0-9]*$")
RE_SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RE_COLOR_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def strip_accents_ascii(text: str) -> str:
    cleaned = text.replace("ñ", "n").replace("Ñ", "N")
    nfkd = unicodedata.normalize("NFKD", cleaned)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def normalize_display_text(text: str) -> str:
    """
    Normaliza espacios y capitalización de nombres comerciales respetando siglas técnicas
    (LED, E14, E27, G9, PLA, 3D) y conectores/unidades en minúscula.
    """
    collapsed = re.sub(r"\s+", " ", (text or "").strip())
    if not collapsed:
        return ""

    tokens = collapsed.split(" ")
    normalized: list[str] = []
    for idx, token in enumerate(tokens):
        # Separa puntuación externa conservando letras/números/guiones
        match = re.match(r"^([^\wÁÉÍÓÚÜÑáéíóúüñ]*)(.*?)([^\wÁÉÍÓÚÜÑáéíóúüñ]*)$", token)
        if not match:
            normalized.append(token)
            continue
        prefix, core, suffix = match.groups()
        if not core:
            normalized.append(token)
            continue

        upper_core = core.upper()
        lower_core = core.lower()

        if upper_core in UPPERCASE_ACRONYMS:
            fixed = upper_core
        elif re.fullmatch(r"\d+(w|v|k|lm|cm|mm|g|kg|m|h)", lower_core):
            # Ej: "7W", "220V", "3000K", "28cm"
            num_part = re.match(r"\d+", lower_core).group(0)  # type: ignore[union-attr]
            unit_part = lower_core[len(num_part) :]
            fixed = f"{num_part}{unit_part.upper() if unit_part in {'w', 'v', 'k'} else unit_part}"
        elif idx > 0 and lower_core in LOWERCASE_WORDS:
            fixed = lower_core
        else:
            fixed = core[0].upper() + core[1:].lower()

        normalized.append(f"{prefix}{fixed}{suffix}")

    return " ".join(normalized)


def suggest_codigo(text: str) -> str:
    """Genera un código camelCase ASCII válido (^[a-z][a-zA-Z0-9]*$) a partir de un nombre."""
    ascii_text = strip_accents_ascii(text or "")
    words = re.findall(r"[A-Za-z0-9]+", ascii_text)
    if not words:
        return ""
    first = words[0].lower()
    if not first[0].isalpha():
        first = "p" + first
    rest = [w[0].upper() + w[1:].lower() if w else "" for w in words[1:]]
    candidate = first + "".join(rest)
    return candidate if RE_CODIGO.match(candidate) else ""


def suggest_slug(text: str) -> str:
    """Genera un slug kebab-case válido (^[a-z0-9]+(-[a-z0-9]+)*$) a partir de un nombre."""
    ascii_text = strip_accents_ascii(text or "").lower()
    words = re.findall(r"[a-z0-9]+", ascii_text)
    candidate = "-".join(words)
    return candidate if RE_SLUG.match(candidate) else ""
