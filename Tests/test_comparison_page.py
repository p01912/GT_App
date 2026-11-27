"""Scaffolding for comparison-page behavior tests."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication


class TestComparisonPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make_page(self, data=None):
        from pages.comparison import ComparisonPage

        page = ComparisonPage(data if data is not None else self.sample_data())

        def dispose_page():
            page.close()
            page.deleteLater()
            QCoreApplication.sendPostedEvents(
                None, QEvent.Type.DeferredDelete
            )
            self.app.processEvents()

        self.addCleanup(dispose_page)
        return page

    @staticmethod
    def sample_data():
        index = pd.date_range("2025-01-01", periods=3, freq="5min")
        return pd.DataFrame(
            {
                "U6Load": [100.0, 105.0, 110.0],
                "U7Load": [80.0, 82.5, 85.0],
            },
            index=index,
        )
