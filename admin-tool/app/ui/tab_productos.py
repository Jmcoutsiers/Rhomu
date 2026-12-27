"""Pestaña Productos: catálogo, receta (componentes) y variantes de color."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFormLayout,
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
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.db import DatabaseClient, FriendlyDatabaseError, VALID_ROLES
from app.normalizer import RE_CODIGO, RE_COLOR_HEX, RE_SLUG, normalize_display_text, suggest_codigo, suggest_slug
from app.ui.formatters import format_ars, format_number, parse_optional_decimal
from app.ui.table_utils import fit_table_columns, make_item, setup_table


class ProductosTab(QWidget):
    def __init__(self, get_db: Callable[[], DatabaseClient], on_data_changed: Callable[[], None]) -> None:
        super().__init__()
        self.get_db = get_db
        self.on_data_changed = on_data_changed
        self._productos: list[dict[str, Any]] = []
        self._categorias: list[dict[str, Any]] = []
        self._subcategorias: list[dict[str, Any]] = []
        self._insumos: list[dict[str, Any]] = []
        self._componentes: list[dict[str, Any]] = []
        self._variantes: list[dict[str, Any]] = []
        self._selected_prod: dict[str, Any] | None = None
        self._selected_var_id: Any | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        # Barra de filtros
        filter_bar = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Buscar por código, nombre o slug...")
        self.search_edit.textChanged.connect(self._reload_list_only)

        self.filter_cat = QComboBox()
        self.filter_cat.currentIndexChanged.connect(self._reload_list_only)

        self.filter_pub = QComboBox()
        self.filter_pub.addItem("Todos los estados", "todos")
        self.filter_pub.addItem("Solo publicados", "publicados")
        self.filter_pub.addItem("Solo borradores (no publicados)", "borradores")
        self.filter_pub.addItem("Solo Estrenos", "estrenos")
        self.filter_pub.addItem("Solo Populares", "populares")
        self.filter_pub.currentIndexChanged.connect(self._reload_list_only)

        self.show_archived = QCheckBox("Mostrar archivados")
        self.show_archived.toggled.connect(self._reload_list_only)

        btn_new = QPushButton("+ Nuevo producto")
        btn_new.setObjectName("PrimaryBtn")
        btn_new.clicked.connect(self._start_new_product)

        filter_bar.addWidget(self.search_edit, 3)
        filter_bar.addWidget(self.filter_cat, 2)
        filter_bar.addWidget(self.filter_pub, 2)
        filter_bar.addWidget(self.show_archived)
        filter_bar.addWidget(btn_new)
        root.addLayout(filter_bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ---- Lista de productos (izquierda) ----
        self.table = QTableWidget(0, 6)
        setup_table(
            self.table,
            ["Código", "Nombre", "Categoría", "Precio venta", "Portada", "Estado"],
            stretch_cols={1},
        )
        self.table.itemSelectionChanged.connect(self._on_product_selected)
        splitter.addWidget(self.table)

        # ---- Editor detallado (derecha) ----
        right = QWidget()
        r_lay = QVBoxLayout(right)
        r_lay.setContentsMargins(6, 0, 0, 0)

        self.detail_header = QLabel("<b>Nuevo producto</b>")
        self.detail_header.setStyleSheet("font-size: 14px; padding: 4px 0;")
        r_lay.addWidget(self.detail_header)

        self.manual_badge = QLabel("PRECIO MANUAL ACTIVO: este producto ignora el cálculo automático de margen.")
        self.manual_badge.setObjectName("InfoBanner")
        self.manual_badge.setVisible(False)
        r_lay.addWidget(self.manual_badge)

        self.detail_tabs = QTabWidget()
        self.detail_tabs.addTab(self._build_general_tab(), "Datos generales")
        self.detail_tabs.addTab(self._build_receta_tab(), "Receta (componentes)")
        self.detail_tabs.addTab(self._build_variantes_tab(), "Variantes (colores)")
        r_lay.addWidget(self.detail_tabs)

        splitter.addWidget(right)
        splitter.setSizes([800, 520])
        root.addWidget(splitter)

    def _build_general_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()

        self.codigo_edit = QLineEdit()
        self.codigo_edit.setPlaceholderText("camelCase ASCII, ej: lampara016 (inmutable al guardar)")
        self.nombre_edit = QLineEdit()
        self.nombre_edit.setPlaceholderText("Ej: Lámpara Cumulus")
        self.slug_edit = QLineEdit()
        self.slug_edit.setPlaceholderText("Ej: lampara-cumulus")
        self.desc_edit = QPlainTextEdit()
        self.desc_edit.setMaximumHeight(90)
        self.desc_edit.setPlaceholderText("Descripción comercial y medidas (ej: Medidas: 28 x 28 x 24 cm)")

        self.cat_combo = QComboBox()
        self.cat_combo.currentIndexChanged.connect(self._refresh_subcat_combo)
        self.subcat_combo = QComboBox()

        flags_row = QHBoxLayout()
        self.estreno_check = QCheckBox("Estreno")
        self.popular_check = QCheckBox("Popular")
        flags_row.addWidget(self.estreno_check)
        flags_row.addWidget(self.popular_check)
        flags_row.addStretch()

        self.margen_override_edit = QLineEdit()
        self.margen_override_edit.setPlaceholderText("Vacío = usa margen general")
        self.precio_manual_edit = QLineEdit()
        self.precio_manual_edit.setPlaceholderText("Vacío = usa precio calculado automáticamente")
        self.precio_manual_edit.textChanged.connect(
            lambda txt: self.manual_badge.setVisible(bool(txt.strip()))
        )

        self.pricing_summary = QLabel("Costo calculado: — | Redondeado: — | Precio venta: —")
        self.pricing_summary.setObjectName("HintLabel")
        self.pricing_summary.setWordWrap(True)

        self.cover_status_label = QLabel("Imagen de portada: —")
        self.cover_status_label.setObjectName("HintLabel")
        self.cover_status_label.setWordWrap(True)

        btn_norm = QPushButton("Normalizar nombre + sugerir código/slug")
        btn_norm.clicked.connect(self._on_normalize_product)

        form.addRow("Código (inmutable):", self.codigo_edit)
        form.addRow("Nombre:", self.nombre_edit)
        form.addRow("Slug:", self.slug_edit)
        form.addRow("", btn_norm)
        form.addRow("Categoría:", self.cat_combo)
        form.addRow("Subcategoría:", self.subcat_combo)
        form.addRow("Colecciones en web:", flags_row)
        form.addRow("Descripción / Medidas:", self.desc_edit)
        form.addRow("Margen puntual (%):", self.margen_override_edit)
        form.addRow("Precio manual ($):", self.precio_manual_edit)
        form.addRow("Precios actuales:", self.pricing_summary)
        form.addRow("Portada:", self.cover_status_label)
        lay.addLayout(form)

        # Botonera de acción del producto
        actions = QHBoxLayout()
        self.btn_save_prod = QPushButton("Guardar datos")
        self.btn_save_prod.setObjectName("PrimaryBtn")
        self.btn_save_prod.clicked.connect(self._save_product)

        self.btn_toggle_pub = QPushButton("Publicar")
        self.btn_toggle_pub.clicked.connect(self._toggle_publish)

        self.btn_archive = QPushButton("Archivar")
        self.btn_archive.setObjectName("DangerBtn")
        self.btn_archive.clicked.connect(self._toggle_archive)

        actions.addWidget(self.btn_save_prod)
        actions.addWidget(self.btn_toggle_pub)
        actions.addWidget(self.btn_archive)
        actions.addStretch()
        lay.addLayout(actions)
        lay.addStretch()
        return w

    def _build_receta_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        self.receta_hint = QLabel("Seleccioná o guardá primero un producto para editar su receta.")
        self.receta_hint.setObjectName("HintLabel")
        lay.addWidget(self.receta_hint)

        self.receta_table = QTableWidget(0, 5)
        setup_table(self.receta_table, ["Insumo", "Rol", "Cantidad", "Costo unit.", "Subtotal"], stretch_cols={0})
        lay.addWidget(self.receta_table)

        self.receta_total_label = QLabel("Costo directo estimado de la receta: —")
        self.receta_total_label.setStyleSheet("font-weight: 700; color: #166534;")
        lay.addWidget(self.receta_total_label)

        grp = QGroupBox("Agregar o actualizar componente")
        f = QHBoxLayout(grp)
        self.comp_insumo = QComboBox()
        self.comp_rol = QComboBox()
        for rol in VALID_ROLES:
            self.comp_rol.addItem(rol, rol)
        self.comp_cant = QLineEdit()
        self.comp_cant.setPlaceholderText("Cantidad")
        self.comp_cant.setMaximumWidth(95)

        btn_add_comp = QPushButton("Guardar")
        btn_add_comp.setObjectName("PrimaryBtn")
        btn_add_comp.clicked.connect(self._save_componente)
        btn_del_comp = QPushButton("Quitar seleccionado")
        btn_del_comp.setObjectName("DangerBtn")
        btn_del_comp.clicked.connect(self._delete_componente)

        f.addWidget(self.comp_insumo, 3)
        f.addWidget(self.comp_rol, 2)
        f.addWidget(self.comp_cant, 1)
        f.addWidget(btn_add_comp)
        f.addWidget(btn_del_comp)
        lay.addWidget(grp)
        return w

    def _build_variantes_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        self.var_hint = QLabel("Opcional: colores disponibles que se muestran como selector en la web.")
        self.var_hint.setObjectName("HintLabel")
        lay.addWidget(self.var_hint)

        self.var_table = QTableWidget(0, 3)
        setup_table(self.var_table, ["Color", "HEX", "Delta precio"], stretch_cols={0})
        self.var_table.itemSelectionChanged.connect(self._on_var_selected)
        lay.addWidget(self.var_table)

        grp = QGroupBox("Crear / Editar Variante")
        form = QFormLayout(grp)
        self.var_nombre = QLineEdit()
        self.var_nombre.setPlaceholderText("Ej: Blanco cálido, Arena, Negro mate")

        hex_row = QHBoxLayout()
        self.var_hex = QLineEdit("#F5F0E6")
        self.var_hex.setMaximumWidth(110)
        btn_pick_color = QPushButton("Elegir color...")
        btn_pick_color.clicked.connect(self._pick_color)
        hex_row.addWidget(self.var_hex)
        hex_row.addWidget(btn_pick_color)
        hex_row.addStretch()

        self.var_delta = QLineEdit("0")

        form.addRow("Nombre:", self.var_nombre)
        form.addRow("Color HEX:", hex_row)
        form.addRow("Recargo/Descuento ($):", self.var_delta)

        btns = QHBoxLayout()
        btn_new = QPushButton("Nueva")
        btn_new.clicked.connect(self._clear_var_form)
        btn_save = QPushButton("Guardar variante")
        btn_save.setObjectName("PrimaryBtn")
        btn_save.clicked.connect(self._save_variante)
        btn_del = QPushButton("Eliminar")
        btn_del.setObjectName("DangerBtn")
        btn_del.clicked.connect(self._delete_variante)
        btns.addWidget(btn_new)
        btns.addWidget(btn_save)
        btns.addWidget(btn_del)
        form.addRow("", btns)
        lay.addWidget(grp)
        return w

    def refresh(self) -> None:
        db = self.get_db()
        self._categorias = db.list_categorias()
        self._subcategorias = db.list_subcategorias()
        self._insumos = db.list_insumos(only_active=True)

        # Combos de categoría (filtro y formulario)
        prev_filter_cat = self.filter_cat.currentData()
        self.filter_cat.blockSignals(True)
        self.filter_cat.clear()
        self.filter_cat.addItem("Todas las categorías", None)
        for cat in self._categorias:
            self.filter_cat.addItem(cat["nombre"], cat["id"])
        if prev_filter_cat is not None:
            idx = self.filter_cat.findData(prev_filter_cat)
            if idx >= 0:
                self.filter_cat.setCurrentIndex(idx)
        self.filter_cat.blockSignals(False)

        prev_form_cat = self.cat_combo.currentData()
        self.cat_combo.blockSignals(True)
        self.cat_combo.clear()
        for cat in self._categorias:
            self.cat_combo.addItem(cat["nombre"], cat["id"])
        if prev_form_cat is not None:
            idx = self.cat_combo.findData(prev_form_cat)
            if idx >= 0:
                self.cat_combo.setCurrentIndex(idx)
        self.cat_combo.blockSignals(False)
        self._refresh_subcat_combo()

        # Combo de insumos para receta
        self.comp_insumo.clear()
        for ins in self._insumos:
            self.comp_insumo.addItem(f"{ins['codigo']} — {ins['nombre']} ({ins['unidad']})", ins["id"])

        self._reload_list_only()

    def _reload_list_only(self) -> None:
        selected_id = self._selected_prod["id"] if self._selected_prod else None
        self._productos = self.get_db().list_productos(
            search=self.search_edit.text(),
            categoria_id=self.filter_cat.currentData(),
            publicado_filter=str(self.filter_pub.currentData() or "todos"),
            include_archived=self.show_archived.isChecked(),
        )
        self.table.setRowCount(len(self._productos))
        row_to_reselect = -1
        for r, p in enumerate(self._productos):
            if selected_id is not None and p["id"] == selected_id:
                row_to_reselect = r
            self.table.setItem(r, 0, make_item(p["codigo"]))
            self.table.setItem(r, 1, make_item(p["nombre"]))
            cat_label = p["categoria_nombre"]
            if p.get("subcategoria_nombre"):
                cat_label += f" / {p['subcategoria_nombre']}"
            self.table.setItem(r, 2, make_item(cat_label))

            precio_txt = format_ars(p["precio_venta"], 0)
            if p["precio_manual"] is not None:
                precio_txt += " (Manual)"
            self.table.setItem(
                r, 3, make_item(precio_txt, align=Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
            )

            portada_item = make_item(
                "OK" if p["tiene_portada"] else "Sin portada",
                align=Qt.AlignmentFlag.AlignCenter,
            )
            portada_item.setForeground(QColor("#15803D" if p["tiene_portada"] else "#B45309"))
            self.table.setItem(r, 4, portada_item)

            if p["archivado_en"] is not None:
                estado_txt, color = "Archivado", "#6B7280"
            elif p["publicado"]:
                tags = []
                if p.get("es_estreno"):
                    tags.append("Estreno")
                if p.get("es_popular"):
                    tags.append("Popular")
                estado_txt = "Publicado" + (f" · {'/'.join(tags)}" if tags else "")
                color = "#15803D"
            else:
                estado_txt, color = "Borrador", "#44403C"
            est_item = make_item(estado_txt, align=Qt.AlignmentFlag.AlignCenter)
            est_item.setForeground(QColor(color))
            self.table.setItem(r, 5, est_item)

        fit_table_columns(
            self.table,
            stretch_cols={1},
            min_widths={0: 105, 1: 165, 2: 90, 3: 95, 4: 95, 5: 86},
        )
        if row_to_reselect >= 0:
            self.table.selectRow(row_to_reselect)

    def _refresh_subcat_combo(self, select_sub_id: Any | None = None) -> None:
        cat_id = self.cat_combo.currentData()
        self.subcat_combo.clear()
        self.subcat_combo.addItem("(Sin subcategoría)", None)
        for sub in self._subcategorias:
            if sub["categoria_id"] == cat_id:
                self.subcat_combo.addItem(sub["nombre"], sub["id"])
        if select_sub_id is not None:
            idx = self.subcat_combo.findData(select_sub_id)
            if idx >= 0:
                self.subcat_combo.setCurrentIndex(idx)

    def _on_product_selected(self) -> None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        prod = self._productos[rows[0].row()]
        self._load_product_into_editor(prod)

    def _load_product_into_editor(self, prod: dict[str, Any]) -> None:
        self._selected_prod = prod
        self.detail_header.setText(f"<b>Editando: {prod['nombre']}</b> ({prod['codigo']})")
        self.codigo_edit.setText(prod["codigo"])
        self.codigo_edit.setReadOnly(True)
        self.nombre_edit.setText(prod["nombre"])
        self.slug_edit.setText(prod["slug"])
        self.desc_edit.setPlainText(prod["descripcion"] or "")

        idx_cat = self.cat_combo.findData(prod["categoria_id"])
        if idx_cat >= 0:
            self.cat_combo.setCurrentIndex(idx_cat)
        self._refresh_subcat_combo(select_sub_id=prod.get("subcategoria_id"))
        self.estreno_check.setChecked(bool(prod.get("es_estreno")))
        self.popular_check.setChecked(bool(prod.get("es_popular")))

        self.margen_override_edit.setText(
            "" if prod["margen_override"] is None else str(prod["margen_override"])
        )
        self.precio_manual_edit.setText(
            "" if prod["precio_manual"] is None else str(prod["precio_manual"])
        )
        self.manual_badge.setVisible(prod["precio_manual"] is not None)

        self.pricing_summary.setText(
            f"Costo calculado: {format_ars(prod['costo_calculado'], 2)} | "
            f"Redondeado: {format_ars(prod['costo_redondeado'], 0)} | "
            f"Precio venta: {format_ars(prod['precio_venta'], 0)}"
        )
        if prod["tiene_portada"]:
            self.cover_status_label.setText(
                f"Portada configurada ({prod['imagenes_count']} foto/s en total)."
            )
            self.cover_status_label.setStyleSheet("color: #15803D; font-weight: 600;")
        else:
            self.cover_status_label.setText(
                "Sin imagen de portada — cargá al menos una foto en la pestaña 'Imágenes' antes de publicar."
            )
            self.cover_status_label.setStyleSheet("color: #B45309; font-weight: 600;")

        self.btn_toggle_pub.setEnabled(prod["archivado_en"] is None)
        self.btn_toggle_pub.setText("Ocultar de la web" if prod["publicado"] else "Publicar en la web")
        self.btn_archive.setEnabled(True)
        self.btn_archive.setText("Restaurar producto" if prod["archivado_en"] is not None else "Archivar")

        self._load_receta(prod["id"])
        self._load_variantes(prod["id"])

    def _start_new_product(self) -> None:
        self._selected_prod = None
        self.table.clearSelection()
        self.detail_header.setText("<b>Nuevo producto</b>")
        self.codigo_edit.clear()
        self.codigo_edit.setReadOnly(False)
        self.nombre_edit.clear()
        self.slug_edit.clear()
        self.desc_edit.clear()
        self.estreno_check.setChecked(False)
        self.popular_check.setChecked(False)
        self.margen_override_edit.clear()
        self.precio_manual_edit.clear()
        self.manual_badge.setVisible(False)
        self.pricing_summary.setText("Guardá el producto, cargá su receta y calculá precios en la pestaña 'Precios'.")
        self.cover_status_label.setText("Sin imagen de portada (se carga en la pestaña 'Imágenes').")
        self.cover_status_label.setStyleSheet("color: #57534E;")
        self.btn_toggle_pub.setEnabled(False)
        self.btn_archive.setEnabled(False)
        self.receta_table.setRowCount(0)
        self.receta_total_label.setText("Costo directo estimado de la receta: —")
        self.var_table.setRowCount(0)
        self._clear_var_form()

    def _on_normalize_product(self) -> None:
        clean = normalize_display_text(self.nombre_edit.text())
        self.nombre_edit.setText(clean)
        if not self.codigo_edit.isReadOnly() and not self.codigo_edit.text().strip() and clean:
            self.codigo_edit.setText(suggest_codigo(clean))
        if not self.slug_edit.text().strip() and clean:
            self.slug_edit.setText(suggest_slug(clean))

    def _save_product(self) -> None:
        codigo = self.codigo_edit.text().strip()
        nombre = self.nombre_edit.text().strip()
        slug = self.slug_edit.text().strip().lower() or suggest_slug(nombre)
        cat_id = self.cat_combo.currentData()

        if not RE_CODIGO.match(codigo):
            QMessageBox.warning(
                self,
                "Código inválido",
                "El código debe estar en camelCase ASCII sin espacios, tildes ni ñ (ej: lampara016).",
            )
            return
        if not nombre:
            QMessageBox.warning(self, "Dato requerido", "Ingresá el nombre del producto.")
            return
        if not RE_SLUG.match(slug):
            QMessageBox.warning(
                self,
                "Slug inválido",
                "El slug debe usar solo minúsculas, números y guiones (ej: lampara-cumulus).",
            )
            return
        if cat_id is None:
            QMessageBox.warning(self, "Falta categoría", "Primero creá al menos una categoría.")
            return

        try:
            margen_ov = parse_optional_decimal(self.margen_override_edit.text())
            precio_man = parse_optional_decimal(self.precio_manual_edit.text())
        except ValueError as exc:
            QMessageBox.warning(self, "Número inválido", str(exc))
            return

        if margen_ov is not None and margen_ov < 0:
            QMessageBox.warning(self, "Dato inválido", "El margen puntual debe ser >= 0.")
            return
        if precio_man is not None and precio_man < 0:
            QMessageBox.warning(self, "Dato inválido", "El precio manual debe ser >= 0.")
            return

        try:
            saved = self.get_db().save_producto(
                producto_id=self._selected_prod["id"] if self._selected_prod else None,
                codigo=codigo,
                nombre=nombre,
                slug=slug,
                descripcion=self.desc_edit.toPlainText(),
                categoria_id=cat_id,
                subcategoria_id=self.subcat_combo.currentData(),
                publicado=bool(self._selected_prod["publicado"]) if self._selected_prod else False,
                margen_override=margen_ov.quantize(Decimal("0.01")) if margen_ov is not None else None,
                precio_manual=precio_man.quantize(Decimal("0.01")) if precio_man is not None else None,
                es_estreno=self.estreno_check.isChecked(),
                es_popular=self.popular_check.isChecked(),
            )
            self._selected_prod = {"id": saved["id"]}
            self.refresh()
            self.on_data_changed()
            QMessageBox.information(self, "Producto guardado", f"Producto '{saved['nombre']}' guardado correctamente.")
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo guardar", str(exc))

    def _toggle_publish(self) -> None:
        if not self._selected_prod:
            return
        target = not bool(self._selected_prod["publicado"])
        if target:
            if not self._selected_prod.get("tiene_portada"):
                QMessageBox.warning(
                    self,
                    "Falta imagen de portada",
                    f"No se puede publicar '{self._selected_prod['nombre']}' porque todavía no tiene "
                    "una imagen de portada.\n\nAndá a la pestaña 'Imágenes', sincronizá o agregá una foto "
                    "y asegurate de que tenga portada asignada.",
                )
                return
            if not self._selected_prod.get("precio_venta") or Decimal(str(self._selected_prod["precio_venta"])) <= 0:
                QMessageBox.warning(
                    self,
                    "Falta precio de venta",
                    f"No se puede publicar '{self._selected_prod['nombre']}' sin un precio de venta mayor a $0.\n\n"
                    "Cargá su receta y aplicá precios en la pestaña 'Precios'.",
                )
                return

        try:
            self.get_db().set_producto_publicado(self._selected_prod["id"], target)
            self.refresh()
            self.on_data_changed()
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "No se pudo cambiar publicación", str(exc))

    def _toggle_archive(self) -> None:
        if not self._selected_prod:
            return
        will_archive = self._selected_prod["archivado_en"] is None
        msg = (
            f"¿Archivar '{self._selected_prod['nombre']}'? Dejará de publicarse en la web pero conservará su historial."
            if will_archive
            else f"¿Restaurar '{self._selected_prod['nombre']}' como borrador activo?"
        )
        if QMessageBox.question(self, "Confirmar", msg) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.get_db().archive_producto(self._selected_prod["id"], will_archive)
            self.refresh()
            self.on_data_changed()
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "Error", str(exc))

    # ---- Receta ----
    def _load_receta(self, producto_id: Any) -> None:
        self._componentes = self.get_db().list_componentes(producto_id)
        self.receta_table.setRowCount(len(self._componentes))
        total = Decimal("0")
        for r, c in enumerate(self._componentes):
            sub = Decimal(str(c["subtotal"]))
            total += sub
            self.receta_table.setItem(r, 0, make_item(f"{c['insumo_codigo']} ({c['insumo_nombre']})"))
            self.receta_table.setItem(r, 1, make_item(c["rol"], align=Qt.AlignmentFlag.AlignCenter))
            self.receta_table.setItem(
                r,
                2,
                make_item(
                    f"{format_number(c['cantidad'], 4)} {c['unidad']}",
                    align=Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                ),
            )
            self.receta_table.setItem(
                r, 3, make_item(format_ars(c["costo_unitario"], 4), align=Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
            )
            self.receta_table.setItem(
                r, 4, make_item(format_ars(sub, 2), align=Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
            )
        fit_table_columns(self.receta_table, stretch_cols={0}, min_widths={1: 80, 2: 90, 3: 85, 4: 85})
        self.receta_total_label.setText(
            f"Costo directo estimado de la receta: {format_ars(total, 2)} "
            "(para impactar en precio de venta, aplicar en pestaña 'Precios')"
        )
        self.receta_hint.setText(f"Receta de '{self._selected_prod['codigo']}' ({len(self._componentes)} componentes).")

    def _save_componente(self) -> None:
        if not self._selected_prod:
            QMessageBox.information(self, "Guardar producto primero", "Primero creá y guardá el producto.")
            return
        insumo_id = self.comp_insumo.currentData()
        rol = str(self.comp_rol.currentData())
        try:
            cant = parse_optional_decimal(self.comp_cant.text())
        except ValueError as exc:
            QMessageBox.warning(self, "Cantidad inválida", str(exc))
            return
        if cant is None or cant < 0:
            QMessageBox.warning(self, "Cantidad inválida", "Ingresá una cantidad >= 0.")
            return
        try:
            self.get_db().upsert_componente(
                self._selected_prod["id"], insumo_id, rol, cant.quantize(Decimal("0.0001"))
            )
            self.comp_cant.clear()
            self._load_receta(self._selected_prod["id"])
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "Error en receta", str(exc))

    def _delete_componente(self) -> None:
        if not self._selected_prod:
            return
        rows = self.receta_table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.information(self, "Seleccionar", "Elegí un componente de la receta para quitar.")
            return
        comp = self._componentes[rows[0].row()]
        try:
            self.get_db().delete_componente(comp["producto_id"], comp["insumo_id"], comp["rol"])
            self._load_receta(self._selected_prod["id"])
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "Error", str(exc))

    # ---- Variantes ----
    def _load_variantes(self, producto_id: Any) -> None:
        self._variantes = self.get_db().list_variantes(producto_id)
        self.var_table.setRowCount(len(self._variantes))
        r_align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight
        for r, v in enumerate(self._variantes):
            name_item = make_item(v["nombre"])
            col = QColor(v["color_hex"])
            hex_item = make_item(v["color_hex"], align=Qt.AlignmentFlag.AlignCenter)
            hex_item.setBackground(col)
            luminance = 0.299 * col.red() + 0.587 * col.green() + 0.114 * col.blue()
            hex_item.setForeground(QColor("#141414" if luminance > 140 else "#FFFFFF"))
            self.var_table.setItem(r, 0, name_item)
            self.var_table.setItem(r, 1, hex_item)
            self.var_table.setItem(r, 2, make_item(format_ars(v["precio_delta"], 2), align=r_align))
        fit_table_columns(self.var_table, stretch_cols={0}, min_widths={1: 90, 2: 100})
        self._clear_var_form()

    def _on_var_selected(self) -> None:
        rows = self.var_table.selectionModel().selectedRows()
        if not rows:
            return
        v = self._variantes[rows[0].row()]
        self._selected_var_id = v["id"]
        self.var_nombre.setText(v["nombre"])
        self.var_hex.setText(v["color_hex"])
        self.var_delta.setText(str(v["precio_delta"]))

    def _clear_var_form(self) -> None:
        self._selected_var_id = None
        self.var_table.clearSelection()
        self.var_nombre.clear()
        self.var_hex.setText("#F5F0E6")
        self.var_delta.setText("0")

    def _pick_color(self) -> None:
        initial = QColor(self.var_hex.text().strip() or "#F5F0E6")
        chosen = QColorDialog.getColor(initial, self, "Elegir color de variante")
        if chosen.isValid():
            self.var_hex.setText(chosen.name().upper())

    def _save_variante(self) -> None:
        if not self._selected_prod:
            QMessageBox.information(self, "Guardar producto primero", "Primero guardá el producto.")
            return
        nombre = self.var_nombre.text().strip()
        color_hex = self.var_hex.text().strip().upper()
        if not nombre:
            QMessageBox.warning(self, "Dato requerido", "Ingresá el nombre del color.")
            return
        if not RE_COLOR_HEX.match(color_hex):
            QMessageBox.warning(self, "HEX inválido", "Usá formato #RRGGBB (ej: #F5F0E6).")
            return
        try:
            delta = parse_optional_decimal(self.var_delta.text()) or Decimal("0")
        except ValueError as exc:
            QMessageBox.warning(self, "Número inválido", str(exc))
            return

        try:
            self.get_db().save_variante(
                variante_id=self._selected_var_id,
                producto_id=self._selected_prod["id"],
                nombre=nombre,
                color_hex=color_hex,
                precio_delta=delta.quantize(Decimal("0.01")),
            )
            self._load_variantes(self._selected_prod["id"])
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "Error", str(exc))

    def _delete_variante(self) -> None:
        if self._selected_var_id is None or not self._selected_prod:
            return
        try:
            self.get_db().delete_variante(self._selected_var_id)
            self._load_variantes(self._selected_prod["id"])
        except FriendlyDatabaseError as exc:
            QMessageBox.warning(self, "Error", str(exc))
