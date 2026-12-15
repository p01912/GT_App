"""Tests for temperature playback page behavior."""

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QAbstractSpinBox, QLabel

from pages.date_time_utils import as_qdatetime
from pages.load_region import LOAD_REGIONS
from pages.temperature_playback import TemperaturePlaybackPage
from visuals.video_export import Mp4ExportWorker


class TestTemperaturePlaybackPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make_page(self):
        index = pd.to_datetime(
            [
                "2025-01-01 00:00:00+00:00",
                "2025-01-01 00:05:00+00:00",
                "2025-01-01 00:10:00+00:00",
            ],
            utc=True,
        )
        data = pd.DataFrame(
            {
                "U6_CT101": [10, 11, 12],
                "U6_CT102": [20, 21, 22],
                "U7_CT101": [30, 31, 32],
                "U7_CT102": [40, 41, 42],
                "U6Load": [100, 101, 102],
                "U7Load": [200, 201, 202],
            },
            index=index,
        )
        page = TemperaturePlaybackPage(data)

        def dispose_page():
            page.timer.stop()
            page.close()
            page.deleteLater()
            QCoreApplication.sendPostedEvents(
                None, QEvent.Type.DeferredDelete
            )
            self.app.processEvents()

        self.addCleanup(dispose_page)
        return page

    def set_range(self, page, start, end):
        page.start_time_input.setDateTime(
            as_qdatetime(pd.Timestamp(start))
        )
        page.end_time_input.setDateTime(
            as_qdatetime(pd.Timestamp(end))
        )

    # Check that Unit 7's chart and info update per frame and playback reaches
    # the last reading in the selected range.
    def test_playback_shows_selected_unit_and_finishes_at_range_end(self):
        page = self.make_page()
        page.unit_selector.setCurrentText("Unit 7")
        page.start_time_input.setDateTime(
            as_qdatetime(pd.Timestamp("2025-01-01 00:05:00"))
        )
        self.set_range(
            page,
            "2025-01-01 00:00:00",
            "2025-01-01 00:10:00",
        )
        page.duration_input.setValue(4)

        page.play_button.click()
        self.assertIn("Apply time", page.status_label.text())
        self.assertFalse(page.timer.isActive())

        page.apply_time_button.click()
        page.play_button.click()

        self.assertEqual(page.chart.radial_maximum, 1000)
        self.assertEqual(page.chart.axes.get_rmax(), 1000)
        labels = [
            label.get_text()
            for label in page.chart.axes.get_xticklabels()
        ]
        self.assertEqual(labels, ["CT101", "CT102"])
        self.assertEqual(
            page.chart.axes.lines[0].get_ydata().tolist(),
            [30, 40, 30],
        )
        self.assertEqual(page.short_info.unit_value.text(), "Unit 7")
        self.assertEqual(page.short_info.load_value.text(), "200.0 MW")
        self.assertEqual(page.short_info.channels_value.text(), "2/2")
        self.assertEqual(page.timer.interval(), 16)
        self.assertTrue(page.timer.isActive())
        self.assertNotIn("UTC", page.status_label.text())

        page.elapsed_before_pause_ms = 2000
        page._advance_playback()

        self.assertEqual(page.current_frame_index, 1)
        self.assertEqual(
            page.chart.axes.lines[0].get_ydata().tolist(),
            [31, 41, 31],
        )
        self.assertEqual(page.short_info.load_value.text(), "201.0 MW")

        page.elapsed_before_pause_ms = 4000
        page._advance_playback()
        self.assertEqual(page.current_frame_index, 2)
        self.assertEqual(
            page.chart.axes.lines[0].get_ydata().tolist(),
            [32, 42, 32],
        )
        self.assertFalse(page.timer.isActive())
        self.assertIn("Playback complete", page.status_label.text())

    # A start time after the end time should show an error and leave playback
    # stopped.
    def test_reversed_time_range_reports_an_error_without_playing(self):
        page = self.make_page()
        self.set_range(
            page,
            "2025-01-01 00:10:00",
            "2025-01-01 00:00:00",
        )

        page.apply_time_button.click()

        self.assertIn("Start time must be earlier", page.status_label.text())
        self.assertFalse(page.timer.isActive())

    def test_applied_range_is_used_for_playback(self):
        page = self.make_page()
        self.set_range(
            page,
            "2025-01-01 00:05:00",
            "2025-01-01 00:10:00",
        )

        page.apply_time_button.click()

        self.assertEqual(
            page.confirmed_time_range,
            (
                pd.Timestamp("2025-01-01 00:05:00", tz="UTC"),
                pd.Timestamp("2025-01-01 00:10:00", tz="UTC"),
            ),
        )
        page.play_button.click()
        self.assertEqual(len(page.playback_data), 2)
        self.assertEqual(
            page.playback_data.iloc[0].tolist(),
            [11, 21],
        )

    def test_load_region_filters_playback_and_export_selection(self):
        page = self.make_page()
        page.data["U6Load"] = [9, 10, 200]
        page.set_load_region(dict(LOAD_REGIONS)["10-200 MW"])

        positions, _ = page._collect_selected_data()
        self.assertEqual(positions, [1])
        page.play_button.click()
        self.assertEqual(page.playback_data.iloc[0].tolist(), [11, 21])
        self.assertEqual(page.short_info.load_value.text(), "10.0 MW")

        page.set_load_region(dict(LOAD_REGIONS)["200-250 MW"])
        self.assertIsNone(page.playback_data)
        self.assertEqual(len(page.chart.axes.lines), 0)
        self.assertEqual(page._collect_selected_data()[0], [2])

        page.set_load_region(dict(LOAD_REGIONS)["400 MW+"])
        self.assertIsNone(page._collect_selected_data())
        self.assertIn("No readings match", page.status_label.text())

    def test_duration_has_spin_buttons_and_controls_omit_utc_labels(self):
        page = self.make_page()

        self.assertEqual(
            page.duration_input.buttonSymbols(),
            QAbstractSpinBox.ButtonSymbols.UpDownArrows,
        )
        self.assertEqual(
            [
                label.text()
                for label in page.findChildren(QLabel)
                if label.text() in ("Start", "End")
            ],
            ["Start", "End"],
        )
        self.assertFalse(
            any("UTC" in label.text() for label in page.findChildren(QLabel))
        )

    # Pause stops the timer, Play resumes it, and Restart resets playback to
    # the first reading.
    def test_pause_resume_and_restart_controls(self):
        page = self.make_page()

        page.play_button.click()
        page.pause_button.click()
        self.assertFalse(page.timer.isActive())
        self.assertEqual(page.status_label.text(), "Playback paused.")

        page.play_button.click()
        self.assertTrue(page.timer.isActive())

        page.restart_button.click()
        self.assertTrue(page.timer.isActive())
        self.assertEqual(page.current_frame_index, 0)
        self.assertEqual(page.elapsed_before_pause_ms, 0)

    # Exporting a short sample should produce a non-empty MP4 without encoder errors.
    def test_mp4_export_creates_a_video_file(self):
        index = pd.to_datetime(
            [
                "2025-01-01 00:00:00+00:00",
                "2025-01-01 00:05:00+00:00",
                "2025-01-01 00:10:00+00:00",
            ],
            utc=True,
        )
        readings = [[10, 20], [11, 21], [12, 22]]
        timestamps = list(index)
        with tempfile.TemporaryDirectory() as directory:
            output_path = os.path.join(directory, "unit-6.mp4")
            worker = Mp4ExportWorker(
                output_path,
                "Unit 6",
                ["U6_CT101", "U6_CT102"],
                readings,
                timestamps,
                [100, 101, 102],
                1,
            )
            failures = []
            worker.failed.connect(failures.append)

            worker.run()

            self.assertEqual(failures, [])
            self.assertTrue(os.path.isfile(output_path))
            self.assertGreater(os.path.getsize(output_path), 1000)
            with open(output_path, "rb") as video_file:
                self.assertIn(b"ftyp", video_file.read(32))
