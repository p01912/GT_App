"""Page for comparing unit temperature channels on a radar chart."""

import re

import pandas as pd

from PySide6.QtCore import QDate, QDateTime, Qt, QTime
from PySide6.QtWidgets import (
    QComboBox,
    QDateTimeEdit,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from visuals.radar_chart import RadarChart
from pages.calendar_style import use_normal_weekend_color


class ComparisonPage(QWidget):
    """Overlay named unit readings on a single radar chart."""

    UNIT_PREFIXES = {
        "Unit 6": "U6_",
        "Unit 7": "U7_",
        "Unit 8": "U8_",
        "Enfield": "ENF_",
    }
    MAX_SERIES = 8

    def __init__(self, data):
        super().__init__()
        self.setObjectName("comparisonPage")
        self.setStyleSheet("#comparisonPage { background-color: #F2F8FD; }")
        self.data = data
        self.timestamps = pd.DatetimeIndex(pd.to_datetime(data.index, utc=True))
        self.series = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        controls = QWidget()
        controls.setObjectName("comparisonControlsCard")
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(14, 12, 14, 12)
        controls_layout.setSpacing(10)

        row = QHBoxLayout()
        row.addWidget(QLabel("Graph name"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Graph 1")
        row.addWidget(self.name_input, 2)

        row.addWidget(QLabel("Unit"))
        self.unit_selector = QComboBox()
        self.unit_selector.addItems(self.UNIT_PREFIXES)
        row.addWidget(self.unit_selector)

        row.addWidget(QLabel("Mode"))
        self.mode_selector = QComboBox()
        self.mode_selector.addItems(("Exact time", "Average range"))
        row.addWidget(self.mode_selector)

        self.add_button = QPushButton("Add graph")
        self.add_button.clicked.connect(self.add_series)
        row.addWidget(self.add_button)
        controls_layout.addLayout(row)

        time_row = QHBoxLayout()
        time_row.addWidget(QLabel("Time"))
        self.timestamp_input = self._create_time_input()
        time_row.addWidget(self.timestamp_input)

        time_row.addWidget(QLabel("Start"))
        self.start_time_input = self._create_time_input()
        time_row.addWidget(self.start_time_input)

        time_row.addWidget(QLabel("End"))
        self.end_time_input = self._create_time_input()
        time_row.addWidget(self.end_time_input)

        time_row.addStretch()
        controls_layout.addLayout(time_row)
        layout.addWidget(controls)

        content = QHBoxLayout()
        content.setSpacing(12)
        self.chart = RadarChart("Comparison")
        content.addWidget(self.chart, 5)

        series_panel = QWidget()
        series_panel.setObjectName("comparisonSeriesPanel")
        series_layout = QVBoxLayout(series_panel)
        series_layout.setContentsMargins(12, 12, 12, 12)
        series_layout.setSpacing(10)
        series_title = QLabel("Graphs")
        series_title.setObjectName("sectionTitle")
        series_layout.addWidget(series_title)
        self.series_list = QListWidget()
        series_layout.addWidget(self.series_list)
        self.remove_button = QPushButton("Remove selected")
        self.remove_button.setProperty("variant", "danger")
        self.remove_button.clicked.connect(self.remove_selected_series)
        series_layout.addWidget(self.remove_button)
        content.addWidget(series_panel, 1)
        layout.addLayout(content, 1)

        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        self._set_time_bounds()
        self._set_initial_range()
        self.mode_selector.currentTextChanged.connect(self._update_mode_visibility)
        self._update_mode_visibility(self.mode_selector.currentText())
        self.chart.show_empty("Add a graph to compare unit temperatures.")

    @staticmethod
    def _create_time_input():
        time_input = QDateTimeEdit()
        time_input.setCalendarPopup(True)
        use_normal_weekend_color(time_input)
        time_input.setDisplayFormat("dd/MM/yyyy HH:mm")
        time_input.setMinimumWidth(170)
        return time_input

    @staticmethod
    def _as_qdatetime(timestamp):
        timestamp = pd.Timestamp(timestamp)
        return QDateTime(
            QDate(timestamp.year, timestamp.month, timestamp.day),
            QTime(timestamp.hour, timestamp.minute, timestamp.second),
        )

    def _set_time_bounds(self):
        if self.timestamps.empty:
            now = QDateTime.currentDateTime()
            for time_input in (
                self.timestamp_input,
                self.start_time_input,
                self.end_time_input,
            ):
                time_input.setDateTime(now)
            return

        earliest = self.timestamps.min().tz_convert(None)
        latest = self.timestamps.max().tz_convert(None)
        minimum = self._as_qdatetime(earliest)
        maximum = self._as_qdatetime(latest)
        for time_input in (
            self.timestamp_input,
            self.start_time_input,
            self.end_time_input,
        ):
            time_input.setDateTimeRange(minimum, maximum)

    def _set_initial_range(self):
        if self.timestamps.empty:
            return
        latest = self.timestamps.max().tz_convert(None)
        earliest = self.timestamps.min().tz_convert(None)
        start = max(earliest, latest - pd.Timedelta(hours=1))
        self.timestamp_input.setDateTime(self._as_qdatetime(latest))
        self.start_time_input.setDateTime(self._as_qdatetime(start))
        self.end_time_input.setDateTime(self._as_qdatetime(latest))

    @staticmethod
    def _input_timestamp(time_input):
        value = time_input.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        return pd.Timestamp(value, tz="UTC")

    def _update_mode_visibility(self, mode):
        exact = mode == "Exact time"
        self.timestamp_input.setVisible(exact)
        for label in self.findChildren(QLabel):
            if label.text() == "Time":
                label.setVisible(exact)
        average = mode == "Average range"
        self.start_time_input.setVisible(average)
        self.end_time_input.setVisible(average)
        for label in self.findChildren(QLabel):
            if label.text() in ("Start", "End"):
                label.setVisible(average)

    def _selected_channel_tags(self, unit):
        prefix = self.UNIT_PREFIXES[unit]
        return [
            str(column)
            for column in self.data.select_dtypes(include="number").columns
            if str(column).upper().startswith(prefix)
            and re.search(r"CT\d+", str(column), re.IGNORECASE)
        ]

    def add_series(self):
        if len(self.series) >= self.MAX_SERIES:
            self.status_label.setText("A maximum of 8 graphs can be displayed.")
            return

        unit = self.unit_selector.currentText()
        tags = self._selected_channel_tags(unit)
        if not tags:
            self.status_label.setText(
                f"No temperature channels found for {unit}."
            )
            return

        name = self.name_input.text().strip()
        if not name:
            name = f"Graph {len(self.series) + 1}"

        if self.mode_selector.currentText() == "Exact time":
            requested = self._input_timestamp(self.timestamp_input)
            position = int(self.timestamps.get_indexer([requested], method="nearest")[0])
            timestamp = self.timestamps[position]
            values = self.data.iloc[position][tags].tolist()
            description = f"{name} - {unit} - {timestamp.strftime('%d/%m/%y %H:%M')}"
        else:
            start = self._input_timestamp(self.start_time_input)
            end = self._input_timestamp(self.end_time_input)
            if start > end:
                self.status_label.setText(
                    "Start time must be earlier than or equal to end time."
                )
                return
            selected = self.data.loc[
                (self.timestamps >= start) & (self.timestamps <= end),
                tags,
            ]
            if selected.empty:
                self.status_label.setText(
                    "No readings are available in the selected range."
                )
                return
            values = selected.mean().tolist()
            timestamp = f"Average {start.strftime('%d/%m/%y %H:%M')} to {end.strftime('%d/%m/%y %H:%M')}"
            description = f"{name} - {unit} - {timestamp}"

        series_item = {
            "name": name,
            "unit": unit,
            "tags": tags,
            "values": values,
            "description": description,
        }
        self.series.append(series_item)
        self.series_list.addItem(QListWidgetItem(description))
        self.name_input.clear()
        self.status_label.setText(f"Added {description}.")
        self.refresh_chart()

    def remove_selected_series(self):
        row = self.series_list.currentRow()
        if row < 0:
            return
        self.series_list.takeItem(row)
        del self.series[row]
        self.status_label.setText("Graph removed.")
        self.refresh_chart()

    def remove_series(self, index):
        if 0 <= index < len(self.series):
            self.series_list.takeItem(index)
            del self.series[index]
            self.refresh_chart()

    def refresh_chart(self):
        if not self.series:
            self.chart.show_empty("Add a graph to compare unit temperatures.")
            return

        labels = self.series[0]["tags"]
        label_count = len(labels)
        for item in self.series:
            if len(item["tags"]) == label_count:
                continue
            self.refresh_chart_from_union()
            return

        channel_labels = labels
        plot_series = [
            (item["description"], item["values"])
            for item in self.series
        ]
        self.chart.plot_series(channel_labels, plot_series)

    def refresh_chart_from_union(self):
        labels = []
        label_set = set()
        for item in self.series:
            for tag in item["tags"]:
                if tag not in label_set:
                    label_set.add(tag)
                    labels.append(tag)

        plot_series = []
        for item in self.series:
            values_by_tag = dict(zip(item["tags"], item["values"]))
            plot_series.append(
                (
                    item["description"],
                    [values_by_tag.get(label, float("nan")) for label in labels],
                )
            )
        self.chart.plot_series(labels, plot_series)
