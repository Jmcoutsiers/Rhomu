"""
Pestaña Imágenes (FASE 5):
- Escaneo solo lectura de carpeta local sincronizada de Google Drive (<drive>/<codigo>/<codigo>_01.jpg + _marca/).
- Conversión automática a WebP (<=1600 px, <300 KB, EXIF corregido) y SHA-256 anti-duplicados.
- Almacenamiento local (public/images/products/) para probar en localhost:3000, listo para Supabase en FASE 6.
- Galería con miniaturas, orden (1, 2, 3...) y selección exclusiva de portada.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.config import ConfigManager
from app.db import DatabaseClient, FriendlyDatabaseError
from app.images.drive_scanner import DriveScanReport, scan_drive_folder
from app.images.processor import process_image_to_webp
from app.images.storage import ImageStorageBackend, LocalWebStorage, SupabaseStorageBackend
from app.images.sync_service import sync_product_folder, sync_single_image_file
from app.ui.table_utils import fit_table_columns, make_item, setup_table


class ImagenesTab(QWidget):
    def __init__(
        self,
        config_manager: ConfigManager,
        get_db: Callable[[], DatabaseClient],
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__()
        self.config_manager = config_manager
        self.get_db = get_db
        self.on_data_changed = on_data_changed
        self._productos: list[dict[str, Any]] = []
        self._selected_prod: dict[str, Any] | None = None
        self._current_images: list[dict[str, Any]] = []
        self._scan_report: DriveScanReport | None = None
        self._build_ui()

    def _get_storage(self) -> ImageStorageBackend:
        s = self.config_manager.settings
        if s.storage_mode == "supabase":
            return SupabaseStorageBackend(
                self.config_manager.get_supabase_url(),
                self.config_manager.get_supabase_key(),
                bucket=s.supabase_bucket,
            )
        return LocalWebStorage(Path(s.local_images_dir))

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        # Barra superior Drive
        grp_drive = QGroupBox("Carpeta local sincronizada de Google Drive (solo lectura — nunca modifica tus originales)")
        d_lay = QHBoxLayout(grp_drive)

        self.drive_edit = QLineEdit()
        self.drive_edit.setPlaceholderText("Elegí la carpeta de Drive con subcarpetas por código (ej: lampara016/lampara016_01.jpg)")
        btn_pick = QPushButton("Elegir carpeta...")
        btn_pick.clicked.connect(self._pick_drive_folder)

        self.btn_scan = QPushButton("Escanear Drive")
        self.btn_scan.setObjectName("PrimaryBtn")
        self.btn_scan.clicked.connect(self._scan_drive)

        self.btn_sync_all = QPushButton("Sincronizar todos los coincidentes (WebP)")
        self.btn_sync_all.setObjectName("PublishWebBtn")
        self.btn_sync_all.clicked.connect(self._sync_all_from_drive)

        d_lay.addWidget(self.drive_edit, 4)
        d_lay.addWidget(btn_pick)
        d_lay.addWidget(self.btn_scan)
        d_lay.addWidget(self.btn_sync_all)
        root.addWidget(grp_drive)

        self.storage_label = QLabel("")
        self.storage_label.setObjectName("HintLabel")
        root.addWidget(self.storage_label)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ---- Izquierda: Tabla de productos + estado Drive ----
        left = QWidget()
        l_lay = QVBoxLayout(left)
        l_lay.setContentsMargins(0, 0, 0, 0)
        l_lay.addWidget(QLabel("<b>Productos y estado de fotos</b>"))

        self.prod_table = QTableWidget(0, 5)
        setup_table(self.prod_table, ["Código", "Nombre", "En BD", "Portada", "En Drive"], stretch_cols={1})
        self.prod_table.itemSelectionChanged.connect(self._on_product_selected)
        l_lay.addWidget(self.prod_table)

        splitter.addWidget(left)

        # ---- Derecha: Galería del producto + Diagnóstico Drive ----
        right = QWidget()
        r_lay = QVBoxLayout(right)
        r_lay.setContentsMargins(6, 0, 0, 0)

        self.gallery_title = QLabel("<b>Galería del producto</b> (elegí un producto de la izquierda)")
        r_lay.addWidget(self.gallery_title)

        self.gallery_list = QListWidget()
        self.gallery_list.setIconSize(QSize(96, 96))
        self.gallery_list.setSpacing(6)
        self.gallery_list.setMinimumHeight(250)
        r_lay.addWidget(self.gallery_list, 3)

        g_btns = QHBoxLayout()
        self.btn_sync_one = QPushButton("Sincronizar este producto desde Drive")
        self.btn_sync_one.setObjectName("PrimaryBtn")
        self.btn_sync_one.clicked.connect(self._sync_selected_product)

        self.btn_add_manual = QPushButton("+ Agregar foto manual")
        self.btn_add_manual.clicked.connect(self._add_manual_image)

        self.btn_set_cover = QPushButton("Marcar como portada")
        self.btn_set_cover.clicked.connect(self._set_selected_cover)

        self.btn_up = QPushButton("Subir orden")
        self.btn_up.clicked.connect(lambda: self._move_selected(-1))

        self.btn_down = QPushButton("Bajar orden")
        self.btn_down.clicked.connect(lambda: self._move_selected(1))

        self.btn_del = QPushButton("Eliminar")
        self.btn_del.setObjectName("DangerBtn")
        self.btn_del.clicked.connect(self._delete_selected_image)

        for b in (self.btn_sync_one, self.btn_add_manual, self.btn_set_cover, self.btn_up, self.btn_down, self.btn_del):
            g_btns.addWidget(b)
        r_lay.addLayout(g_btns)

        # Diagnóstico Drive + _marca
        diag_header = QHBoxLayout()
        diag_header.addWidget(QLabel("<b>Diagnóstico de Drive y carpeta _marca/</b>"))
        diag_header.addStretch()
        self.btn_sync_brand = QPushButton("Convertir _marca/ a WebP")
        self.btn_sync_brand.clicked.connect(self._sync_brand_folder)
        diag_header.addWidget(self.btn_sync_brand)
        r_lay.addLayout(diag_header)

        self.diag_box = QPlainTextEdit()
        self.diag_box.setReadOnly(True)
        self.diag_box.setMaximumHeight(165)
        self.diag_box.setPlaceholderText(
            "Al escanear tu carpeta de Drive verás acá las coincidencias, carpetas faltantes y "
            "sugerencias de nombres para archivos fuera de convención."
        )
        r_lay.addWidget(self.diag_box, 1)

        splitter.addWidget(right)
        splitter.setSizes([520, 660])
        root.addWidget(splitter)

    def refresh(self) -> None:
        s = self.config_manager.settings
        self.drive_edit.setText(s.drive_folder)
        mode_desc = (
            f"Modo LOCAL -> {s.local_images_dir} (visible al instante en {s.web_url})"
            if s.storage_mode == "local"
            else f"Modo SUPABASE STORAGE -> bucket '{s.supabase_bucket}' ({self.config_manager.get_supabase_url() or 'sin URL'})"
        )
        self.storage_label.setText(f"Destino WebP activo: {mode_desc}")

        selected_id = self._selected_prod["id"] if self._selected_prod else None
        self._productos = self.get_db().list_productos(include_archived=False)
        self._render_product_table(selected_id)

    def _render_product_table(self, reselect_id: Any | None = None) -> None:
        self.prod_table.setRowCount(len(self._productos))
        row_to_select = -1
        for r, p in enumerate(self._productos):
            if reselect_id is not None and p["id"] == reselect_id:
                row_to_select = r
            self.prod_table.setItem(r, 0, make_item(p["codigo"]))
            self.prod_table.setItem(r, 1, make_item(p["nombre"]))
            self.prod_table.setItem(
                r, 2, make_item(str(p["imagenes_count"]), align=Qt.AlignmentFlag.AlignCenter)
            )

            cov_item = make_item("OK" if p["tiene_portada"] else "Falta", align=Qt.AlignmentFlag.AlignCenter)
            cov_item.setForeground(QColor("#15803D" if p["tiene_portada"] else "#B45309"))
            self.prod_table.setItem(r, 3, cov_item)

            drive_txt = "—"
            if self._scan_report is not None:
                folder_scan = self._scan_report.matched_products.get(p["codigo"])
                if folder_scan:
                    drive_txt = f"{len(folder_scan.candidates)} archivo/s"
                    if folder_scan.non_conforming_count:
                        drive_txt += f" ({folder_scan.non_conforming_count} revisar)"
                else:
                    drive_txt = "Sin carpeta"
            self.prod_table.setItem(r, 4, make_item(drive_txt, align=Qt.AlignmentFlag.AlignCenter))

        fit_table_columns(
            self.prod_table,
            stretch_cols={1},
            min_widths={0: 115, 2: 65, 3: 75, 4: 105},
        )
        if row_to_select >= 0:
            self.prod_table.selectRow(row_to_select)

    def _pick_drive_folder(self) -> None:
        start = self.drive_edit.text().strip() or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(self, "Elegir carpeta local sincronizada de Google Drive", start)
        if chosen:
            self.drive_edit.setText(chosen)
            self.config_manager.settings.drive_folder = chosen
            self.config_manager.save_settings(self.config_manager.settings)
            self._scan_drive()

    def _scan_drive(self) -> None:
        folder_str = self.drive_edit.text().strip()
        if not folder_str:
            QMessageBox.information(self, "Elegir carpeta", "Primero seleccioná tu carpeta local de Drive.")
            return
        self.config_manager.settings.drive_folder = folder_str
        self.config_manager.save_settings(self.config_manager.settings)

        codes = [p["codigo"] for p in self._productos]
        try:
            report = scan_drive_folder(Path(folder_str), codes)
        except Exception as exc:
            QMessageBox.warning(self, "Error al escanear Drive", str(exc))
            return

        self._scan_report = report
        self._render_product_table(self._selected_prod["id"] if self._selected_prod else None)

        lines: list[str] = [
            f"Escaneo completo: {len(report.matched_products)} carpeta/s coincidentes con productos, "
            f"{len(report.missing_product_folders)} productos sin carpeta en Drive, "
            f"{len(report.brand_images)} imagen/es en _marca/."
        ]
        for scan in report.matched_products.values():
            for cand in scan.candidates:
                if not cand.conforms_naming:
                    lines.append(f"  [NOMBRE] {scan.codigo}: {cand.diagnostic}")
        for w in report.warnings:
            lines.append(f"  [AVISO] {w}")
        if report.missing_product_folders:
            sample = ", ".join(report.missing_product_folders[:12])
            extra = f" (+{len(report.missing_product_folders) - 12} más)" if len(report.missing_product_folders) > 12 else ""
            lines.append(f"  [FALTANTES] Sin carpeta aún: {sample}{extra}")

        self.diag_box.setPlainText("\n".join(lines))

    def _on_product_selected(self) -> None:
        rows = self.prod_table.selectionModel().selectedRows()
        if not rows:
            return
        self._selected_prod = self._productos[rows[0].row()]
        self._load_gallery()

    def _load_gallery(self) -> None:
        if not self._selected_prod:
            return
        p = self._selected_prod
        self.gallery_title.setText(f"<b>Galería de {p['nombre']}</b> ({p['codigo']})")
        self._current_images = self.get_db().list_imagenes(p["id"])
        storage = self._get_storage()

        self.gallery_list.clear()
        for img in self._current_images:
            portada_tag = " [PORTADA]" if img["es_portada"] else ""
            hash_tag = f" · sha256:{img['hash'][:10]}" if img.get("hash") else ""
            label = f"#{img['orden']}{portada_tag}\n{img['url']}{hash_tag}"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, img["id"])

            pix = QPixmap()
            local_path = storage.resolve_local_preview_path(img["url"])
            if local_path and local_path.exists():
                pix = QPixmap(str(local_path))
            elif img["url"].startswith(("http://", "https://")):
                raw_bytes = storage.fetch_remote_preview_bytes(img["url"])
                if raw_bytes:
                    pix.loadFromData(raw_bytes)
            if not pix.isNull():
                item.setIcon(QIcon(pix.scaled(96, 96, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)))

            if img["es_portada"]:
                item.setBackground(QColor("#ECFDF5"))
            self.gallery_list.addItem(item)

    def _sync_selected_product(self) -> None:
        if not self._selected_prod:
            QMessageBox.information(self, "Seleccionar producto", "Elegí un producto de la lista.")
            return
        if self._scan_report is None:
            self._scan_drive()
        if self._scan_report is None:
            return

        codigo = self._selected_prod["codigo"]
        folder_scan = self._scan_report.matched_products.get(codigo)
        if not folder_scan or not folder_scan.candidates:
            QMessageBox.information(
                self,
                "Sin fotos en Drive",
                f"No se encontró la carpeta '{codigo}/' con imágenes dentro de tu Drive.",
            )
            return

        try:
            res = sync_product_folder(
                db=self.get_db(),
                storage=self._get_storage(),
                producto_id=self._selected_prod["id"],
                folder_scan=folder_scan,
            )
            self.refresh()
            self._load_gallery()
            self.on_data_changed()
            detail = "\n".join(
                f"  - {d['source']} -> {d['target']} ({d['dims']}, {d['kb']} KB, q={d['quality']}) "
                f"{'SUBIDA' if d['uploaded'] else 'OMITIDA (duplicada SHA-256)'}"
                for d in res.processed_details
            )
            QMessageBox.information(
                self,
                f"Sincronización {codigo}",
                f"Subidas nuevas: {res.uploaded}\nDuplicadas omitidas (SHA-256): {res.skipped_duplicates}\n"
                f"Errores: {len(res.errors)}\n\n{detail}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Error al sincronizar", str(exc))

    def _sync_all_from_drive(self) -> None:
        if self._scan_report is None:
            self._scan_drive()
        if self._scan_report is None:
            return

        prod_by_code = {p["codigo"]: p for p in self._productos}
        matched_codes = [c for c, s in self._scan_report.matched_products.items() if s.candidates and c in prod_by_code]
        if not matched_codes:
            QMessageBox.information(self, "Sin coincidencias", "No hay carpetas con imágenes para sincronizar.")
            return

        if (
            QMessageBox.question(
                self,
                "Sincronizar Drive",
                f"Se procesarán a WebP (<300 KB, <=1600 px) las carpetas de {len(matched_codes)} producto/s.\n"
                "Tus archivos originales en Drive NO serán modificados.\n\n¿Continuar?",
            )
            != QMessageBox.StandardButton.Yes
        ):
            return

        storage = self._get_storage()
        db = self.get_db()
        total_up = 0
        total_dup = 0
        total_err: list[str] = []

        for code in matched_codes:
            res = sync_product_folder(
                db=db,
                storage=storage,
                producto_id=prod_by_code[code]["id"],
                folder_scan=self._scan_report.matched_products[code],
            )
            total_up += res.uploaded
            total_dup += res.skipped_duplicates
            total_err.extend(f"{code}/{e}" for e in res.errors)

        self.refresh()
        self._load_gallery()
        self.on_data_changed()
        QMessageBox.information(
            self,
            "Sincronización completada",
            f"Productos procesados: {len(matched_codes)}\n"
            f"Imágenes WebP nuevas: {total_up}\n"
            f"Duplicadas omitidas (SHA-256): {total_dup}\n"
            f"Errores: {len(total_err)}",
        )

    def _add_manual_image(self) -> None:
        if not self._selected_prod:
            QMessageBox.information(self, "Seleccionar producto", "Elegí primero un producto.")
            return
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar imágenes para convertir a WebP",
            self.drive_edit.text().strip() or str(Path.home()),
            "Imágenes (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff)",
        )
        if not files:
            return
        uploaded = 0
        dups = 0
        try:
            storage = self._get_storage()
            for file_path in files:
                is_new, _proc, _row = sync_single_image_file(
                    db=self.get_db(),
                    storage=storage,
                    producto_id=self._selected_prod["id"],
                    producto_codigo=self._selected_prod["codigo"],
                    source_path=Path(file_path),
                    make_cover_if_none=True,
                )
                if is_new:
                    uploaded += 1
                else:
                    dups += 1
            self.refresh()
            self._load_gallery()
            self.on_data_changed()
            QMessageBox.information(
                self,
                "Imágenes agregadas",
                f"Convertidas a WebP y guardadas: {uploaded}\nDuplicadas omitidas (SHA-256): {dups}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Error al procesar imagen", str(exc))

    def _selected_image_row(self) -> dict[str, Any] | None:
        row_idx = self.gallery_list.currentRow()
        if row_idx < 0 or row_idx >= len(self._current_images):
            return None
        return self._current_images[row_idx]

    def _set_selected_cover(self) -> None:
        img = self._selected_image_row()
        if not img or not self._selected_prod:
            QMessageBox.information(self, "Seleccionar foto", "Elegí una foto de la galería.")
            return
        try:
            self.get_db().set_imagen_portada(self._selected_prod["id"], img["id"])
            self.refresh()
            self._load_gallery()
            self.on_data_changed()
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo cambiar portada", str(exc))

    def _move_selected(self, delta: int) -> None:
        row_idx = self.gallery_list.currentRow()
        if row_idx < 0 or not self._selected_prod:
            return
        new_idx = row_idx + delta
        if new_idx < 0 or new_idx >= len(self._current_images):
            return
        ids = [i["id"] for i in self._current_images]
        ids[row_idx], ids[new_idx] = ids[new_idx], ids[row_idx]
        try:
            self.get_db().reorder_imagenes(self._selected_prod["id"], ids)
            self._load_gallery()
            self.gallery_list.setCurrentRow(new_idx)
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo reordenar", str(exc))

    def _delete_selected_image(self) -> None:
        img = self._selected_image_row()
        if not img or not self._selected_prod:
            return
        if QMessageBox.question(self, "Eliminar imagen", f"¿Eliminar la imagen {img['url']}?") != QMessageBox.StandardButton.Yes:
            return
        try:
            self.get_db().delete_imagen(img["id"])
            self._get_storage().delete_by_url(img["url"])
            self.refresh()
            self._load_gallery()
            self.on_data_changed()
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo eliminar", str(exc))

    def _sync_brand_folder(self) -> None:
        if self._scan_report is None:
            self._scan_drive()
        if self._scan_report is None or not self._scan_report.brand_images:
            QMessageBox.information(
                self,
                "Carpeta _marca/",
                "No se encontraron imágenes en la subcarpeta '_marca/' de tu Drive.",
            )
            return
        storage = self._get_storage()
        saved_urls: list[str] = []
        try:
            for src in self._scan_report.brand_images:
                proc = process_image_to_webp(src)
                target_name = f"{src.stem.lower().replace(' ', '-')}.webp"
                url = storage.save_brand_webp(target_name, proc.webp_bytes)
                saved_urls.append(f"{url} ({round(proc.size_bytes / 1024, 1)} KB)")
            QMessageBox.information(
                self,
                "Imágenes de _marca/ convertidas",
                "Guardadas en WebP:\n" + "\n".join(f"  - {u}" for u in saved_urls),
            )
        except Exception as exc:
            QMessageBox.warning(self, "Error en _marca/", str(exc))
