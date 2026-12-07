"""Application entry point."""

import pandas as pd
import logging
import sys

from Data import update_data

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from pages.dashboard import DashboardPage
from pathlib import Path
import os

log_dir = r'c:\Users\P01912\OneDrive - Uniper SE\Projects\GTPyApp\logs.log'
logging.basicConfig(filename=log_dir, level=logging.INFO, format = '%(asctime)s %(levelname)s %(message)s')

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("GT App")
    # logging.info('Updating data')
    # update_data()
    logging.info('Done Updating data')
    data = pd.read_csv('Data/PIData.csv', index_col='Date', parse_dates=['Date'])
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

    sidebar = QWidget()
    sidebar.setObjectName("navigationSidebar")
    sidebar.setFixedWidth(160)
    sidebar.setStyleSheet(
        "#navigationSidebar { background-color: #1A5EAA; }"
    )
    content_layout.addWidget(DashboardPage(data), 1)
    content_layout.addWidget(sidebar)
    layout.addLayout(content_layout, 1)

    window.setCentralWidget(central_widget)
    window.show()
    logging.info('Function done')
    return app.exec()


if __name__ == "__main__":
    logging.info('Application Started')
    raise SystemExit(main())