"""Reusable polar chart for comparing tag readings at one timestamp."""

import math
import re
import itertools

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Signal


class RadarChart(FigureCanvasQTAgg):
    """Render a polar chart of numeric tag values."""

    clicked = Signal(str)

    def __init__(self, asset_name=None, parent=None):
        self.asset_name = asset_name
        self.figure = Figure()
        self.axes = self.figure.add_subplot(111, projection="polar")
        super().__init__(self.figure)
        if parent is not None:
            self.setParent(parent)

    def show_empty(self, message):
        self.axes.clear()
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
        angles = [
            index * 2 * math.pi / len(valid_readings)
            for index in range(len(valid_readings))
        ]
        closed_angles = angles + angles[:1]
        closed_values = valid_values + valid_values[:1]

        self.axes.plot(closed_angles, closed_values, marker="o")
        self.axes.fill(closed_angles, closed_values, alpha=0.25)
        self.axes.set_xticks(angles)
        self.axes.set_xticklabels(valid_labels, fontsize=8)
        self.axes.set_rlabel_position(0)
        self.figure.tight_layout()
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
        if not valid_labels:
            self.show_empty("No numeric readings to display.")
            return

        angles = [
            index * 2 * math.pi / len(valid_labels)
            for index in range(len(valid_labels))
        ]
        closed_angles = angles + angles[:1]
        colors = itertools.cycle(
            ("#003DA5", "#00A5A8", "#F39C12", "#D55E00",
             "#7A68B5", "#2CA02C", "#C44E52", "#17A2B8")
        )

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
                marker="o",
                linewidth=2,
                label=name,
                color=color,
            )
            self.axes.fill(
                closed_angles,
                closed_values,
                alpha=0.10,
                color=color,
            )

        self.axes.set_xticks(angles)
        self.axes.set_xticklabels(valid_labels, fontsize=8)
        self.axes.set_rlabel_position(0)
        self.axes.legend(
            loc="upper right",
            bbox_to_anchor=(1.25, 1.12),
            fontsize=8,
        )
        self.figure.tight_layout()
        self.draw_idle()
