"""Punto de entrada de la aplicación de escritorio Rhomu Admin Tool."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.config import ConfigManager
from app.ui.config_dialog import ConfigDialog
from app.ui.main_window import MainWindow
from app.ui.theme import apply_app_theme


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Rhomu Admin")
    apply_app_theme(app)

    config_manager = ConfigManager()

    # Asistente inicial si todavía no hay URL configurada en Windows Credential Manager
    if not config_manager.get_database_url():
        dlg = ConfigDialog(config_manager)
        dlg.exec()

    window = MainWindow(config_manager, auto_load=True)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
