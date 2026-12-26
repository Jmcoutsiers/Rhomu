"""Diálogo de Configuración y Credenciales (Windows Credential Manager vía keyring)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from app.config import AppSettings, ConfigManager, DEFAULT_ENV_LOCAL_PATH
from app.db import DatabaseClient, FriendlyDatabaseError
from app.images.storage import SupabaseStorageBackend


class ConfigDialog(QDialog):
    def __init__(self, config_manager: ConfigManager, parent=None) -> None:
        super().__init__(parent)
        self.config_manager = config_manager
        self.setWindowTitle("Configuración — Rhomu Admin")
        self.setMinimumWidth(760)
        self._build_ui()
        self._load_values()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(12)

        hint = QLabel(
            "Las credenciales (URL de PostgreSQL y secreto de revalidación) se guardan cifradas en "
            "el Administrador de Credenciales de Windows (keyring). Nunca se escriben en texto plano."
        )
        hint.setWordWrap(True)
        hint.setObjectName("HintLabel")
        root.addWidget(hint)

        # Grupo 1: Base de datos y Web
        grp_db = QGroupBox("Conexión a Base de Datos (rol admin_app) y Sitio Web")
        form_db = QFormLayout(grp_db)
        form_db.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        form_db.setVerticalSpacing(10)
        form_db.setHorizontalSpacing(14)

        self.db_url_edit = QLineEdit()
        self.db_url_edit.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.db_url_edit.setPlaceholderText("postgresql://admin_app:PASSWORD@127.0.0.1:5433/rhomu_dev")
        form_db.addRow("URL PostgreSQL (admin_app):", self.db_url_edit)

        self.web_url_edit = QLineEdit()
        self.web_url_edit.setPlaceholderText("http://127.0.0.1:3000")
        form_db.addRow("URL del sitio web:", self.web_url_edit)

        self.revalidate_secret_edit = QLineEdit()
        self.revalidate_secret_edit.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.revalidate_secret_edit.setPlaceholderText("REVALIDATE_SECRET")
        form_db.addRow("Secreto de revalidación:", self.revalidate_secret_edit)

        row_actions = QHBoxLayout()
        self.btn_import_env = QPushButton("Importar desde .env.local (desarrollo)")
        self.btn_import_env.clicked.connect(self._on_import_env)
        self.btn_test_db = QPushButton("Probar conexión")
        self.btn_test_db.clicked.connect(self._on_test_connection)
        row_actions.addWidget(self.btn_import_env)
        row_actions.addWidget(self.btn_test_db)
        row_actions.addStretch()
        form_db.addRow("", row_actions)

        root.addWidget(grp_db)

        # Grupo 2: Imágenes y Respaldos
        grp_paths = QGroupBox("Imágenes (Local o Supabase Storage) y Respaldos")
        form_paths = QFormLayout(grp_paths)
        form_paths.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        form_paths.setVerticalSpacing(10)
        form_paths.setHorizontalSpacing(14)

        self.storage_mode_combo = QComboBox()
        self.storage_mode_combo.addItem("Local (public/images/products — pruebas en localhost:3000)", "local")
        self.storage_mode_combo.addItem("Supabase Storage (producción / Vercel)", "supabase")
        self.storage_mode_combo.currentIndexChanged.connect(self._update_storage_fields_state)
        form_paths.addRow("Destino de imágenes WebP:", self.storage_mode_combo)

        self.supabase_url_edit = QLineEdit()
        self.supabase_url_edit.setPlaceholderText("https://tu-proyecto.supabase.co")
        form_paths.addRow("Supabase URL:", self.supabase_url_edit)

        self.supabase_key_edit = QLineEdit()
        self.supabase_key_edit.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.supabase_key_edit.setPlaceholderText("Secret Key (sb_secret_...) o Service Role Key")
        form_paths.addRow("Supabase Secret Key:", self.supabase_key_edit)

        row_bucket = QHBoxLayout()
        self.supabase_bucket_edit = QLineEdit()
        self.supabase_bucket_edit.setPlaceholderText("products")
        self.btn_test_storage = QPushButton("Probar Supabase Storage")
        self.btn_test_storage.clicked.connect(self._on_test_storage)
        row_bucket.addWidget(self.supabase_bucket_edit, 1)
        row_bucket.addWidget(self.btn_test_storage)
        form_paths.addRow("Bucket Storage:", row_bucket)

        self.drive_folder_edit = QLineEdit()
        self.drive_folder_edit.setPlaceholderText("Carpeta local sincronizada de Google Drive (ej: G:\\Mi unidad\\Rhomu\\Fotos)")
        btn_drive = QPushButton("Elegir...")
        btn_drive.clicked.connect(lambda: self._pick_dir(self.drive_folder_edit, "Seleccionar carpeta de Drive"))
        row_drive = QHBoxLayout()
        row_drive.addWidget(self.drive_folder_edit, 1)
        row_drive.addWidget(btn_drive)
        form_paths.addRow("Carpeta Drive (solo lectura):", row_drive)

        self.local_images_edit = QLineEdit()
        btn_img_dir = QPushButton("Elegir...")
        btn_img_dir.clicked.connect(lambda: self._pick_dir(self.local_images_edit, "Carpeta destino WebP local"))
        row_img = QHBoxLayout()
        row_img.addWidget(self.local_images_edit, 1)
        row_img.addWidget(btn_img_dir)
        form_paths.addRow("Carpeta WebP local:", row_img)

        self.backup_dir_edit = QLineEdit()
        btn_bak_dir = QPushButton("Elegir...")
        btn_bak_dir.clicked.connect(lambda: self._pick_dir(self.backup_dir_edit, "Carpeta de respaldos"))
        row_bak = QHBoxLayout()
        row_bak.addWidget(self.backup_dir_edit, 1)
        row_bak.addWidget(btn_bak_dir)
        form_paths.addRow("Carpeta de respaldos:", row_bak)

        root.addWidget(grp_paths)

        # Botonera inferior
        footer = QHBoxLayout()
        footer.addStretch()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Guardar configuración")
        btn_save.setObjectName("PrimaryBtn")
        btn_save.clicked.connect(self._on_save)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        root.addLayout(footer)

    def _load_values(self) -> None:
        s = self.config_manager.settings
        self.db_url_edit.setText(self.config_manager.get_database_url())
        self.revalidate_secret_edit.setText(self.config_manager.get_revalidate_secret())
        self.supabase_url_edit.setText(self.config_manager.get_supabase_url())
        self.supabase_key_edit.setText(self.config_manager.get_supabase_key())
        self.supabase_bucket_edit.setText(s.supabase_bucket or "products")
        self.web_url_edit.setText(s.web_url)
        self.drive_folder_edit.setText(s.drive_folder)
        self.local_images_edit.setText(s.local_images_dir)
        self.backup_dir_edit.setText(s.backup_dir)
        idx = self.storage_mode_combo.findData(s.storage_mode)
        if idx >= 0:
            self.storage_mode_combo.setCurrentIndex(idx)
        self._update_storage_fields_state()

    def _update_storage_fields_state(self) -> None:
        is_supabase = str(self.storage_mode_combo.currentData()) == "supabase"
        self.supabase_url_edit.setEnabled(is_supabase)
        self.supabase_key_edit.setEnabled(is_supabase)
        self.supabase_bucket_edit.setEnabled(is_supabase)
        self.btn_test_storage.setEnabled(is_supabase)

    def _on_test_storage(self) -> None:
        sb = SupabaseStorageBackend(
            self.supabase_url_edit.text().strip(),
            self.supabase_key_edit.text().strip(),
            bucket=self.supabase_bucket_edit.text().strip() or "products",
        )
        try:
            info = sb.test_bucket()
            is_public = bool(info.get("public", False))
            warn = (
                ""
                if is_public
                else "\n\nAtención: el bucket existe pero NO está marcado como público. "
                "Activalo como público en Supabase para que Next.js pueda mostrar las fotos."
            )
            QMessageBox.information(
                self,
                "Supabase Storage OK",
                f"Conexión exitosa con el bucket '{info.get('name', sb.bucket)}' "
                f"({'público' if is_public else 'privado'}).{warn}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Error en Supabase Storage", str(exc))

    def _pick_dir(self, target_edit: QLineEdit, title: str) -> None:
        start_dir = target_edit.text().strip() or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(self, title, start_dir)
        if chosen:
            target_edit.setText(chosen)

    def _on_import_env(self) -> None:
        env_path = DEFAULT_ENV_LOCAL_PATH
        if not env_path.exists():
            picked, _ = QFileDialog.getOpenFileName(
                self,
                "Seleccionar archivo .env.local",
                str(Path.home()),
                "Archivos env (*.local *.env *);;Todos (*.*)",
            )
            if not picked:
                return
            env_path = Path(picked)

        try:
            imported = self.config_manager.import_from_env_local(env_path)
            self._load_values()
            details = [k for k, ok in imported.items() if ok]
            QMessageBox.information(
                self,
                "Importación exitosa",
                "Se importaron y guardaron en Windows Credential Manager: " + (", ".join(details) or "ningún campo"),
            )
        except Exception as exc:
            QMessageBox.warning(self, "No se pudo importar", str(exc))

    def _on_test_connection(self) -> None:
        url = self.db_url_edit.text().strip()
        if not url:
            QMessageBox.warning(self, "Falta URL", "Ingresá la URL de PostgreSQL antes de probar.")
            return
        try:
            info = DatabaseClient(url).test_connection()
            user = info.get("usuario", "?")
            warn = ""
            if user != "admin_app":
                warn = "\n\nAtención: se recomienda conectar con el rol 'admin_app' (no superusuario)."
            QMessageBox.information(
                self,
                "Conexión exitosa",
                f"Conectado correctamente a '{info.get('db')}' como rol '{user}'.{warn}",
            )
        except FriendlyDatabaseError as exc:
            QMessageBox.critical(self, "Error de conexión", str(exc))

    def _on_save(self) -> None:
        db_url = self.db_url_edit.text().strip()
        if not db_url:
            QMessageBox.warning(self, "Dato requerido", "Ingresá la URL de PostgreSQL (rol admin_app).")
            return

        storage_mode = str(self.storage_mode_combo.currentData())
        sb_url = self.supabase_url_edit.text().strip().rstrip("/")
        sb_key = self.supabase_key_edit.text().strip()
        sb_bucket = self.supabase_bucket_edit.text().strip() or "products"

        if storage_mode == "supabase" and (not sb_url or not sb_key):
            QMessageBox.warning(
                self,
                "Faltan datos de Supabase Storage",
                "En modo Supabase Storage debés completar Supabase URL y Supabase Secret Key.",
            )
            return

        self.config_manager.set_database_url(db_url)
        self.config_manager.set_revalidate_secret(self.revalidate_secret_edit.text().strip())
        if sb_url or storage_mode == "supabase":
            self.config_manager.set_supabase_url(sb_url)
        if sb_key or storage_mode == "supabase":
            self.config_manager.set_supabase_key(sb_key)

        new_settings = AppSettings(
            web_url=self.web_url_edit.text().strip().rstrip("/") or "http://127.0.0.1:3000",
            drive_folder=self.drive_folder_edit.text().strip(),
            storage_mode=storage_mode,
            local_images_dir=self.local_images_edit.text().strip() or self.config_manager.settings.local_images_dir,
            backup_dir=self.backup_dir_edit.text().strip() or self.config_manager.settings.backup_dir,
            supabase_bucket=sb_bucket,
        )
        self.config_manager.save_settings(new_settings)
        self.accept()
