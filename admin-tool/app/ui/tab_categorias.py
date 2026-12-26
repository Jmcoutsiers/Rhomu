"""Pestaña Categorías y Subcategorías (relación 1:N, subcategorías sin slug)."""

from __future__ import annotations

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

from app.db import DatabaseClient, FriendlyDatabaseError
from app.normalizer import RE_SLUG, normalize_display_text, suggest_slug
from app.ui.table_utils import fit_table_columns, make_item, setup_table


class CategoriasTab(QWidget):
    def __init__(self, get_db: Callable[[], DatabaseClient], on_data_changed: Callable[[], None]) -> None:
        super().__init__()
        self.get_db = get_db
        self.on_data_changed = on_data_changed
        self._categorias: list[dict[str, Any]] = []
        self._subcategorias: list[dict[str, Any]] = []
        self._selected_cat_id: Any | None = None
        self._selected_sub_id: Any | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ---- Panel izquierdo: Categorías ----
        left = QWidget()
        l_lay = QVBoxLayout(left)
        l_lay.addWidget(QLabel("<b>Categorías</b>"))

        self.cat_table = QTableWidget(0, 4)
        setup_table(self.cat_table, ["Nombre", "Slug", "Activa", "Productos"], stretch_cols={0})
        self.cat_table.itemSelectionChanged.connect(self._on_cat_selected)
        l_lay.addWidget(self.cat_table)

        grp_cat = QGroupBox("Crear / Editar Categoría")
        f_cat = QFormLayout(grp_cat)
        self.cat_nombre = QLineEdit()
        self.cat_nombre.setPlaceholderText("Ej: Lámparas")
        self.cat_slug = QLineEdit()
        self.cat_slug.setPlaceholderText("Ej: lamparas")
        self.cat_img = QLineEdit()
        self.cat_img.setPlaceholderText("Opcional: /images/categories/lamparas.webp")
        self.cat_activo = QCheckBox("Activa (visible en la web si tiene productos)")
        self.cat_activo.setChecked(True)

        btn_norm_cat = QPushButton("Normalizar + sugerir slug")
        btn_norm_cat.clicked.connect(self._on_normalize_cat)

        f_cat.addRow("Nombre:", self.cat_nombre)
        f_cat.addRow("Slug:", self.cat_slug)
        f_cat.addRow("Imagen URL:", self.cat_img)
        f_cat.addRow("", self.cat_activo)
        f_cat.addRow("", btn_norm_cat)

        cat_btns = QHBoxLayout()
        btn_cat_new = QPushButton("Nueva")
        btn_cat_new.clicked.connect(self._clear_cat_form)
        btn_cat_save = QPushButton("Guardar categoría")
        btn_cat_save.setObjectName("PrimaryBtn")
        btn_cat_save.clicked.connect(self._save_cat)
        btn_cat_del = QPushButton("Eliminar")
        btn_cat_del.setObjectName("DangerBtn")
        btn_cat_del.clicked.connect(self._delete_cat)
        cat_btns.addWidget(btn_cat_new)
        cat_btns.addWidget(btn_cat_save)
        cat_btns.addWidget(btn_cat_del)
        f_cat.addRow("", cat_btns)
        l_lay.addWidget(grp_cat)

        # ---- Panel derecho: Subcategorías ----
        right = QWidget()
        r_lay = QVBoxLayout(right)
        r_lay.addWidget(QLabel("<b>Subcategorías (opcionales, sin slug)</b>"))

        self.sub_table = QTableWidget(0, 3)
        setup_table(self.sub_table, ["Categoría", "Subcategoría", "Activa"], stretch_cols={1})
        self.sub_table.itemSelectionChanged.connect(self._on_sub_selected)
        r_lay.addWidget(self.sub_table)

        grp_sub = QGroupBox("Crear / Editar Subcategoría")
        f_sub = QFormLayout(grp_sub)
        self.sub_cat_combo = QComboBox()
        self.sub_nombre = QLineEdit()
        self.sub_nombre.setPlaceholderText("Ej: Colgantes, De pie, Mesa de luz")
        self.sub_activo = QCheckBox("Activa")
        self.sub_activo.setChecked(True)

        f_sub.addRow("Categoría:", self.sub_cat_combo)
        f_sub.addRow("Nombre:", self.sub_nombre)
        f_sub.addRow("", self.sub_activo)

        sub_btns = QHBoxLayout()
        btn_sub_new = QPushButton("Nueva")
        btn_sub_new.clicked.connect(self._clear_sub_form)
        btn_sub_save = QPushButton("Guardar subcategoría")
        btn_sub_save.setObjectName("PrimaryBtn")
        btn_sub_save.clicked.connect(self._save_sub)
        btn_sub_del = QPushButton("Eliminar")
        btn_sub_del.setObjectName("DangerBtn")
        btn_sub_del.clicked.connect(self._delete_sub)
        sub_btns.addWidget(btn_sub_new)
        sub_btns.addWidget(btn_sub_save)
        sub_btns.addWidget(btn_sub_del)
        f_sub.addRow("", sub_btns)
        r_lay.addWidget(grp_sub)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([540, 460])
        layout.addWidget(splitter)

    def refresh(self) -> None:
        db = self.get_db()
        self._categorias = db.list_categorias()
        self._subcategorias = db.list_subcategorias()

        self.cat_table.setRowCount(len(self._categorias))
        for r, cat in enumerate(self._categorias):
            self.cat_table.setItem(r, 0, make_item(cat["nombre"]))
            self.cat_table.setItem(r, 1, make_item(cat["slug"]))
            self.cat_table.setItem(r, 2, make_item("Sí" if cat["activo"] else "No", align=Qt.AlignmentFlag.AlignCenter))
            self.cat_table.setItem(
                r, 3, make_item(str(cat["productos_count"]), align=Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
            )
        fit_table_columns(self.cat_table, stretch_cols={0}, min_widths={1: 110, 2: 70, 3: 85})

        current_combo_data = self.sub_cat_combo.currentData()
        self.sub_cat_combo.clear()
        for cat in self._categorias:
            self.sub_cat_combo.addItem(cat["nombre"], cat["id"])
        if current_combo_data is not None:
            idx = self.sub_cat_combo.findData(current_combo_data)
            if idx >= 0:
                self.sub_cat_combo.setCurrentIndex(idx)

        self.sub_table.setRowCount(len(self._subcategorias))
        for r, sub in enumerate(self._subcategorias):
            self.sub_table.setItem(r, 0, make_item(sub["categoria_nombre"]))
            self.sub_table.setItem(r, 1, make_item(sub["nombre"]))
            self.sub_table.setItem(r, 2, make_item("Sí" if sub["activo"] else "No", align=Qt.AlignmentFlag.AlignCenter))
        fit_table_columns(self.sub_table, stretch_cols={1}, min_widths={0: 120, 2: 70})

    def _on_normalize_cat(self) -> None:
        clean_name = normalize_display_text(self.cat_nombre.text())
        self.cat_nombre.setText(clean_name)
        if not self.cat_slug.text().strip() and clean_name:
            self.cat_slug.setText(suggest_slug(clean_name))

    def _on_cat_selected(self) -> None:
        rows = self.cat_table.selectionModel().selectedRows()
        if not rows:
            return
        cat = self._categorias[rows[0].row()]
        self._selected_cat_id = cat["id"]
        self.cat_nombre.setText(cat["nombre"])
        self.cat_slug.setText(cat["slug"])
        self.cat_img.setText(cat["imagen_url"] or "")
        self.cat_activo.setChecked(bool(cat["activo"]))

    def _clear_cat_form(self) -> None:
        self._selected_cat_id = None
        self.cat_table.clearSelection()
        self.cat_nombre.clear()
        self.cat_slug.clear()
        self.cat_img.clear()
        self.cat_activo.setChecked(True)

    def _save_cat(self) -> None:
        nombre = normalize_display_text(self.cat_nombre.text())
        slug = self.cat_slug.text().strip().lower() or suggest_slug(nombre)
        if not nombre:
            QMessageBox.warning(self, "Dato requerido", "Ingresá el nombre de la categoría.")
            return
        if not RE_SLUG.match(slug):
            QMessageBox.warning(self, "Slug inválido", "El slug debe usar solo minúsculas, números y guiones (ej: lamparas).")
            return
        try:
            self.get_db().save_categoria(
                categoria_id=self._selected_cat_id,
                nombre=nombre,
                slug=slug,
                imagen_url=self.cat_img.text().strip() or None,
                activo=self.cat_activo.isChecked(),
            )
            self._clear_cat_form()
            self.refresh()
            self.on_data_changed()
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo guardar", str(exc))

    def _delete_cat(self) -> None:
        if self._selected_cat_id is None:
            QMessageBox.information(self, "Seleccionar", "Elegí una categoría de la lista para eliminar.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar eliminación",
            "¿Eliminar la categoría seleccionada? (Solo se permite si no tiene productos ni subcategorías).",
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.get_db().delete_categoria(self._selected_cat_id)
            self._clear_cat_form()
            self.refresh()
            self.on_data_changed()
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo eliminar", str(exc))

    def _on_sub_selected(self) -> None:
        rows = self.sub_table.selectionModel().selectedRows()
        if not rows:
            return
        sub = self._subcategorias[rows[0].row()]
        self._selected_sub_id = sub["id"]
        idx = self.sub_cat_combo.findData(sub["categoria_id"])
        if idx >= 0:
            self.sub_cat_combo.setCurrentIndex(idx)
        self.sub_nombre.setText(sub["nombre"])
        self.sub_activo.setChecked(bool(sub["activo"]))

    def _clear_sub_form(self) -> None:
        self._selected_sub_id = None
        self.sub_table.clearSelection()
        self.sub_nombre.clear()
        self.sub_activo.setChecked(True)

    def _save_sub(self) -> None:
        cat_id = self.sub_cat_combo.currentData()
        nombre = normalize_display_text(self.sub_nombre.text())
        if cat_id is None:
            QMessageBox.warning(self, "Falta categoría", "Primero creá una categoría.")
            return
        if not nombre:
            QMessageBox.warning(self, "Dato requerido", "Ingresá el nombre de la subcategoría.")
            return
        try:
            self.get_db().save_subcategoria(
                subcategoria_id=self._selected_sub_id,
                categoria_id=cat_id,
                nombre=nombre,
                activo=self.sub_activo.isChecked(),
            )
            self._clear_sub_form()
            self.refresh()
            self.on_data_changed()
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo guardar", str(exc))

    def _delete_sub(self) -> None:
        if self._selected_sub_id is None:
            QMessageBox.information(self, "Seleccionar", "Elegí una subcategoría para eliminar.")
            return
        reply = QMessageBox.question(self, "Confirmar eliminación", "¿Eliminar la subcategoría seleccionada?")
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.get_db().delete_subcategoria(self._selected_sub_id)
            self._clear_sub_form()
            self.refresh()
            self.on_data_changed()
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo eliminar", str(exc))
