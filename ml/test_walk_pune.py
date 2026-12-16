import unittest
import pandas as pd
from walk_pune import ROOT, predictors, folds, TEST, END


class WalkTests(unittest.TestCase):
    def setUp(self):
        df = pd.read_csv(ROOT/"pune.csv",parse_dates=["day"])
        self.s = df[df.crop=="Onion"].set_index("day").price.sort_index()

    def test_future_invariance(self):
        cutoff = pd.Timestamp("2025-08-15")
        changed = self.s.copy()
        changed.loc[changed.index>cutoff] *= 4
        a,b = [predictors(s)[0] for s in (self.s,changed)]
        pd.testing.assert_frame_equal(a.loc[:cutoff],b.loc[:cutoff])
        def before(x,s):
            table = folds(x,s,7,pd.Timestamp("2025-09-01"),pd.Timestamp("2025-08-01"))
            return table.loc[:cutoff].drop(columns="actual")
        pd.testing.assert_frame_equal(before(a,self.s),before(b,changed))

    def test_exact_horizons_and_missing_days(self):
        x, flags = predictors(self.s)
        self.assertIn(pd.Timestamp("2025-07-14"),flags)
        self.assertFalse(((x.index>END)&(x.index<"2026-11-01")).any())
        for h in (7,30):
            table = folds(x,self.s,h,pd.Timestamp("2025-08-01"),TEST)
            for origin,row in table.iterrows():
                self.assertEqual(row.actual,self.s.loc[origin+pd.Timedelta(days=h)])
                self.assertEqual(row["Last price"],self.s.loc[origin])


if __name__=="__main__":
    unittest.main()
