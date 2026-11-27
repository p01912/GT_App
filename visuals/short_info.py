"""Compact information panel for the selected dashboard radar chart."""

import math

from PySide6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget


class Short_Info(QWidget):
    """Display summary information for a selected asset and timestamp."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("shortInfo")
        self.setStyleSheet(
            "#shortInfo {"
            " background-color: #F7F9FC;"
            " border: 1px solid #E4EAF1;"
            " border-radius: 8px;"
            "}"
            "QLabel { background: transparent; border: none; }"
        )
        self.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Expanding,
        )

        self._metric_layouts = []
        self.unit_value = self._add_metric("Unit")
        self.load_value = self._add_metric("Load")
        self.channels_value = self._add_metric("Channels")
        self.datetime_value = self._add_metric("DateTime")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)
        for metric_layout in self._metric_layouts:
            layout.addLayout(metric_layout, 1)

    def _add_metric(self, title):
        metric_layout = QVBoxLayout()
        metric_layout.setSpacing(2)

        title_label = QLabel(title)
        title_label.setStyleSheet(
            "font-size: 13px; font-weight: bold; color: #A0A7B2;"
        )
        value_label = QLabel()
        value_label.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #003DA5;"
        )
        value_label.setWordWrap(True)

        metric_layout.addWidget(title_label)
        metric_layout.addWidget(value_label)
        self._metric_layouts.append(metric_layout)
        return value_label

    def set_info(self, asset_name, timestamp, channel_values, load_value=None):
        """Update the panel for an asset at the current timestamp."""
        total_signals = len(channel_values)
        available_signals = 0

        for value in channel_values:
            try:
                numeric_value = float(value)
            except (TypeError, ValueError):
                continue
            if math.isfinite(numeric_value) and numeric_value != 0:
                available_signals += 1

        timestamp_text = (
            timestamp.strftime("%d/%m/%y %H:%M")
            if hasattr(timestamp, "strftime")
            else str(timestamp)
        )
        self.unit_value.setText(asset_name)
        try:
            numeric_load = float(load_value)
        except (TypeError, ValueError):
            load_text = "N/A"
        else:
            load_text = (
                f"{numeric_load:.1f} MW"
                if math.isfinite(numeric_load)
                else "N/A"
            )
        self.load_value.setText(load_text)
        self.channels_value.setText(
            f"{available_signals}/{total_signals}"
        )
        self.datetime_value.setText(timestamp_text)
