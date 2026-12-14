"""Shared date/time inputs, conversion, and range setup for application pages."""

import pandas as pd

from PySide6.QtCore import QDate, QDateTime, QPoint, Qt, QTime, Signal
from PySide6.QtWidgets import (
    QCalendarWidget,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QWidget,
)

from pages.calendar_style import use_normal_weekend_color_on_calendar


def as_qdatetime(timestamp):
    """Convert a pandas timestamp to a Qt date/time value."""
    return QDateTime(
        QDate(timestamp.year, timestamp.month, timestamp.day),
        QTime(timestamp.hour, timestamp.minute, timestamp.second),
    )


def input_timestamp(time_input):
    """Return a date/time widget's value as a UTC pandas timestamp."""
    value = time_input.dateTime().toString("yyyy-MM-dd HH:mm:ss")
    return pd.Timestamp(value, tz="UTC")


def configure_time_inputs(
    timestamps,
    start_input,
    end_input,
    exact_time_input=None,
):
    """Set available bounds and the initial one-hour time range."""
    inputs = [start_input, end_input]
    if exact_time_input is not None:
        inputs.append(exact_time_input)

    if timestamps.empty:
        now = QDateTime.currentDateTime()
        for time_input in inputs:
            time_input.setDateTime(now)
        return

    earliest = timestamps.min().tz_convert(None)
    latest = timestamps.max().tz_convert(None)
    minimum = as_qdatetime(earliest)
    maximum = as_qdatetime(latest)
    for time_input in inputs:
        time_input.setDateTimeRange(minimum, maximum)

    start = max(earliest, latest - pd.Timedelta(hours=1))
    start_input.setDateTime(as_qdatetime(start))
    end_input.setDateTime(maximum)
    if exact_time_input is not None:
        exact_time_input.setDateTime(maximum)


class _DateTimeLineEdit(QLineEdit):
    sectionStepRequested = Signal(int)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            step = 1 if event.key() == Qt.Key.Key_Up else -1
            self.sectionStepRequested.emit(step)
            event.accept()
            return
        super().keyPressEvent(event)


class DateTimeInput(QWidget):
    """Directly editable date/time field with calendar and section stepping."""

    dateTimeChanged = Signal()
    DISPLAY_FORMAT = "dd/MM/yyyy HH:mm"
    ISO_FORMAT = "yyyy-MM-dd HH:mm"

    def __init__(self):
        super().__init__()
        self._minimum = QDateTime()
        self._maximum = QDateTime()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self.editor = _DateTimeLineEdit()
        self.editor.textChanged.connect(
            lambda *_: self.dateTimeChanged.emit()
        )
        self.editor.setPlaceholderText(self.DISPLAY_FORMAT)
        self.editor.setMaxLength(len("dd/MM/yyyy HH:mm"))
        self.editor.setMinimumWidth(150)
        self.editor.setToolTip(
            "Type or paste dd/MM/yyyy HH:mm or yyyy-MM-dd HH:mm. "
            "Use Up/Down to adjust the field at the cursor."
        )
        self.editor.editingFinished.connect(self._normalize_input)
        self.editor.sectionStepRequested.connect(self._step_current_section)
        layout.addWidget(self.editor, 1)

        self.calendar_button = QPushButton("Date")
        self.calendar_button.setToolTip("Choose a date from the calendar")
        self.calendar_button.clicked.connect(self._show_calendar)
        layout.addWidget(self.calendar_button)

        self.calendar = QCalendarWidget(self)
        self.calendar.setWindowFlags(Qt.WindowType.Popup)
        self.calendar.clicked.connect(self._select_date)
        use_normal_weekend_color_on_calendar(self.calendar)

    @classmethod
    def _parse(cls, text):
        for date_format in (cls.DISPLAY_FORMAT, cls.ISO_FORMAT):
            value = QDateTime.fromString(text.strip(), date_format)
            if value.isValid():
                return value
        return QDateTime()

    def dateTime(self):
        return self._parse(self.editor.text())

    def isValid(self):
        value = self.dateTime()
        return (
            value.isValid()
            and (not self._minimum.isValid() or value >= self._minimum)
            and (not self._maximum.isValid() or value <= self._maximum)
        )

    def commit(self):
        self._normalize_input()
        return self.isValid()

    def setDateTime(self, value):
        if not value.isValid():
            self.editor.clear()
            return
        if self._minimum.isValid() and value < self._minimum:
            value = self._minimum
        if self._maximum.isValid() and value > self._maximum:
            value = self._maximum
        self.editor.setText(value.toString(self.DISPLAY_FORMAT))
        self.calendar.setSelectedDate(value.date())

    def setDateTimeRange(self, minimum, maximum):
        self._minimum = minimum
        self._maximum = maximum
        if minimum.isValid():
            self.calendar.setMinimumDate(minimum.date())
        if maximum.isValid():
            self.calendar.setMaximumDate(maximum.date())

        value = self.dateTime()
        if value.isValid():
            self.setDateTime(value)

    def _normalize_input(self):
        if self.isValid():
            self.setDateTime(self.dateTime())

    def _show_calendar(self):
        value = self.dateTime()
        if value.isValid():
            selected_date = value.date()
        else:
            selected_date = QDate.currentDate()
        self.calendar.setSelectedDate(selected_date)
        self.calendar.move(
            self.calendar_button.mapToGlobal(
                QPoint(0, self.calendar_button.height())
            )
        )
        self.calendar.show()

    def _select_date(self, date):
        value = self.dateTime()
        time = value.time() if value.isValid() else QTime(0, 0)
        self.setDateTime(QDateTime(date, time))
        self.calendar.hide()

    def _step_current_section(self, step):
        value = self.dateTime()
        if not value.isValid():
            return

        position = self.editor.cursorPosition()
        if position < 3:
            new_value = QDateTime(value.date().addDays(step), value.time())
        elif position < 6:
            new_value = QDateTime(value.date().addMonths(step), value.time())
        elif position < 11:
            new_value = QDateTime(value.date().addYears(step), value.time())
        elif position < 14:
            new_value = value.addSecs(step * 60 * 60)
        else:
            new_value = value.addSecs(step * 60)

        if (
            (self._minimum.isValid() and new_value < self._minimum)
            or (self._maximum.isValid() and new_value > self._maximum)
        ):
            return

        self.setDateTime(new_value)
        self.editor.setCursorPosition(position)
