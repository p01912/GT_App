"""Shared formatting for date-picker calendar popups."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QTextCharFormat
from PySide6.QtWidgets import QCalendarWidget, QDateTimeEdit


def use_normal_weekend_color(date_input: QDateTimeEdit):
    """Keep weekends the same color as weekdays in the popup calendar."""
    use_normal_weekend_color_on_calendar(date_input.calendarWidget())


def use_normal_weekend_color_on_calendar(calendar: QCalendarWidget):
    """Keep weekends the same color as weekdays in a calendar widget."""
    text_format = QTextCharFormat()
    text_format.setForeground(QColor("#23364B"))
    for day in (Qt.DayOfWeek.Saturday, Qt.DayOfWeek.Sunday):
        calendar.setWeekdayTextFormat(day, text_format)
