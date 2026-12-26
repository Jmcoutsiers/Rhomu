"""Helpers reutilizables para configurar tablas PySide6 limpias, sin recortes ni headers oscuros."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHeaderView, QTableWidget, QTableWidgetItem


def setup_table(
    table: QTableWidget,
    headers: list[str],
    *,
    stretch_cols: set[int] | None = None,
    row_height: int = 34,
    selectable: bool = True,
) -> None:
    stretch_cols = stretch_cols or set()
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(row_height)
    table.setAlternatingRowColors(True)
    table.setShowGrid(True)
    table.setWordWrap(False)
    table.setTextElideMode(Qt.TextElideMode.ElideRight)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    if selectable:
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
    else:
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)

    header = table.horizontalHeader()
    header.setHighlightSections(False)
    header.setStretchLastSection(False)
    header.setMinimumSectionSize(48)
    for col in range(len(headers)):
        mode = QHeaderView.ResizeMode.Stretch if col in stretch_cols else QHeaderView.ResizeMode.Interactive
        header.setSectionResizeMode(col, mode)


def fit_table_columns(
    table: QTableWidget,
    *,
    stretch_cols: set[int] | None = None,
    min_widths: dict[int, int] | None = None,
    padding: int = 18,
    stretch_min_width: int = 150,
) -> None:
    """
    Ajusta el ancho de cada columna al contenido real con margen extra para evitar recortes '...'.
    Si las columnas fijas ocupan casi todo el ancho disponible, la columna stretch mantiene un
    ancho mínimo legible (stretch_min_width) en lugar de colapsar.
    """
    stretch_cols = stretch_cols or set()
    min_widths = min_widths or {}
    header = table.horizontalHeader()

    fixed_total = 0
    for col in range(table.columnCount()):
        if col in stretch_cols:
            continue
        header.setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
        table.resizeColumnToContents(col)
        target = max(table.columnWidth(col) + padding, min_widths.get(col, 56))
        table.setColumnWidth(col, target)
        fixed_total += target

    viewport_w = max(table.viewport().width(), table.width() - 24)
    remaining = viewport_w - fixed_total
    per_stretch = (remaining // len(stretch_cols)) if stretch_cols else 0

    for col in stretch_cols:
        min_w = min_widths.get(col, stretch_min_width)
        if table.isVisible() and viewport_w > 100 and per_stretch < min_w:
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
            table.resizeColumnToContents(col)
            table.setColumnWidth(col, max(table.columnWidth(col) + padding, min_w))
        else:
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)


def make_item(
    text: str,
    *,
    align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
    tooltip: str | None = None,
) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setTextAlignment(align)
    item.setToolTip(tooltip or text)
    return item
