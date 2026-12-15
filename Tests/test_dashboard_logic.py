"""Logic tests for the dashboard page.

Each test must have a docstring describing what it checks.
"""

import os
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication

from pages.dashboard import DashboardPage
from pages.date_time_utils import as_qdatetime

PI_DATA_FILE = Path(__file__).resolve().parent.parent / "Data" / "PIData.csv"
# A fixed day keeps the tests repeatable while PIData.csv keeps growing.
# It has all 288 readings and varying, gap-free loads for every unit.
TEST_DAY = "2025-01-14"


def load_day_data(day=TEST_DAY):
    """Return one day of real readings from PIData.csv."""
    data = pd.read_csv(PI_DATA_FILE, index_col="Date", parse_dates=["Date"])
    return data.loc[day].copy()


class TestDashboardLogic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.day_data = load_day_data()

    def make_page(self, data):
        page = DashboardPage(data)

        def dispose_page():
            page.close()
            page.deleteLater()
            QCoreApplication.sendPostedEvents(
                None, QEvent.Type.DeferredDelete
            )
            self.app.processEvents()

        self.addCleanup(dispose_page)
        return page

    def make_day_page(self):
        """Create a dashboard page loaded with the real test day."""
        return self.make_page(self.day_data.copy())

    def set_average_range(self, page, start, end):
        page.start_time_input.setDateTime(as_qdatetime(pd.Timestamp(start)))
        page.end_time_input.setDateTime(as_qdatetime(pd.Timestamp(end)))
        page.apply_time_button.click()


if __name__ == "__main__":
    unittest.main()
