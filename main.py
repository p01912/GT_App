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
    central_widget.setStyleSheet(
        "#centralWidget { background-color: #F2F8FD; }"
    )
    layout = QVBoxLayout(central_widget)
    layout.setContentsMargins(0, 0, 0, 0)

    banner = QLabel("Gas Turbine Overview")
    banner.setAlignment(Qt.AlignCenter)
    banner.setFixedHeight(56)
    banner.setStyleSheet(
        "background-color: #003DA5; color: white; "
        "font-size: 20px; font-weight: bold; padding: 8px;"
    )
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
    sidebar.setStyleSheet(
        "#navigationSidebar { background-color: #1A5EAA; }"
        "#navigationSidebar QPushButton {"
        " color: white; background-color: transparent; border: 0;"
        " padding: 12px 8px; text-align: left; font-weight: bold;"
        "}"
        "#navigationSidebar QPushButton:hover,"
        "#navigationSidebar QPushButton:checked {"
        " background-color: #003DA5;"
        "}"
    )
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