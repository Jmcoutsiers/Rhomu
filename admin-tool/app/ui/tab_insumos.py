"""Pestaña Insumos: ABM con merma y cálculo informativo del costo unitario neto."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.db import DatabaseClient, FriendlyDatabaseError, VALID_UNIDADES
from app.normalizer import RE_CODIGO, normalize_display_text, suggest_codigo
from app.ui.formatters import format_ars, format_number, parse_optional_decimal
from app.ui.table_utils import fit_table_columns, make_item, setup_table


class InsumosTab(QWidget):
    def __init__(self, get_db: Callable[[], DatabaseClient], on_data_changed: Callable[[], None]) -> None:
        super().__init__()
        self.get_db = get_db
        self.on_data_changed = on_data_changed
        self._insumos: list[dict[str, Any]] = []
        self._selected_id: Any | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        self.reminder_banner = QLabel(
            "Recordatorio: al editar el precio o merma de un insumo, los precios publicados en la web "
            "NO cambian automáticamente. Para actualizar los precios de venta, andá a la pestaña 'Precios', "
            "revisá la previsualización y confirmá 'Aplicar precios'."
        )
        self.reminder_banner.setObjectName("InfoBanner")
        self.reminder_banner.setWordWrap(True)
        root.addWidget(self.reminder_banner)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Tabla de insumos
        left = QWidget()
        l_lay = QVBoxLayout(left)
        self.table = QTableWidget(0, 8)
        setup_table(
            self.table,
            ["Código", "Nombre", "Proveedor", "Precio compra", "Cant.", "Merma", "Unidad", "Costo unit. neto"],
            stretch_cols={1},
        )
        self.table.itemSelectionChanged.connect(self._on_selected)
        l_lay.addWidget(self.table)

        # Formulario lateral
        grp = QGroupBox("Crear / Editar Insumo")
        form = QFormLayout(grp)

        self.codigo_edit = QLineEdit()
        self.codigo_edit.setPlaceholderText("camelCase ASCII, ej: filamentoEcofila")
        self.nombre_edit = QLineEdit()
        self.nombre_edit.setPlaceholderText("Ej: Filamento Ecofila recarga")
        self.proveedor_edit = QLineEdit()
        self.proveedor_edit.setPlaceholderText("Opcional (ej: Aguilera, Tolca)")
        self.precio_edit = QLineEdit()
        self.precio_edit.setPlaceholderText("Ej: 16900")
        self.cantidad_edit = QLineEdit()
        self.cantidad_edit.setPlaceholderText("Ej: 1000")
        self.merma_edit = QLineEdit()
        self.merma_edit.setPlaceholderText("Ej: 100 (0 si no tiene merma)")
        self.unidad_combo = QComboBox()
        for u in VALID_UNIDADES:
            self.unidad_combo.addItem(u, u)
        self.activo_check = QCheckBox("Insumo activo")
        self.activo_check.setChecked(True)

        self.unit_cost_label = QLabel("Costo unitario neto estimado: —")
        self.unit_cost_label.setStyleSheet("font-weight: 700; color: #166534; padding: 4px 0;")

        for edit in (self.precio_edit, self.cantidad_edit, self.merma_edit):
            edit.textChanged.connect(self._update_live_unit_cost)
        self.unidad_combo.currentIndexChanged.connect(self._update_live_unit_cost)

        btn_norm = QPushButton("Normalizar texto + sugerir código")
        btn_norm.clicked.connect(self._on_normalize)

        form.addRow("Código:", self.codigo_edit)
        form.addRow("Nombre:", self.nombre_edit)
        form.addRow("Proveedor:", self.proveedor_edit)
        form.addRow("Precio compra ($):", self.precio_edit)
        form.addRow("Cantidad compra:", self.cantidad_edit)
        form.addRow("Merma (misma unidad):", self.merma_edit)
        form.addRow("Unidad:", self.unidad_combo)
        form.addRow("", self.unit_cost_label)
        form.addRow("", self.activo_check)
        form.addRow("", btn_norm)

        btns = QHBoxLayout()
        btn_new = QPushButton("Nuevo")
        btn_new.clicked.connect(self._clear_form)
        btn_save = QPushButton("Guardar insumo")
        btn_save.setObjectName("PrimaryBtn")
        btn_save.clicked.connect(self._save)
        btn_del = QPushButton("Eliminar")
        btn_del.setObjectName("DangerBtn")
        btn_del.clicked.connect(self._delete)
        btns.addWidget(btn_new)
        btns.addWidget(btn_save)
        btns.addWidget(btn_del)
        form.addRow("", btns)

        splitter.addWidget(left)
        splitter.addWidget(grp)
        splitter.setSizes([720, 380])
        root.addWidget(splitter)

    def refresh(self) -> None:
        self._insumos = self.get_db().list_insumos()
        self.table.setRowCount(len(self._insumos))
        r_align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight
        for r, ins in enumerate(self._insumos):
            self.table.setItem(r, 0, make_item(ins["codigo"]))
            self.table.setItem(r, 1, make_item(ins["nombre"]))
            self.table.setItem(r, 2, make_item(ins["proveedor"] or "—"))
            self.table.setItem(r, 3, make_item(format_ars(ins["precio_compra"], 2), align=r_align))
            self.table.setItem(r, 4, make_item(format_number(ins["cantidad_compra"], 2), align=r_align))
            self.table.setItem(r, 5, make_item(format_number(ins["merma_cantidad"], 2), align=r_align))
            self.table.setItem(r, 6, make_item(ins["unidad"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(r, 7, make_item(f"{format_ars(ins['costo_unitario_neto'], 4)}/{ins['unidad']}", align=r_align))
        fit_table_columns(
            self.table,
            stretch_cols={1},
            min_widths={0: 120, 2: 85, 3: 105, 4: 70, 5: 65, 6: 60, 7: 120},
        )

    def _update_live_unit_cost(self) -> None:
        try:
            precio = parse_optional_decimal(self.precio_edit.text())
            cant = parse_optional_decimal(self.cantidad_edit.text())
            merma = parse_optional_decimal(self.merma_edit.text()) or Decimal("0")
            if precio is None or cant is None or cant <= merma or precio < 0 or merma < 0:
                self.unit_cost_label.setText("Costo unitario neto estimado: — (revisá cantidad > merma)")
                return
            neto = precio / (cant - merma)
            u = self.unidad_combo.currentText()
            self.unit_cost_label.setText(
                f"Costo unitario neto estimado: {format_ars(neto, 4)} / {u} "
                f"(cantidad útil: {format_number(cant - merma, 2)} {u})"
            )
        except ValueError:
            self.unit_cost_label.setText("Costo unitario neto estimado: —")

    def _on_normalize(self) -> None:
        clean = normalize_display_text(self.nombre_edit.text())
        self.nombre_edit.setText(clean)
        if not self.codigo_edit.text().strip() and clean:
            self.codigo_edit.setText(suggest_codigo(clean))

    def _on_selected(self) -> None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        ins = self._insumos[rows[0].row()]
        self._selected_id = ins["id"]
        self.codigo_edit.setText(ins["codigo"])
        self.nombre_edit.setText(ins["nombre"])
        self.proveedor_edit.setText(ins["proveedor"] or "")
        self.precio_edit.setText(str(ins["precio_compra"]))
        self.cantidad_edit.setText(str(ins["cantidad_compra"]))
        self.merma_edit.setText(str(ins["merma_cantidad"]))
        idx = self.unidad_combo.findData(ins["unidad"])
        if idx >= 0:
            self.unidad_combo.setCurrentIndex(idx)
        self.activo_check.setChecked(bool(ins["activo"]))
        self._update_live_unit_cost()

    def _clear_form(self) -> None:
        self._selected_id = None
        self.table.clearSelection()
        self.codigo_edit.clear()
        self.nombre_edit.clear()
        self.proveedor_edit.clear()
        self.precio_edit.clear()
        self.cantidad_edit.clear()
        self.merma_edit.setText("0")
        self.unidad_combo.setCurrentIndex(0)
        self.activo_check.setChecked(True)
        self._update_live_unit_cost()

    def _save(self) -> None:
        codigo = self.codigo_edit.text().strip()
        nombre = self.nombre_edit.text().strip()
        if not RE_CODIGO.match(codigo):
            QMessageBox.warning(
                self,
                "Código inválido",
                "El código debe estar en camelCase ASCII sin espacios, tildes ni ñ (ej: tuboRoscado).",
            )
            return
        if not nombre:
            QMessageBox.warning(self, "Dato requerido", "Ingresá el nombre del insumo.")
            return

        try:
            precio = parse_optional_decimal(self.precio_edit.text())
            cant = parse_optional_decimal(self.cantidad_edit.text())
            merma = parse_optional_decimal(self.merma_edit.text()) or Decimal("0")
        except ValueError as exc:
            QMessageBox.warning(self, "Número inválido", str(exc))
            return

        if precio is None or precio < 0:
            QMessageBox.warning(self, "Dato inválido", "El precio de compra debe ser >= 0.")
            return
        if cant is None or cant <= 0:
            QMessageBox.warning(self, "Dato inválido", "La cantidad de compra debe ser > 0.")
            return
        if merma < 0 or merma >= cant:
            QMessageBox.warning(self, "Merma inválida", "La merma debe ser >= 0 y menor que la cantidad de compra.")
            return

        try:
            self.get_db().save_insumo(
                insumo_id=self._selected_id,
                codigo=codigo,
                nombre=nombre,
                proveedor=self.proveedor_edit.text().strip() or None,
                precio_compra=precio.quantize(Decimal("0.01")),
                cantidad_compra=cant.quantize(Decimal("0.0001")),
                merma_cantidad=merma.quantize(Decimal("0.0001")),
                unidad=str(self.unidad_combo.currentData()),
                activo=self.activo_check.isChecked(),
            )
            self._clear_form()
            self.refresh()
            self.on_data_changed()
            QMessageBox.information(
                self,
                "Insumo guardado",
                "Insumo guardado correctamente.\n\n"
                "Recordá que los precios de venta publicados NO cambiaron todavía: "
                "cuando quieras recalcularlos, andá a la pestaña 'Precios' para previsualizar y aplicar.",
            )
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo guardar", str(exc))

    def _delete(self) -> None:
        if self._selected_id is None:
            QMessageBox.information(self, "Seleccionar", "Elegí un insumo de la lista para eliminar.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar eliminación",
            "¿Eliminar el insumo seleccionado? (Solo se permite si no está usado en ninguna receta).",
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.get_db().delete_insumo(self._selected_id)
            self._clear_form()
            self.refresh()
            self.on_data_changed()
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo eliminar", str(exc))
