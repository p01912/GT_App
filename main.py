"""Application entry point."""

import pandas as pd
import logging
import sys
from pathlib import Path

from Data import update_data

from PySide6.QtCore import Qt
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
    background-color: #F2F8FD;
}
QLabel#appBanner {
    background-color: #003DA5;
    border-bottom: 3px solid #1A5EAA;
    color: white;
    font-size: 19pt;
    font-weight: 700;
    padding: 8px;
}
QWidget#navigationSidebar {
    background-color: #1A5EAA;
    border-left: 1px solid #D8E2ED;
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

    banner = QLabel("Gas Turbine Overview")
    banner.setObjectName("appBanner")
    banner.setAlignment(Qt.AlignCenter)
    banner.setFixedHeight(56)
    layout.addWidget(banner)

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
    sidebar_layout.setContentsMargins(8, 12, 8, 12)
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