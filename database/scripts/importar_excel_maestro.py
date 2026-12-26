r"""
Importador idempotente y transaccional de docs/CARGA_MAESTRA_RHOMU.xlsx hacia PostgreSQL.

Características:
- Valida formatos, reglas de negocio y referencias cruzadas antes de escribir,
  informando hoja y fila exacta de cada error.
- Ignora columnas de referencia (*_SOLO_REF) y filas vacías.
- Crea respaldo automático JSON previo (retención últimos 30 archivos).
- Modo --dry-run: ejecuta validación completa + simulación dentro de transacción con ROLLBACK
  y muestra preview de cambios de precios y alertas > 30% sin modificar la BD.
- Reutilizable tanto desde CLI como desde la app de escritorio (admin-tool).

Uso CLI (desde raíz del repo Rhomu):
  admin-tool\.venv\Scripts\python.exe database\scripts\importar_excel_maestro.py --dry-run
  admin-tool\.venv\Scripts\python.exe database\scripts\importar_excel_maestro.py
  admin-tool\.venv\Scripts\python.exe database\scripts\importar_excel_maestro.py --excel docs\CARGA_MAESTRA_RHOMU.xlsx
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError as exc:
    psycopg = None  # type: ignore[assignment]
    dict_row = None  # type: ignore[assignment]
    _PSYCOPG_IMPORT_ERROR = exc
else:
    _PSYCOPG_IMPORT_ERROR = None


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXCEL = REPO_ROOT / "docs" / "CARGA_MAESTRA_RHOMU.xlsx"
DEFAULT_BACKUP_DIR = REPO_ROOT / "database" / "backups"
ENV_LOCAL_PATH = REPO_ROOT / ".env.local"

RE_CODIGO = re.compile(r"^[a-z][a-zA-Z0-9]*$")
RE_SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RE_COLOR_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")

VALID_UNIDADES = {"g", "m", "un", "h"}
VALID_ROLES = {
    "cuerpo",
    "base",
    "floron",
    "tapa",
    "agarre",
    "copa",
    "embalaje",
    "desgaste",
    "electrico",
    "herraje",
    "foco",
    "mecanismo",
}


@dataclass
class ValidationErrorItem:
    sheet: str
    row: int
    field: str
    message: str

    def format(self) -> str:
        loc = f"Hoja '{self.sheet}'"
        if self.row > 0:
            loc += f", fila {self.row}"
        if self.field:
            loc += f" ({self.field})"
        return f"{loc}: {self.message}"


@dataclass
class ParsedWorkbook:
    categorias: list[dict[str, Any]] = field(default_factory=list)
    subcategorias: list[dict[str, Any]] = field(default_factory=list)
    parametros_precio: dict[str, Any] | None = None
    insumos: list[dict[str, Any]] = field(default_factory=list)
    productos: list[dict[str, Any]] = field(default_factory=list)
    producto_componentes: list[dict[str, Any]] = field(default_factory=list)
    producto_variantes: list[dict[str, Any]] = field(default_factory=list)
    producto_imagenes: list[dict[str, Any]] = field(default_factory=list)
    errors: list[ValidationErrorItem] = field(default_factory=list)


@dataclass
class ImportSummary:
    dry_run: bool
    backup_path: str | None
    counts: dict[str, int]
    preview_rows: list[dict[str, Any]]
    precios_actualizados: int
    historial_insertado: int
    alertas_detectadas: int
    warnings: list[str] = field(default_factory=list)


class ExcelValidationError(Exception):
    def __init__(self, errors: list[ValidationErrorItem]) -> None:
        self.errors = errors
        lines = [f"Se encontraron {len(errors)} errores de validación en el Excel:"]
        lines.extend(f"  - {e.format()}" for e in errors)
        super().__init__("\n".join(lines))


def _norm_text(value: str) -> str:
    nfkd = unicodedata.normalize("NFKD", value)
    ascii_like = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_like).strip().lower()


def _clean_str(val: Any) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    return s if s != "" else None


def _parse_bool(val: Any, default: bool | None = None) -> tuple[bool | None, str | None]:
    if val is None or (isinstance(val, str) and val.strip() == ""):
        if default is not None:
            return default, None
        return None, "valor obligatorio (usar SI o NO)"
    if isinstance(val, bool):
        return val, None
    s = _norm_text(str(val))
    if s in {"si", "s", "true", "1", "yes"}:
        return True, None
    if s in {"no", "n", "false", "0"}:
        return False, None
    return None, f"valor booleano inválido '{val}' (usar SI o NO)"


def _parse_decimal(val: Any, *, required: bool = True, default: Decimal | None = None) -> tuple[Decimal | None, str | None]:
    if val is None or (isinstance(val, str) and val.strip() == ""):
        if default is not None:
            return default, None
        if not required:
            return None, None
        return None, "valor numérico obligatorio"
    if isinstance(val, bool):
        return None, f"valor numérico inválido '{val}'"
    if isinstance(val, (int, Decimal)):
        return Decimal(val), None
    if isinstance(val, float):
        return Decimal(str(val)), None
    raw = str(val).strip().replace("$", "").replace(" ", "")
    # Soporta formato español "1.234,56" o "2539,43" y formato inglés "2539.43"
    if "," in raw and "." in raw:
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif "," in raw:
        raw = raw.replace(",", ".")
    try:
        return Decimal(raw), None
    except InvalidOperation:
        return None, f"número inválido '{val}'"


def _parse_int(val: Any, *, required: bool = True, default: int | None = None) -> tuple[int | None, str | None]:
    dec, err = _parse_decimal(val, required=required, default=Decimal(default) if default is not None else None)
    if err is not None:
        return None, err
    if dec is None:
        return None, None
    if dec != dec.to_integral_value():
        return None, f"debe ser un número entero (recibido '{val}')"
    return int(dec), None


def _read_sheet_rows(wb, sheet_name: str, required_cols: list[str], errors: list[ValidationErrorItem], *, required_sheet: bool) -> list[tuple[int, dict[str, Any]]]:
    if sheet_name not in wb.sheetnames:
        if required_sheet:
            errors.append(ValidationErrorItem(sheet_name, 0, "", f"falta la hoja obligatoria '{sheet_name}'"))
        return []

    ws = wb[sheet_name]
    rows_iter = list(ws.iter_rows(values_only=True))
    if not rows_iter:
        if required_sheet:
            errors.append(ValidationErrorItem(sheet_name, 1, "", "la hoja está vacía"))
        return []

    raw_headers = [(_clean_str(h) or "") for h in rows_iter[0]]
    # Ignora columnas *_SOLO_REF y columnas sin encabezado
    col_map: dict[str, int] = {}
    for idx, h in enumerate(raw_headers):
        if not h or h.upper().endswith("_SOLO_REF"):
            continue
        col_map[h] = idx

    missing_cols = [c for c in required_cols if c not in col_map]
    if missing_cols:
        errors.append(
            ValidationErrorItem(
                sheet_name,
                1,
                ", ".join(missing_cols),
                f"faltan columnas obligatorias: {', '.join(missing_cols)}",
            )
        )
        return []

    result: list[tuple[int, dict[str, Any]]] = []
    for excel_row_idx, values in enumerate(rows_iter[1:], start=2):
        row_dict = {col: (values[idx] if idx < len(values) else None) for col, idx in col_map.items()}
        if all(v is None or (isinstance(v, str) and v.strip() == "") for v in row_dict.values()):
            continue
        result.append((excel_row_idx, row_dict))
    return result


def parse_excel_workbook(xlsx_path: Path) -> ParsedWorkbook:
    if not xlsx_path.exists():
        raise FileNotFoundError(f"No se encontró el archivo Excel: {xlsx_path}")

    wb = load_workbook(xlsx_path, data_only=True)
    parsed = ParsedWorkbook()
    errors = parsed.errors

    # 1. categorias
    cat_rows = _read_sheet_rows(wb, "categorias", ["slug", "nombre", "activo"], errors, required_sheet=True)
    cat_slugs: set[str] = set()
    cat_names_norm: set[str] = set()
    for row_num, row in cat_rows:
        slug = _clean_str(row.get("slug"))
        nombre = _clean_str(row.get("nombre"))
        imagen_url = _clean_str(row.get("imagen_url"))
        activo, err_act = _parse_bool(row.get("activo"), default=True)

        if not slug or not RE_SLUG.match(slug):
            errors.append(ValidationErrorItem("categorias", row_num, "slug", f"slug inválido '{slug}' (usar minúsculas con guiones, sin tildes)"))
        elif slug in cat_slugs:
            errors.append(ValidationErrorItem("categorias", row_num, "slug", f"slug duplicado '{slug}'"))
        else:
            cat_slugs.add(slug)

        if not nombre:
            errors.append(ValidationErrorItem("categorias", row_num, "nombre", "nombre obligatorio"))
        else:
            nn = _norm_text(nombre)
            if nn in cat_names_norm:
                errors.append(ValidationErrorItem("categorias", row_num, "nombre", f"nombre duplicado (sin tildes/mayúsculas): '{nombre}'"))
            else:
                cat_names_norm.add(nn)

        if err_act:
            errors.append(ValidationErrorItem("categorias", row_num, "activo", err_act))

        if slug and nombre and err_act is None:
            parsed.categorias.append(
                {"slug": slug, "nombre": nombre, "imagen_url": imagen_url, "activo": bool(activo)}
            )

    # 2. subcategorias (opcional)
    sub_rows = _read_sheet_rows(wb, "subcategorias", ["categoria_slug", "nombre", "activo"], errors, required_sheet=False)
    sub_keys: set[tuple[str, str]] = set()
    for row_num, row in sub_rows:
        cat_slug = _clean_str(row.get("categoria_slug"))
        nombre = _clean_str(row.get("nombre"))
        activo, err_act = _parse_bool(row.get("activo"), default=True)

        if not cat_slug or cat_slug not in cat_slugs:
            errors.append(ValidationErrorItem("subcategorias", row_num, "categoria_slug", f"la categoría '{cat_slug}' no existe en hoja 'categorias'"))
        if not nombre:
            errors.append(ValidationErrorItem("subcategorias", row_num, "nombre", "nombre obligatorio"))
        elif cat_slug:
            key = (cat_slug, _norm_text(nombre))
            if key in sub_keys:
                errors.append(ValidationErrorItem("subcategorias", row_num, "nombre", f"subcategoría duplicada '{nombre}' para categoría '{cat_slug}'"))
            else:
                sub_keys.add(key)
        if err_act:
            errors.append(ValidationErrorItem("subcategorias", row_num, "activo", err_act))

        if cat_slug and nombre and err_act is None:
            parsed.subcategorias.append(
                {"categoria_slug": cat_slug, "nombre": nombre, "activo": bool(activo)}
            )

    # 3. parametros_precio
    par_rows = _read_sheet_rows(
        wb,
        "parametros_precio",
        ["margen_ganancia_pct", "redondeo_multiplo", "costo_indirecto"],
        errors,
        required_sheet=True,
    )
    if len(par_rows) != 1:
        errors.append(
            ValidationErrorItem(
                "parametros_precio",
                2,
                "",
                f"debe contener exactamente 1 fila de datos (encontradas: {len(par_rows)})",
            )
        )
    else:
        row_num, row = par_rows[0]
        margen, e_m = _parse_decimal(row.get("margen_ganancia_pct"))
        redondeo, e_r = _parse_int(row.get("redondeo_multiplo"))
        indirecto, e_i = _parse_decimal(row.get("costo_indirecto"), default=Decimal("0"))

        if e_m or margen is None or margen < 0:
            errors.append(ValidationErrorItem("parametros_precio", row_num, "margen_ganancia_pct", e_m or "debe ser >= 0"))
        if e_r or redondeo is None or redondeo <= 0:
            errors.append(ValidationErrorItem("parametros_precio", row_num, "redondeo_multiplo", e_r or "debe ser un entero > 0"))
        if e_i or indirecto is None or indirecto < 0:
            errors.append(ValidationErrorItem("parametros_precio", row_num, "costo_indirecto", e_i or "debe ser >= 0"))

        if margen is not None and redondeo is not None and indirecto is not None and margen >= 0 and redondeo > 0 and indirecto >= 0:
            parsed.parametros_precio = {
                "margen_ganancia_pct": margen.quantize(Decimal("0.01")),
                "redondeo_multiplo": redondeo,
                "costo_indirecto": indirecto.quantize(Decimal("0.01")),
            }

    # 4. insumos
    ins_rows = _read_sheet_rows(
        wb,
        "insumos",
        ["codigo", "nombre", "precio_compra", "cantidad_compra", "merma_cantidad", "unidad", "activo"],
        errors,
        required_sheet=True,
    )
    ins_codigos: set[str] = set()
    ins_names_norm: set[str] = set()
    for row_num, row in ins_rows:
        codigo = _clean_str(row.get("codigo"))
        nombre = _clean_str(row.get("nombre"))
        proveedor = _clean_str(row.get("proveedor"))
        precio_compra, e_pc = _parse_decimal(row.get("precio_compra"))
        cantidad_compra, e_cc = _parse_decimal(row.get("cantidad_compra"))
        merma_cantidad, e_mc = _parse_decimal(row.get("merma_cantidad"), default=Decimal("0"))
        unidad = _clean_str(row.get("unidad"))
        activo, e_act = _parse_bool(row.get("activo"), default=True)

        if not codigo or not RE_CODIGO.match(codigo):
            errors.append(ValidationErrorItem("insumos", row_num, "codigo", f"código inválido '{codigo}' (debe ser camelCase ASCII sin tildes ni ñ)"))
        elif codigo in ins_codigos:
            errors.append(ValidationErrorItem("insumos", row_num, "codigo", f"código duplicado '{codigo}'"))
        else:
            ins_codigos.add(codigo)

        if not nombre:
            errors.append(ValidationErrorItem("insumos", row_num, "nombre", "nombre obligatorio"))
        else:
            nn = _norm_text(nombre)
            if nn in ins_names_norm:
                errors.append(ValidationErrorItem("insumos", row_num, "nombre", f"nombre duplicado (sin tildes/mayúsculas): '{nombre}'"))
            else:
                ins_names_norm.add(nn)

        if e_pc or precio_compra is None or precio_compra < 0:
            errors.append(ValidationErrorItem("insumos", row_num, "precio_compra", e_pc or "debe ser >= 0"))
        if e_cc or cantidad_compra is None or cantidad_compra <= 0:
            errors.append(ValidationErrorItem("insumos", row_num, "cantidad_compra", e_cc or "debe ser > 0"))
        if e_mc or merma_cantidad is None or merma_cantidad < 0:
            errors.append(ValidationErrorItem("insumos", row_num, "merma_cantidad", e_mc or "debe ser >= 0"))
        elif cantidad_compra is not None and merma_cantidad >= cantidad_compra:
            errors.append(ValidationErrorItem("insumos", row_num, "merma_cantidad", f"merma ({merma_cantidad}) debe ser menor que cantidad_compra ({cantidad_compra})"))

        if not unidad or unidad not in VALID_UNIDADES:
            errors.append(ValidationErrorItem("insumos", row_num, "unidad", f"unidad inválida '{unidad}' (permitidas: {', '.join(sorted(VALID_UNIDADES))})"))
        if e_act:
            errors.append(ValidationErrorItem("insumos", row_num, "activo", e_act))

        if (
            codigo
            and nombre
            and precio_compra is not None
            and cantidad_compra is not None
            and merma_cantidad is not None
            and unidad in VALID_UNIDADES
            and e_act is None
        ):
            parsed.insumos.append(
                {
                    "codigo": codigo,
                    "nombre": nombre,
                    "proveedor": proveedor,
                    "precio_compra": precio_compra.quantize(Decimal("0.01")),
                    "cantidad_compra": cantidad_compra.quantize(Decimal("0.0001")),
                    "merma_cantidad": merma_cantidad.quantize(Decimal("0.0001")),
                    "unidad": unidad,
                    "activo": bool(activo),
                }
            )

    # 5. productos (si un Excel previo incluye columna 'stock', se ignora limpiamente)
    prod_rows = _read_sheet_rows(
        wb,
        "productos",
        ["codigo", "nombre", "slug", "categoria_slug", "publicado"],
        errors,
        required_sheet=True,
    )
    prod_codigos: set[str] = set()
    prod_slugs: set[str] = set()
    prod_names_norm: set[str] = set()
    for row_num, row in prod_rows:
        codigo = _clean_str(row.get("codigo"))
        nombre = _clean_str(row.get("nombre"))
        slug = _clean_str(row.get("slug"))
        descripcion = _clean_str(row.get("descripcion")) or ""
        categoria_slug = _clean_str(row.get("categoria_slug"))
        subcategoria_nombre = _clean_str(row.get("subcategoria_nombre"))
        publicado, e_pub = _parse_bool(row.get("publicado"), default=False)
        margen_override, e_mo = _parse_decimal(row.get("margen_override"), required=False)
        precio_manual, e_pm = _parse_decimal(row.get("precio_manual"), required=False)

        if not codigo or not RE_CODIGO.match(codigo):
            errors.append(ValidationErrorItem("productos", row_num, "codigo", f"código inválido '{codigo}' (usar camelCase ASCII)"))
        elif codigo in prod_codigos:
            errors.append(ValidationErrorItem("productos", row_num, "codigo", f"código duplicado '{codigo}'"))
        else:
            prod_codigos.add(codigo)

        if not nombre:
            errors.append(ValidationErrorItem("productos", row_num, "nombre", "nombre obligatorio"))
        else:
            nn = _norm_text(nombre)
            if nn in prod_names_norm:
                errors.append(ValidationErrorItem("productos", row_num, "nombre", f"nombre duplicado (sin tildes/mayúsculas): '{nombre}'"))
            else:
                prod_names_norm.add(nn)

        if not slug or not RE_SLUG.match(slug):
            errors.append(ValidationErrorItem("productos", row_num, "slug", f"slug inválido '{slug}' (minúsculas con guiones, sin tildes)"))
        elif slug in prod_slugs:
            errors.append(ValidationErrorItem("productos", row_num, "slug", f"slug duplicado '{slug}'"))
        else:
            prod_slugs.add(slug)

        if not categoria_slug or categoria_slug not in cat_slugs:
            errors.append(ValidationErrorItem("productos", row_num, "categoria_slug", f"categoría '{categoria_slug}' no existe en hoja 'categorias'"))

        if subcategoria_nombre and categoria_slug:
            if (categoria_slug, _norm_text(subcategoria_nombre)) not in sub_keys:
                errors.append(
                    ValidationErrorItem(
                        "productos",
                        row_num,
                        "subcategoria_nombre",
                        f"subcategoría '{subcategoria_nombre}' no existe para categoría '{categoria_slug}' en hoja 'subcategorias'",
                    )
                )

        if e_pub:
            errors.append(ValidationErrorItem("productos", row_num, "publicado", e_pub))
        if e_mo or (margen_override is not None and margen_override < 0):
            errors.append(ValidationErrorItem("productos", row_num, "margen_override", e_mo or "debe ser >= 0"))
        if e_pm or (precio_manual is not None and precio_manual < 0):
            errors.append(ValidationErrorItem("productos", row_num, "precio_manual", e_pm or "debe ser >= 0"))

        if codigo and nombre and slug and categoria_slug and e_pub is None:
            parsed.productos.append(
                {
                    "codigo": codigo,
                    "nombre": nombre,
                    "slug": slug,
                    "descripcion": descripcion,
                    "categoria_slug": categoria_slug,
                    "subcategoria_nombre": subcategoria_nombre,
                    "publicado": bool(publicado),
                    "margen_override": margen_override.quantize(Decimal("0.01")) if margen_override is not None else None,
                    "precio_manual": precio_manual.quantize(Decimal("0.01")) if precio_manual is not None else None,
                }
            )

    # 6. producto_componentes
    comp_rows = _read_sheet_rows(
        wb,
        "producto_componentes",
        ["producto_codigo", "insumo_codigo", "rol", "cantidad"],
        errors,
        required_sheet=True,
    )
    comp_pks: set[tuple[str, str, str]] = set()
    for row_num, row in comp_rows:
        p_cod = _clean_str(row.get("producto_codigo"))
        i_cod = _clean_str(row.get("insumo_codigo"))
        rol = _clean_str(row.get("rol"))
        cantidad, e_cant = _parse_decimal(row.get("cantidad"))

        if not p_cod or p_cod not in prod_codigos:
            errors.append(ValidationErrorItem("producto_componentes", row_num, "producto_codigo", f"producto '{p_cod}' no existe en hoja 'productos'"))
        if not i_cod or i_cod not in ins_codigos:
            errors.append(ValidationErrorItem("producto_componentes", row_num, "insumo_codigo", f"insumo '{i_cod}' no existe en hoja 'insumos'"))
        if not rol or rol not in VALID_ROLES:
            errors.append(ValidationErrorItem("producto_componentes", row_num, "rol", f"rol inválido '{rol}'"))
        if e_cant or cantidad is None or cantidad < 0:
            errors.append(ValidationErrorItem("producto_componentes", row_num, "cantidad", e_cant or "debe ser >= 0"))

        if p_cod and i_cod and rol in VALID_ROLES and cantidad is not None and cantidad >= 0:
            pk = (p_cod, i_cod, rol)
            if pk in comp_pks:
                errors.append(
                    ValidationErrorItem(
                        "producto_componentes",
                        row_num,
                        "producto_codigo/insumo_codigo/rol",
                        f"componente duplicado ({p_cod}, {i_cod}, {rol})",
                    )
                )
            else:
                comp_pks.add(pk)
                parsed.producto_componentes.append(
                    {
                        "producto_codigo": p_cod,
                        "insumo_codigo": i_cod,
                        "rol": rol,
                        "cantidad": cantidad.quantize(Decimal("0.0001")),
                    }
                )

    # 7. producto_variantes (opcional; si un Excel previo incluye 'stock', se ignora limpiamente)
    var_rows = _read_sheet_rows(
        wb,
        "producto_variantes",
        ["producto_codigo", "nombre", "color_hex"],
        errors,
        required_sheet=False,
    )
    for row_num, row in var_rows:
        p_cod = _clean_str(row.get("producto_codigo"))
        nombre = _clean_str(row.get("nombre"))
        color_hex = _clean_str(row.get("color_hex"))
        precio_delta, e_pd = _parse_decimal(row.get("precio_delta"), default=Decimal("0"))

        if not p_cod or p_cod not in prod_codigos:
            errors.append(ValidationErrorItem("producto_variantes", row_num, "producto_codigo", f"producto '{p_cod}' no existe en hoja 'productos'"))
        if not nombre:
            errors.append(ValidationErrorItem("producto_variantes", row_num, "nombre", "nombre del color obligatorio"))
        if not color_hex or not RE_COLOR_HEX.match(color_hex):
            errors.append(ValidationErrorItem("producto_variantes", row_num, "color_hex", f"color HEX inválido '{color_hex}' (formato #RRGGBB)"))
        if e_pd or precio_delta is None:
            errors.append(ValidationErrorItem("producto_variantes", row_num, "precio_delta", e_pd or "número inválido"))

        if p_cod and nombre and color_hex and RE_COLOR_HEX.match(color_hex) and precio_delta is not None:
            parsed.producto_variantes.append(
                {
                    "producto_codigo": p_cod,
                    "nombre": nombre,
                    "color_hex": color_hex.upper(),
                    "precio_delta": precio_delta.quantize(Decimal("0.01")),
                }
            )

    # 8. producto_imagenes (opcional)
    img_rows = _read_sheet_rows(
        wb,
        "producto_imagenes",
        ["producto_codigo", "url", "orden", "es_portada"],
        errors,
        required_sheet=False,
    )
    portadas_por_prod: dict[str, int] = {}
    for row_num, row in img_rows:
        p_cod = _clean_str(row.get("producto_codigo"))
        url = _clean_str(row.get("url"))
        orden, e_ord = _parse_int(row.get("orden"), default=1)
        es_portada, e_port = _parse_bool(row.get("es_portada"), default=False)

        if not p_cod or p_cod not in prod_codigos:
            errors.append(ValidationErrorItem("producto_imagenes", row_num, "producto_codigo", f"producto '{p_cod}' no existe en hoja 'productos'"))
        if not url:
            errors.append(ValidationErrorItem("producto_imagenes", row_num, "url", "url obligatoria"))
        if e_ord or orden is None or orden < 1:
            errors.append(ValidationErrorItem("producto_imagenes", row_num, "orden", e_ord or "debe ser entero >= 1"))
        if e_port:
            errors.append(ValidationErrorItem("producto_imagenes", row_num, "es_portada", e_port))

        if p_cod and es_portada:
            portadas_por_prod[p_cod] = portadas_por_prod.get(p_cod, 0) + 1
            if portadas_por_prod[p_cod] > 1:
                errors.append(
                    ValidationErrorItem(
                        "producto_imagenes",
                        row_num,
                        "es_portada",
                        f"el producto '{p_cod}' tiene más de una imagen marcada como portada (SI)",
                    )
                )

        if p_cod and url and orden is not None and orden >= 1 and e_port is None:
            parsed.producto_imagenes.append(
                {
                    "producto_codigo": p_cod,
                    "url": url,
                    "orden": orden,
                    "es_portada": bool(es_portada),
                }
            )

    return parsed


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)


def backup_database_json(
    conn: Any,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
    prefix: str = "backup_pre_import",
    max_keep: int = 30,
) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    tables = [
        "categorias",
        "subcategorias",
        "parametros_precio",
        "insumos",
        "productos",
        "producto_componentes",
        "producto_imagenes",
        "producto_variantes",
        "historial_precios",
    ]
    snapshot: dict[str, Any] = {
        "created_at": datetime.now().isoformat(),
        "tables": {},
    }
    with conn.cursor(row_factory=dict_row) as cur:
        for table in tables:
            cur.execute(f"SELECT * FROM public.{table}")
            snapshot["tables"][table] = cur.fetchall()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = backup_dir / f"{prefix}_{timestamp}.json"
    out_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2, default=_json_default), encoding="utf-8")

    # Retención de últimos max_keep respaldos
    existing = sorted(backup_dir.glob(f"{prefix}_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old_file in existing[max_keep:]:
        try:
            old_file.unlink()
        except OSError:
            pass

    return out_path


def import_workbook_to_db(
    conn: Any,
    parsed: ParsedWorkbook,
    *,
    dry_run: bool = False,
    backup_dir: Path | None = DEFAULT_BACKUP_DIR,
) -> ImportSummary:
    if parsed.errors:
        raise ExcelValidationError(parsed.errors)

    backup_path_str: str | None = None
    if not dry_run and backup_dir is not None:
        backup_path = backup_database_json(conn, backup_dir=backup_dir)
        backup_path_str = str(backup_path)

    warnings: list[str] = []
    preview_rows: list[dict[str, Any]] = []
    precios_actualizados = 0
    historial_insertado = 0
    alertas_detectadas = 0

    class _DryRunRollback(Exception):
        pass

    try:
        with conn.transaction():
            with conn.cursor(row_factory=dict_row) as cur:
                # 1. Categorías (upsert por slug)
                cat_id_by_slug: dict[str, Any] = {}
                for cat in parsed.categorias:
                    cur.execute(
                        """
                        INSERT INTO public.categorias (slug, nombre, imagen_url, activo)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (slug) DO UPDATE SET
                          nombre = EXCLUDED.nombre,
                          imagen_url = COALESCE(EXCLUDED.imagen_url, public.categorias.imagen_url),
                          activo = EXCLUDED.activo
                        RETURNING id
                        """,
                        (cat["slug"], cat["nombre"], cat["imagen_url"], cat["activo"]),
                    )
                    cat_id_by_slug[cat["slug"]] = cur.fetchone()["id"]

                # 2. Subcategorías (upsert por categoria_id + nombre normalizado)
                sub_id_by_key: dict[tuple[str, str], Any] = {}
                for sub in parsed.subcategorias:
                    cat_id = cat_id_by_slug[sub["categoria_slug"]]
                    cur.execute(
                        """
                        SELECT id FROM public.subcategorias
                        WHERE categoria_id = %s
                          AND public.fn_normalizar_texto(nombre) = public.fn_normalizar_texto(%s)
                        """,
                        (cat_id, sub["nombre"]),
                    )
                    existing = cur.fetchone()
                    if existing:
                        cur.execute(
                            "UPDATE public.subcategorias SET nombre = %s, activo = %s WHERE id = %s",
                            (sub["nombre"], sub["activo"], existing["id"]),
                        )
                        sub_id = existing["id"]
                    else:
                        cur.execute(
                            """
                            INSERT INTO public.subcategorias (categoria_id, nombre, activo)
                            VALUES (%s, %s, %s)
                            RETURNING id
                            """,
                            (cat_id, sub["nombre"], sub["activo"]),
                        )
                        sub_id = cur.fetchone()["id"]
                    sub_id_by_key[(sub["categoria_slug"], _norm_text(sub["nombre"]))] = sub_id

                # 3. Parámetros de precio (fila única id = 1)
                if parsed.parametros_precio is not None:
                    cur.execute(
                        """
                        UPDATE public.parametros_precio
                        SET margen_ganancia_pct = %s,
                            redondeo_multiplo = %s,
                            costo_indirecto = %s
                        WHERE id = 1
                        """,
                        (
                            parsed.parametros_precio["margen_ganancia_pct"],
                            parsed.parametros_precio["redondeo_multiplo"],
                            parsed.parametros_precio["costo_indirecto"],
                        ),
                    )

                # 4. Insumos (upsert por codigo)
                insumo_id_by_codigo: dict[str, Any] = {}
                for ins in parsed.insumos:
                    cur.execute(
                        """
                        INSERT INTO public.insumos
                          (codigo, nombre, proveedor, precio_compra, cantidad_compra, merma_cantidad, unidad, activo)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (codigo) DO UPDATE SET
                          nombre = EXCLUDED.nombre,
                          proveedor = EXCLUDED.proveedor,
                          precio_compra = EXCLUDED.precio_compra,
                          cantidad_compra = EXCLUDED.cantidad_compra,
                          merma_cantidad = EXCLUDED.merma_cantidad,
                          unidad = EXCLUDED.unidad,
                          activo = EXCLUDED.activo
                        RETURNING id
                        """,
                        (
                            ins["codigo"],
                            ins["nombre"],
                            ins["proveedor"],
                            ins["precio_compra"],
                            ins["cantidad_compra"],
                            ins["merma_cantidad"],
                            ins["unidad"],
                            ins["activo"],
                        ),
                    )
                    insumo_id_by_codigo[ins["codigo"]] = cur.fetchone()["id"]

                # 5. Productos (upsert por codigo; publicar=TRUE se aplica al final tras precios e imágenes)
                prod_id_by_codigo: dict[str, Any] = {}
                to_publish_codes: list[str] = []
                for prod in parsed.productos:
                    cat_id = cat_id_by_slug[prod["categoria_slug"]]
                    sub_id = None
                    if prod["subcategoria_nombre"]:
                        sub_id = sub_id_by_key[(prod["categoria_slug"], _norm_text(prod["subcategoria_nombre"]))]

                    if prod["publicado"]:
                        to_publish_codes.append(prod["codigo"])

                    # Insertamos/actualizamos con publicado=FALSE temporalmente dentro de la misma
                    # transacción; el paso 10 sube a TRUE los marcados SI una vez cargadas las
                    # imágenes y recalculados los precios (y hace ROLLBACK si falta portada).
                    cur.execute(
                        """
                        INSERT INTO public.productos (
                          codigo, nombre, slug, descripcion,
                          categoria_id, subcategoria_id,
                          publicado, margen_override, precio_manual, archivado_en
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, FALSE, %s, %s, NULL)
                        ON CONFLICT (codigo) DO UPDATE SET
                          nombre = EXCLUDED.nombre,
                          slug = EXCLUDED.slug,
                          descripcion = EXCLUDED.descripcion,
                          categoria_id = EXCLUDED.categoria_id,
                          subcategoria_id = EXCLUDED.subcategoria_id,
                          publicado = FALSE,
                          margen_override = EXCLUDED.margen_override,
                          precio_manual = EXCLUDED.precio_manual,
                          archivado_en = NULL
                        RETURNING id
                        """,
                        (
                            prod["codigo"],
                            prod["nombre"],
                            prod["slug"],
                            prod["descripcion"],
                            cat_id,
                            sub_id,
                            prod["margen_override"],
                            prod["precio_manual"],
                        ),
                    )
                    prod_id_by_codigo[prod["codigo"]] = cur.fetchone()["id"]

                # 6. Recetas (producto_componentes): reemplazamos la receta de cada producto importado
                # para reflejar cambios como cajaChica -> cajaGrande sin dejar componentes huérfanos.
                comps_by_prod: dict[str, list[dict[str, Any]]] = {c: [] for c in prod_id_by_codigo}
                for comp in parsed.producto_componentes:
                    comps_by_prod[comp["producto_codigo"]].append(comp)

                for p_cod, p_id in prod_id_by_codigo.items():
                    cur.execute("DELETE FROM public.producto_componentes WHERE producto_id = %s", (p_id,))
                    for comp in comps_by_prod[p_cod]:
                        cur.execute(
                            """
                            INSERT INTO public.producto_componentes (producto_id, insumo_id, rol, cantidad)
                            VALUES (%s, %s, %s, %s)
                            """,
                            (p_id, insumo_id_by_codigo[comp["insumo_codigo"]], comp["rol"], comp["cantidad"]),
                        )

                # 7. Variantes (solo sincroniza productos presentes en la hoja para no borrar variantes cargadas por app si la hoja está vacía)
                if parsed.producto_variantes:
                    vars_by_prod: dict[str, list[dict[str, Any]]] = {}
                    for var in parsed.producto_variantes:
                        vars_by_prod.setdefault(var["producto_codigo"], []).append(var)
                    for p_cod, items in vars_by_prod.items():
                        p_id = prod_id_by_codigo[p_cod]
                        cur.execute("DELETE FROM public.producto_variantes WHERE producto_id = %s", (p_id,))
                        for var in items:
                            cur.execute(
                                """
                                INSERT INTO public.producto_variantes (producto_id, nombre, color_hex, precio_delta)
                                VALUES (%s, %s, %s, %s)
                                """,
                                (p_id, var["nombre"], var["color_hex"], var["precio_delta"]),
                            )

                # 8. Imágenes (solo sincroniza productos presentes en la hoja para no borrar fotos cargadas en FASE 5)
                if parsed.producto_imagenes:
                    imgs_by_prod: dict[str, list[dict[str, Any]]] = {}
                    for img in parsed.producto_imagenes:
                        imgs_by_prod.setdefault(img["producto_codigo"], []).append(img)
                    for p_cod, items in imgs_by_prod.items():
                        p_id = prod_id_by_codigo[p_cod]
                        # Conservar hashes existentes por URL si se re-importa
                        cur.execute(
                            "SELECT url, hash FROM public.producto_imagenes WHERE producto_id = %s",
                            (p_id,),
                        )
                        old_hashes = {r["url"]: r["hash"] for r in cur.fetchall()}
                        cur.execute("DELETE FROM public.producto_imagenes WHERE producto_id = %s", (p_id,))
                        for img in sorted(items, key=lambda x: x["orden"]):
                            cur.execute(
                                """
                                INSERT INTO public.producto_imagenes (producto_id, url, orden, es_portada, hash)
                                VALUES (%s, %s, %s, %s, %s)
                                """,
                                (p_id, img["url"], img["orden"], img["es_portada"], old_hashes.get(img["url"])),
                            )

                # 9. Recalcular precios con el motor SQL exclusivo (solo para productos importados)
                imported_ids = list(prod_id_by_codigo.values())
                if imported_ids:
                    cur.execute(
                        "SELECT * FROM public.fn_preview_precios(NULL, NULL, NULL, %s::uuid[])",
                        (imported_ids,),
                    )
                    preview_rows = cur.fetchall()

                    cur.execute(
                        "SELECT * FROM public.fn_aplicar_precios(NULL, NULL, NULL, %s::uuid[], FALSE)",
                        (imported_ids,),
                    )
                    applied = cur.fetchone()
                    precios_actualizados = int(applied["productos_actualizados"])
                    historial_insertado = int(applied["historial_insertado"])
                    alertas_detectadas = int(applied["alertas_detectadas"])

                # 10. Publicar productos marcados con publicado = SI (valida precio > 0 y portada por trigger)
                publish_errors: list[ValidationErrorItem] = []
                for p_cod in to_publish_codes:
                    p_id = prod_id_by_codigo[p_cod]
                    cur.execute(
                        """
                        SELECT
                          p.precio_venta,
                          EXISTS (
                            SELECT 1 FROM public.producto_imagenes pi
                            WHERE pi.producto_id = p.id AND pi.es_portada = TRUE
                          ) AS tiene_portada
                        FROM public.productos p
                        WHERE p.id = %s
                        """,
                        (p_id,),
                    )
                    info = cur.fetchone()
                    if not info["precio_venta"] or info["precio_venta"] <= 0:
                        publish_errors.append(
                            ValidationErrorItem(
                                "productos",
                                0,
                                p_cod,
                                f"no se puede publicar '{p_cod}' porque no tiene precio_venta > 0 (revisar componentes/precio_manual)",
                            )
                        )
                        continue
                    if not info["tiene_portada"]:
                        publish_errors.append(
                            ValidationErrorItem(
                                "productos",
                                0,
                                p_cod,
                                f"no se puede publicar '{p_cod}' sin imagen de portada (cargá la foto en FASE 5 o poné publicado = NO)",
                            )
                        )
                        continue
                    cur.execute("UPDATE public.productos SET publicado = TRUE WHERE id = %s", (p_id,))

                if publish_errors:
                    raise ExcelValidationError(publish_errors)

                if dry_run:
                    raise _DryRunRollback()
    except _DryRunRollback:
        pass

    return ImportSummary(
        dry_run=dry_run,
        backup_path=backup_path_str,
        counts={
            "categorias": len(parsed.categorias),
            "subcategorias": len(parsed.subcategorias),
            "insumos": len(parsed.insumos),
            "productos": len(parsed.productos),
            "producto_componentes": len(parsed.producto_componentes),
            "producto_variantes": len(parsed.producto_variantes),
            "producto_imagenes": len(parsed.producto_imagenes),
        },
        preview_rows=preview_rows,
        precios_actualizados=precios_actualizados,
        historial_insertado=historial_insertado,
        alertas_detectadas=alertas_detectadas,
        warnings=warnings,
    )


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _get_db_url() -> str:
    _load_env_file(ENV_LOCAL_PATH)
    url = os.environ.get("DATABASE_APP_ADMIN_URL") or os.environ.get("DATABASE_ADMIN_URL")
    if not url:
        raise RuntimeError(
            "No se encontró DATABASE_APP_ADMIN_URL ni DATABASE_ADMIN_URL en el entorno ni en Rhomu/.env.local."
        )
    return url


def main() -> None:
    if psycopg is None:
        print(
            "ERROR: psycopg (v3) no está instalado en este intérprete Python.\n"
            "Ejecutá el script con el entorno virtual del proyecto:\n"
            r"  admin-tool\.venv\Scripts\python.exe database\scripts\importar_excel_maestro.py --dry-run",
            file=sys.stderr,
        )
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Importador idempotente del Excel maestro de Rhomu.")
    parser.add_argument("--excel", type=Path, default=DEFAULT_EXCEL, help="Ruta al archivo .xlsx maestro")
    parser.add_argument("--dry-run", action="store_true", help="Valida y simula sin escribir cambios en PostgreSQL")
    parser.add_argument("--no-backup", action="store_true", help="Omitir respaldo JSON previo")
    args = parser.parse_args()

    print(f"Leyendo Excel maestro: {args.excel}")
    parsed = parse_excel_workbook(args.excel)
    if parsed.errors:
        print(ExcelValidationError(parsed.errors), file=sys.stderr)
        sys.exit(2)

    db_url = _get_db_url()
    try:
        with psycopg.connect(db_url, row_factory=dict_row) as conn:
            summary = import_workbook_to_db(
                conn,
                parsed,
                dry_run=args.dry_run,
                backup_dir=None if args.no_backup else DEFAULT_BACKUP_DIR,
            )
    except ExcelValidationError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)

    mode = "DRY-RUN (ROLLBACK — sin cambios aplicados)" if summary.dry_run else "IMPORTACIÓN APLICADA"
    print(f"\n=== {mode} ===")
    if summary.backup_path:
        print(f"Respaldo previo: {summary.backup_path}")
    print("Registros procesados:", ", ".join(f"{k}={v}" for k, v in summary.counts.items()))
    print(
        f"Motor de precios: actualizados={summary.precios_actualizados}, "
        f"historial_insertado={summary.historial_insertado}, alertas_>30%={summary.alertas_detectadas}"
    )

    changed = [r for r in summary.preview_rows if r["cambia_precio"]]
    if changed:
        print(f"\nCambios de costo/precio detectados ({len(changed)}):")
        for r in changed:
            alerta = " [ALERTA >30%!]" if r["alerta_variacion"] else ""
            manual = " [MANUAL]" if r["es_precio_manual"] else ""
            print(
                f"  - {r['codigo']:16s} | costo: {r['costo_actual']} -> {r['costo_nuevo']} | "
                f"precio: {r['precio_actual']} -> {r['precio_nuevo']} ({r['diferencia_pct']}%){manual}{alerta}"
            )
    else:
        print("\nSin cambios de costos ni precios respecto a la BD actual (100% idempotente).")


if __name__ == "__main__":
    main()
