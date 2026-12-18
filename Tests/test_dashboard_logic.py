"""Logic tests for the dashboard, temperature playback and comparison pages, using real PI data.

Each test must have a docstring describing what it checks.
"""

import os
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd
from PySide6.QtCore import QCoreApplication, QDate, QEvent
from PySide6.QtWidgets import QApplication

from pages.comparison import ComparisonPage
from pages.dashboard import DashboardPage
from pages.date_time_utils import as_qdatetime
from pages.load_region import LOAD_REGIONS
from pages.temperature_playback import TemperaturePlaybackPage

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

    def test_newest_pi_reading_exists_and_is_not_all_zero(self):
        """Check today's latest five-minute reading exists and is not all zero."""
        expected_time = pd.Timestamp.now(tz="UTC").floor("5min")
        try:
            data = load_day_data(expected_time.strftime("%Y-%m-%d"))
        except KeyError:
            self.fail(f"No PI data found for {expected_time.date()}")

        self.assertIn(expected_time, data.index)
        reading = pd.to_numeric(data.loc[expected_time], errors="coerce").dropna()
        self.assertTrue((reading != 0).any(), "The latest reading is all zero or missing")

    def test_unit_7_radar_values_match_real_reading(self):
        """Check Unit 7's radar chart against the 14 January 2025 midnight reading."""
        page = self.make_day_page()
        page.jump_button.click()

        # All values: PIData.csv line 3746 (Date 2025-01-14 00:00:00+00:00),
        # columns U7_CT101 to U7_CT624 (the first 24 columns after Date).
        expected = {
            "CT101": 326.0632, "CT102": 325.0825,  # U7_CT101, U7_CT102
            "CT103": 325.321564, "CT104": 323.771179,  # U7_CT103, U7_CT104
            "CT205": 324.5601, "CT206": 324.0492,  # U7_CT205, U7_CT206
            "CT207": 326.288971, "CT208": 325.98053,  # U7_CT207, U7_CT208
            "CT309": 324.778259, "CT310": 320.1881,  # U7_CT309, U7_CT310
            "CT311": 318.8034, "CT312": 315.343353,  # U7_CT311, U7_CT312
            "CT413": 313.384674, "CT414": 313.1906,  # U7_CT413, U7_CT414
            "CT415": 313.5485, "CT416": 313.511078,  # U7_CT415, U7_CT416
            "CT517": 312.6928, "CT518": 316.6756,  # U7_CT517, U7_CT518
            "CT519": 320.2819, "CT520": 325.7171,  # U7_CT519, U7_CT520
            "CT621": 327.551178, "CT622": 325.786377,  # U7_CT621, U7_CT622
            "CT623": 326.127045, "CT624": 325.904266,  # U7_CT623, U7_CT624
        }
        chart = page.charts[7]

        self.assertEqual(page.short_infos[7].datetime_value.text(), "14/01/25 00:00")
        self.assertEqual(
            [label.get_text() for label in chart.axes.get_xticklabels()],
            list(expected),
        )
        self.assertEqual(
            chart.axes.lines[0].get_ydata().tolist(),
            list(expected.values()) + [expected["CT101"]],
        )

    def test_step_buttons_show_correct_real_radar_values(self):
        """Check each forward and backward step against real Unit 7 readings."""
        data = pd.concat([self.day_data, load_day_data("2025-01-15")])
        page = self.make_page(data)
        page.date_input.setDate(QDate(2025, 1, 14))
        page.jump_button.click()
        # 326.0632: PIData.csv line 3746, Date 2025-01-14 00:00, column U7_CT101
        self.assertEqual((page.short_infos[7].datetime_value.text(), page.charts[7].axes.lines[0].get_ydata()[0]), ("14/01/25 00:00", 326.0632))

        # Each value is column U7_CT101 in PIData.csv.
        steps = [
            (page.forward_button, page.backward_button, "14/01/25 00:05", 326.580627),  # line 3747, 2025-01-14 00:05
            (page.forward_hour_button, page.backward_hour_button, "14/01/25 01:00", 323.918121),  # line 3758, 2025-01-14 01:00
            (page.forward_day_button, page.backward_day_button, "15/01/25 00:00", 1009.94312),  # line 4034, 2025-01-15 00:00
        ]
        chart = page.charts[7]
        self.assertEqual(chart.axes.get_xticklabels()[0].get_text(), "CT101")

        for forward, backward, expected_time, expected_value in steps:
            with self.subTest(forward=forward.accessibleName()):
                self.assertTrue(forward.isEnabled())
                forward.click()
                self.assertEqual(page.short_infos[7].datetime_value.text(), expected_time)
                self.assertAlmostEqual(chart.axes.lines[0].get_ydata()[0], expected_value)

                self.assertTrue(backward.isEnabled())
                backward.click()
                self.assertEqual(page.short_infos[7].datetime_value.text(), "14/01/25 00:00")
                self.assertAlmostEqual(chart.axes.lines[0].get_ydata()[0], 326.0632)  # line 3746, 2025-01-14 00:00, U7_CT101

    def test_jump_to_date_moves_between_several_real_days(self):
        """Jump across three days and check each lands on that day's midnight reading."""
        data = pd.concat([load_day_data(day) for day in ("2025-01-13", "2025-01-14", "2025-01-15")])
        page = self.make_page(data)

        def shown():
            return (
                page.short_infos[7].datetime_value.text(),
                float(page.charts[7].axes.lines[0].get_ydata()[0]),
            )

        # The page opens on the newest reading, so no jump target is already shown.
        # 1007.76221: PIData.csv line 4321, Date 2025-01-15 23:55, column U7_CT101
        self.assertEqual(shown(), ("15/01/25 23:55", 1007.76221))

        # Each value is column U7_CT101 in PIData.csv.
        jumps = [
            (QDate(2025, 1, 13), ("13/01/25 00:00", 1015.07056)),  # line 3458, 2025-01-13 00:00
            (QDate(2025, 1, 15), ("15/01/25 00:00", 1009.94312)),  # line 4034, 2025-01-15 00:00
            (QDate(2025, 1, 14), ("14/01/25 00:00", 326.0632)),  # line 3746, 2025-01-14 00:00
        ]
        for date, expected in jumps:
            with self.subTest(date=date.toString("yyyy-MM-dd")):
                self.assertNotEqual(shown(), expected)
                page.date_input.setDate(date)
                page.jump_button.click()
                self.assertEqual(shown(), expected)

    def test_load_region_moves_to_nearest_matching_reading(self):
        """Choosing a load range moves Unit 7 to the nearest reading in that range."""
        # Unit 7 is in 300-350 MW at 06:30, 13:15 and 13:30 on 2025-01-14.
        cases = [
            # (hours after midnight, start shown, expected time, load, U7_CT101)
            # Start: line 3854, 2025-01-14 09:00, U7Load 426.173 (outside range).
            # 06:30 is 2.5 hours back and 13:15 is 4.25 hours ahead, so expect 06:30.
            # Expected: line 3824, 2025-01-14 06:30, U7Load 334.593, U7_CT101 1011.1684
            (9, "14/01/25 09:00", "426.2 MW", "14/01/25 06:30", "334.6 MW", 1011.1684),
            # Start: line 3866, 2025-01-14 10:00, U7Load 425.253 (outside range).
            # 06:30 is 3.5 hours back and 13:15 is 3.25 hours ahead, so expect 13:15.
            # Expected: line 3905, 2025-01-14 13:15, U7Load 322.92, U7_CT101 1018.16559
            (10, "14/01/25 10:00", "425.3 MW", "14/01/25 13:15", "322.9 MW", 1018.16559),
        ]
        for hours, start_time, start_load, expected_time, expected_load, expected_ct101 in cases:
            with self.subTest(start=start_time):
                page = self.make_day_page()
                page.jump_button.click()
                for _ in range(hours):
                    page.forward_hour_button.click()
                info = page.short_infos[7]
                self.assertEqual(
                    (info.datetime_value.text(), info.load_value.text()),
                    (start_time, start_load),
                )

                page.set_load_region(dict(LOAD_REGIONS)["300-350 MW"])

                self.assertEqual(
                    (info.datetime_value.text(), info.load_value.text()),
                    (expected_time, expected_load),
                )
                self.assertAlmostEqual(
                    page.charts[7].axes.lines[0].get_ydata()[0], expected_ct101
                )


    # Needs checking
    def test_load_region_step_buttons_only_search_in_their_direction(self):
        """With a load range active, each step jumps first and then searches only onward."""
        # Made-up data: three days of 5-minute readings where Unit 7 is off (0 MW)
        # except at the times below, where it is 100 MW (inside 10-200 MW).
        # Each button has a decoy reading closer to its target but on the wrong side.
        matching_times = [
            "2025-01-01 11:30",  # Back 1 day expected
            "2025-01-01 12:05",  # decoy: after the Back 1 day target
            "2025-01-02 10:40",  # Back 1 hour expected
            "2025-01-02 11:05",  # decoy: after the Back 1 hour target
            "2025-01-02 11:50",  # Back 5 min expected
            "2025-01-02 12:00",  # start
            "2025-01-02 12:55",  # Forward 5 min expected; decoy for Forward 1 hour
            "2025-01-02 13:10",  # Forward 1 hour expected
            "2025-01-03 11:55",  # decoy: before the Forward 1 day target
            "2025-01-03 12:30",  # Forward 1 day expected
        ]
        index = pd.date_range("2025-01-01", periods=3 * 288, freq="5min", tz="UTC")
        data = pd.DataFrame({"U7_CT101": range(len(index)), "U7Load": 0.0}, index=index)
        data.loc[pd.to_datetime(matching_times, utc=True), "U7Load"] = 100.0

        cases = [
            # (button name, target after the jump, expected reading)
            ("forward_button", "02/01/25 12:05", "02/01/25 12:55"),
            ("forward_hour_button", "02/01/25 13:00", "02/01/25 13:10"),
            ("forward_day_button", "03/01/25 12:00", "03/01/25 12:30"),
            ("backward_button", "02/01/25 11:55", "02/01/25 11:50"),
            ("backward_hour_button", "02/01/25 11:00", "02/01/25 10:40"),
            ("backward_day_button", "01/01/25 12:00", "01/01/25 11:30"),
        ]
        for button_name, target, expected_time in cases:
            with self.subTest(button=button_name, target=target):
                page = self.make_page(data.copy())
                page.date_input.setDate(QDate(2025, 1, 2))
                page.jump_button.click()
                for _ in range(12):
                    page.forward_hour_button.click()
                page.set_load_region(dict(LOAD_REGIONS)["10-200 MW"])
                info = page.short_infos[7]
                self.assertEqual(info.datetime_value.text(), "02/01/25 12:00")

                getattr(page, button_name).click()

                self.assertEqual(
                    (info.datetime_value.text(), info.load_value.text()),
                    (expected_time, "100.0 MW"),
                )

    def test_frozen_unit_keeps_its_reading_until_unfrozen(self):
        """Freezing Unit 7 holds its real reading while Unit 6 keeps moving."""
        page = self.make_day_page()
        page.jump_button.click()

        def shown(asset):
            return (
                page.short_infos[asset].datetime_value.text(),
                float(page.charts[asset].axes.lines[0].get_ydata()[0]),
            )

        # Line 3746, 2025-01-14 00:00: U7_CT101 326.0632, U6_CT101 331.641
        self.assertEqual(shown(7), ("14/01/25 00:00", 326.0632))
        self.assertEqual(shown(6), ("14/01/25 00:00", 331.641))

        freeze_button = page.freeze_buttons[7]
        freeze_button.click()
        self.assertEqual((freeze_button.isChecked(), freeze_button.text()), (True, "Unfreeze"))

        page.forward_hour_button.click()

        # Unit 7 stays on line 3746; Unit 6 moves to line 3758, 2025-01-14 01:00, U6_CT101 330.134247
        self.assertEqual(shown(7), ("14/01/25 00:00", 326.0632))
        self.assertEqual(shown(6), ("14/01/25 01:00", 330.134247))

        freeze_button.click()

        # Unit 7 catches up: line 3758, 2025-01-14 01:00, U7_CT101 323.918121
        self.assertEqual((freeze_button.isChecked(), freeze_button.text()), (False, "Freeze"))
        self.assertEqual(shown(7), ("14/01/25 01:00", 323.918121))

    @staticmethod
    def short_info_text(page, asset):
        """Return (unit, load, channels, datetime) as shown in an asset's short info."""
        info = page.short_infos[asset]
        return (
            info.unit_value.text(),
            info.load_value.text(),
            info.channels_value.text(),
            info.datetime_value.text(),
        )

    def test_short_info_matches_real_readings(self):
        """Short info shows the right unit, load, channel count and time for real rows."""
        cases = {
            # Normal day: line 3746, 2025-01-14 00:00.
            # Loads U6Load -2.3, U7Load -2.1, U8Load 242.827, EnfieldLoad 56.8.
            "2025-01-14": {
                6: ("Unit 6", "-2.3 MW", "24/24", "14/01/25 00:00"),
                7: ("Unit 7", "-2.1 MW", "24/24", "14/01/25 00:00"),
                8: ("Unit 8", "242.8 MW", "24/24", "14/01/25 00:00"),
                "Enfield": ("Enfield", "56.8 MW", "24/24", "14/01/25 00:00"),
            },
            # Enfield off: line 2, 2025-01-01 00:00. Only ENF_CT520 and ENF_CT621 are
            # non-zero, so 2/24. Loads U6Load 284.693, U7Load 268.147, U8Load -2.1, EnfieldLoad 0.0.
            "2025-01-01": {
                6: ("Unit 6", "284.7 MW", "24/24", "01/01/25 00:00"),
                7: ("Unit 7", "268.1 MW", "24/24", "01/01/25 00:00"),
                8: ("Unit 8", "-2.1 MW", "24/24", "01/01/25 00:00"),
                "Enfield": ("Enfield", "0.0 MW", "2/24", "01/01/25 00:00"),
            },
            # Missing Enfield data: line 205346, 2026-12-15 00:00. Every ENF_CT column is
            # empty, so 0/24. Loads U6Load -2.3, U7Load -2.2, U8Load -2.1, EnfieldLoad 0.0.
            "2026-12-15": {
                6: ("Unit 6", "-2.3 MW", "24/24", "15/12/26 00:00"),
                7: ("Unit 7", "-2.2 MW", "24/24", "15/12/26 00:00"),
                8: ("Unit 8", "-2.1 MW", "24/24", "15/12/26 00:00"),
                "Enfield": ("Enfield", "0.0 MW", "0/24", "15/12/26 00:00"),
            },
        }
        for day, expected_by_asset in cases.items():
            # Only the first (00:00) reading of the day is loaded, so that is what is shown.
            page = self.make_page(load_day_data(day).iloc[[0]])
            for asset, expected in expected_by_asset.items():
                with self.subTest(day=day, asset=asset):
                    self.assertEqual(self.short_info_text(page, asset), expected)

    def test_short_info_with_no_load_match_and_with_averaging(self):
        """Short info handles a load filter with no match, and averaged real readings."""
        page = self.make_day_page()
        page.jump_button.click()

        # Unit 8 never drops below 239.867 MW on 2025-01-14, so 0-10 MW has no match.
        page.set_load_region(dict(LOAD_REGIONS)["0-10 MW"])
        self.assertEqual(
            self.short_info_text(page, 8),
            ("Unit 8", "N/A", "0/0", "No matching reading"),
        )
        page.set_load_region(None)

        # Average of line 3746 (00:00) and line 3747 (00:05):
        # U8Load (242.827 + 242.087) / 2 = 242.457; EnfieldLoad (56.8 + 56.267) / 2 = 56.5335.
        page.mode_selector.setCurrentText("Average range")
        self.set_average_range(page, "2025-01-14 00:00", "2025-01-14 00:05")
        average_time = "Avg 14/01/25 00:00 to 14/01/25 00:05"
        self.assertEqual(
            self.short_info_text(page, 8),
            ("Unit 8", "242.5 MW", "24/24", average_time),
        )
        self.assertEqual(
            self.short_info_text(page, "Enfield"),
            ("Enfield", "56.5 MW", "24/24", average_time),
        )

    def test_short_info_handles_missing_and_bad_values(self):
        """Short info shows N/A for missing loads and counts only usable channels."""
        # Start from the real 2025-01-14 00:00 reading (line 3746), then break some values.
        data = self.day_data.iloc[[0]].copy()
        data["U7Load"] = float("nan")  # load present but empty
        data = data.drop(columns="U8Load")  # load column missing altogether
        data["U6_CT101"] = float("inf")  # not counted
        data["U6_CT102"] = 0.0  # not counted
        data["U6_CT103"] = float("nan")  # not counted
        data["U6_CT104"] = -5.0  # negative but real, so counted
        page = self.make_page(data)

        self.assertEqual(self.short_info_text(page, 7), ("Unit 7", "N/A", "24/24", "14/01/25 00:00"))
        self.assertEqual(self.short_info_text(page, 8), ("Unit 8", "N/A", "24/24", "14/01/25 00:00"))
        # 24 channels minus the inf, 0 and empty ones = 21. U6Load is -2.3 on line 3746.
        self.assertEqual(self.short_info_text(page, 6), ("Unit 6", "-2.3 MW", "21/24", "14/01/25 00:00"))

    def test_average_ignores_readings_outside_the_load_filter(self):
        """With a load filter, the average divides by the matching readings only."""
        page = self.make_day_page()
        page.mode_selector.setCurrentText("Average range")
        # 06:00 to 06:35 on 2025-01-14 is 8 readings while Unit 7 starts up.
        # (U7Load, U7_CT101) from PIData.csv:
        #   06:00 line 3818: 138.52,  1016.73193   in 10-200 MW
        #   06:05 line 3819: 167.947, 1016.62732   in 10-200 MW
        #   06:10 line 3820: 180.36,  1016.31641   in 10-200 MW
        #   06:15 line 3821: 181.833, 1017.17786   in 10-200 MW
        #   06:20 line 3822: 213.693, 1022.14392   outside
        #   06:25 line 3823: 274.053, 1016.86353   outside
        #   06:30 line 3824: 334.593, 1011.1684    outside
        #   06:35 line 3825: 394.133, 1007.30249   outside
        self.set_average_range(page, "2025-01-14 06:00", "2025-01-14 06:35")

        def shown():
            return (
                page.short_infos[7].load_value.text(),
                float(page.charts[7].axes.lines[0].get_ydata()[0]),
            )

        # No filter: all 8 readings. Load (138.52 + ... + 394.133) / 8 = 235.6415.
        all_ct101 = (
            1016.73193 + 1016.62732 + 1016.31641 + 1017.17786
            + 1022.14392 + 1016.86353 + 1011.1684 + 1007.30249
        ) / 8
        load, ct101 = shown()
        self.assertEqual(load, "235.6 MW")
        self.assertAlmostEqual(ct101, all_ct101)

        page.set_load_region(dict(LOAD_REGIONS)["10-200 MW"])

        # Filter on: only the 4 matching readings, so sum / 4 rather than sum / 8.
        # Load (138.52 + 167.947 + 180.36 + 181.833) / 4 = 668.66 / 4 = 167.165.
        in_range_ct101 = (1016.73193 + 1016.62732 + 1016.31641 + 1017.17786) / 4
        load, ct101 = shown()
        self.assertEqual(load, "167.2 MW")
        self.assertAlmostEqual(ct101, in_range_ct101)
        self.assertEqual(
            page.short_infos[7].datetime_value.text(),
            "Avg 14/01/25 06:00 to 14/01/25 06:35",
        )


class TestTemperaturePlaybackLogic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.day_data = load_day_data()

    def make_page(self):
        """Create a playback page loaded with the real test day."""
        page = TemperaturePlaybackPage(self.day_data.copy())

        def dispose_page():
            page.timer.stop()
            page.close()
            page.deleteLater()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            self.app.processEvents()

        self.addCleanup(dispose_page)
        return page

    def test_playback_uses_selected_unit_and_real_readings(self):
        """Unit 7 playback shows its own real readings at the start, middle and end."""
        page = self.make_page()
        page.unit_selector.setCurrentText("Unit 7")
        page.start_time_input.setDateTime(as_qdatetime(pd.Timestamp("2025-01-14 06:00")))
        page.end_time_input.setDateTime(as_qdatetime(pd.Timestamp("2025-01-14 07:00")))
        # 13 readings (06:00 to 07:00) over 12 seconds = one reading per second.
        page.duration_input.setValue(12)

        page.play_button.click()

        def shown():
            info = page.short_info
            return (
                info.unit_value.text(),
                info.datetime_value.text(),
                info.load_value.text(),
                float(page.chart.axes.lines[0].get_ydata()[0]),
            )

        # Only Unit 7's 24 temperature channels are loaded.
        columns = page.playback_data.columns.tolist()
        self.assertEqual(len(columns), 24)
        self.assertTrue(all(column.startswith("U7_") for column in columns))
        self.assertEqual(len(page.playback_data), 13)

        # Start: line 3818, 2025-01-14 06:00, U7Load 138.52, U7_CT101 1016.73193
        self.assertEqual(shown(), ("Unit 7", "14/01/25 06:00", "138.5 MW", 1016.73193))

        # Pretend time has passed, then let the page pick the matching reading.
        # 3 seconds -> reading 4: line 3821, 2025-01-14 06:15, U7Load 181.833, U7_CT101 1017.17786
        page.elapsed_before_pause_ms = 3000
        page._advance_playback()
        self.assertEqual(shown(), ("Unit 7", "14/01/25 06:15", "181.8 MW", 1017.17786))

        # 8 seconds -> reading 9: line 3826, 2025-01-14 06:40, U7Load 424.74, U7_CT101 1006.18353
        page.elapsed_before_pause_ms = 8000
        page._advance_playback()
        self.assertEqual(shown(), ("Unit 7", "14/01/25 06:40", "424.7 MW", 1006.18353))

        # End: line 3830, 2025-01-14 07:00, U7Load 424.667, U7_CT101 1004.4826
        page.elapsed_before_pause_ms = 12000
        page._advance_playback()
        self.assertEqual(shown(), ("Unit 7", "14/01/25 07:00", "424.7 MW", 1004.4826))
        self.assertFalse(page.timer.isActive())
        self.assertEqual(page.status_label.text(), "Playback complete | 2025-01-14 07:00:00")

    def test_playback_skips_readings_outside_the_load_filter(self):
        """With 350-400 MW selected, playback shows only Unit 7's real readings in that range."""
        page = self.make_page()
        page.unit_selector.setCurrentText("Unit 7")
        page.start_time_input.setDateTime(as_qdatetime(pd.Timestamp("2025-01-14 06:00")))
        page.end_time_input.setDateTime(as_qdatetime(pd.Timestamp("2025-01-14 14:00")))
        page.set_load_region(dict(LOAD_REGIONS)["350-400 MW"])
        # 5 matching readings over 4 seconds = one reading per second.
        page.duration_input.setValue(4)

        page.play_button.click()

        # 06:00 to 14:00 has 97 readings, but only these 5 have U7Load in 350-400 MW.
        # (time shown, load shown, U7_CT101) - all from PIData.csv, columns U7Load and U7_CT101.
        expected_frames = [
            ("14/01/25 06:35", "394.1 MW", 1007.30249),  # line 3825, U7Load 394.133
            ("14/01/25 12:40", "398.3 MW", 1009.39441),  # line 3898, U7Load 398.28
            ("14/01/25 12:45", "400.0 MW", 1008.20227),  # line 3899, U7Load 399.98 (rounds to 400.0)
            ("14/01/25 13:10", "383.3 MW", 1012.28833),  # line 3904, U7Load 383.273
            ("14/01/25 13:35", "394.4 MW", 1005.89581),  # line 3909, U7Load 394.393
        ]
        self.assertEqual(len(page.playback_data), len(expected_frames))
        self.assertTrue(page.playback_loads.between(350, 400, inclusive="left").all())

        for seconds, expected in enumerate(expected_frames):
            with self.subTest(frame=seconds + 1, time=expected[0]):
                # Pretend this many seconds have passed, then let the page pick the reading.
                page.elapsed_before_pause_ms = seconds * 1000
                page._advance_playback()
                self.assertEqual(
                    (
                        page.short_info.datetime_value.text(),
                        page.short_info.load_value.text(),
                        float(page.chart.axes.lines[0].get_ydata()[0]),
                    ),
                    expected,
                )

        self.assertEqual(page.status_label.text(), "Playback complete | 2025-01-14 13:35:00")


class TestComparisonLogic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.day_data = load_day_data()

    def make_page(self):
        """Create a comparison page loaded with the real test day."""
        page = ComparisonPage(self.day_data.copy())

        def dispose_page():
            page.close()
            page.deleteLater()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            self.app.processEvents()

        self.addCleanup(dispose_page)
        return page

    def add_exact(self, page, name, unit, time):
        """Add an exact-time series the same way a user would."""
        page.name_input.setText(name)
        page.unit_selector.setCurrentText(unit)
        page.mode_selector.setCurrentText("Exact time")
        page.timestamp_input.setDateTime(as_qdatetime(pd.Timestamp(time)))
        page.add_button.click()
        return page.series[-1]

    def csv_row(self, time, prefix):
        """Return the unit's 24 CT values for one row, read straight from PIData.csv."""
        row = self.day_data.loc[pd.Timestamp(time, tz="UTC")]
        return row[[column for column in row.index if column.startswith(prefix + "_CT")]].tolist()

# Contains a wierd 00:07 case which should convert to 00:06
    def test_exact_time_uses_the_selected_unit_and_reading(self):
        """Exact-time graphs use the chosen unit's real readings at the nearest time."""
        page = self.make_page()

        # Unit 7 at a reading time: line 3746, 2025-01-14 00:00.
        unit_7 = self.add_exact(page, "U7 midnight", "Unit 7", "2025-01-14 00:00")
        self.assertEqual(len(unit_7["tags"]), 24)
        self.assertTrue(all(tag.startswith("U7_") for tag in unit_7["tags"]))
        self.assertEqual(unit_7["values"], self.csv_row("2025-01-14 00:00", "U7"))
        self.assertEqual(unit_7["values"][0], 326.0632)  # U7_CT101
        self.assertEqual(unit_7["values"][-1], 325.904266)  # U7_CT624
        self.assertEqual(page.series_list.item(0).toolTip(), "U7 midnight - Unit 7 - 14/01/25 00:00")

        # Unit 6 at another time: line 3758, 2025-01-14 01:00.
        unit_6 = self.add_exact(page, "U6 1am", "Unit 6", "2025-01-14 01:00")
        self.assertTrue(all(tag.startswith("U6_") for tag in unit_6["tags"]))
        self.assertEqual(unit_6["values"], self.csv_row("2025-01-14 01:00", "U6"))
        self.assertEqual(unit_6["values"][0], 330.134247)  # U6_CT101
        self.assertEqual(unit_6["values"][-1], 326.8842)  # U6_CT624
        self.assertEqual(page.series_list.item(1).toolTip(), "U6 1am - Unit 6 - 14/01/25 01:00")

        # Between readings: 00:07 is 2 minutes from 00:05 and 3 from 00:10, so it uses
        # line 3747, 2025-01-14 00:05, U7_CT101 326.580627.
        between = self.add_exact(page, "U7 00:07", "Unit 7", "2025-01-14 00:07")
        self.assertEqual(between["values"], self.csv_row("2025-01-14 00:05", "U7"))
        self.assertEqual(between["values"][0], 326.580627)  # U7_CT101
        self.assertEqual(page.series_list.item(2).toolTip(), "U7 00:07 - Unit 7 - 14/01/25 00:05")

        # The chart draws each graph from those values, starting at CT101.
        self.assertEqual(
            [float(line.get_ydata()[0]) for line in page.chart.axes.lines],
            [326.0632, 330.134247, 326.580627],
        )

    def add_average(self, page, name, unit, start, end):
        """Add an average-range series the same way a user would."""
        page.name_input.setText(name)
        page.unit_selector.setCurrentText(unit)
        page.mode_selector.setCurrentText("Average range")
        page.start_time_input.setDateTime(as_qdatetime(pd.Timestamp(start)))
        page.end_time_input.setDateTime(as_qdatetime(pd.Timestamp(end)))
        page.add_button.click()
        return page.series[-1]

    def csv_mean(self, start, end, prefix):
        """Average the unit's 24 CT columns between two times, read straight from PIData.csv."""
        rows = self.day_data.loc[pd.Timestamp(start, tz="UTC"):pd.Timestamp(end, tz="UTC")]
        return rows[[column for column in rows.columns if column.startswith(prefix + "_CT")]].mean().tolist()

    def test_average_range_uses_the_selected_unit_and_readings(self):
        """Average graphs use the mean of the chosen unit's real readings in the range."""
        page = self.make_page()

        # Unit 7, 00:00 to 00:05: 2 readings, lines 3746 and 3747.
        short = self.add_average(page, "U7 avg", "Unit 7", "2025-01-14 00:00", "2025-01-14 00:05")
        self.assertEqual(len(short["tags"]), 24)
        self.assertTrue(all(tag.startswith("U7_") for tag in short["tags"]))
        self.assertEqual(short["values"], self.csv_mean("2025-01-14 00:00", "2025-01-14 00:05", "U7"))
        self.assertAlmostEqual(short["values"][0], (326.0632 + 326.580627) / 2)  # U7_CT101
        self.assertAlmostEqual(short["values"][-1], (325.904266 + 326.62265) / 2)  # U7_CT624
        self.assertEqual(
            page.series_list.item(0).toolTip(),
            "U7 avg - Unit 7 - Average 14/01/25 00:00 to 14/01/25 00:05",
        )

        # Unit 6, 00:00 to 01:00: 13 readings, lines 3746 to 3758 (U6_CT101 column).
        hour = self.add_average(page, "U6 hour", "Unit 6", "2025-01-14 00:00", "2025-01-14 01:00")
        self.assertTrue(all(tag.startswith("U6_") for tag in hour["tags"]))
        self.assertEqual(hour["values"], self.csv_mean("2025-01-14 00:00", "2025-01-14 01:00", "U6"))
        self.assertAlmostEqual(
            hour["values"][0],
            (
                331.641 + 332.268951 + 332.8969 + 333.052643 + 332.728851
                + 332.40506 + 332.0813 + 331.7575 + 331.433716 + 331.109924
                + 330.786163 + 330.462372 + 330.134247
            ) / 13,
        )

        # Start and end between readings: 00:02 to 00:13 includes only 00:05 and 00:10
        # (lines 3747 and 3748), not 00:00 or 00:15.
        between = self.add_average(page, "U7 between", "Unit 7", "2025-01-14 00:02", "2025-01-14 00:13")
        self.assertEqual(between["values"], self.csv_mean("2025-01-14 00:05", "2025-01-14 00:10", "U7"))
        self.assertAlmostEqual(between["values"][0], (326.580627 + 326.3386) / 2)  # U7_CT101
        self.assertEqual(
            page.series_list.item(2).toolTip(),
            "U7 between - Unit 7 - Average 14/01/25 00:02 to 14/01/25 00:13",
        )

        # Load filter: 06:00 to 06:35 has 8 readings, but only 06:00-06:15
        # (lines 3818 to 3821) have U7Load in 10-200 MW, so the average uses those 4.
        page.set_load_region(dict(LOAD_REGIONS)["10-200 MW"])
        filtered = self.add_average(page, "U7 filtered", "Unit 7", "2025-01-14 06:00", "2025-01-14 06:35")
        self.assertEqual(filtered["values"], self.csv_mean("2025-01-14 06:00", "2025-01-14 06:15", "U7"))
        self.assertAlmostEqual(
            filtered["values"][0],
            (1016.73193 + 1016.62732 + 1016.31641 + 1017.17786) / 4,  # U7_CT101
        )
        self.assertEqual(
            page.series_list.item(3).toolTip(),
            "U7 filtered - Unit 7 - Average 14/01/25 06:00 to 14/01/25 06:35 - 10-200 MW",
        )

        # The chart draws each graph from those averages, starting at CT101.
        chart_ct101 = [float(line.get_ydata()[0]) for line in page.chart.axes.lines]
        expected_ct101 = [item["values"][0] for item in (short, hour, between, filtered)]
        self.assertEqual(chart_ct101, expected_ct101)


if __name__ == "__main__":
    unittest.main()
