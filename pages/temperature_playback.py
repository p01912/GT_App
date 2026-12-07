"""Page for replaying a unit's temperature profile over a selected time range."""

import re

import pandas as pd

from PySide6.QtCore import (
    QDate,
    QDateTime,
    QElapsedTimer,
    QTime,
    QTimer,
    Qt,
)
from PySide6.QtWidgets import (
    QComboBox,
    QDateTimeEdit,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from visuals.radar_chart import RadarChart
from visuals.short_info import Short_Info


class TemperaturePlaybackPage(QWidget):
    """Animate a selected unit's temperature channels on a radar chart."""

    UNIT_PREFIXES = {
        "Unit 6": "U6_",
        "Unit 7": "U7_",
        "Unit 8": "U8_",
        "Enfield": "ENF_",
    }
    LOAD_COLUMNS = {
        "Unit 6": "U6Load",
        "Unit 7": "U7Load",
        "Unit 8": "U8Load",
        "Enfield": "EnfieldLoad",
    }

    def __init__(self, data):
        super().__init__()
        self.setObjectName("temperaturePlaybackPage")
        self.setStyleSheet(
            "#temperaturePlaybackPage { background-color: #F2F8FD; }"
        )
        self.data = data
        self.timestamps = pd.DatetimeIndex(pd.to_datetime(data.index, utc=True))
        self.playback_data = None
        self.playback_loads = None
        self.playback_timestamps = None
        self.current_frame_index = -1
        self.elapsed_before_pause_ms = 0
        self.elapsed_clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._advance_playback)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        controls_layout = QHBoxLayout()
        controls_layout.addWidget(QLabel("Unit"))
        self.unit_selector = QComboBox()
        self.unit_selector.addItems(self.UNIT_PREFIXES)
        controls_layout.addWidget(self.unit_selector)

        controls_layout.addWidget(QLabel("Start (UTC)"))
        self.start_time_input = self._create_time_input()
        controls_layout.addWidget(self.start_time_input)

        controls_layout.addWidget(QLabel("End (UTC)"))
        self.end_time_input = self._create_time_input()
        controls_layout.addWidget(self.end_time_input)

        controls_layout.addWidget(QLabel("Duration (seconds)"))
        self.duration_input = QSpinBox()
        self.duration_input.setRange(1, 3600)
        self.duration_input.setValue(30)
        self.duration_input.setToolTip(
            "Total time to animate the selected range"
        )
        controls_layout.addWidget(self.duration_input)
        layout.addLayout(controls_layout)

        chart_and_info_layout = QHBoxLayout()
        chart_and_info_layout.setSpacing(12)
        self.chart = RadarChart("Temperature playback")
        self.short_info = Short_Info()
        self.short_info.setMinimumWidth(170)
        chart_and_info_layout.addWidget(self.chart, 4)
        chart_and_info_layout.addWidget(self.short_info, 1)
        layout.addLayout(chart_and_info_layout, 1)

        playback_controls = QHBoxLayout()
        playback_controls.addStretch()
        self.play_button = QPushButton("Play")
        self.pause_button = QPushButton("Pause")
        self.restart_button = QPushButton("Restart")
        playback_controls.addWidget(self.play_button)
        playback_controls.addWidget(self.pause_button)
        playback_controls.addWidget(self.restart_button)
        playback_controls.addStretch()
        layout.addLayout(playback_controls)

        self.status_label = QLabel()
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        self.play_button.clicked.connect(self._play)
        self.pause_button.clicked.connect(self._pause)
        self.restart_button.clicked.connect(self._restart)
        self._set_time_input_bounds()
        self._set_initial_range()
        self._reset_info()
        if not self.timestamps.empty:
            self.chart.show_empty("Press Play to animate the selected range.")
            self._set_status("Choose a unit and date/time range, then press Play.")
        self.unit_selector.currentTextChanged.connect(
            self._invalidate_playback
        )
        self.start_time_input.dateTimeChanged.connect(
            self._invalidate_playback
        )
        self.end_time_input.dateTimeChanged.connect(self._invalidate_playback)
        self.duration_input.valueChanged.connect(self._invalidate_playback)

        if self.timestamps.empty:
            self._set_status("No timestamped data is available.")
            self._set_controls_enabled(False)
            self.chart.show_empty("No temperature data available.")

    @staticmethod
    def _create_time_input():
        time_input = QDateTimeEdit()
        time_input.setCalendarPopup(True)
        time_input.setDisplayFormat("dd/MM/yyyy HH:mm")
        time_input.setMinimumWidth(170)
        return time_input

    @staticmethod
    def _as_qdatetime(timestamp):
        return QDateTime(
            QDate(timestamp.year, timestamp.month, timestamp.day),
            QTime(timestamp.hour, timestamp.minute, timestamp.second),
        )

    def _set_time_input_bounds(self):
        if self.timestamps.empty:
            now = QDateTime.currentDateTime()
            self.start_time_input.setDateTime(now)
            self.end_time_input.setDateTime(now)
            return

        earliest = self.timestamps.min().tz_convert(None)
        latest = self.timestamps.max().tz_convert(None)
        minimum = self._as_qdatetime(earliest)
        maximum = self._as_qdatetime(latest)
        for time_input in (self.start_time_input, self.end_time_input):
            time_input.setDateTimeRange(minimum, maximum)

    def _set_initial_range(self):
        if self.timestamps.empty:
            return

        latest = self.timestamps.max().tz_convert(None)
        earliest = self.timestamps.min().tz_convert(None)
        start = max(earliest, latest - pd.Timedelta(hours=1))
        self.start_time_input.setDateTime(self._as_qdatetime(start))
        self.end_time_input.setDateTime(self._as_qdatetime(latest))

    @staticmethod
    def _input_timestamp(time_input):
        value = time_input.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        return pd.Timestamp(value, tz="UTC")

    def _selected_channel_tags(self):
        prefix = self.UNIT_PREFIXES[self.unit_selector.currentText()]
        return [
            str(column)
            for column in self.data.select_dtypes(include="number").columns
            if str(column).upper().startswith(prefix)
            and re.search(r"CT\d+", str(column), re.IGNORECASE)
        ]

    def _prepare_playback(self):
        start = self._input_timestamp(self.start_time_input)
        end = self._input_timestamp(self.end_time_input)
        if start > end:
            self._reset_info()
            self._set_status("Start time must be earlier than or equal to end time.")
            return False

        tags = self._selected_channel_tags()
        if not tags:
            self._reset_info()
            self.chart.show_empty("No temperature channels found for this unit.")
            self._set_status("No temperature channels found for the selected unit.")
            return False

        ordered_positions = sorted(
            range(len(self.timestamps)),
            key=self.timestamps.__getitem__,
        )
        selected_positions = [
            position
            for position in ordered_positions
            if start <= self.timestamps[position] <= end
        ]
        if not selected_positions:
            self._reset_info()
            self.chart.show_empty("No readings in the selected range.")
            self._set_status("No readings in the selected range.")
            return False

        selected_data = self.data.iloc[selected_positions]
        self.playback_data = selected_data[tags]
        load_column = self.LOAD_COLUMNS[self.unit_selector.currentText()]
        self.playback_loads = (
            selected_data[load_column]
            if load_column in selected_data.columns
            else None
        )
        self.playback_timestamps = self.timestamps.take(selected_positions)
        self.current_frame_index = 0
        self.elapsed_before_pause_ms = 0
        return True

    def _start_timer(self):
        self.elapsed_clock.start()
        self.timer.start(16)

    def _show_current_frame(self):
        timestamp = self.playback_timestamps[self.current_frame_index]
        reading = self.playback_data.iloc[self.current_frame_index]
        tags = self.playback_data.columns.tolist()
        self.chart.plot_reading(tags, reading.tolist(), timestamp)
        unit = self.unit_selector.currentText()
        load_value = (
            self.playback_loads.iloc[self.current_frame_index]
            if self.playback_loads is not None
            else None
        )
        self.short_info.set_info(unit, timestamp, reading.tolist(), load_value)
        self._set_status(
            f"{unit} | {timestamp:%Y-%m-%d %H:%M:%S} UTC | "
            f"Reading {self.current_frame_index + 1} of "
            f"{len(self.playback_data)}"
        )

    def _play(self):
        if self.timer.isActive():
            return
        if self.playback_data is None and not self._prepare_playback():
            return
        if self.current_frame_index >= len(self.playback_data) - 1:
            self.current_frame_index = 0
            self.elapsed_before_pause_ms = 0

        self._show_current_frame()
        frame_count = len(self.playback_data)
        if frame_count > 1:
            self._start_timer()
        else:
            self._set_status("Playback complete - only one reading in range.")

    def _pause(self):
        if self.timer.isActive():
            self.timer.stop()
            self.elapsed_before_pause_ms += self.elapsed_clock.elapsed()
            self._set_status("Playback paused.")

    def _restart(self):
        self.timer.stop()
        if self.playback_data is None and not self._prepare_playback():
            return
        self.current_frame_index = 0
        self.elapsed_before_pause_ms = 0
        self._show_current_frame()
        if len(self.playback_data) > 1:
            self._start_timer()
        else:
            self._set_status("Playback complete - only one reading in range.")

    def _advance_playback(self):
        duration_ms = self.duration_input.value() * 1000
        elapsed_ms = self.elapsed_before_pause_ms + self.elapsed_clock.elapsed()
        progress = min(elapsed_ms / duration_ms, 1)
        frame_count = len(self.playback_data)
        next_index = int(progress * (frame_count - 1))
        if next_index != self.current_frame_index:
            self.current_frame_index = next_index
            self._show_current_frame()
        if progress >= 1:
            self.timer.stop()
            timestamp = self.playback_timestamps[self.current_frame_index]
            self._set_status(
                f"Playback complete | {timestamp:%Y-%m-%d %H:%M:%S} UTC"
            )

    def _invalidate_playback(self, *_):
        self.timer.stop()
        self.playback_data = None
        self.playback_loads = None
        self.playback_timestamps = None
        self.current_frame_index = -1
        self.elapsed_before_pause_ms = 0
        self._reset_info()
        if not self.timestamps.empty:
            self._set_status("Selection changed. Press Play to load the range.")

    def _reset_info(self):
        self.short_info.set_info(
            self.unit_selector.currentText(),
            "No reading available",
            [],
        )

    def _set_controls_enabled(self, enabled):
        for control in (
            self.unit_selector,
            self.start_time_input,
            self.end_time_input,
            self.duration_input,
            self.play_button,
            self.pause_button,
            self.restart_button,
        ):
            control.setEnabled(enabled)

    def _set_status(self, message):
        self.status_label.setText(message)
