import unittest

import pandas as pd

from leaflet_salinity.salinity import (
    NoSectionObservations,
    build_salinity_section,
)


class SalinitySectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = pd.DataFrame(
            [
                {"date": "1987-05", "lat": 40.1, "long": -134.8, "Depthm": 0, "Salnty": 33.0, "T_degC": 10.0},
                {"date": "1987-05", "lat": 40.1, "long": -134.8, "Depthm": 25, "Salnty": 33.4, "T_degC": 9.0},
                {"date": "1987-05", "lat": 40.1, "long": -134.8, "Depthm": 50, "Salnty": 33.6, "T_degC": None},
                {"date": "1987-05", "lat": 40.1, "long": -134.8, "Depthm": 25, "Salnty": None, "T_degC": 8.0},
                {"date": "1987-06", "lat": 40.1, "long": -134.8, "Depthm": 125, "Salnty": 34.0, "T_degC": 7.0},
                {"date": "1988-05", "lat": 40.1, "long": -134.8, "Depthm": 250, "Salnty": 34.2, "T_degC": 6.0},
                {"date": "1987-05", "lat": 40.3, "long": -134.8, "Depthm": 25, "Salnty": 35.0, "T_degC": 8.5},
                {"date": "1987-05", "lat": 40.1, "long": -122.9, "Depthm": 25, "Salnty": 35.0, "T_degC": 8.5},
            ]
        )
        self.elevations = (
            (-135.0, -1000.0),
            (-134.75, -1500.0),
            (-123.0, -2000.0),
        )

    def test_selected_month_aggregates_observations_into_depth_bands(self) -> None:
        result = build_salinity_section(
            self.data,
            track_latitude=40,
            year=1987,
            month=5,
            elevations=self.elevations,
        )

        self.assertEqual(result["observation_count"], 4)
        self.assertEqual(result["available_years"], [1987, 1988])
        self.assertEqual(result["available_months"], [5, 6])
        self.assertEqual(
            result["available_periods"],
            [
                {"year": 1987, "month": 5},
                {"year": 1987, "month": 6},
                {"year": 1988, "month": 5},
            ],
        )
        self.assertEqual(result["salinity_observation_count"], 3)
        self.assertEqual(result["max_sample_depth_m"], 50.0)
        cells = {
            (cell["longitude_bin"], cell["depth_band"]): cell
            for cell in result["cells"]
        }
        self.assertEqual(cells[(0, "0-50")]["sample_count"], 2)
        self.assertEqual(cells[(0, "0-50")]["mean_salinity"], 33.2)
        self.assertEqual(cells[(0, "0-50")]["temperature_sample_count"], 3)
        self.assertEqual(cells[(0, "0-50")]["mean_temperature"], 9.0)
        self.assertEqual(cells[(0, "50-100")]["sample_count"], 1)
        self.assertEqual(cells[(0, "50-100")]["temperature_sample_count"], 0)
        self.assertIsNone(cells[(0, "50-100")]["mean_temperature"])
        self.assertEqual(result["temperature_observation_count"], 3)
        self.assertEqual(result["temperature_range"], [8.0, 10.0])

    def test_empty_month_is_reported_instead_of_returning_fake_data(self) -> None:
        with self.assertRaises(NoSectionObservations):
            build_salinity_section(
                self.data,
                track_latitude=40,
                year=1987,
                month=12,
                elevations=self.elevations,
            )


if __name__ == "__main__":
    unittest.main()
