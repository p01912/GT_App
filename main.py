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
    QLineEdit,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from pages.dashboard import DashboardPage
from pages.temperature_playback import TemperaturePlaybackPage
from pages.comparison import ComparisonPage
from pages.load_region import create_load_selector
from visuals.radar_chart import RadarChart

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
QWidget#navigationSidebar QLabel#radialAxisMaximumLabel,
QWidget#navigationSidebar QLabel#sidebarLabel {
    color: #EAF2FC;
    font-weight: 700;
    padding: 8px 8px 0;
}
QWidget#navigationSidebar QComboBox#loadRegionSelector {
    font-weight: 700;
}
QWidget#latestDataPanel {
    background-color: #003DA5;
    border: 1px solid #BDD2ED;
    border-radius: 8px;
}
QWidget#latestDataPanel QLabel {
    background-color: transparent;
    color: #EAF2FC;
}
QWidget#latestDataPanel QLabel#latestDataTitle {
    font-size: 9pt;
    font-weight: 600;
}
QWidget#latestDataPanel QLabel#latestDataTime {
    color: white;
    font-size: 12pt;
    font-weight: 700;
}
QWidget#navigationSidebar QLineEdit#radialAxisMaximum {
    background-color: #EAF2FC;
    border: 1px solid #BDD2ED;
    color: #003DA5;
    font-weight: 700;
}
QWidget#navigationSidebar QLineEdit#radialAxisMaximum:focus {
    border: 2px solid #BDD2ED;
}
QWidget#navigationSidebar QLineEdit#radialAxisMaximum[invalid="true"] {
    background-color: #FFF7F6;
    border-color: #E5B8B3;
    color: #A33B32;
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
QComboBox, QDateEdit, QDateTimeEdit {
    background-color: #EAF2FC;
    border: 1px solid #BDD2ED;
    border-radius: 6px;
    color: #003DA5;
    min-height: 22px;
    padding: 5px 8px;
    selection-background-color: #003DA5;
    selection-color: white;
}
QSpinBox, QLineEdit {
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
QComboBox:hover, QDateEdit:hover, QDateTimeEdit:hover {
    background-color: #DCEAFF;
    border-color: #1A5EAA;
}
QComboBox::drop-down, QDateEdit::drop-down, QDateTimeEdit::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border-left: 1px solid #BDD2ED;
    border-top-right-radius: 6px;
    border-bottom-right-radius: 6px;
    background-color: #DCEAFF;
}
QComboBox::drop-down:hover, QDateEdit::drop-down:hover,
QDateTimeEdit::drop-down:hover {
    background-color: #CFE2FA;
}
QComboBox::down-arrow, QDateEdit::down-arrow, QDateTimeEdit::down-arrow {
    image: url("__DROPDOWN_ARROW_IMAGE__");
    width: 12px;
    height: 8px;
}
QComboBox:disabled, QDateEdit:disabled, QDateTimeEdit:disabled,
QSpinBox:disabled, QLineEdit:disabled {
    background-color: #EEF1F5;
    color: #8997A8;
}
QComboBox QAbstractItemView {
    background-color: #F7FBFF;
    border: 1px solid #BDD2ED;
    selection-background-color: #003DA5;
    selection-color: white;
}
QCalendarWidget {
    background-color: #F7FBFF;
    color: #23364B;
}
QCalendarWidget QWidget#qt_calendar_navigationbar {
    background-color: #003DA5;
}
QCalendarWidget QToolButton {
    background-color: transparent;
    border: none;
    border-radius: 4px;
    color: white;
    padding: 4px;
}
QCalendarWidget QToolButton:hover {
    background-color: #1A5EAA;
}
QCalendarWidget QSpinBox {
    background-color: #1A5EAA;
    border: 1px solid #1A5EAA;
    color: white;
}
QCalendarWidget QAbstractItemView:enabled {
    background-color: #F7FBFF;
    alternate-background-color: #EAF2FC;
    color: #23364B;
    selection-background-color: #003DA5;
    selection-color: white;
}
QCalendarWidget QAbstractItemView:disabled {
    color: #8EA9C9;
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


def _application_stylesheet():
    arrow_path = app_resource_path(
        Path("assets") / "dropdown_arrow.png"
    )
    if not arrow_path.is_file():
        raise FileNotFoundError(f"Unable to load image asset: {arrow_path}")
    return APP_STYLESHEET.replace(
        "__DROPDOWN_ARROW_IMAGE__",
        arrow_path.as_posix(),
    )


def latest_reading_text(data):
    """Return the most recent data timestamp formatted for the sidebar."""
    timestamps = pd.to_datetime(data.index, errors="coerce").dropna()
    if timestamps.empty:
        return "No data available"
    return timestamps.max().strftime("%d/%m/%Y %H:%M")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("GT App")
    app.setStyleSheet(_application_stylesheet())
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
    content_layout = QHBoxLayout(central_widget)
    content_layout.setContentsMargins(0, 0, 0, 0)
    content_layout.setSpacing(0)

    main_column = QWidget()
    main_layout = QVBoxLayout(main_column)
    main_layout.setContentsMargins(0, 0, 0, 0)
    main_layout.setSpacing(0)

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
    main_layout.addWidget(header)

    page_stack = QStackedWidget()
    pages = (
        DashboardPage(data),
        TemperaturePlaybackPage(data),
        ComparisonPage(data),
    )
    for page in pages:
        page_stack.addWidget(page)
    main_layout.addWidget(page_stack, 1)
    radar_charts = [
        chart
        for page in pages
        for chart in page.findChildren(RadarChart)
    ]

    sidebar = QWidget()
    sidebar.setObjectName("navigationSidebar")
    sidebar.setFixedWidth(190)
    sidebar_layout = QVBoxLayout(sidebar)
    sidebar_layout.setContentsMargins(8, 0, 8, 12)
    sidebar_layout.setSpacing(6)

    uniper_logo = QLabel()
    uniper_logo.setFixedHeight(88)
    uniper_logo.setPixmap(
        _load_asset_pixmap(Path("assets") / "uniper_logo.png")
    )
    uniper_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
    sidebar_layout.addWidget(uniper_logo)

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

    radial_maximum_label = QLabel("Radar axis maximum")
    radial_maximum_label.setObjectName("radialAxisMaximumLabel")
    sidebar_layout.addWidget(radial_maximum_label)
    radial_maximum_input = QLineEdit(
        str(RadarChart.DEFAULT_RADIAL_MAX)
    )
    radial_maximum_input.setObjectName("radialAxisMaximum")
    radial_maximum_input.setMaxLength(10)
    radial_maximum_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
    radial_maximum_input.setToolTip(
        "Enter a positive whole number and press Enter to set the maximum "
        "radial-axis value for all charts."
    )
    sidebar_layout.addWidget(radial_maximum_input)

    def show_radial_input_error(message):
        radial_maximum_input.setProperty("invalid", True)
        radial_maximum_input.style().unpolish(radial_maximum_input)
        radial_maximum_input.style().polish(radial_maximum_input)
        radial_maximum_input.update()
        radial_maximum_input.setToolTip(message)

    def apply_radial_maximum():
        text = radial_maximum_input.text().strip()
        if not text.isdecimal():
            show_radial_input_error(
                "Enter a positive whole number for the radial-axis maximum."
            )
            return

        maximum = int(text)
        if not 1 <= maximum <= RadarChart.MAX_RADIAL_MAX:
            show_radial_input_error(
                f"Enter a whole number between 1 and "
                f"{RadarChart.MAX_RADIAL_MAX}."
            )
            return

        radial_maximum_input.setProperty("invalid", False)
        radial_maximum_input.style().unpolish(radial_maximum_input)
        radial_maximum_input.style().polish(radial_maximum_input)
        radial_maximum_input.update()
        radial_maximum_input.setText(str(maximum))
        radial_maximum_input.setToolTip(
            "Enter a positive whole number and press Enter to set the maximum "
            "radial-axis value for all charts."
        )
        for chart in radar_charts:
            chart.set_radial_maximum(maximum)

    radial_maximum_input.editingFinished.connect(apply_radial_maximum)

    load_region_label = QLabel("Load region")
    load_region_label.setObjectName("sidebarLabel")
    sidebar_layout.addWidget(load_region_label)
    load_region_selector = create_load_selector()
    load_region_selector.setObjectName("loadRegionSelector")
    sidebar_layout.addWidget(load_region_selector)

    def apply_load_region():
        bounds = load_region_selector.currentData()
        for page in pages:
            page.set_load_region(bounds)

    load_region_selector.currentIndexChanged.connect(apply_load_region)
    sidebar_layout.addStretch()

    latest_data_panel = QWidget()
    latest_data_panel.setObjectName("latestDataPanel")
    latest_data_layout = QVBoxLayout(latest_data_panel)
    latest_data_layout.setContentsMargins(10, 8, 10, 8)
    latest_data_layout.setSpacing(2)
    latest_data_title = QLabel("Latest data")
    latest_data_title.setObjectName("latestDataTitle")
    latest_data_layout.addWidget(latest_data_title)
    latest_data_time = QLabel(latest_reading_text(data))
    latest_data_time.setObjectName("latestDataTime")
    latest_data_time.setWordWrap(True)
    latest_data_layout.addWidget(latest_data_time)
    sidebar_layout.addWidget(latest_data_panel)

    content_layout.addWidget(main_column, 1)
    content_layout.addWidget(sidebar)

    window.setCentralWidget(central_widget)
    window.show()
    logging.info('Function done')
    return app.exec()


if __name__ == "__main__":
    logging.info('Application Started')
    raise SystemExit(main())