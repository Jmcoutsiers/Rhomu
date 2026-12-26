"""
Tema visual claro y de alto contraste para Rhomu Admin Tool.
Fuerza estilo Fusion + QPalette claro completo para evitar conflictos con Windows 11 Dark Mode
(texto blanco invisible en tablas, etiquetas o popups).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


def build_light_palette() -> QPalette:
    pal = QPalette()

    bg_window = QColor("#FAF9F6")
    bg_base = QColor("#FFFFFF")
    bg_alt = QColor("#F7F5F0")
    bg_button = QColor("#F3F1EC")
    text_main = QColor("#1A1A1A")
    text_muted = QColor("#57534E")
    text_disabled = QColor("#9CA3AF")
    highlight_bg = QColor("#E5E0D5")
    highlight_text = QColor("#141414")
    border_mid = QColor("#D6D2C9")

    pal.setColor(QPalette.ColorRole.Window, bg_window)
    pal.setColor(QPalette.ColorRole.WindowText, text_main)
    pal.setColor(QPalette.ColorRole.Base, bg_base)
    pal.setColor(QPalette.ColorRole.AlternateBase, bg_alt)
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor("#181818"))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor("#FAF9F6"))
    pal.setColor(QPalette.ColorRole.Text, text_main)
    pal.setColor(QPalette.ColorRole.PlaceholderText, text_muted)
    pal.setColor(QPalette.ColorRole.Button, bg_button)
    pal.setColor(QPalette.ColorRole.ButtonText, text_main)
    pal.setColor(QPalette.ColorRole.BrightText, QColor("#FFFFFF"))
    pal.setColor(QPalette.ColorRole.Link, QColor("#166534"))
    pal.setColor(QPalette.ColorRole.Highlight, highlight_bg)
    pal.setColor(QPalette.ColorRole.HighlightedText, highlight_text)
    pal.setColor(QPalette.ColorRole.Mid, border_mid)
    pal.setColor(QPalette.ColorRole.Dark, QColor("#A8A29E"))
    pal.setColor(QPalette.ColorRole.Light, QColor("#FFFFFF"))

    # Estados deshabilitados
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, text_disabled)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, text_disabled)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, text_disabled)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Base, QColor("#F5F4F0"))

    return pal


def apply_app_theme(app: QApplication) -> None:
    """Aplica estilo Fusion, esquema claro Qt 6, QPalette completa y QSS."""
    app.setStyle("Fusion")
    hints = app.styleHints()
    if hasattr(hints, "setColorScheme") and hasattr(Qt, "ColorScheme"):
        try:
            hints.setColorScheme(Qt.ColorScheme.Light)
        except Exception:
            pass
    app.setPalette(build_light_palette())
    app.setStyleSheet(APP_STYLESHEET)


APP_STYLESHEET = """
* {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
}

QMainWindow, QDialog, QMessageBox {
    background-color: #FAF9F6;
    color: #1A1A1A;
}

QWidget {
    color: #1A1A1A;
}

QLabel {
    color: #1A1A1A;
    background-color: transparent;
}

QMessageBox {
    background-color: #FAF9F6;
    min-width: 380px;
}

QMessageBox QLabel {
    color: #1A1A1A;
    font-size: 13px;
    padding: 4px 2px;
}

QMessageBox QPushButton {
    min-width: 90px;
    padding: 7px 16px;
}

QWidget#TopBar {
    background-color: #181818;
    color: #FAF9F6;
    border-bottom: 1px solid #2C2C2C;
}

QLabel#BrandTitle {
    color: #FAF9F6;
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 1px;
}

QLabel#ConnBadgeLocal {
    background-color: #243B2E;
    color: #A7F3D0;
    border: 1px solid #2F6F4E;
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
}

QLabel#ConnBadgeRemote {
    background-color: #3D2814;
    color: #FDE68A;
    border: 1px solid #B45309;
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
}

QLabel#ConnBadgeWarn {
    background-color: #451A1A;
    color: #FECACA;
    border: 1px solid #B91C1C;
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
}

QTabWidget::pane {
    border: 1px solid #E2DFD8;
    background-color: #FFFFFF;
    border-radius: 6px;
    top: -1px;
}

QTabBar::tab {
    background-color: #EFECE6;
    color: #44403C;
    padding: 9px 18px;
    margin-right: 4px;
    border: 1px solid #E2DFD8;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #141414;
    border-bottom: 2px solid #141414;
}

QTabBar::tab:hover:!selected {
    background-color: #E7E3DA;
}

QGroupBox {
    background-color: #FFFFFF;
    color: #1A1A1A;
    border: 1px solid #E5E2DC;
    border-radius: 8px;
    margin-top: 12px;
    padding: 14px 12px 12px 12px;
    font-weight: 600;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #1A1A1A;
}

QSplitter::handle {
    background-color: #E5E2DC;
    border-radius: 1px;
}

QSplitter::handle:horizontal {
    width: 4px;
    margin: 4px 3px;
}

QSplitter::handle:vertical {
    height: 4px;
    margin: 3px 4px;
}

QSplitter::handle:hover {
    background-color: #A8A29E;
}

QPushButton {
    background-color: #F3F1EC;
    color: #1A1A1A;
    border: 1px solid #D6D2C9;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #E8E4DC;
}

QPushButton:pressed {
    background-color: #DDD8CE;
}

QPushButton:disabled {
    color: #9CA3AF;
    background-color: #F5F5F4;
    border-color: #E7E5E4;
}

QPushButton#PrimaryBtn {
    background-color: #181818;
    color: #FFFFFF;
    border: 1px solid #181818;
}

QPushButton#PrimaryBtn:hover {
    background-color: #333333;
}

QPushButton#PublishWebBtn {
    background-color: #166534;
    color: #FFFFFF;
    border: 1px solid #15803D;
    padding: 7px 16px;
}

QPushButton#PublishWebBtn:hover {
    background-color: #15803D;
}

QPushButton#DangerBtn {
    background-color: #FEF2F2;
    color: #B91C1C;
    border: 1px solid #FCA5A5;
}

QPushButton#DangerBtn:hover {
    background-color: #FEE2E2;
}

QPushButton#TopSecondaryBtn {
    background-color: #2A2A2A;
    color: #FAF9F6;
    border: 1px solid #444444;
}

QPushButton#TopSecondaryBtn:hover {
    background-color: #3B3B3B;
}

QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #FFFFFF;
    color: #1A1A1A;
    border: 1px solid #D6D2C9;
    border-radius: 5px;
    padding: 6px 8px;
    selection-background-color: #181818;
    selection-color: #FFFFFF;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1px solid #181818;
}

QLineEdit:read-only {
    background-color: #F5F4F0;
    color: #57534E;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #1A1A1A;
    border: 1px solid #D6D2C9;
    selection-background-color: #E7E3D8;
    selection-color: #141414;
    outline: 0;
    padding: 2px;
}

QCheckBox {
    color: #1A1A1A;
    spacing: 7px;
}

QTableWidget, QListWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F9F8F5;
    color: #1A1A1A;
    border: 1px solid #E2DFD8;
    border-radius: 6px;
    gridline-color: #ECE9E2;
    selection-background-color: #E7E2D6;
    selection-color: #141414;
    outline: 0;
}

QTableWidget::item {
    color: #1A1A1A;
    padding: 4px 8px;
    border: none;
}

QTableWidget::item:selected {
    background-color: #E5DFD2;
    color: #141414;
}

QListWidget::item {
    color: #1A1A1A;
    padding: 6px 8px;
    border-bottom: 1px solid #F0EDE6;
}

QListWidget::item:selected {
    background-color: #E5DFD2;
    color: #141414;
}

QHeaderView {
    background-color: #F3F1EC;
}

QHeaderView::section {
    background-color: #F3F1EC;
    color: #292524;
    padding: 8px 10px;
    border: none;
    border-bottom: 1px solid #DCD8CE;
    border-right: 1px solid #E7E4DC;
    font-weight: 600;
    text-align: left;
}

QTableCornerButton::section {
    background-color: #F3F1EC;
    border: none;
    border-bottom: 1px solid #DCD8CE;
    border-right: 1px solid #E7E4DC;
}

QStatusBar {
    background-color: #F3F1EC;
    color: #44403C;
    border-top: 1px solid #E2DFD8;
}

QScrollBar:vertical {
    background: #F5F4F0;
    width: 10px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #C7C2B8;
    min-height: 28px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #A8A29E;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    background: #F5F4F0;
    height: 10px;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background: #C7C2B8;
    min-width: 28px;
    border-radius: 5px;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}

QLabel#InfoBanner {
    background-color: #FEF3C7;
    color: #78350F;
    border: 1px solid #F59E0B;
    border-radius: 6px;
    padding: 8px 12px;
}

QLabel#SuccessBanner {
    background-color: #ECFDF5;
    color: #065F46;
    border: 1px solid #34D399;
    border-radius: 6px;
    padding: 8px 12px;
}

QLabel#HintLabel {
    color: #57534E;
    font-size: 12px;
}
"""
