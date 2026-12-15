"""Tests for load-region boundary handling."""

import unittest

import pandas as pd

from pages.load_region import LOAD_REGIONS, load_region_mask


class TestLoadRegions(unittest.TestCase):
    def test_boundaries_and_invalid_values(self):
        values = [-1, 0, 9.99, 10, 199.99, 200, 250, 300, 350, 400,
                  float("nan"), float("inf"), "bad"]
        data = pd.DataFrame({"load": values})
        expected = [
            [1, 2], [3, 4], [5], [6], [7], [8], [9],
        ]
        for (_, bounds), indices in zip(LOAD_REGIONS[1:], expected):
            with self.subTest(bounds=bounds):
                mask = load_region_mask(data, "load", bounds)
                self.assertEqual(mask[mask].index.tolist(), indices)

        self.assertTrue(load_region_mask(data, "missing", None).all())
        self.assertFalse(load_region_mask(data, "missing", (0, 10)).any())
