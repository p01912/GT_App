"""Scaffolding for comparison-page behavior tests."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from pages.date_time_utils import as_qdatetime
from pages.load_region import LOAD_REGIONS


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
                "U6_CT101": [10.0, 20.0, 30.0],
                "U6_CT102": [15.0, 25.0, 35.0],
                "U7_CT101": [40.0, 50.0, 60.0],
                "U7_CT102": [45.0, 55.0, 65.0],
            },
            index=index,
        )

    def test_exact_time_and_average_series_can_be_added(self):
        page = self.make_page()
        page.name_input.setText("Exact U6")
        page.unit_selector.setCurrentText("Unit 6")
        page.mode_selector.setCurrentText("Exact time")
        page.timestamp_input.setDateTime(
            as_qdatetime(pd.Timestamp("2025-01-01 00:05:00"))
        )
        page.add_button.click()

        self.assertEqual(page.series, [])
        self.assertIn("Apply the time selection", page.status_label.text())

        page.apply_time_button.click()
        page.add_button.click()

        self.assertEqual(len(page.series), 1)
        self.assertEqual(page.series[0]["values"], [20.0, 25.0])
        self.assertEqual(page.series_list.item(0).text(), "Exact U6")
        self.assertEqual(
            page.series_list.item(0).toolTip(),
            "Exact U6 - Unit 6 - 01/01/25 00:05",
        )
        self.assertEqual(page.chart.axes.lines[0].get_label(), "Exact U6")

        page.name_input.setText("Average U7")
        page.unit_selector.setCurrentText("Unit 7")
        page.mode_selector.setCurrentText("Average range")
        page.start_time_input.setDateTime(
            as_qdatetime(pd.Timestamp("2025-01-01 00:00:00"))
        )
        page.end_time_input.setDateTime(
            as_qdatetime(pd.Timestamp("2025-01-01 00:10:00"))
        )
        page.apply_time_button.click()
        page.add_button.click()

        self.assertEqual(len(page.series), 2)
        self.assertEqual(page.series[1]["values"], [50.0, 55.0])
        self.assertEqual(page.series_list.item(1).text(), "Average U7")
        self.assertEqual(
            page.series_list.item(1).toolTip(),
            "Average U7 - Unit 7 - Average 01/01/25 00:00 to 01/01/25 00:10",
        )
        self.assertEqual(
            [line.get_label() for line in page.chart.axes.lines],
            ["Exact U6", "Average U7"],
        )
        expected_colors = page.chart.SERIES_COLORS[:2]
        self.assertEqual(
            [
                page.series_list.item(row)
                .icon()
                .pixmap(page.series_list.iconSize())
                .toImage()
                .pixelColor(3, 9)
                .name()
                for row in range(page.series_list.count())
            ],
            [color.lower() for color in expected_colors],
        )
        self.assertEqual(
            [line.get_color() for line in page.chart.axes.lines],
            list(expected_colors),
        )
        self.assertIsNone(page.chart.axes.get_legend())

    def test_load_region_filters_nearest_and_average_by_selected_unit(self):
        data = self.sample_data()
        data["U6Load"] = [5, 10, 200]
        data["U7Load"] = [200, 201, 202]
        page = self.make_page(data)
        page.set_load_region(dict(LOAD_REGIONS)["10-200 MW"])
        page.add_button.click()
        self.assertEqual(page.series[0]["values"], [20.0, 25.0])
        self.assertIn("10-200 MW", page.series_list.item(0).toolTip())

        page.mode_selector.setCurrentText("Average range")
        page.apply_time_button.click()
        page.add_button.click()
        self.assertEqual(page.series[1]["values"], [20.0, 25.0])

        page.unit_selector.setCurrentText("Unit 7")
        page.add_button.click()
        self.assertEqual(len(page.series), 2)
        self.assertIn("No readings match", page.status_label.text())

        page.unit_selector.setCurrentText("Unit 8")
        data["U8_CT101"] = [1, 2, 3]
        page.add_button.click()
        self.assertIn("Load data is unavailable", page.status_label.text())

    def test_remove_series_updates_chart_and_enforces_limit(self):
        page = self.make_page()
        page.name_input.setText("U6")
        page.unit_selector.setCurrentText("Unit 6")

        for index in range(9):
            page.name_input.setText(f"U6 {index + 1}")
            page.add_button.click()

        self.assertEqual(len(page.series), 8)
        self.assertIn("maximum", page.status_label.text())

        page.series_list.setCurrentRow(0)
        page.remove_button.click()
        self.assertEqual(len(page.series), 7)
        self.assertEqual(
            page.series_list.item(0)
            .icon()
            .pixmap(page.series_list.iconSize())
            .toImage()
            .pixelColor(3, 9)
            .name(),
            page.chart.SERIES_COLORS[0].lower(),
        )
        self.assertEqual(
            page.chart.axes.lines[0].get_color(),
            page.chart.SERIES_COLORS[0],
        )

    def test_datetime_input_accepts_full_text_and_steps_time_sections(self):
        page = self.make_page()
        time_input = page.timestamp_input
        time_input.setDateTimeRange(
            as_qdatetime(pd.Timestamp("2025-01-01 00:00:00")),
            as_qdatetime(pd.Timestamp("2025-01-02 00:00:00")),
        )
        time_input.editor.setText("01/01/2025 00:05")
        time_input.editor.setCursorPosition(11)
        QTest.keyClick(time_input.editor, Qt.Key.Key_Up)
        self.assertEqual(
            time_input.dateTime().toString("yyyy-MM-dd HH:mm"),
            "2025-01-01 01:05",
        )

        time_input.editor.setCursorPosition(14)
        QTest.keyClick(time_input.editor, Qt.Key.Key_Down)
        self.assertEqual(
            time_input.dateTime().toString("yyyy-MM-dd HH:mm"),
            "2025-01-01 01:04",
        )

        time_input.editor.setText("2025-01-01 00:05")
        page.apply_time_button.click()
        page.add_button.click()
        self.assertEqual(page.series[0]["values"], [20.0, 25.0])

    def test_invalid_full_datetime_entry_is_reported(self):
        page = self.make_page()
        page.timestamp_input.editor.setText("not a date")
        page.apply_time_button.click()

        self.assertIn("valid date/time", page.status_label.text())
        page.add_button.click()

        self.assertEqual(page.series, [])

    def test_radial_axis_limit_is_editable_and_persists_across_plots(self):
        page = self.make_page()
        chart = page.chart
        self.assertEqual(chart.radial_maximum, 1000)

        chart.plot_reading(["U6_CT101"], [1200], "2025-01-01")
        self.assertEqual(chart.axes.get_rmax(), 1000)
        self.assertTrue(
            all(
                not label.get_visible()
                for label in chart.axes.get_yticklabels()
            )
        )

        chart.set_radial_maximum(1500)
        self.assertEqual(chart.axes.get_rmax(), 1500)

        chart.plot_series(["U6_CT101"], [("Graph", [1400])])
        self.assertEqual(chart.axes.get_rmax(), 1500)
        with self.assertRaises(ValueError):
            chart.set_radial_maximum(0)

    def test_sidebar_move_buttons_set_plot_order(self):
        page = self.make_page()
        for name, unit in (("First", "Unit 6"), ("Second", "Unit 7")):
            page.name_input.setText(name)
            page.unit_selector.setCurrentText(unit)
            page.add_button.click()

        self.assertTrue(page.move_up_button.isEnabled())
        self.assertFalse(page.move_down_button.isEnabled())
        page.move_up_button.click()

        self.assertEqual(
            [page.series_list.item(row).text() for row in range(2)],
            ["Second", "First"],
        )
        self.assertEqual(
            [line.get_label() for line in page.chart.axes.lines],
            ["Second", "First"],
        )
        self.assertEqual(
            [line.get_color() for line in page.chart.axes.lines],
            list(page.chart.SERIES_COLORS[:2]),
        )
        self.assertFalse(page.move_up_button.isEnabled())
        self.assertTrue(page.move_down_button.isEnabled())

        page.move_down_button.click()
        self.assertEqual(
            [line.get_label() for line in page.chart.axes.lines],
            ["First", "Second"],
        )
        self.assertTrue(page.move_up_button.isEnabled())
        self.assertFalse(page.move_down_button.isEnabled())

    def test_bring_selected_series_to_front(self):
        page = self.make_page()
        for name, unit in (
            ("First", "Unit 6"),
            ("Second", "Unit 7"),
            ("Third", "Unit 6"),
        ):
            page.name_input.setText(name)
            page.unit_selector.setCurrentText(unit)
            page.add_button.click()

        page.series_list.setCurrentRow(0)
        self.assertTrue(page.bring_to_front_button.isEnabled())
        page.bring_to_front_button.click()

        order = ["Second", "Third", "First"]
        self.assertEqual(
            [page.series_list.item(row).text() for row in range(3)],
            order,
        )
        self.assertEqual(
            [line.get_label() for line in page.chart.axes.lines],
            order,
        )
        self.assertEqual(
            [line.get_color() for line in page.chart.axes.lines],
            list(page.chart.SERIES_COLORS[:3]),
        )
        self.assertEqual(
            page.series_list.item(2).toolTip().split(" - ")[0],
            "First",
        )
        self.assertFalse(page.bring_to_front_button.isEnabled())
