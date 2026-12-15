"""Page for comparing unit temperature channels on a radar chart."""

import re

import pandas as pd

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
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
from pages.date_time_utils import (
    DateTimeInput,
    configure_time_inputs,
    input_timestamp,
)
from pages.load_region import (
    LOAD_COLUMNS,
    LOAD_REGIONS,
    load_region_mask,
    nearest_matching_position,
)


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
        self.load_bounds = None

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

        self.apply_time_button = QPushButton("Apply time")
        self.apply_time_button.clicked.connect(self._confirm_time_selection)
        time_row.addWidget(self.apply_time_button)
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
        series_layout.addWidget(
            QLabel("Plot order follows this list; lower items draw on top.")
        )
        self.series_list = QListWidget()
        self.series_list.setIconSize(QSize(6, 18))
        self.series_list.currentRowChanged.connect(
            self._update_reorder_button_state
        )
        series_layout.addWidget(self.series_list)
        reorder_buttons = QHBoxLayout()
        self.move_up_button = QPushButton("Move up")
        self.move_up_button.clicked.connect(self.move_selected_up)
        reorder_buttons.addWidget(self.move_up_button)
        self.move_down_button = QPushButton("Move down")
        self.move_down_button.clicked.connect(self.move_selected_down)
        reorder_buttons.addWidget(self.move_down_button)
        series_layout.addLayout(reorder_buttons)
        self.bring_to_front_button = QPushButton("Bring to front")
        self.bring_to_front_button.clicked.connect(
            self.bring_selected_series_to_front
        )
        series_layout.addWidget(self.bring_to_front_button)
        self.remove_button = QPushButton("Remove selected")
        self.remove_button.setProperty("variant", "danger")
        self.remove_button.clicked.connect(self.remove_selected_series)
        series_layout.addWidget(self.remove_button)
        self._update_reorder_button_state()
        content.addWidget(series_panel, 1)
        layout.addLayout(content, 1)

        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        configure_time_inputs(
            self.timestamps,
            self.start_time_input,
            self.end_time_input,
            self.timestamp_input,
        )
        self.confirmed_time_selection = (
            (
                "Exact time",
                input_timestamp(self.timestamp_input),
            )
            if not self.timestamps.empty
            else None
        )
        for time_input in (
            self.timestamp_input,
            self.start_time_input,
            self.end_time_input,
        ):
            time_input.dateTimeChanged.connect(
                self._invalidate_time_confirmation
            )
        self.mode_selector.currentTextChanged.connect(
            self._invalidate_time_confirmation
        )
        self.mode_selector.currentTextChanged.connect(self._update_mode_visibility)
        self._update_mode_visibility(self.mode_selector.currentText())
        self.chart.show_empty("Add a graph to compare unit temperatures.")

    @staticmethod
    def _create_time_input():
        time_input = DateTimeInput()
        time_input.setMinimumWidth(205)
        return time_input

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

    def _invalidate_time_confirmation(self, *_):
        self.confirmed_time_selection = None

    def _confirm_time_selection(self):
        if self.timestamps.empty:
            self.status_label.setText("No timestamped data is available.")
            return

        mode = self.mode_selector.currentText()
        time_inputs = (
            (self.timestamp_input,)
            if mode == "Exact time"
            else (self.start_time_input, self.end_time_input)
        )
        for time_input in time_inputs:
            if time_input.commit():
                continue
            self.status_label.setText(
                "Enter a valid date/time in dd/MM/yyyy HH:mm or "
                "yyyy-MM-dd HH:mm, within the available data range."
            )
            time_input.editor.setFocus()
            time_input.editor.selectAll()
            return

        if mode == "Exact time":
            timestamp = input_timestamp(self.timestamp_input)
            self.confirmed_time_selection = (mode, timestamp)
            self.status_label.setText(
                f"Time applied: {timestamp.strftime('%d/%m/%Y %H:%M')}."
            )
            return

        start = input_timestamp(self.start_time_input)
        end = input_timestamp(self.end_time_input)
        if start > end:
            self.confirmed_time_selection = None
            self.status_label.setText(
                "Start time must be earlier than or equal to end time."
            )
            return

        self.confirmed_time_selection = (mode, start, end)
        self.status_label.setText(
            "Time range applied: "
            f"{start.strftime('%d/%m/%Y %H:%M')} to "
            f"{end.strftime('%d/%m/%Y %H:%M')}."
        )

    def set_load_region(self, bounds):
        self.load_bounds = bounds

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

        if self.confirmed_time_selection is None:
            self.status_label.setText(
                "Apply the time selection before adding a graph."
            )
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

        mode, *selected_times = self.confirmed_time_selection
        bounds = self.load_bounds
        load_column = LOAD_COLUMNS[unit]
        if bounds is not None and load_column not in self.data.columns:
            self.status_label.setText(f"Load data is unavailable for {unit}.")
            return
        load_mask = load_region_mask(self.data, load_column, bounds).to_numpy()
        if mode == "Exact time":
            requested = selected_times[0]
            if bounds is None:
                position = int(self.timestamps.get_indexer([requested], method="nearest")[0])
            else:
                position = nearest_matching_position(
                    self.timestamps, load_mask, requested
                )
                if position is None:
                    self.status_label.setText("No readings match the selected load region.")
                    return
            timestamp = self.timestamps[position]
            values = self.data.iloc[position][tags].tolist()
            description = f"{name} - {unit} - {timestamp.strftime('%d/%m/%y %H:%M')}"
        else:
            start, end = selected_times
            selected = self.data.loc[
                (self.timestamps >= start) & (self.timestamps <= end) & load_mask,
                tags,
            ]
            if selected.empty:
                self.status_label.setText(
                    "No readings match the selected time and load region."
                )
                return
            values = selected.mean().tolist()
            timestamp = f"Average {start.strftime('%d/%m/%y %H:%M')} to {end.strftime('%d/%m/%y %H:%M')}"
            description = f"{name} - {unit} - {timestamp}"

        if bounds is not None:
            region = next(
                label for label, value in LOAD_REGIONS if value == bounds
            )
            description += f" - {region}"

        series_item = {
            "name": name,
            "unit": unit,
            "tags": tags,
            "values": values,
            "description": description,
        }
        self.series.append(series_item)
        list_item = QListWidgetItem(name)
        list_item.setToolTip(description)
        self.series_list.addItem(list_item)
        self.series_list.setCurrentRow(self.series_list.count() - 1)
        self.name_input.clear()
        self.status_label.setText(f"Added {description}.")
        self.refresh_chart()

    def _update_reorder_button_state(self, *_):
        row = self.series_list.currentRow()
        self.move_up_button.setEnabled(row > 0)
        self.move_down_button.setEnabled(
            0 <= row < self.series_list.count() - 1
        )
        self.bring_to_front_button.setEnabled(
            0 <= row < self.series_list.count() - 1
        )

    def move_selected_series(self, offset):
        source_row = self.series_list.currentRow()
        self._move_series_to_row(source_row, source_row + offset)

    def move_selected_up(self):
        self.move_selected_series(-1)

    def move_selected_down(self):
        self.move_selected_series(1)

    def bring_selected_series_to_front(self):
        source_row = self.series_list.currentRow()
        destination_row = len(self.series) - 1
        self._move_series_to_row(source_row, destination_row)

    def _move_series_to_row(self, source_row, destination_row):
        if not 0 <= source_row < len(self.series):
            return
        if not 0 <= destination_row < len(self.series):
            return

        series_item = self.series.pop(source_row)
        self.series.insert(destination_row, series_item)
        list_item = self.series_list.takeItem(source_row)
        self.series_list.insertItem(destination_row, list_item)
        self.series_list.setCurrentRow(destination_row)
        self.status_label.setText(
            f"Moved {series_item['name']} to position {destination_row + 1}."
        )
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

    @staticmethod
    def _series_color_icon(color):
        pixmap = QPixmap(6, 18)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        painter.drawRoundedRect(0, 0, 6, 18, 2, 2)
        painter.end()
        return QIcon(pixmap)

    def refresh_chart(self):
        for index in range(self.series_list.count()):
            color = self.chart.SERIES_COLORS[index]
            self.series_list.item(index).setIcon(
                self._series_color_icon(color)
            )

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
            (item["name"], item["values"])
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
                    item["name"],
                    [values_by_tag.get(label, float("nan")) for label in labels],
                )
            )
        self.chart.plot_series(labels, plot_series)
