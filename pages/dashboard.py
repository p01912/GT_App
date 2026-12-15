"""Dashboard page for browsing PI readings."""

import re

import numpy as np
import pandas as pd

from PySide6.QtCore import QDate, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QGraphicsDropShadowEffect,
    QDateEdit,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from visuals.radar_chart import RadarChart
from visuals.short_info import Short_Info
from pages.calendar_style import use_normal_weekend_color
from pages.date_time_utils import (
    DateTimeInput,
    as_qdatetime,
    configure_time_inputs,
    input_timestamp,
)
from pages.load_region import (
    load_region_mask,
    nearest_matching_position,
)


def _step_arrow_icon(direction):
    icon = QIcon()
    for mode, color in (
        (QIcon.Mode.Normal, QColor("#003DA5")),
        (QIcon.Mode.Disabled, QColor("#8EA9C9")),
    ):
        pixmap = QPixmap(48, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(color, 4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)

        path = QPainterPath()
        if direction < 0:
            path.moveTo(39, 16)
            path.lineTo(9, 16)
            path.moveTo(23, 7)
            path.lineTo(9, 16)
            path.lineTo(23, 25)
        else:
            path.moveTo(9, 16)
            path.lineTo(39, 16)
            path.moveTo(25, 7)
            path.lineTo(39, 16)
            path.lineTo(25, 25)
        painter.drawPath(path)
        painter.end()
        icon.addPixmap(pixmap, mode, QIcon.State.Off)
    return icon


class DashboardPage(QWidget):
    """Display tag readings and controls for stepping through timestamps."""

    EXACT_MODE = "Exact time"
    AVERAGE_MODE = "Average range"
    READING_INTERVAL_MINUTES = 5

    def __init__(self, data):
        super().__init__()
        self.setObjectName("dashboardPage")
        self.setStyleSheet(
            "#dashboardPage { background-color: #EFF9FF; }"
        )
        self.data = data
        self.timestamps = pd.DatetimeIndex(pd.to_datetime(data.index, utc=True))
        self.average_range = None
        self.load_bounds = None
        self.asset_masks = {}
        self.asset_positions = {}
        self.tags = data.select_dtypes(include="number").columns.tolist()
        self.current_index = max(len(data) - 1, 0)
        asset_patterns = {
            unit: rf"(?:^|[^a-z0-9])(?:unit|u)[\s_-]*{unit}(?:$|[^0-9])"
            for unit in (6, 7, 8)
        }
        asset_patterns["Enfield"] = (
            r"(?:^|[^a-z0-9])(?:uk[\s_-]*)?enf(?:ield)?(?:$|[^a-z0-9])"
        )
        self.asset_tags = {
            asset: [
                tag
                for tag in self.tags
                if re.search(pattern, str(tag), re.IGNORECASE)
            ]
            for asset, pattern in asset_patterns.items()
        }
        self.asset_channel_tags = {
            asset: [
                tag
                for tag in tags
                if re.search(r"CT\d+", str(tag), re.IGNORECASE)
            ]
            for asset, tags in self.asset_tags.items()
        }
        self.asset_load_columns = {
            "Enfield": "EnfieldLoad",
            6: "U6Load",
            7: "U7Load",
            8: "U8Load",
        }
        layout = QVBoxLayout(self)

        controls_panel = QWidget()
        controls_panel.setObjectName("controlsCard")
        controls_panel.setStyleSheet(
            "#controlsCard {"
            " background-color: white;"
            " border: 1px solid #BDD2ED;"
            " border-radius: 12px;"
            "}"
            "#controlsCard QLabel {"
            " color: #003DA5;"
            " font-weight: bold;"
            "}"
            "#controlsCard QPushButton {"
            " color: #003DA5;"
            " background-color: #EAF2FC;"
            " border: 1px solid #BDD2ED;"
            " border-radius: 7px;"
            " min-height: 22px;"
            " padding: 6px 10px;"
            " font-weight: bold;"
            "}"
            "#controlsCard QPushButton#stepButton {"
            " background-color: #CFE2FA;"
            " border-color: #BDD2ED;"
            " min-width: 58px;"
            " max-width: 58px;"
            " min-height: 42px;"
            " max-height: 42px;"
            " padding: 0px;"
            " text-align: center;"
            "}"
            "#controlsCard QPushButton#stepButton:hover {"
            " background-color: #BDD2ED;"
            " border-color: #AFC9E5;"
            "}"
            "#controlsCard QPushButton#stepButton:pressed {"
            " background-color: #AFC9E5;"
            "}"
            "#controlsCard QPushButton:hover {"
            " background-color: #DCEAFF;"
            " border-color: #BDD2ED;"
            "}"
            "#controlsCard QPushButton:pressed {"
            " background-color: #DCEAFF;"
            "}"
            "#controlsCard QPushButton:checked {"
            " color: white;"
            " background-color: #003DA5;"
            " border-color: #003DA5;"
            "}"
            "#controlsCard QPushButton:disabled {"
            " color: #8EA9C9;"
            " background-color: #F3F7FC;"
            " border-color: #E2EAF2;"
            "}"
            "#controlsCard QDateEdit {"
            " color: #003DA5;"
            " background-color: #EAF2FC;"
            " border: 1px solid #BDD2ED;"
            " border-radius: 6px;"
            " padding: 5px;"
            " font-weight: bold;"
            "}"
            "#controlsCard QDateEdit:hover {"
            " background-color: #DCEAFF;"
            " border-color: #1A5EAA;"
            "}"
            "#controlsCard QDateEdit:focus {"
            " background-color: #F7FBFF;"
            " border-color: #1A5EAA;"
            "}"
        )
        controls_shadow = QGraphicsDropShadowEffect(controls_panel)
        controls_shadow.setBlurRadius(16)
        controls_shadow.setOffset(0, 3)
        controls_shadow.setColor(QColor(0, 61, 165, 24))
        controls_panel.setGraphicsEffect(controls_shadow)

        controls_layout = QVBoxLayout(controls_panel)
        controls_layout.setContentsMargins(14, 10, 14, 10)
        controls_layout.setSpacing(10)
        button_layout = QHBoxLayout()
        button_layout.setSpacing(14)
        controls_layout.addLayout(button_layout)

        step_controls = QVBoxLayout()
        step_controls.setSpacing(4)
        step_title = QLabel("Step back/forward")
        step_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        step_controls.addWidget(step_title)
        step_button_layout = QHBoxLayout()
        step_button_layout.setSpacing(12)
        self.backward_button, self.forward_button = self._add_step_control(
            step_button_layout, "5 min", -1, 1
        )
        self.backward_hour_button, self.forward_hour_button = self._add_step_control(
            step_button_layout, "1 hour", -12, 12
        )
        self.backward_day_button, self.forward_day_button = self._add_step_control(
            step_button_layout, "1 day", -288, 288
        )
        step_controls.addLayout(step_button_layout)
        button_layout.addLayout(step_controls)

        date_controls = QVBoxLayout()
        date_controls.setContentsMargins(0, 0, 0, 4)
        date_controls.setSpacing(4)
        date_title = QLabel("Jump to date")
        date_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        date_controls.addWidget(date_title)
        date_input_layout = QHBoxLayout()
        date_input_layout.setSpacing(8)
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        use_normal_weekend_color(self.date_input)
        self.date_input.setDisplayFormat("dd/MM/yyyy")
        self.date_input.setMinimumWidth(150)
        self.date_input.setMinimumHeight(42)
        self.date_input.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        if not data.empty:
            initial_date = data.index[self.current_index]
            self.date_input.setDate(
                QDate(initial_date.year, initial_date.month, initial_date.day)
            )
        self.jump_button = QPushButton("Jump")
        self.jump_button.setMinimumHeight(42)
        self.jump_button.clicked.connect(self._jump_to_day)
        date_input_layout.addWidget(self.date_input, 1)
        date_input_layout.addWidget(self.jump_button)
        self.date_status_label = QLabel()
        date_input_layout.addWidget(self.date_status_label)
        date_controls.addLayout(date_input_layout)
        button_layout.addStretch(1)
        button_layout.addLayout(date_controls, 2)

        mode_layout = QHBoxLayout()
        mode_layout.setSpacing(8)
        mode_layout.addWidget(QLabel("Mode"))
        self.mode_selector = QComboBox()
        self.mode_selector.addItems((self.EXACT_MODE, self.AVERAGE_MODE))
        self.mode_selector.setToolTip(
            "Applies to all panes that are not frozen"
        )
        mode_layout.addWidget(self.mode_selector)
        self.start_label = QLabel("Start")
        mode_layout.addWidget(self.start_label)
        self.start_time_input = DateTimeInput()
        mode_layout.addWidget(self.start_time_input)
        self.end_label = QLabel("End")
        mode_layout.addWidget(self.end_label)
        self.end_time_input = DateTimeInput()
        mode_layout.addWidget(self.end_time_input)
        self.apply_time_button = QPushButton("Apply time")
        self.apply_time_button.clicked.connect(self._apply_time_selection)
        mode_layout.addWidget(self.apply_time_button)
        self.time_status_label = QLabel()
        mode_layout.addWidget(self.time_status_label, 1)
        controls_layout.addLayout(mode_layout)
        configure_time_inputs(
            self.timestamps,
            self.start_time_input,
            self.end_time_input,
        )
        self._update_mode_controls()
        self.mode_selector.currentTextChanged.connect(self._mode_changed)

        layout.addWidget(controls_panel)

        chart_layout = QGridLayout()
        chart_layout.setContentsMargins(4, 4, 4, 4)
        chart_layout.setHorizontalSpacing(12)
        chart_layout.setVerticalSpacing(12)
        self.charts = {}
        self.short_infos = {}
        self.freeze_buttons = {}
        self.frozen_assets = set()
        chart_positions = (('Enfield', 0, 0), (6, 0, 1), (7, 1, 0), (8, 1, 1))
        for asset, row, column in chart_positions:
            panel = QWidget()
            panel.setObjectName("radarCard")
            panel.setStyleSheet(
                "#radarCard {"
                " background-color: white;"
                " border: 1px solid #BDD2ED;"
                " border-radius: 12px;"
                "}"
            )
            shadow = QGraphicsDropShadowEffect(panel)
            shadow.setBlurRadius(16)
            shadow.setOffset(0, 3)
            shadow.setColor(QColor(0, 61, 165, 24))
            panel.setGraphicsEffect(shadow)

            panel_layout = QVBoxLayout(panel)
            panel_layout.setContentsMargins(6, 6, 6, 6)
            label = "Enfield" if asset == "Enfield" else f"Unit {asset}"

            freeze_button = QPushButton("Freeze")
            freeze_button.setObjectName(f"freezeButton{asset}")
            freeze_button.setAccessibleName(f"Freeze {label} pane")
            freeze_button.setCheckable(True)
            freeze_button.setProperty("variant", "secondary")
            freeze_button.setToolTip(f"Freeze {label} values")
            freeze_button.toggled.connect(
                lambda frozen, asset=asset: self._toggle_asset_freeze(
                    asset, frozen
                )
            )
            self.freeze_buttons[asset] = freeze_button
            panel_layout.addWidget(
                freeze_button,
                alignment=Qt.AlignmentFlag.AlignRight,
            )

            chart_and_info_layout = QHBoxLayout()
            chart_and_info_layout.setContentsMargins(0, 0, 0, 0)
            chart_and_info_layout.setSpacing(4)
            chart = RadarChart(label)
            short_info = Short_Info()
            short_info.setMinimumWidth(150)

            chart_and_info_layout.addWidget(chart, 4)
            chart_and_info_layout.addWidget(short_info, 1)
            panel_layout.addLayout(chart_and_info_layout)

            chart_layout.addWidget(panel, row, column)
            self.charts[asset] = chart
            self.short_infos[asset] = short_info

        layout.addLayout(chart_layout)
        self._refresh()

    def _add_step_control(self, layout, label, backward_step, forward_step):
        control = QWidget()
        control_layout = QHBoxLayout(control)
        control_layout.setContentsMargins(0, 0, 0, 0)
        control_layout.setSpacing(2)

        backward_button = self._add_step_button(
            control_layout, backward_step
        )
        backward_button.setToolTip(f"Back {label}")
        backward_button.setAccessibleName(f"Back {label}")
        control_layout.addWidget(QLabel(label))
        forward_button = self._add_step_button(
            control_layout, forward_step
        )
        forward_button.setToolTip(f"Forward {label}")
        forward_button.setAccessibleName(f"Forward {label}")

        layout.addWidget(control)
        return backward_button, forward_button

    def _add_step_button(self, layout, step):
        button = QPushButton()
        button.setObjectName("stepButton")
        button.setProperty("variant", "secondary")
        button.setContentsMargins(0, 0, 0, 0)
        button.setIcon(_step_arrow_icon(step))
        button.setIconSize(QSize(36, 24))
        button.clicked.connect(lambda: self._change_step(step))
        layout.addWidget(button)
        return button

    def _is_average_mode(self):
        return self.mode_selector.currentText() == self.AVERAGE_MODE

    def _update_mode_controls(self):
        average = self._is_average_mode()
        for widget in (
            self.start_label,
            self.start_time_input,
            self.end_label,
            self.end_time_input,
            self.apply_time_button,
        ):
            widget.setVisible(average)

    def _mode_changed(self, *_):
        self._update_mode_controls()
        if self._is_average_mode():
            self._apply_time_selection()
        else:
            self._refresh()

    def _apply_time_selection(self):
        if self.timestamps.empty:
            self.time_status_label.setText("No timestamped data is available.")
            return

        for time_input in (self.start_time_input, self.end_time_input):
            if time_input.commit():
                continue
            self.time_status_label.setText(
                "Enter a valid date/time in dd/MM/yyyy HH:mm or "
                "yyyy-MM-dd HH:mm, within the available data range."
            )
            time_input.editor.setFocus()
            time_input.editor.selectAll()
            return

        start = input_timestamp(self.start_time_input)
        end = input_timestamp(self.end_time_input)
        if start > end:
            self.time_status_label.setText(
                "Start time must be earlier than or equal to end time."
            )
            return

        self.average_range = (start, end)
        self._refresh()

    def _set_average_range(self, start, end):
        """Store an averaging window, shifted to stay inside the data."""
        earliest = self.timestamps.min()
        latest = self.timestamps.max()
        duration = end - start
        if start < earliest:
            start = earliest
            end = start + duration
        if end > latest:
            end = latest
            start = max(earliest, end - duration)
        self.average_range = (start, end)
        self.start_time_input.setDateTime(as_qdatetime(start.tz_convert(None)))
        self.end_time_input.setDateTime(as_qdatetime(end.tz_convert(None)))

    def _average_selection(self):
        if self.average_range is None:
            return None
        start, end = self.average_range
        return self.data.loc[
            (self.timestamps >= start) & (self.timestamps <= end)
        ]

    def _current_view(self, asset=None):
        """Return the reading and its label for panes that are not frozen."""
        if self.data.empty or not self.tags:
            return None, None
        bounds = self.load_bounds
        if bounds is not None and asset is not None:
            mask = self._asset_mask(asset)
            if not self._is_average_mode():
                position = self._asset_position(asset)
                if position is None:
                    return None, None
                return self.data.iloc[position], self.data.index[position]
            if self.average_range is None:
                return None, None
            start, end = self.average_range
            selected = self.data.loc[
                (self.timestamps >= start) & (self.timestamps <= end) & mask
            ]
            if selected.empty:
                return None, None
            label = f"Avg {start:%d/%m/%y %H:%M} to {end:%d/%m/%y %H:%M}"
            return selected.mean(numeric_only=True), label
        if not self._is_average_mode():
            return (
                self.data.iloc[self.current_index],
                self.data.index[self.current_index],
            )

        selected = self._average_selection()
        if selected is None or selected.empty:
            return None, None
        start, end = self.average_range
        label = f"Avg {start:%d/%m/%y %H:%M} to {end:%d/%m/%y %H:%M}"
        return selected.mean(numeric_only=True), label

    def _change_step(self, step):
        if self._is_average_mode():
            if self.average_range is None:
                return
            shift = pd.Timedelta(minutes=self.READING_INTERVAL_MINUTES * step)
            start, end = self.average_range
            self._set_average_range(start + shift, end + shift)
        else:
            if self.load_bounds is not None:
                for asset in self.charts:
                    if asset not in self.frozen_assets:
                        self._step_asset(asset, step)
            self.current_index = self._clamp_index(self.current_index + step)
        self._refresh()

    def _clamp_index(self, index):
        return max(0, min(len(self.data) - 1, index))

    def _asset_mask(self, asset):
        if asset not in self.asset_masks:
            self.asset_masks[asset] = load_region_mask(
                self.data, self.asset_load_columns[asset], self.load_bounds
            ).to_numpy()
        return self.asset_masks[asset]

    def _asset_position(self, asset):
        """Return the row shown by a load-filtered pane in exact-time mode."""
        if self.data.empty:
            return None
        if asset not in self.asset_positions:
            self.asset_positions[asset] = nearest_matching_position(
                self.timestamps,
                self._asset_mask(asset),
                self.timestamps[self.current_index],
            )
        return self.asset_positions[asset]

    def _next_matching_position(self, asset, step):
        """Move by step rows, then snap to the next match in that direction."""
        position = self._asset_position(asset)
        if position is None:
            return None
        matches = np.flatnonzero(self._asset_mask(asset))
        target = self._clamp_index(position + step)
        if step > 0:
            candidates = matches[matches >= max(target, position + 1)]
            return int(candidates[0]) if len(candidates) else None
        candidates = matches[matches <= min(target, position - 1)]
        return int(candidates[-1]) if len(candidates) else None

    def _step_asset(self, asset, step):
        position = self._next_matching_position(asset, step)
        if position is not None:
            self.asset_positions[asset] = position

    def _reset_asset_positions(self):
        self.asset_positions = {
            asset: position
            for asset, position in self.asset_positions.items()
            if asset in self.frozen_assets
        }

    def _jump_to_day(self):
        selected_date = (
            self.date_input.date().year(),
            self.date_input.date().month(),
            self.date_input.date().day(),
        )
        matching_indices = [
            index
            for index, timestamp in enumerate(self.data.index)
            if (timestamp.year, timestamp.month, timestamp.day) == selected_date
        ]
        if not matching_indices:
            self.date_status_label.setText("No readings for this day.")
            return

        self.current_index = matching_indices[0]
        self._reset_asset_positions()
        if self._is_average_mode() and self.average_range is not None:
            start, end = self.average_range
            new_start = self.timestamps[self.current_index]
            self._set_average_range(new_start, new_start + (end - start))
        self._refresh()

    def set_load_region(self, bounds):
        if bounds == self.load_bounds:
            return
        self.load_bounds = bounds
        self.asset_masks = {}
        self._reset_asset_positions()
        self._refresh()

    def _toggle_asset_freeze(self, asset, frozen):
        freeze_button = self.freeze_buttons[asset]
        freeze_button.setText("Unfreeze" if frozen else "Freeze")

        if frozen:
            self.frozen_assets.add(asset)
            return

        self.frozen_assets.discard(asset)
        self.asset_positions.pop(asset, None)
        reading, timestamp = self._current_view(asset)
        self._refresh_asset(asset, reading, timestamp)

    def _refresh(self):
        self.date_status_label.clear()
        has_readings = not self.data.empty and bool(self.tags)
        reading, timestamp = self._current_view()
        average = self._is_average_mode()

        if average and self.average_range is not None:
            date_value = self.average_range[0]
        elif not average and timestamp is not None:
            date_value = timestamp
        else:
            date_value = None
        if date_value is not None:
            self.date_input.setDate(
                QDate(date_value.year, date_value.month, date_value.day)
            )

        for asset in self.charts:
            if asset not in self.frozen_assets:
                asset_reading, asset_timestamp = self._current_view(asset)
                self._refresh_asset(asset, asset_reading, asset_timestamp)

        if not average:
            self.time_status_label.clear()
        elif self.average_range is not None:
            count = len(self._average_selection())
            self.time_status_label.setText(
                "Averaging matching readings separately for each unit."
                if self.load_bounds is not None and count
                else f"Averaging {count} reading{'s' if count != 1 else ''}."
                if count
                else "No readings in the selected range."
            )

        if average and self.average_range is not None:
            start, end = self.average_range
            can_step_back = start > self.timestamps.min()
            can_step_forward = end < self.timestamps.max()
        elif average:
            can_step_back = can_step_forward = False
        elif self.load_bounds is not None:
            active_assets = [
                asset for asset in self.charts
                if asset not in self.frozen_assets
            ]
            can_step_back = any(
                self._next_matching_position(asset, -1) is not None
                for asset in active_assets
            )
            can_step_forward = any(
                self._next_matching_position(asset, 1) is not None
                for asset in active_assets
            )
        else:
            can_step_back = self.current_index > 0
            can_step_forward = self.current_index < len(self.data) - 1

        self.date_input.setEnabled(has_readings)
        self.jump_button.setEnabled(has_readings)
        for button in (
            self.backward_button,
            self.backward_hour_button,
            self.backward_day_button,
        ):
            button.setEnabled(has_readings and can_step_back)
        for button in (
            self.forward_button,
            self.forward_hour_button,
            self.forward_day_button,
        ):
            button.setEnabled(has_readings and can_step_forward)

    def _refresh_asset(self, asset, reading, timestamp):
        chart = self.charts[asset]
        label = "Enfield" if asset == "Enfield" else f"Unit {asset}"
        if reading is not None:
            channel_tags = self.asset_channel_tags[asset]
            if channel_tags:
                channel_values = reading[channel_tags].tolist()
                chart.plot_reading(channel_tags, channel_values, timestamp)
            else:
                chart.show_empty(
                    f"No sensor-channel readings for {label}."
                )
            self.short_infos[asset].set_info(
                label,
                timestamp,
                reading[channel_tags].tolist(),
                reading.get(self.asset_load_columns[asset]),
            )
        else:
            if self.load_bounds is not None:
                message = (
                    f"Load data unavailable for {label}."
                    if self.asset_load_columns[asset] not in self.data.columns
                    else f"No readings match the load region for {label}."
                )
            else:
                message = f"No sensor-channel readings for {label}."
            chart.show_empty(message)
            self.short_infos[asset].set_info(
                label,
                "No matching reading" if self.load_bounds is not None
                else "No timestamp available",
                [],
            )
        self._style_dashboard_chart(chart)

    @staticmethod
    def _style_dashboard_chart(chart):
        chart.axes.set_facecolor("#F4F9FE")
        chart.axes.spines["polar"].set_color("#BDD2ED")
        chart.axes.grid(color="#D6E4F3", linewidth=0.8)
        chart.axes.tick_params(axis="y", colors="#6C88A8", labelsize=6)
        chart.axes.tick_params(axis="x", colors="#1A5EAA", pad=4)
        chart.draw_idle()
