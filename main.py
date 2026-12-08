"""Application entry point."""

import pandas as pd
import logging
import sys
from pathlib import Path

from Data import update_data

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from pages.dashboard import DashboardPage
from pages.temperature_playback import TemperaturePlaybackPage
from pages.comparison import ComparisonPage

APP_STYLESHEET = """
QWidget {
    color: #23364B;
    font-family: "Segoe UI";
    font-size: 10pt;
}
QWidget#centralWidget {
    background-color: #EFF9FF;
}
QLabel#appBanner {
    background-color: #005FB8;
    border-top-left-radius: 22px;
    border-bottom-left-radius: 22px;
    color: white;
    font-size: 19pt;
    font-weight: 700;
    padding: 10px;
}
QWidget#appHeader, QLabel#codeLogo {
    background-color: #EFF9FF;
}
QWidget#appLogoPanel {
    background-color: #267AC7;
}
QWidget#navigationSidebar {
    background-color: #267AC7;
    border-bottom-left-radius: 34px;
}
QWidget#navigationSidebar QPushButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    border-radius: 8px;
    color: #EAF2FC;
    font-weight: 600;
    min-height: 24px;
    padding: 10px 12px;
    text-align: left;
}
QWidget#navigationSidebar QPushButton:hover {
    background-color: #003DA5;
    color: white;
}
QWidget#navigationSidebar QPushButton:checked {
    background-color: #003DA5;
    border-left: 3px solid #BDD2ED;
    color: white;
}
QPushButton {
    background-color: #003DA5;
    border: 1px solid #003DA5;
    border-radius: 7px;
    color: white;
    font-weight: 600;
    min-height: 20px;
    padding: 7px 13px;
}
QPushButton:hover {
    background-color: #1A5EAA;
    border-color: #1A5EAA;
}
QPushButton:pressed {
    background-color: #003DA5;
    border-color: #003DA5;
}
QPushButton:disabled {
    background-color: #E5EAF0;
    border-color: #E5EAF0;
    color: #8997A8;
}
QPushButton:focus {
    border: 1px solid #1A5EAA;
}
QPushButton[variant="secondary"] {
    background-color: white;
    border: 1px solid #C7D5E4;
    color: #003DA5;
}
QPushButton[variant="secondary"]:hover {
    background-color: #EAF2FC;
    border-color: #BDD2ED;
}
QPushButton[variant="secondary"]:pressed {
    background-color: #DCEAF6;
}
QPushButton[variant="secondary"]:checked {
    background-color: #003DA5;
    border-color: #003DA5;
    color: white;
}
QPushButton[variant="danger"] {
    background-color: #FFF7F6;
    border-color: #E5B8B3;
    color: #A33B32;
}
QPushButton[variant="danger"]:hover {
    background-color: #FCE8E5;
    border-color: #D98F87;
}
QPushButton#stepButton {
    max-width: 34px;
    min-width: 34px;
    padding: 4px;
}
QComboBox, QDateEdit, QDateTimeEdit, QSpinBox, QLineEdit {
    background-color: white;
    border: 1px solid #C9D5E2;
    border-radius: 6px;
    color: #23364B;
    min-height: 22px;
    padding: 5px 8px;
    selection-background-color: #003DA5;
}
QComboBox:focus, QDateEdit:focus, QDateTimeEdit:focus,
QSpinBox:focus, QLineEdit:focus {
    border: 1px solid #1A5EAA;
}
QComboBox:disabled, QDateEdit:disabled, QDateTimeEdit:disabled,
QSpinBox:disabled, QLineEdit:disabled {
    background-color: #EEF1F5;
    color: #8997A8;
}
QComboBox QAbstractItemView {
    background-color: white;
    border: 1px solid #C9D5E2;
    selection-background-color: #EAF2FC;
    selection-color: #003DA5;
}
QListWidget {
    background-color: white;
    border: 1px solid #D8E2ED;
    border-radius: 8px;
    outline: none;
    padding: 4px;
}
QListWidget::item {
    border-radius: 5px;
    padding: 7px 8px;
}
QListWidget::item:selected {
    background-color: #EAF2FC;
    color: #003DA5;
}
QWidget#playbackControlsCard, QWidget#comparisonControlsCard,
QWidget#comparisonSeriesPanel {
    background-color: white;
    border: 1px solid #DCE4ED;
    border-radius: 12px;
}
QLabel#sectionTitle {
    color: #003DA5;
    font-size: 11pt;
    font-weight: 700;
}
QLabel#statusLabel {
    color: #52677D;
    padding: 3px 4px;
}
QToolTip {
    background-color: #003DA5;
    border: 1px solid #003DA5;
    color: white;
    padding: 5px 7px;
}
"""


def application_directory():
    """Return the directory containing the app or the source entry point."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


logging.basicConfig(
    filename=str(application_directory() / "logs.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


def app_resource_path(relative_path):
    """Resolve a file in the source tree or PyInstaller bundle."""
    base_path = Path(
        getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    )
    return base_path / relative_path


def _load_asset_pixmap(relative_path):
    asset_path = app_resource_path(relative_path)
    pixmap = QPixmap(str(asset_path))
    if pixmap.isNull():
        raise FileNotFoundError(f"Unable to load image asset: {asset_path}")
    return pixmap


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("GT App")
    app.setStyleSheet(APP_STYLESHEET)
    # logging.info('Updating data')
    # update_data()
    logging.info('Done Updating data')
    data = pd.read_csv(
        app_resource_path(Path("Data") / "PIData.csv"),
        index_col="Date",
        parse_dates=["Date"],
    )
    logging.info('Data has been red')
    window = QMainWindow()
    window.setWindowTitle("Gas Turbine Dashboard")
    window.resize(1000, 700)

    central_widget = QWidget()
    central_widget.setObjectName("centralWidget")
    layout = QVBoxLayout(central_widget)
    layout.setContentsMargins(0, 0, 0, 0)

    header = QWidget()
    header.setObjectName("appHeader")
    header.setFixedHeight(88)
    header_layout = QHBoxLayout(header)
    header_layout.setContentsMargins(0, 0, 0, 0)
    header_layout.setSpacing(0)

    code_logo = QLabel()
    code_logo.setObjectName("codeLogo")
    code_logo.setFixedSize(145, 88)
    code_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
    code_logo.setPixmap(_load_asset_pixmap(Path("assets") / "code_logo.png"))
    header_layout.addWidget(code_logo)
    header_layout.addSpacing(12)

    banner = QLabel("Gas Turbine Overview")
    banner.setObjectName("appBanner")
    banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
    banner.setFixedHeight(88)
    header_layout.addWidget(banner, 1)

    logo_panel = QWidget()
    logo_panel.setObjectName("appLogoPanel")
    logo_panel.setFixedWidth(190)
    logo_layout = QHBoxLayout(logo_panel)
    logo_layout.setContentsMargins(0, 0, 0, 0)
    logo_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
    uniper_logo = QLabel()
    uniper_logo.setPixmap(
        _load_asset_pixmap(Path("assets") / "uniper_logo.png")
    )
    uniper_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
    logo_layout.addWidget(uniper_logo)
    header_layout.addWidget(logo_panel)
    layout.addWidget(header)

    content_layout = QHBoxLayout()
    content_layout.setContentsMargins(0, 0, 0, 0)
    content_layout.setSpacing(0)

    page_stack = QStackedWidget()
    page_stack.addWidget(DashboardPage(data))
    page_stack.addWidget(TemperaturePlaybackPage(data))
    page_stack.addWidget(ComparisonPage(data))

    sidebar = QWidget()
    sidebar.setObjectName("navigationSidebar")
    sidebar.setFixedWidth(190)
    sidebar_layout = QVBoxLayout(sidebar)
    sidebar_layout.setContentsMargins(8, 0, 8, 12)
    sidebar_layout.setSpacing(6)
    navigation_group = QButtonGroup(sidebar)
    navigation_group.setExclusive(True)
    for page_index, label in enumerate(("Dashboard", "Temperature Playback", "Comparison")):
        button = QPushButton(label)
        button.setCheckable(True)
        button.setChecked(page_index == 0)
        navigation_group.addButton(button, page_index)
        button.clicked.connect(
            lambda checked=False, index=page_index: page_stack.setCurrentIndex(
                index
            )
        )
        sidebar_layout.addWidget(button)
    sidebar_layout.addStretch()

    content_layout.addWidget(page_stack, 1)
    content_layout.addWidget(sidebar)
    layout.addLayout(content_layout, 1)

    window.setCentralWidget(central_widget)
    window.show()
    logging.info('Function done')
    return app.exec()


if __name__ == "__main__":
    logging.info('Application Started')
    raise SystemExit(main())