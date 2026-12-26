"""
Pestaña Precios: parámetros globales, previsualización (fn_preview_precios),
aplicación atómica con respaldo automático y doble confirmación en alertas > 30%
(fn_aplicar_precios) e historial de precios.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.backups import create_full_backup
from app.db import DatabaseClient, FriendlyDatabaseError
from app.ui.formatters import format_ars, format_number, parse_optional_decimal
from app.ui.table_utils import fit_table_columns, make_item, setup_table


class PreciosTab(QWidget):
    def __init__(
        self,
        get_db: Callable[[], DatabaseClient],
        get_backup_dir: Callable[[], Path],
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__()
        self.get_db = get_db
        self.get_backup_dir = get_backup_dir
        self.on_data_changed = on_data_changed
        self._last_preview: list[dict[str, Any]] = []
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        # Panel de parámetros globales
        grp_params = QGroupBox("Parámetros globales de cálculo (motor SQL exclusivo)")
        p_lay = QHBoxLayout(grp_params)

        p_lay.addWidget(QLabel("Margen ganancia (%):"))
        self.margen_edit = QLineEdit("100.00")
        self.margen_edit.setFixedWidth(92)
        p_lay.addWidget(self.margen_edit)

        p_lay.addWidget(QLabel("Redondeo múltiplo ($):"))
        self.redondeo_spin = QSpinBox()
        self.redondeo_spin.setRange(1, 100000)
        self.redondeo_spin.setSingleStep(500)
        self.redondeo_spin.setValue(1000)
        self.redondeo_spin.setMinimumWidth(96)
        p_lay.addWidget(self.redondeo_spin)

        p_lay.addWidget(QLabel("Costo indirecto ($ fuera del margen):"))
        self.indirecto_edit = QLineEdit("0.00")
        self.indirecto_edit.setFixedWidth(104)
        p_lay.addWidget(self.indirecto_edit)

        p_lay.addStretch()

        self.btn_preview = QPushButton("Previsualizar precios")
        self.btn_preview.setObjectName("PrimaryBtn")
        self.btn_preview.clicked.connect(self.run_preview)
        p_lay.addWidget(self.btn_preview)

        self.btn_apply = QPushButton("Aplicar precios (con respaldo)")
        self.btn_apply.setObjectName("PublishWebBtn")
        self.btn_apply.clicked.connect(self._on_apply)
        p_lay.addWidget(self.btn_apply)

        root.addWidget(grp_params)

        self.summary_label = QLabel("Presioná 'Previsualizar precios' para simular cambios sin modificar la base de datos.")
        self.summary_label.setObjectName("HintLabel")
        root.addWidget(self.summary_label)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # Tabla de previsualización
        prev_box = QWidget()
        prev_lay = QVBoxLayout(prev_box)
        prev_lay.setContentsMargins(0, 0, 0, 0)
        prev_lay.addWidget(QLabel("<b>Previsualización comparativa (sin guardar hasta confirmar)</b>"))

        self.preview_table = QTableWidget(0, 9)
        setup_table(
            self.preview_table,
            [
                "Código",
                "Producto",
                "Costo red. actual",
                "Costo red. nuevo",
                "Precio actual",
                "Precio nuevo",
                "Dif. ($)",
                "Dif. (%)",
                "Notas / Alerta",
            ],
            stretch_cols={1},
        )
        prev_lay.addWidget(self.preview_table)
        splitter.addWidget(prev_box)

        # Tabla de historial
        hist_box = QWidget()
        hist_lay = QVBoxLayout(hist_box)
        hist_lay.setContentsMargins(0, 4, 0, 0)
        hist_lay.addWidget(QLabel("<b>Historial de cambios de precios (últimos 200)</b>"))

        self.hist_table = QTableWidget(0, 7)
        setup_table(
            self.hist_table,
            ["Fecha", "Código", "Producto", "Costo red.", "Precio anterior", "Precio nuevo", "Margen / Indirecto"],
            stretch_cols={2},
        )
        hist_lay.addWidget(self.hist_table)
        splitter.addWidget(hist_box)

        splitter.setSizes([420, 240])
        root.addWidget(splitter)

    def refresh(self) -> None:
        db = self.get_db()
        params = db.get_parametros_precio()
        if params:
            self.margen_edit.setText(str(params["margen_ganancia_pct"]))
            self.redondeo_spin.setValue(int(params["redondeo_multiplo"]))
            self.indirecto_edit.setText(str(params["costo_indirecto"]))
        self._load_historial()
        self.run_preview(silent=True)

    def _read_params(self) -> tuple[Decimal, int, Decimal]:
        margen = parse_optional_decimal(self.margen_edit.text())
        indirecto = parse_optional_decimal(self.indirecto_edit.text()) or Decimal("0")
        redondeo = self.redondeo_spin.value()
        if margen is None or margen < 0:
            raise ValueError("El margen de ganancia debe ser >= 0.")
        if indirecto < 0:
            raise ValueError("El costo indirecto debe ser >= 0.")
        return margen.quantize(Decimal("0.01")), redondeo, indirecto.quantize(Decimal("0.01"))

    def run_preview(self, silent: bool = False) -> None:
        try:
            margen, redondeo, indirecto = self._read_params()
            rows = self.get_db().preview_precios(
                margen_pct=margen,
                redondeo_multiplo=redondeo,
                costo_indirecto=indirecto,
            )
        except (ValueError, FriendlyDatabaseError) as exc:
            if not silent:
                QMessageBox.warning(self, "Error en previsualización", str(exc))
            return

        self._last_preview = rows
        self.preview_table.setRowCount(len(rows))
        changed_count = 0
        alert_count = 0

        for r, item in enumerate(rows):
            if item["cambia_precio"]:
                changed_count += 1
            if item["alerta_variacion"]:
                alert_count += 1

            notes: list[str] = []
            if item["es_precio_manual"]:
                notes.append("PRECIO MANUAL")
            if item["alerta_variacion"]:
                notes.append("ALERTA > 30%")
            if item["cambia_precio"] and not item["alerta_variacion"]:
                notes.append("Cambia")

            dif_pct_txt = "—" if item["diferencia_pct"] is None else f"{format_number(item['diferencia_pct'], 2)}%"
            r_align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight
            cells = [
                make_item(item["codigo"]),
                make_item(item["nombre"]),
                make_item(format_ars(item["costo_redondeado_actual"], 0), align=r_align),
                make_item(format_ars(item["costo_redondeado_nuevo"], 0), align=r_align),
                make_item(format_ars(item["precio_actual"], 0), align=r_align),
                make_item(format_ars(item["precio_nuevo"], 0), align=r_align),
                make_item(format_ars(item["diferencia_pesos"], 0), align=r_align),
                make_item(dif_pct_txt, align=r_align),
                make_item(" · ".join(notes) or "Sin cambios", align=Qt.AlignmentFlag.AlignCenter),
            ]

            for c_idx, cell in enumerate(cells):
                if item["alerta_variacion"]:
                    cell.setBackground(QColor("#FEE2E2"))
                    cell.setForeground(QColor("#991B1B"))
                elif item["es_precio_manual"]:
                    cell.setBackground(QColor("#FEF3C7"))
                    cell.setForeground(QColor("#78350F"))
                elif item["cambia_precio"]:
                    cell.setBackground(QColor("#ECFDF5"))
                    cell.setForeground(QColor("#065F46"))
                self.preview_table.setItem(r, c_idx, cell)

        fit_table_columns(
            self.preview_table,
            stretch_cols={1},
            min_widths={0: 115, 2: 115, 3: 115, 4: 100, 5: 100, 6: 85, 7: 75, 8: 120},
        )

        self.summary_label.setText(
            f"Previsualización lista: {len(rows)} productos evaluados · "
            f"{changed_count} con cambios · {alert_count} alertas > 30%."
        )
        if alert_count > 0:
            self.summary_label.setStyleSheet("color: #B91C1C; font-weight: 700;")
        else:
            self.summary_label.setStyleSheet("color: #166534; font-weight: 600;")

    def _on_apply(self) -> None:
        try:
            margen, redondeo, indirecto = self._read_params()
            self.run_preview(silent=False)
        except ValueError as exc:
            QMessageBox.warning(self, "Parámetros inválidos", str(exc))
            return

        changed = [r for r in self._last_preview if r["cambia_precio"]]
        alerts = [r for r in self._last_preview if r["alerta_variacion"]]

        msg = (
            f"¿Aplicar los nuevos parámetros (margen {margen}%, redondeo ${redondeo}, "
            f"costo indirecto ${indirecto}) y actualizar {len(changed)} producto/s?\n\n"
            "Se creará un respaldo automático JSON + CSV antes de aplicar los cambios."
        )
        if QMessageBox.question(self, "Confirmar aplicación de precios", msg) != QMessageBox.StandardButton.Yes:
            return

        if alerts:
            sample = "\n".join(
                f"  - {a['codigo']} ({a['nombre']}): {format_ars(a['precio_actual'])} -> "
                f"{format_ars(a['precio_nuevo'])} ({a['diferencia_pct']}%)"
                for a in alerts[:8]
            )
            warn_msg = (
                f"ATENCIÓN — DOBLE CONFIRMACIÓN:\n"
                f"Se detectaron {len(alerts)} producto/s con variación superior al 30%:\n\n"
                f"{sample}\n\n"
                "¿Estás seguro de confirmar estos nuevos precios?"
            )
            if (
                QMessageBox.warning(
                    self,
                    "Doble confirmación — Alertas > 30%",
                    warn_msg,
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                != QMessageBox.StandardButton.Yes
            ):
                return

        try:
            backup = create_full_backup(self.get_db(), self.get_backup_dir(), tag="pre_precios")
            res = self.get_db().aplicar_precios(
                margen_pct=margen,
                redondeo_multiplo=redondeo,
                costo_indirecto=indirecto,
                actualizar_parametros=True,
            )
            self.refresh()
            self.on_data_changed()
            QMessageBox.information(
                self,
                "Precios aplicados",
                f"Se actualizaron {res['productos_actualizados']} producto/s "
                f"({res['historial_insertado']} registro/s en historial).\n"
                f"Respaldo automático guardado en:\n{backup.folder}\n\n"
                "Cuando quieras ver los nuevos precios en la web, presioná 'Publicar cambios en la web'.",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Error al aplicar precios", str(exc))

    def _load_historial(self) -> None:
        rows = self.get_db().list_historial_precios(limit=200)
        self.hist_table.setRowCount(len(rows))
        r_align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight
        for r, h in enumerate(rows):
            fecha_str = h["fecha"].strftime("%Y-%m-%d %H:%M") if hasattr(h["fecha"], "strftime") else str(h["fecha"])
            self.hist_table.setItem(r, 0, make_item(fecha_str))
            self.hist_table.setItem(r, 1, make_item(h["codigo"]))
            self.hist_table.setItem(r, 2, make_item(h["producto_nombre"]))
            self.hist_table.setItem(r, 3, make_item(format_ars(h["costo_redondeado"], 0), align=r_align))
            self.hist_table.setItem(r, 4, make_item(format_ars(h["precio_anterior"], 0), align=r_align))
            self.hist_table.setItem(r, 5, make_item(format_ars(h["precio_nuevo"], 0), align=r_align))
            self.hist_table.setItem(
                r,
                6,
                make_item(f"{h['margen_usado']}% / {format_ars(h['costo_indirecto_usado'], 0)}", align=r_align),
            )
        fit_table_columns(
            self.hist_table,
            stretch_cols={2},
            min_widths={0: 130, 1: 115, 3: 95, 4: 105, 5: 100, 6: 130},
        )
