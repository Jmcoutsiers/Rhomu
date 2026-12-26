"""
Pestaña Respaldos e Importación:
- Crear respaldo completo JSON + CSV (retención automática de los últimos 30).
- Restaurar respaldo JSON completo en una transacción.
- Importar Excel maestro (docs/CARGA_MAESTRA_RHOMU.xlsx) reutilizando
  database/scripts/importar_excel_maestro.py con modo Dry-Run y respaldo automático.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.backups import BackupInfo, create_full_backup, list_backups, restore_from_json_backup
from app.config import REPO_ROOT
from app.db import DatabaseClient
from app.ui.table_utils import fit_table_columns, make_item, setup_table


def _load_excel_importer_module():
    import sys

    script_path = REPO_ROOT / "database" / "scripts" / "importar_excel_maestro.py"
    spec = importlib.util.spec_from_file_location("importar_excel_maestro", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"No se pudo cargar el módulo importador: {script_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class RespaldosTab(QWidget):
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
        self._backups: list[BackupInfo] = []
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Vertical)

        # ---- Bloque superior: Respaldos JSON + CSV ----
        grp_bak = QGroupBox("Respaldos locales completos (JSON + CSV · retención automática: últimos 30)")
        b_lay = QVBoxLayout(grp_bak)

        btn_row = QHBoxLayout()
        self.btn_create_bak = QPushButton("Crear respaldo completo ahora (JSON + CSV)")
        self.btn_create_bak.setObjectName("PrimaryBtn")
        self.btn_create_bak.clicked.connect(self._create_backup)

        self.btn_restore = QPushButton("Restaurar respaldo seleccionado")
        self.btn_restore.setObjectName("DangerBtn")
        self.btn_restore.clicked.connect(self._restore_selected)

        self.btn_restore_file = QPushButton("Restaurar desde otro archivo JSON...")
        self.btn_restore_file.clicked.connect(self._restore_from_file)

        btn_row.addWidget(self.btn_create_bak)
        btn_row.addWidget(self.btn_restore)
        btn_row.addWidget(self.btn_restore_file)
        btn_row.addStretch()
        b_lay.addLayout(btn_row)

        self.bak_table = QTableWidget(0, 5)
        setup_table(self.bak_table, ["Fecha", "Motivo / Tag", "Productos", "Insumos", "Carpeta"], stretch_cols={4})
        b_lay.addWidget(self.bak_table)

        splitter.addWidget(grp_bak)

        # ---- Bloque inferior: Importar Excel maestro ----
        grp_xl = QGroupBox("Importar Excel maestro (CARGA_MAESTRA_RHOMU.xlsx)")
        x_lay = QVBoxLayout(grp_xl)

        path_row = QHBoxLayout()
        default_xl = REPO_ROOT / "docs" / "CARGA_MAESTRA_RHOMU.xlsx"
        self.excel_edit = QLineEdit(str(default_xl) if default_xl.exists() else "")
        self.excel_edit.setPlaceholderText("Seleccioná docs/CARGA_MAESTRA_RHOMU.xlsx")
        btn_pick_xl = QPushButton("Elegir Excel...")
        btn_pick_xl.clicked.connect(self._pick_excel)

        self.btn_dry_run = QPushButton("Validar y simular (Dry-Run)")
        self.btn_dry_run.setObjectName("PrimaryBtn")
        self.btn_dry_run.clicked.connect(lambda: self._run_excel_import(dry_run=True))

        self.btn_import_xl = QPushButton("Importar Excel a la BD")
        self.btn_import_xl.setObjectName("PublishWebBtn")
        self.btn_import_xl.clicked.connect(lambda: self._run_excel_import(dry_run=False))

        path_row.addWidget(self.excel_edit, 4)
        path_row.addWidget(btn_pick_xl)
        path_row.addWidget(self.btn_dry_run)
        path_row.addWidget(self.btn_import_xl)
        x_lay.addLayout(path_row)

        self.import_log = QPlainTextEdit()
        self.import_log.setReadOnly(True)
        self.import_log.setPlaceholderText(
            "Presioná 'Validar y simular (Dry-Run)' para verificar el Excel sin modificar la base de datos."
        )
        x_lay.addWidget(self.import_log)

        splitter.addWidget(grp_xl)
        splitter.setSizes([340, 320])
        root.addWidget(splitter)

    def refresh(self) -> None:
        self._backups = list_backups(self.get_backup_dir())
        self.bak_table.setRowCount(len(self._backups))
        r_align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight
        for r, b in enumerate(self._backups):
            self.bak_table.setItem(r, 0, make_item(b.created_at[:19].replace("T", " ")))
            self.bak_table.setItem(r, 1, make_item(b.tag))
            self.bak_table.setItem(r, 2, make_item(str(b.counts.get("productos", 0)), align=r_align))
            self.bak_table.setItem(r, 3, make_item(str(b.counts.get("insumos", 0)), align=r_align))
            self.bak_table.setItem(r, 4, make_item(str(b.folder)))
        fit_table_columns(self.bak_table, stretch_cols={4}, min_widths={0: 145, 1: 110, 2: 85, 3: 75})

    def _create_backup(self) -> None:
        try:
            info = create_full_backup(self.get_db(), self.get_backup_dir(), tag="manual")
            self.refresh()
            QMessageBox.information(
                self,
                "Respaldo creado",
                f"Respaldo completo (JSON + CSV) guardado en:\n{info.folder}\n\n"
                f"Productos: {info.counts.get('productos', 0)} · Insumos: {info.counts.get('insumos', 0)} · "
                f"Componentes: {info.counts.get('producto_componentes', 0)}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Error al crear respaldo", str(exc))

    def _restore_selected(self) -> None:
        rows = self.bak_table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.information(self, "Seleccionar respaldo", "Elegí un respaldo de la lista para restaurar.")
            return
        self._confirm_and_restore(self._backups[rows[0].row()].json_path)

    def _restore_from_file(self) -> None:
        picked, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar respaldo JSON",
            str(self.get_backup_dir()),
            "Respaldo JSON (*.json)",
        )
        if picked:
            self._confirm_and_restore(Path(picked))

    def _confirm_and_restore(self, json_path: Path) -> None:
        msg = (
            f"ATENCIÓN: restaurar el respaldo:\n{json_path}\n\n"
            "Esto reemplazará el estado actual del catálogo, insumos y precios por el contenido del respaldo "
            "(antes se guardará un respaldo de seguridad del estado actual).\n\n¿Deseás continuar?"
        )
        if (
            QMessageBox.warning(
                self,
                "Confirmar restauración",
                msg,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return

        try:
            create_full_backup(self.get_db(), self.get_backup_dir(), tag="pre_restore")
            counts = restore_from_json_backup(self.get_db(), json_path)
            self.refresh()
            self.on_data_changed()
            QMessageBox.information(
                self,
                "Restauración exitosa",
                "Base de datos restaurada correctamente:\n"
                + ", ".join(f"{k}={v}" for k, v in counts.items()),
            )
        except Exception as exc:
            QMessageBox.critical(self, "Error al restaurar", str(exc))

    def _pick_excel(self) -> None:
        start = self.excel_edit.text().strip() or str(REPO_ROOT / "docs")
        picked, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar Excel maestro",
            start,
            "Excel (*.xlsx)",
        )
        if picked:
            self.excel_edit.setText(picked)

    def _run_excel_import(self, *, dry_run: bool) -> None:
        xl_str = self.excel_edit.text().strip()
        if not xl_str:
            QMessageBox.warning(self, "Falta archivo", "Elegí un archivo .xlsx primero.")
            return
        xl_path = Path(xl_str)
        if not xl_path.exists():
            QMessageBox.warning(self, "No encontrado", f"No existe el archivo: {xl_path}")
            return

        if not dry_run:
            reply = QMessageBox.question(
                self,
                "Confirmar importación de Excel",
                f"¿Importar {xl_path.name} hacia la base de datos?\n\n"
                "Se creará un respaldo automático JSON + CSV antes de aplicar los cambios "
                "y PostgreSQL recalculará todos los precios.",
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        try:
            mod = _load_excel_importer_module()
            parsed = mod.parse_excel_workbook(xl_path)
            if parsed.errors:
                err_text = str(mod.ExcelValidationError(parsed.errors))
                self.import_log.setPlainText(err_text)
                QMessageBox.warning(
                    self,
                    "Errores en el Excel",
                    f"Se encontraron {len(parsed.errors)} errores de validación. Revisá el detalle abajo.",
                )
                return

            backup_folder: str | None = None
            if not dry_run:
                bak = create_full_backup(self.get_db(), self.get_backup_dir(), tag="pre_excel")
                backup_folder = str(bak.folder)

            with self.get_db().connect() as conn:
                summary = mod.import_workbook_to_db(conn, parsed, dry_run=dry_run, backup_dir=None)

            lines: list[str] = [
                "=== SIMULACIÓN DRY-RUN (sin cambios en BD) ===" if dry_run else "=== IMPORTACIÓN APLICADA ==="
            ]
            if backup_folder:
                lines.append(f"Respaldo automático previo (JSON + CSV): {backup_folder}")
            lines.append("Registros procesados: " + ", ".join(f"{k}={v}" for k, v in summary.counts.items()))
            lines.append(
                f"Precios: actualizados={summary.precios_actualizados}, "
                f"historial={summary.historial_insertado}, alertas_>30%={summary.alertas_detectadas}"
            )
            changed = [r for r in summary.preview_rows if r["cambia_precio"]]
            if changed:
                lines.append(f"\nCambios de costo/precio ({len(changed)}):")
                for r in changed:
                    alerta = " [ALERTA >30%!]" if r["alerta_variacion"] else ""
                    lines.append(
                        f"  - {r['codigo']}: precio {r['precio_actual']} -> {r['precio_nuevo']} "
                        f"({r['diferencia_pct']}%){alerta}"
                    )
            else:
                lines.append("\nSin cambios de precios respecto a la BD actual (idempotente).")

            self.import_log.setPlainText("\n".join(lines))
            if not dry_run:
                self.refresh()
                self.on_data_changed()
                QMessageBox.information(
                    self,
                    "Excel importado",
                    f"Importación aplicada correctamente ({summary.counts['productos']} productos, "
                    f"{summary.precios_actualizados} precios actualizados).",
                )
        except Exception as exc:
            self.import_log.setPlainText(f"ERROR:\n{exc}")
            QMessageBox.warning(self, "Error durante la importación", str(exc))
