"""Load-region selection and filtering shared by the application pages."""

import numpy as np
import pandas as pd
from PySide6.QtWidgets import QComboBox


LOAD_COLUMNS = {
    "Unit 6": "U6Load",
    "Unit 7": "U7Load",
    "Unit 8": "U8Load",
    "Enfield": "EnfieldLoad",
}

LOAD_REGIONS = (
    ("All loads", None),
    ("0-10 MW", (0, 10)),
    ("10-200 MW", (10, 200)),
    ("200-250 MW", (200, 250)),
    ("250-300 MW", (250, 300)),
    ("300-350 MW", (300, 350)),
    ("350-400 MW", (350, 400)),
    ("400 MW+", (400, None)),
)


def create_load_selector():
    selector = QComboBox()
    for label, bounds in LOAD_REGIONS:
        selector.addItem(label, bounds)
    selector.setToolTip(
        "Filter by unit load. Lower bounds are inclusive and upper bounds "
        "are exclusive."
    )
    return selector


def load_region_mask(data, load_column, bounds):
    if bounds is None:
        return pd.Series(True, index=data.index)
    if load_column not in data.columns:
        return pd.Series(False, index=data.index)
    loads = pd.to_numeric(data[load_column], errors="coerce")
    lower, upper = bounds
    mask = loads.ge(lower) & loads.notna() & loads.ne(float("inf"))
    if upper is not None:
        mask &= loads.lt(upper)
    return mask


def nearest_matching_position(timestamps, mask, requested):
    if pd.isna(requested):
        return None
    positions = np.flatnonzero(mask & timestamps.notna())
    if not len(positions):
        return None
    nearest = abs(timestamps.take(positions) - requested).argmin()
    return int(positions[nearest])
