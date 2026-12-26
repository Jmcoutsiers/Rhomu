"""
Genera el Excel maestro precargado (docs/CARGA_MAESTRA_RHOMU.xlsx) leyendo
directamente el estado actual de PostgreSQL local (rhomu_dev), con formato
prolijo, validaciones desplegables y hoja de instrucciones para editar y
re-importar luego.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from aplicar_migraciones import find_psql, get_connection_params, run_psql

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_XLSX = REPO_ROOT / "docs" / "CARGA_MAESTRA_RHOMU.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="141414")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
REF_HEADER_FILL = PatternFill("solid", fgColor="5A5A5A")
ZEBRA_FILL = PatternFill("solid", fgColor="F7F7F5")
TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="141414")
BOLD_FONT = Font(name="Calibri", size=11, bold=True, color="141414")
BODY_FONT = Font(name="Calibri", size=11, color="222222")
THIN_BORDER = Border(
    left=Side(style="thin", color="E2E2E2"),
    right=Side(style="thin", color="E2E2E2"),
    top=Side(style="thin", color="E2E2E2"),
    bottom=Side(style="thin", color="E2E2E2"),
)


def query_json(psql: str, conn: dict[str, str], sql: str) -> list[dict]:
    wrapped = f"SELECT COALESCE(json_agg(t), '[]'::json) FROM ({sql}) t;"
    res = run_psql(psql, conn, ["-tAc", wrapped])
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        sys.exit(res.returncode)
    return json.loads(res.stdout.strip() or "[]")


def style_table_sheet(
    ws,
    headers: list[str],
    rows: list[list[object]],
    col_widths: list[int],
    num_formats: dict[int, str] | None = None,
    ref_cols: set[int] | None = None,
) -> None:
    ref_cols = ref_cols or set()
    num_formats = num_formats or {}

    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = REF_HEADER_FILL if col_idx in ref_cols else HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[1].height = 26

    for r_offset, row_values in enumerate(rows, start=2):
        ws.append(row_values)
        is_zebra = (r_offset % 2) == 1
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_offset, column=col_idx)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            if is_zebra:
                cell.fill = ZEBRA_FILL
            if col_idx in num_formats and cell.value is not None:
                cell.number_format = num_formats[col_idx]
            cell.alignment = Alignment(vertical="center", wrap_text=(col_idx == 4))

    for col_idx, width in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.freeze_panes = "A2"
    last_col = get_column_letter(len(headers))
    last_row = max(2, len(rows) + 1)
    ws.auto_filter.ref = f"A1:{last_col}{last_row}"


def add_dropdown(ws, col_letter: str, formula: str, max_row: int = 1000) -> None:
    dv = DataValidation(type="list", formula1=formula, allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{col_letter}2:{col_letter}{max_row}")


def main() -> None:
    psql = find_psql()
    conn = get_connection_params()

    categorias = query_json(
        psql, conn, "SELECT slug, nombre, imagen_url, activo FROM public.categorias ORDER BY slug"
    )
    subcategorias = query_json(
        psql,
        conn,
        """
        SELECT c.slug AS categoria_slug, s.nombre, s.activo
        FROM public.subcategorias s
        JOIN public.categorias c ON c.id = s.categoria_id
        ORDER BY c.slug, s.nombre
        """,
    )
    parametros = query_json(
        psql,
        conn,
        "SELECT margen_ganancia_pct, redondeo_multiplo, costo_indirecto FROM public.parametros_precio WHERE id = 1",
    )
    insumos = query_json(
        psql,
        conn,
        """
        SELECT codigo, nombre, proveedor, precio_compra, cantidad_compra, merma_cantidad, unidad, activo
        FROM public.insumos
        ORDER BY codigo
        """,
    )
    productos = query_json(
        psql,
        conn,
        """
        SELECT
          p.codigo, p.nombre, p.slug, p.descripcion,
          c.slug AS categoria_slug,
          s.nombre AS subcategoria_nombre,
          p.publicado, p.margen_override, p.precio_manual,
          p.costo_calculado, p.precio_venta
        FROM public.productos p
        JOIN public.categorias c ON c.id = p.categoria_id
        LEFT JOIN public.subcategorias s ON s.id = p.subcategoria_id
        WHERE p.archivado_en IS NULL
        ORDER BY c.slug, p.codigo
        """,
    )
    componentes = query_json(
        psql,
        conn,
        """
        SELECT
          p.codigo AS producto_codigo,
          i.codigo AS insumo_codigo,
          pc.rol,
          pc.cantidad
        FROM public.producto_componentes pc
        JOIN public.productos p ON p.id = pc.producto_id
        JOIN public.insumos i ON i.id = pc.insumo_id
        WHERE p.archivado_en IS NULL
        ORDER BY p.codigo, pc.rol, i.codigo
        """,
    )
    variantes = query_json(
        psql,
        conn,
        """
        SELECT p.codigo AS producto_codigo, v.nombre, v.color_hex, v.precio_delta
        FROM public.producto_variantes v
        JOIN public.productos p ON p.id = v.producto_id
        ORDER BY p.codigo, v.nombre
        """,
    )
    imagenes = query_json(
        psql,
        conn,
        """
        SELECT p.codigo AS producto_codigo, img.url, img.orden, img.es_portada
        FROM public.producto_imagenes img
        JOIN public.productos p ON p.id = img.producto_id
        ORDER BY p.codigo, img.orden
        """,
    )

    wb = Workbook()

    # Hoja 0: LEER_PRIMERO
    ws_info = wb.active
    ws_info.title = "LEER_PRIMERO"
    info_lines = [
        ("CARGA MAESTRA DE DATOS — RHOMU", TITLE_FONT),
        ("", BODY_FONT),
        ("Cómo usar este archivo:", BOLD_FONT),
        ("1. Este Excel ya viene precargado con las 2 categorías, 16 insumos, 29 productos y 310 componentes de tu BD local.", BODY_FONT),
        ("2. Editá directamente los nombres comerciales, descripciones/medidas, categorías/subcategorías, variantes y cajas (cajaChica -> cajaGrande).", BODY_FONT),
        ("3. Podés agregar nuevos modelos (macetas, decoración, relojes, etc.) sumando filas en 'productos' y sus recetas en 'producto_componentes'.", BODY_FONT),
        ("4. NO hace falta calcular precios a mano: las columnas grises de 'productos' son solo referencia; al importar, PostgreSQL recalcula todo.", BODY_FONT),
        ("5. Reglas de formato:", BOLD_FONT),
        ("   - codigo: camelCase ASCII sin espacios, sin tildes y sin ñ (ej: lampara016, cajaGrande, maquinaReloj). Es inmutable.", BODY_FONT),
        ("   - slug: minúsculas con guiones sin tildes (ej: lampara-016, velador-tio).", BODY_FONT),
        ("   - Si un dato opcional falta (subcategoria, proveedor, descripcion, margen_override, precio_manual), dejá la celda VACÍA.", BODY_FONT),
        ("   - publicado: poné 'SI' solo en los modelos listos para salir a la web; el resto dejalo en 'NO'.", BODY_FONT),
        ("   - producto_imagenes: podés dejarla vacía por ahora y cargarlas automáticamente desde tu carpeta de Drive en FASE 5.", BODY_FONT),
        ("   - Nota fila 228 del Excel original ('Lampara-' sin código): no fue importada; si existe ese modelo, agregalo en 'productos'.", BODY_FONT),
    ]
    for idx, (text, font) in enumerate(info_lines, start=1):
        cell = ws_info.cell(row=idx, column=1, value=text)
        cell.font = font
    ws_info.column_dimensions["A"].width = 120

    # Hoja 1: categorias
    ws_cat = wb.create_sheet("categorias")
    style_table_sheet(
        ws_cat,
        ["slug", "nombre", "imagen_url", "activo"],
        [[c["slug"], c["nombre"], c["imagen_url"], "SI" if c["activo"] else "NO"] for c in categorias],
        [20, 26, 45, 10],
    )
    add_dropdown(ws_cat, "D", '"SI,NO"', 200)

    # Hoja 2: subcategorias
    ws_sub = wb.create_sheet("subcategorias")
    style_table_sheet(
        ws_sub,
        ["categoria_slug", "nombre", "activo"],
        [[s["categoria_slug"], s["nombre"], "SI" if s["activo"] else "NO"] for s in subcategorias],
        [22, 28, 10],
    )
    add_dropdown(ws_sub, "C", '"SI,NO"', 200)

    # Hoja 3: parametros_precio
    ws_par = wb.create_sheet("parametros_precio")
    style_table_sheet(
        ws_par,
        ["margen_ganancia_pct", "redondeo_multiplo", "costo_indirecto"],
        [
            [float(p["margen_ganancia_pct"]), int(p["redondeo_multiplo"]), float(p["costo_indirecto"])]
            for p in parametros
        ],
        [24, 22, 20],
        num_formats={1: "0.00", 2: "#,##0", 3: "#,##0.00"},
    )

    # Hoja 4: insumos
    ws_ins = wb.create_sheet("insumos")
    style_table_sheet(
        ws_ins,
        ["codigo", "nombre", "proveedor", "precio_compra", "cantidad_compra", "merma_cantidad", "unidad", "activo"],
        [
            [
                i["codigo"],
                i["nombre"],
                i["proveedor"],
                float(i["precio_compra"]),
                float(i["cantidad_compra"]),
                float(i["merma_cantidad"]),
                i["unidad"],
                "SI" if i["activo"] else "NO",
            ]
            for i in insumos
        ],
        [24, 30, 18, 16, 18, 16, 10, 10],
        num_formats={4: "#,##0.00", 5: "#,##0.####", 6: "#,##0.####"},
    )
    add_dropdown(ws_ins, "G", '"g,m,un,h"', 500)
    add_dropdown(ws_ins, "H", '"SI,NO"', 500)

    # Hoja 5: productos
    ws_prod = wb.create_sheet("productos")
    style_table_sheet(
        ws_prod,
        [
            "codigo",
            "nombre",
            "slug",
            "descripcion",
            "categoria_slug",
            "subcategoria_nombre",
            "publicado",
            "margen_override",
            "precio_manual",
            "costo_actual_SOLO_REF",
            "precio_venta_SOLO_REF",
        ],
        [
            [
                p["codigo"],
                p["nombre"],
                p["slug"],
                p["descripcion"],
                p["categoria_slug"],
                p["subcategoria_nombre"],
                "SI" if p["publicado"] else "NO",
                float(p["margen_override"]) if p["margen_override"] is not None else None,
                float(p["precio_manual"]) if p["precio_manual"] is not None else None,
                float(p["costo_calculado"]) if p["costo_calculado"] is not None else None,
                float(p["precio_venta"]) if p["precio_venta"] is not None else None,
            ]
            for p in productos
        ],
        [18, 24, 22, 42, 16, 22, 12, 18, 16, 22, 22],
        num_formats={8: "0.00", 9: "#,##0.00", 10: "#,##0.00", 11: "#,##0.00"},
        ref_cols={10, 11},
    )
    add_dropdown(ws_prod, "G", '"SI,NO"', 500)

    # Hoja 6: producto_componentes
    ws_comp = wb.create_sheet("producto_componentes")
    style_table_sheet(
        ws_comp,
        ["producto_codigo", "insumo_codigo", "rol", "cantidad"],
        [
            [c["producto_codigo"], c["insumo_codigo"], c["rol"], float(c["cantidad"])]
            for c in componentes
        ],
        [20, 24, 16, 14],
        num_formats={4: "#,##0.####"},
    )
    add_dropdown(
        ws_comp,
        "C",
        '"cuerpo,base,floron,tapa,agarre,copa,embalaje,desgaste,electrico,herraje,foco,mecanismo"',
        2000,
    )

    # Hoja 7: producto_variantes
    ws_var = wb.create_sheet("producto_variantes")
    style_table_sheet(
        ws_var,
        ["producto_codigo", "nombre", "color_hex", "precio_delta"],
        [
            [v["producto_codigo"], v["nombre"], v["color_hex"], float(v["precio_delta"])]
            for v in variantes
        ],
        [20, 24, 14, 14],
        num_formats={4: "#,##0.00"},
    )

    # Hoja 8: producto_imagenes
    ws_img = wb.create_sheet("producto_imagenes")
    style_table_sheet(
        ws_img,
        ["producto_codigo", "url", "orden", "es_portada"],
        [
            [img["producto_codigo"], img["url"], int(img["orden"]), "SI" if img["es_portada"] else "NO"]
            for img in imagenes
        ],
        [20, 48, 10, 12],
        num_formats={3: "0"},
    )
    add_dropdown(ws_img, "D", '"SI,NO"', 1000)

    OUTPUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUTPUT_XLSX)
    print(f"OK: Excel maestro generado en {OUTPUT_XLSX}")
    print(
        f"    Hojas precargadas: {len(categorias)} categorías, {len(insumos)} insumos, "
        f"{len(productos)} productos, {len(componentes)} componentes."
    )


if __name__ == "__main__":
    main()
