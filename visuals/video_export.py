"""MP4 export worker for temperature playback."""

import math
import os
import re
import tempfile
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QThread, Signal


class Mp4ExportWorker(QThread):
    """Render playback frames and encode them into a shareable MP4 file."""

    progress = Signal(int)
    completed = Signal(str)
    failed = Signal(str)

    FPS = 15
    FRAME_SIZE = (1024, 640)

    def __init__(
        self,
        output_path,
        unit,
        tags,
        readings,
        timestamps,
        loads,
        duration_seconds,
    ):
        super().__init__()
        self.output_path = str(output_path)
        self.unit = unit
        self.tags = list(tags)
        self.readings = np.asarray(readings)
        self.timestamps = list(timestamps)
        self.loads = list(loads)
        self.duration_seconds = duration_seconds

    def run(self):
        destination = Path(self.output_path)
        temporary_path = None
        writer = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix=f"{destination.stem}_",
                suffix=".mp4",
                dir=str(destination.parent),
                delete=False,
            ) as temporary_file:
                temporary_path = temporary_file.name

            figure = Figure(
                figsize=(
                    self.FRAME_SIZE[0] / 100,
                    self.FRAME_SIZE[1] / 100,
                ),
                dpi=100,
                facecolor="#F2F8FD",
            )
            canvas = FigureCanvasAgg(figure)
            chart_axes = figure.add_axes(
                [0.03, 0.12, 0.65, 0.78],
                projection="polar",
                facecolor="white",
            )
            info_axes = figure.add_axes(
                [0.73, 0.19, 0.23, 0.62],
                facecolor="white",
            )
            info_axes.set_xticks([])
            info_axes.set_yticks([])
            for spine in info_axes.spines.values():
                spine.set_color("#E1E6ED")

            writer = imageio_ffmpeg.write_frames(
                temporary_path,
                self.FRAME_SIZE,
                fps=self.FPS,
                codec="libx264",
                quality=8,
                ffmpeg_log_level="error",
            )
            writer.send(None)

            frame_count = max(1, self.duration_seconds * self.FPS)
            progress_interval = max(1, frame_count // 100)
            for frame_number in range(frame_count):
                position = (
                    frame_number / (frame_count - 1)
                    if frame_count > 1
                    else 0
                )
                reading_index = round(position * (len(self.readings) - 1))
                self._draw_frame(
                    chart_axes,
                    info_axes,
                    reading_index,
                )
                canvas.draw()
                frame = np.asarray(canvas.buffer_rgba())[:, :, :3]
                writer.send(np.ascontiguousarray(frame))

                if (
                    frame_number % progress_interval == 0
                    or frame_number == frame_count - 1
                ):
                    percent = round(
                        (frame_number + 1) * 100 / frame_count
                    )
                    self.progress.emit(percent)

            writer.close()
            writer = None
            os.replace(temporary_path, self.output_path)
            temporary_path = None
            self.completed.emit(self.output_path)
        except Exception as exc:
            message = str(exc)
            if writer is not None:
                try:
                    writer.close()
                except Exception as close_error:
                    message += f" (encoder cleanup failed: {close_error})"
            if temporary_path and os.path.exists(temporary_path):
                try:
                    os.remove(temporary_path)
                except OSError as cleanup_error:
                    message += f" (temporary file cleanup failed: {cleanup_error})"
            self.failed.emit(message)

    def _draw_frame(self, chart_axes, info_axes, reading_index):
        reading = self.readings[reading_index]
        valid_readings = []
        available_signals = 0
        for tag, value in zip(self.tags, reading):
            try:
                numeric_value = float(value)
            except (TypeError, ValueError):
                continue
            if not math.isfinite(numeric_value):
                continue
            if numeric_value != 0:
                available_signals += 1
            match = re.search(r"CT\d+", str(tag), re.IGNORECASE)
            label = match.group().upper() if match else str(tag)
            valid_readings.append((label, numeric_value))

        chart_axes.clear()
        if valid_readings:
            labels, values = zip(*valid_readings)
            angles = [
                index * 2 * math.pi / len(valid_readings)
                for index in range(len(valid_readings))
            ]
            chart_axes.plot(
                angles + angles[:1],
                values + values[:1],
                color="#003DA5",
                alpha=0.6,
            )
            chart_axes.fill(
                angles + angles[:1],
                values + values[:1],
                color="#003DA5",
                alpha=0.12,
            )
            chart_axes.scatter(
                angles,
                values,
                s=14,
                color="#003DA5",
                edgecolors="#002B73",
                linewidths=0.5,
                zorder=3,
            )
            chart_axes.set_xticks(angles)
            tick_labels = chart_axes.set_xticklabels(labels, fontsize=9)
            for label, angle in zip(tick_labels, angles):
                rotation = math.degrees(angle) % 180 - 90
                label.set_rotation(rotation)
                label.set_rotation_mode("anchor")
            chart_axes.set_rlabel_position(0)
        else:
            chart_axes.text(
                0.5,
                0.5,
                "No numeric readings to display.",
                ha="center",
                va="center",
                transform=chart_axes.transAxes,
            )
            chart_axes.set_xticks([])
            chart_axes.set_yticks([])

        load_text = "N/A"
        try:
            load = float(self.loads[reading_index])
        except (TypeError, ValueError):
            pass
        else:
            if math.isfinite(load):
                load_text = f"{load:.1f} MW"

        timestamp = self.timestamps[reading_index]
        info_axes.clear()
        info_axes.set_facecolor("white")
        info_axes.set_xticks([])
        info_axes.set_yticks([])
        for spine in info_axes.spines.values():
            spine.set_color("#E1E6ED")
        info_axes.text(
            0.08,
            0.88,
            self.unit,
            fontsize=19,
            fontweight="bold",
            color="#003DA5",
            transform=info_axes.transAxes,
        )
        info_axes.text(
            0.08,
            0.68,
            f"Load\n{load_text}",
            fontsize=13,
            color="#003DA5",
            transform=info_axes.transAxes,
            linespacing=1.6,
        )
        info_axes.text(
            0.08,
            0.46,
            f"Signals\n{available_signals}/{len(self.tags)}",
            fontsize=13,
            color="#003DA5",
            transform=info_axes.transAxes,
            linespacing=1.6,
        )
        info_axes.text(
            0.08,
            0.15,
            f"{timestamp:%Y-%m-%d %H:%M}",
            fontsize=10,
            color="#555555",
            transform=info_axes.transAxes,
        )
        chart_axes.set_title("Temperature profile", color="#003DA5")
