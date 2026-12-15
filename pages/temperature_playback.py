"""Page for replaying a unit's temperature profile over a selected time range."""

import re
from pathlib import Path

import pandas as pd

from PySide6.QtCore import (
    QElapsedTimer,
    QTimer,
    Qt,
)
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QDateTimeEdit,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from visuals.radar_chart import RadarChart
from visuals.short_info import Short_Info
from visuals.video_export import Mp4ExportWorker
from pages.calendar_style import use_normal_weekend_color
from pages.date_time_utils import configure_time_inputs, input_timestamp
from pages.load_region import LOAD_COLUMNS, load_region_mask


class TemperaturePlaybackPage(QWidget):
    """Animate a selected unit's temperature channels on a radar chart."""

    UNIT_PREFIXES = {
        "Unit 6": "U6_",
        "Unit 7": "U7_",
        "Unit 8": "U8_",
        "Enfield": "ENF_",
    }
    LOAD_COLUMNS = LOAD_COLUMNS

    def __init__(self, data):
        super().__init__()
        self.setObjectName("temperaturePlaybackPage")
        self.setStyleSheet(
            "#temperaturePlaybackPage { background-color: #F2F8FD; }"
        )
        self.data = data
        self.timestamps = pd.DatetimeIndex(pd.to_datetime(data.index, utc=True))
        self.load_bounds = None
        self.playback_data = None
        self.playback_loads = None
        self.playback_timestamps = None
        self.current_frame_index = -1
        self.elapsed_before_pause_ms = 0
        self.elapsed_clock = QElapsedTimer()
        self.export_worker = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._advance_playback)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        controls_panel = QWidget()
        controls_panel.setObjectName("playbackControlsCard")
        controls_layout = QHBoxLayout(controls_panel)
        controls_layout.setContentsMargins(14, 12, 14, 12)
        controls_layout.setSpacing(10)
        controls_layout.addWidget(QLabel("Unit"))
        self.unit_selector = QComboBox()
        self.unit_selector.addItems(self.UNIT_PREFIXES)
        controls_layout.addWidget(self.unit_selector)

        controls_layout.addWidget(QLabel("Start"))
        self.start_time_input = self._create_time_input()
        controls_layout.addWidget(self.start_time_input)

        controls_layout.addWidget(QLabel("End"))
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
        layout.addWidget(controls_panel)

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
        self.apply_time_button = QPushButton("Apply time")
        self.pause_button = QPushButton("Pause")
        self.restart_button = QPushButton("Restart")
        self.export_button = QPushButton("Download MP4")
        self.pause_button.setProperty("variant", "secondary")
        self.restart_button.setProperty("variant", "secondary")
        self.export_button.setProperty("variant", "secondary")
        playback_controls.addWidget(self.apply_time_button)
        playback_controls.addWidget(self.play_button)
        playback_controls.addWidget(self.pause_button)
        playback_controls.addWidget(self.restart_button)
        playback_controls.addWidget(self.export_button)
        playback_controls.addStretch()
        layout.addLayout(playback_controls)

        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        self.play_button.clicked.connect(self._play)
        self.pause_button.clicked.connect(self._pause)
        self.restart_button.clicked.connect(self._restart)
        self.export_button.clicked.connect(self._export_mp4)
        self.apply_time_button.clicked.connect(self._confirm_time_selection)
        configure_time_inputs(
            self.timestamps,
            self.start_time_input,
            self.end_time_input,
        )
        self.confirmed_time_range = (
            (
                input_timestamp(self.start_time_input),
                input_timestamp(self.end_time_input),
            )
            if not self.timestamps.empty
            else None
        )
        self._reset_info()
        if not self.timestamps.empty:
            self.chart.show_empty("Press Play to animate the selected range.")
            self._set_status("Choose a unit and date/time range, then press Play.")
        self.unit_selector.currentTextChanged.connect(
            self._invalidate_playback
        )
        self.start_time_input.dateTimeChanged.connect(
            self._time_input_changed
        )
        self.end_time_input.dateTimeChanged.connect(self._time_input_changed)
        self.duration_input.valueChanged.connect(self._invalidate_playback)

        if self.timestamps.empty:
            self._set_status("No timestamped data is available.")
            self._set_controls_enabled(False)
            self.chart.show_empty("No temperature data available.")

    @staticmethod
    def _create_time_input():
        time_input = QDateTimeEdit()
        time_input.setCalendarPopup(True)
        use_normal_weekend_color(time_input)
        time_input.setDisplayFormat("dd/MM/yyyy HH:mm")
        time_input.setMinimumWidth(170)
        return time_input

    def _selected_channel_tags(self):
        prefix = self.UNIT_PREFIXES[self.unit_selector.currentText()]
        return [
            str(column)
            for column in self.data.select_dtypes(include="number").columns
            if str(column).upper().startswith(prefix)
            and re.search(r"CT\d+", str(column), re.IGNORECASE)
        ]

    def _time_input_changed(self, *_):
        self.confirmed_time_range = None
        self._invalidate_playback()
        if not self.timestamps.empty:
            self._set_status(
                "Time changed. Press Apply time to confirm the range."
            )

    def _confirm_time_selection(self):
        if self.timestamps.empty:
            self._set_status("No timestamped data is available.")
            return

        self.start_time_input.interpretText()
        self.end_time_input.interpretText()
        start = input_timestamp(self.start_time_input)
        end = input_timestamp(self.end_time_input)
        if start > end:
            self.confirmed_time_range = None
            self._set_status(
                "Start time must be earlier than or equal to end time."
            )
            return

        self.confirmed_time_range = (start, end)
        self._set_status(
            "Time range applied: "
            f"{start.strftime('%d/%m/%Y %H:%M')} to "
            f"{end.strftime('%d/%m/%Y %H:%M')}."
        )

    def _collect_selected_data(self):
        if self.confirmed_time_range is None:
            self._reset_info()
            self._set_status(
                "Press Apply time to confirm the range before playback or export."
            )
            return None
        start, end = self.confirmed_time_range

        tags = self._selected_channel_tags()
        if not tags:
            self._reset_info()
            self.chart.show_empty("No temperature channels found for this unit.")
            self._set_status("No temperature channels found for the selected unit.")
            return None

        ordered_positions = sorted(
            range(len(self.timestamps)),
            key=self.timestamps.__getitem__,
        )
        bounds = self.load_bounds
        load_column = self.LOAD_COLUMNS[self.unit_selector.currentText()]
        if bounds is not None and load_column not in self.data.columns:
            self._reset_info()
            self.chart.show_empty("Load data is unavailable for this unit.")
            self._set_status("Load data is unavailable for the selected unit.")
            return None
        load_mask = load_region_mask(self.data, load_column, bounds).to_numpy()
        selected_positions = [
            position
            for position in ordered_positions
            if start <= self.timestamps[position] <= end and load_mask[position]
        ]
        if not selected_positions:
            self._reset_info()
            self.chart.show_empty("No readings match the selected time and load region.")
            self._set_status("No readings match the selected time and load region.")
            return None

        return selected_positions, tags

    def _prepare_playback(self):
        selection = self._collect_selected_data()
        if selection is None:
            return False
        selected_positions, tags = selection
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

    def _export_mp4(self):
        if self.export_worker is not None:
            return

        selection = self._collect_selected_data()
        if selection is None:
            return
        selected_positions, tags = selection
        start, end = self.confirmed_time_range
        default_name = (
            f"{self.unit_selector.currentText().replace(' ', '_')}_"
            f"{start:%Y%m%d_%H%M}_{end:%Y%m%d_%H%M}.mp4"
        )
        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save temperature playback video",
            default_name,
            "MP4 Video (*.mp4)",
        )
        if not output_path:
            return
        if Path(output_path).suffix.lower() != ".mp4":
            output_path += ".mp4"

        selected_data = self.data.iloc[selected_positions]
        load_column = self.LOAD_COLUMNS[self.unit_selector.currentText()]
        loads = (
            selected_data[load_column].tolist()
            if load_column in selected_data.columns
            else [None] * len(selected_data)
        )
        self.export_worker = Mp4ExportWorker(
            output_path,
            self.unit_selector.currentText(),
            tags,
            selected_data[tags].to_numpy(copy=True),
            self.timestamps.take(selected_positions),
            loads,
            self.duration_input.value(),
        )
        self.export_worker.progress.connect(self._export_progress)
        self.export_worker.completed.connect(self._export_completed)
        self.export_worker.failed.connect(self._export_failed)
        self.export_worker.finished.connect(self._export_finished)
        self.export_button.setEnabled(False)
        self._set_status("Creating MP4 video: 0%")
        self.export_worker.start()

    def _export_progress(self, percentage):
        self._set_status(f"Creating MP4 video: {percentage}%")

    def _export_completed(self, output_path):
        self._set_status(f"MP4 video saved: {output_path}")
        QMessageBox.information(
            self,
            "Video export complete",
            f"The MP4 video was saved to:\n{output_path}",
        )

    def _export_failed(self, error):
        self._set_status(f"MP4 export failed: {error}")
        QMessageBox.critical(
            self,
            "Video export failed",
            f"The MP4 video could not be created:\n{error}",
        )

    def _export_finished(self):
        self.export_button.setEnabled(True)
        self.export_worker = None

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
            f"{unit} | {timestamp:%Y-%m-%d %H:%M:%S} | "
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
                f"Playback complete | {timestamp:%Y-%m-%d %H:%M:%S}"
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

    def set_load_region(self, bounds):
        if bounds == self.load_bounds:
            return
        self.load_bounds = bounds
        self._invalidate_playback()
        if not self.timestamps.empty:
            self.chart.show_empty("Press Play to animate the selected range.")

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
            self.apply_time_button,
            self.play_button,
            self.pause_button,
            self.restart_button,
            self.export_button,
        ):
            control.setEnabled(enabled)

    def _set_status(self, message):
        self.status_label.setText(message)
