"""Helpers for setting up dashboard tests."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd
from matplotlib.collections import PathCollection
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtWidgets import QApplication, QLabel

from pages.dashboard import DashboardPage
from pages.date_time_utils import as_qdatetime
from pages.load_region import LOAD_REGIONS


class TestDashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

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

    @staticmethod
    def sample_data():
        index = pd.to_datetime(
            [
                "2025-01-01 00:00",
                "2025-01-01 00:05",
                "2025-01-02 00:00",
            ]
        )
        return pd.DataFrame(
            {
                "U6_CT101": [10, 11, 12],
                "U7_CT101": [20, 21, 22],
                "U8_CT101": [30, 31, 32],
                "ENF_CT101": [40, 41, 42],
                "U6Load": [101, 102, 103.5],
                "U7Load": [201, 202, 203.5],
                "U8Load": [301, 302, 303.5],
                "EnfieldLoad": [401, 402, 403.5],
            },
            index=index,
        )

    def test_load_values_match_the_selected_reading(self):
        page = self.make_page(self.sample_data())
        expected_loads = {
            "Enfield": "403.5 MW",
            6: "103.5 MW",
            7: "203.5 MW",
            8: "303.5 MW",
        }

        for asset, expected_load in expected_loads.items():
            with self.subTest(asset=asset):
                self.assertEqual(
                    page.short_infos[asset].load_value.text(),
                    expected_load,
                )

        page.backward_button.click()

        self.assertEqual(
            page.short_infos[6].load_value.text(),
            "102.0 MW",
        )

    def test_load_region_uses_nearest_matching_reading_per_unit(self):
        data = self.sample_data()
        data["U6Load"] = [10, 200, 300]
        data["U7Load"] = [200, 10, 300]
        page = self.make_page(data)
        page.set_load_region(dict(LOAD_REGIONS)["10-200 MW"])

        self.assertEqual(page.short_infos[6].load_value.text(), "10.0 MW")
        self.assertEqual(page.short_infos[7].load_value.text(), "10.0 MW")
        self.assertEqual(page.short_infos[6].datetime_value.text(), "01/01/25 00:00")
        self.assertEqual(page.short_infos[7].datetime_value.text(), "01/01/25 00:05")
        self.assertEqual(page.short_infos[8].load_value.text(), "N/A")

        page.freeze_buttons[6].click()
        page.set_load_region(dict(LOAD_REGIONS)["200-250 MW"])
        self.assertEqual(page.short_infos[6].load_value.text(), "10.0 MW")
        page.freeze_buttons[6].click()
        self.assertEqual(page.short_infos[6].load_value.text(), "200.0 MW")

    def test_load_region_filters_average_independently_per_unit(self):
        data = self.sample_data()
        data["U6Load"] = [10, 200, 20]
        data["U7Load"] = [200, 10, 20]
        page = self.make_page(data)
        page.mode_selector.setCurrentText("Average range")
        self.set_average_range(page, "2025-01-01 00:00", "2025-01-02 00:00")
        page.set_load_region(dict(LOAD_REGIONS)["10-200 MW"])

        self.assertEqual(page.charts[6].axes.lines[0].get_ydata().tolist(), [11, 11])
        self.assertEqual(page.charts[7].axes.lines[0].get_ydata().tolist(), [21.5, 21.5])
        self.assertEqual(page.short_infos[8].load_value.text(), "N/A")

    def test_load_region_arrows_step_each_pane_to_its_next_match(self):
        index = pd.date_range("2025-01-01", periods=30, freq="5min")
        u6_load = [0.0] * 30
        u7_load = [0.0] * 30
        for row in (0, 3, 20):
            u6_load[row] = 100.0 + row
        for row in (5, 29):
            u7_load[row] = 150.0 + row
        data = pd.DataFrame(
            {
                "U6_CT101": range(30),
                "U7_CT101": range(30),
                "U6Load": u6_load,
                "U7Load": u7_load,
            },
            index=index,
        )
        page = self.make_page(data)
        page.set_load_region(dict(LOAD_REGIONS)["10-200 MW"])

        def positions():
            return page.asset_positions[6], page.asset_positions[7]

        self.assertEqual(positions(), (20, 29))
        self.assertEqual(page.short_infos[6].load_value.text(), "120.0 MW")

        page.backward_button.click()
        self.assertEqual(positions(), (3, 5))
        self.assertEqual(page.short_infos[7].load_value.text(), "155.0 MW")
        self.assertEqual(page.short_infos[7].datetime_value.text(), "01/01/25 00:25")

        page.backward_button.click()
        self.assertEqual(positions(), (0, 5))
        self.assertFalse(page.backward_hour_button.isEnabled())

        page.forward_hour_button.click()
        self.assertEqual(positions(), (20, 29))
        self.assertFalse(page.forward_button.isEnabled())

        page.backward_hour_button.click()
        self.assertEqual(positions(), (3, 5))

        page.freeze_buttons[7].click()
        page.forward_button.click()
        self.assertEqual(positions(), (20, 5))

        page.set_load_region(None)
        self.assertEqual(page.short_infos[6].load_value.text(), "0.0 MW")

    def test_step_arrows_use_icons_and_keep_accessible_names(self):
        page = self.make_page(self.sample_data())

        for button, accessible_name in (
            (page.backward_button, "Back 5 min"),
            (page.forward_button, "Forward 5 min"),
        ):
            with self.subTest(accessible_name=accessible_name):
                self.assertEqual(button.text(), "")
                self.assertFalse(button.icon().isNull())
                self.assertEqual(button.accessibleName(), accessible_name)

    def test_date_controls_align_vertically_with_step_arrows(self):
        page = self.make_page(self.sample_data())
        page.resize(1200, 900)
        page.show()
        self.app.processEvents()

        arrow_center = page.backward_button.mapTo(
            page, page.backward_button.rect().center()
        ).y()
        date_center = page.date_input.mapTo(
            page, page.date_input.rect().center()
        ).y()
        jump_center = page.jump_button.mapTo(
            page, page.jump_button.rect().center()
        ).y()

        self.assertGreaterEqual(arrow_center - date_center, 1)
        self.assertLessEqual(arrow_center - date_center, 3)
        self.assertEqual(date_center, jump_center)

        title_alignments = {
            label.text(): label.alignment()
            for label in page.findChildren(QLabel)
            if label.text() in ("Step back/forward", "Jump to date")
        }
        for title in ("Step back/forward", "Jump to date"):
            self.assertTrue(
                title_alignments[title] & Qt.AlignmentFlag.AlignHCenter
            )

    def test_calendar_weekend_dates_use_the_normal_text_color(self):
        page = self.make_page(self.sample_data())
        calendar = page.date_input.calendarWidget()
        expected_color = "#23364b"

        for day in (Qt.DayOfWeek.Saturday, Qt.DayOfWeek.Sunday):
            with self.subTest(day=day):
                self.assertEqual(
                    calendar.weekdayTextFormat(day)
                    .foreground()
                    .color()
                    .name(),
                    expected_color,
                )

    def test_radar_diagrams_plot_sensor_channels_but_not_load(self):
        page = self.make_page(self.sample_data())
        expected_channel_values = {
            "Enfield": 42,
            6: 12,
            7: 22,
            8: 32,
        }

        for asset, expected_value in expected_channel_values.items():
            with self.subTest(asset=asset):
                chart = page.charts[asset]
                self.assertEqual(chart.radial_maximum, 1000)
                self.assertEqual(chart.axes.get_rmax(), 1000)
                labels = [
                    label.get_text()
                    for label in chart.axes.get_xticklabels()
                ]
                self.assertEqual(labels, ["CT101"])
                self.assertEqual(
                    chart.axes.lines[0].get_ydata().tolist(),
                    [expected_value, expected_value],
                )
                markers = next(
                    collection
                    for collection in chart.axes.collections
                    if isinstance(collection, PathCollection)
                )
                self.assertLess(markers.get_sizes()[0], 36)
                self.assertLess(max(markers.get_facecolors()[0][:3]), 0.7)

    def test_channels_count_valid_nonzero_sensor_readings_only(self):
        index = pd.to_datetime(["2025-01-01 00:00", "2025-01-01 00:05"])
        data = pd.DataFrame(
            {
                "U6_CT101": [10, 0],
                "U6_CT102": [0, 5],
                "U6_CT103": [float("nan"), -1],
                "U6_CT104": [float("inf"), float("inf")],
                "U6Load": [500, 220],
            },
            index=index,
        )
        page = self.make_page(data)

        # I have mnodified these values so that they reflect what I want to happen dont change them
        self.assertEqual(page.short_infos[6].channels_value.text(), "1/4")
        self.assertEqual(page.short_infos[6].load_value.text(), "220.0 MW")

        page.backward_button.click()

        self.assertEqual(page.short_infos[6].channels_value.text(), "2/4")

    def test_freezing_one_pane_and_unfreezing_catches_up(self):
        page = self.make_page(self.sample_data())
        page.backward_button.click()
        freeze_button = page.freeze_buttons[6]
        frozen_load = page.short_infos[6].load_value.text()
        frozen_timestamp = page.short_infos[6].datetime_value.text()

        freeze_button.click()

        self.assertTrue(freeze_button.isChecked())
        page.forward_button.click()

        self.assertEqual(page.current_index, 2)
        self.assertEqual(page.short_infos[6].load_value.text(), frozen_load)
        self.assertEqual(
            page.short_infos[6].datetime_value.text(),
            frozen_timestamp,
        )
        self.assertEqual(page.short_infos[7].load_value.text(), "203.5 MW")
        self.assertEqual(
            page.short_infos[7].datetime_value.text(),
            "02/01/25 00:00",
        )

        freeze_button.click()

        self.assertFalse(freeze_button.isChecked())
        self.assertEqual(page.short_infos[6].load_value.text(), "103.5 MW")
        self.assertEqual(
            page.short_infos[6].datetime_value.text(),
            "02/01/25 00:00",
        )

    def set_average_range(self, page, start, end):
        page.start_time_input.setDateTime(as_qdatetime(pd.Timestamp(start)))
        page.end_time_input.setDateTime(as_qdatetime(pd.Timestamp(end)))
        page.apply_time_button.click()

    def test_average_range_applies_to_unfrozen_panes_only(self):
        page = self.make_page(self.sample_data())
        page.freeze_buttons[7].click()

        page.mode_selector.setCurrentText("Average range")
        self.set_average_range(page, "2025-01-01 00:00", "2025-01-01 00:05")

        self.assertEqual(
            page.charts[6].axes.lines[0].get_ydata().tolist(),
            [10.5, 10.5],
        )
        self.assertEqual(page.short_infos[6].load_value.text(), "101.5 MW")
        self.assertEqual(
            page.short_infos[6].datetime_value.text(),
            "Avg 01/01/25 00:00 to 01/01/25 00:05",
        )
        self.assertEqual(page.time_status_label.text(), "Averaging 2 readings.")
        self.assertEqual(page.short_infos[7].load_value.text(), "203.5 MW")

        page.freeze_buttons[7].click()
        self.assertEqual(page.short_infos[7].load_value.text(), "201.5 MW")

        page.mode_selector.setCurrentText("Exact time")
        self.assertEqual(page.short_infos[6].load_value.text(), "103.5 MW")

    def test_step_buttons_shift_the_average_window(self):
        page = self.make_page(self.sample_data())
        page.mode_selector.setCurrentText("Average range")
        self.set_average_range(page, "2025-01-01 00:00", "2025-01-01 00:05")
        self.assertFalse(page.backward_button.isEnabled())

        page.forward_button.click()

        self.assertEqual(
            page.average_range,
            (
                pd.Timestamp("2025-01-01 00:05", tz="UTC"),
                pd.Timestamp("2025-01-01 00:10", tz="UTC"),
            ),
        )
        self.assertEqual(
            page.end_time_input.dateTime().toString("yyyy-MM-dd HH:mm"),
            "2025-01-01 00:10",
        )
        self.assertEqual(page.short_infos[6].load_value.text(), "102.0 MW")
        self.assertEqual(page.time_status_label.text(), "Averaging 1 reading.")
