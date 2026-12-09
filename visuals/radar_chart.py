"""Reusable polar chart for comparing tag readings at one timestamp."""

import itertools
import math
import re

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Signal


class RadarChart(FigureCanvasQTAgg):
    """Render a polar chart of numeric tag values."""

    clicked = Signal(str)
    DEFAULT_RADIAL_MAX = 1000
    MAX_RADIAL_MAX = 1_000_000_000
    SERIES_COLORS = (
        "#003DA5",
        "#00A5A8",
        "#F39C12",
        "#D55E00",
        "#7A68B5",
        "#2CA02C",
        "#C44E52",
        "#17A2B8",
    )

    def __init__(self, asset_name=None, parent=None):
        self.asset_name = asset_name
        self.figure = Figure()
        self.axes = self.figure.add_subplot(111, projection="polar")
        super().__init__(self.figure)
        if parent is not None:
            self.setParent(parent)

        self.radial_maximum = self.DEFAULT_RADIAL_MAX
        self.axes.set_rlim(0, self.radial_maximum)

    def set_radial_maximum(self, maximum: int):
        if not 1 <= maximum <= self.MAX_RADIAL_MAX:
            raise ValueError(
                f"Radial maximum must be between 1 and {self.MAX_RADIAL_MAX}."
            )
        self.radial_maximum = maximum
        self.axes.set_rlim(0, self.radial_maximum)
        self.draw_idle()

    def show_empty(self, message):
        self.axes.clear()
        self._style_axes()
        self.axes.set_rlim(0, self.radial_maximum)
        self.axes.text(
            0.5,
            0.5,
            message,
            horizontalalignment="center",
            verticalalignment="center",
            transform=self.axes.transAxes,
        )
        self.axes.set_xticks([])
        self.axes.set_yticks([])
        self.draw_idle()

    def mousePressEvent(self, event):
        self.clicked.emit(str(self.asset_name))
        super().mousePressEvent(event)

    def plot_reading(self, labels, values, timestamp):
        valid_readings = []
        for label, value in zip(labels, values):
            try:
                numeric_value = float(value)
            except (TypeError, ValueError):
                continue
            if math.isfinite(numeric_value):
                valid_readings.append((label, numeric_value))

        self.axes.clear()
        self._style_axes()
        self.axes.set_rlim(0, self.radial_maximum)
        if not valid_readings:
            self.show_empty("No numeric readings to display.")
            return

        valid_labels = []
        for label, _ in valid_readings:
            label = str(label)
            ct_label = re.search(r"CT\d+", label, re.IGNORECASE)
            if ct_label:
                valid_labels.append(ct_label.group().upper())
            else:
                valid_labels.append(re.split(r"[-_]", label)[-1])
        valid_values = [value for _, value in valid_readings]
        angles = self._channel_angles(len(valid_readings))
        closed_angles = angles + angles[:1]
        closed_values = valid_values + valid_values[:1]

        self.axes.plot(
            closed_angles,
            closed_values,
            alpha=0.6,
        )
        self.axes.fill(closed_angles, closed_values, alpha=0.12)
        self._plot_markers(angles, valid_values, "#003DA5")
        self.axes.set_xticks(angles)
        self.axes.set_xticklabels(
            valid_labels,
            fontsize=self._channel_label_size(len(valid_labels)),
        )
        self._rotate_channel_labels(angles)
        self.axes.set_rlabel_position(0)
        self.draw_idle()

    def plot_series(self, labels, series_values):
        """Plot several named label/value series on the same polar chart."""
        valid_labels = []
        for label in labels:
            label = str(label)
            ct_label = re.search(r"CT\d+", label, re.IGNORECASE)
            if ct_label:
                valid_labels.append(ct_label.group().upper())
            else:
                valid_labels.append(re.split(r"[-_]", label)[-1])

        self.axes.clear()
        self._style_axes()
        self.axes.set_rlim(0, self.radial_maximum)
        if not valid_labels:
            self.show_empty("No numeric readings to display.")
            return

        angles = self._channel_angles(len(valid_labels))
        closed_angles = angles + angles[:1]
        colors = itertools.cycle(self.SERIES_COLORS)

        for name, values in series_values:
            valid_values = []
            for value in values:
                try:
                    numeric_value = float(value)
                except (TypeError, ValueError):
                    numeric_value = float("nan")
                valid_values.append(numeric_value)
            closed_values = valid_values + valid_values[:1]
            color = next(colors)
            self.axes.plot(
                closed_angles,
                closed_values,
                linewidth=2,
                label=name,
                color=color,
                alpha=0.6,
            )
            self.axes.fill(
                closed_angles,
                closed_values,
                alpha=0.08,
                color=color,
            )
            self._plot_markers(angles, valid_values, color)

        self.axes.set_xticks(angles)
        self.axes.set_xticklabels(
            valid_labels,
            fontsize=self._channel_label_size(len(valid_labels)),
        )
        self._rotate_channel_labels(angles)
        self.axes.set_rlabel_position(0)
        self.draw_idle()

    @staticmethod
    def _channel_angles(count):
        step = 2 * math.pi / count
        return [
            (index + 0.5) * step
            for index in range(count)
        ]

    @staticmethod
    def _channel_label_size(count):
        return 6 if count >= 16 else 8

    def _rotate_channel_labels(self, angles):
        for label, angle in zip(self.axes.get_xticklabels(), angles):
            rotation = math.degrees(angle) % 180 - 90
            label.set_rotation(rotation)
            label.set_rotation_mode("anchor")

    def _plot_markers(self, angles, values, color):
        self.axes.scatter(
            angles,
            values,
            s=14,
            color=color,
            edgecolors="#002B73",
            linewidths=0.5,
            zorder=3,
        )

    def _style_axes(self):
        self.axes.set_position([0.16, 0.12, 0.68, 0.64])
        self.axes.set_facecolor("#FBFCFE")
        self.axes.spines["polar"].set_color("#B9C8D7")
        self.axes.grid(color="#DCE5EE", linewidth=0.8)
        self.axes.tick_params(
            axis="y",
            colors="#77889A",
            labelsize=6,
            labelleft=False,
        )
        self.axes.tick_params(
            axis="x",
            colors="#34495E",
            pad=4,
        )
