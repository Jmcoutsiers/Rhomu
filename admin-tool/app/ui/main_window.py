"""Ventana principal de Rhomu Admin Tool con barra superior y 6 pestañas funcionales."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import ConfigManager
from app.db import DatabaseClient, FriendlyDatabaseError
from app.revalidate import trigger_web_revalidation
from app.ui.config_dialog import ConfigDialog
from app.ui.tab_categorias import CategoriasTab
from app.ui.tab_imagenes import ImagenesTab
from app.ui.tab_insumos import InsumosTab
from app.ui.tab_precios import PreciosTab
from app.ui.tab_productos import ProductosTab
from app.ui.tab_respaldos import RespaldosTab


class MainWindow(QMainWindow):
    def __init__(self, config_manager: ConfigManager, *, auto_load: bool = True) -> None:
        super().__init__()
        self.config_manager = config_manager
        self.setWindowTitle("Rhomu — Administrador de Catálogo, Precios e Imágenes")
        self.resize(1320, 820)
        self._build_ui()
        self._update_connection_badge()
        if auto_load:
            self.refresh_all(silent_if_unconfigured=True)

    def get_db(self) -> DatabaseClient:
        return DatabaseClient(self.config_manager.get_database_url())

    def get_backup_dir(self) -> Path:
        return Path(self.config_manager.settings.backup_dir)

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Barra superior siempre visible ----
        top_bar = QWidget()
        top_bar.setObjectName("TopBar")
        tb_lay = QHBoxLayout(top_bar)
        tb_lay.setContentsMargins(16, 10, 16, 10)
        tb_lay.setSpacing(12)

        brand = QLabel("RHOMU · ADMIN")
        brand.setObjectName("BrandTitle")
        tb_lay.addWidget(brand)

        self.conn_badge = QLabel("Sin configurar")
        self.conn_badge.setObjectName("ConnBadgeWarn")
        tb_lay.addWidget(self.conn_badge)

        tb_lay.addStretch()

        self.btn_refresh = QPushButton("Actualizar")
        self.btn_refresh.setObjectName("TopSecondaryBtn")
        self.btn_refresh.clicked.connect(lambda: self.refresh_all(silent_if_unconfigured=False))
        tb_lay.addWidget(self.btn_refresh)

        self.btn_config = QPushButton("Configuración")
        self.btn_config.setObjectName("TopSecondaryBtn")
        self.btn_config.clicked.connect(self.open_config_dialog)
        tb_lay.addWidget(self.btn_config)

        self.btn_publish_web = QPushButton("Publicar cambios en la web")
        self.btn_publish_web.setObjectName("PublishWebBtn")
        self.btn_publish_web.clicked.connect(self._on_publish_web)
        tb_lay.addWidget(self.btn_publish_web)

        root.addWidget(top_bar)

        # ---- Contenedor de pestañas ----
        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(12, 12, 12, 8)

        self.tabs = QTabWidget()
        self.tab_productos = ProductosTab(self.get_db, self._on_child_data_changed)
        self.tab_insumos = InsumosTab(self.get_db, self._on_child_data_changed)
        self.tab_precios = PreciosTab(self.get_db, self.get_backup_dir, self._on_child_data_changed)
        self.tab_categorias = CategoriasTab(self.get_db, self._on_child_data_changed)
        self.tab_imagenes = ImagenesTab(self.config_manager, self.get_db, self._on_child_data_changed)
        self.tab_respaldos = RespaldosTab(self.get_db, self.get_backup_dir, self._on_child_data_changed)

        self.tabs.addTab(self.tab_productos, "Productos")
        self.tabs.addTab(self.tab_insumos, "Insumos")
        self.tabs.addTab(self.tab_precios, "Precios")
        self.tabs.addTab(self.tab_categorias, "Categorías")
        self.tabs.addTab(self.tab_imagenes, "Imágenes (Drive / WebP)")
        self.tabs.addTab(self.tab_respaldos, "Respaldos e Importación")

        body_lay.addWidget(self.tabs)
        root.addWidget(body, 1)

        self.setCentralWidget(central)
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Listo.")

    def _update_connection_badge(self) -> None:
        text, is_local = self.config_manager.get_connection_badge_text()
        self.conn_badge.setText(text)
        if text == "Sin configurar":
            self.conn_badge.setObjectName("ConnBadgeWarn")
        elif is_local:
            self.conn_badge.setObjectName("ConnBadgeLocal")
        else:
            self.conn_badge.setObjectName("ConnBadgeRemote")
        # Forzar refresco de estilo tras cambiar objectName
        self.conn_badge.style().unpolish(self.conn_badge)
        self.conn_badge.style().polish(self.conn_badge)

    def _on_child_data_changed(self) -> None:
        self.refresh_all(silent_if_unconfigured=True)

    def refresh_all(self, *, silent_if_unconfigured: bool = False) -> bool:
        self._update_connection_badge()
        if not self.config_manager.get_database_url():
            if not silent_if_unconfigured:
                QMessageBox.information(
                    self,
                    "Configuración inicial",
                    "Configurá la conexión a PostgreSQL (rol admin_app) para comenzar.",
                )
                self.open_config_dialog()
            return False

        try:
            self.tab_categorias.refresh()
            self.tab_insumos.refresh()
            self.tab_productos.refresh()
            self.tab_precios.refresh()
            self.tab_imagenes.refresh()
            self.tab_respaldos.refresh()
            self.statusBar().showMessage("Datos actualizados desde PostgreSQL.", 5000)
            return True
        except FriendlyDatabaseError as exc:
            self.statusBar().showMessage(f"Error de conexión: {exc}")
            if not silent_if_unconfigured:
                QMessageBox.warning(self, "Error de conexión", str(exc))
            return False

    def open_config_dialog(self) -> None:
        dlg = ConfigDialog(self.config_manager, parent=self)
        if dlg.exec():
            self.refresh_all(silent_if_unconfigured=False)

    def _on_publish_web(self) -> None:
        web_url = self.config_manager.settings.web_url
        secret = self.config_manager.get_revalidate_secret()
        res = trigger_web_revalidation(web_url, secret)
        if res.ok:
            self.statusBar().showMessage(res.message, 8000)
            QMessageBox.information(self, "Web actualizada", res.message)
        else:
            self.statusBar().showMessage("No se pudo actualizar la web.", 8000)
            QMessageBox.warning(self, "No se pudo actualizar la web", res.message)
