import unittest
import pandas as pd
from robust_pune import estimate


class MedianTests(unittest.TestCase):
    def test_maturity_and_outlier(self):
        dates = pd.date_range("2024-01-01", periods=100)
        df = pd.DataFrame({"Guarded price": 100, "Relative ridge": 102,
                           "Weekly median": 900, "actual": 105}, index=dates)
        for h in (7, 30):
            point, radius = estimate(df, h)
            self.assertTrue((point == 102).all())
            self.assertTrue(radius.iloc[:19+h+1].isna().all())
            self.assertEqual(radius.iloc[20+h], 3)
            changed = df.copy()
            changed.loc[dates[70-h]:, "actual"] = 10000
            altered, new_radius = estimate(changed, h)
            pd.testing.assert_series_equal(point, altered)
            pd.testing.assert_series_equal(radius.iloc[:71], new_radius.iloc[:71])

    def test_sparse_dates_and_same_day(self):
        dates = pd.date_range("2024-01-01", periods=70, freq="2D")
        df = pd.DataFrame({"Guarded price": 100, "Relative ridge": 100,
                           "Weekly median": 100, "actual": range(100, 170)}, index=dates)
        _, radius = estimate(df, 30)
        # At origin 50 only origins 0..34 have targets strictly before it.
        self.assertEqual(radius.iloc[50], 31)


if __name__ == "__main__":
    unittest.main()
