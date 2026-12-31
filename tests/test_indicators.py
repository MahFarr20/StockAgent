import unittest
from decimal import Decimal as D
from stockagent.indicators import ema, rsi, macd

class IndicatorTests(unittest.TestCase):
    def test_ema_seed_and_recursion(self):
        self.assertEqual(ema([D(x) for x in (1,2,3,4,5)],3),[None,None,D(2),D(3),D(4)])
        self.assertEqual(ema([D(2)],2),[None])
    def test_rsi_wilder_mixed(self):
        values=[D(x) for x in (1,3,2,4,3)]
        result=rsi(values,2)
        self.assertEqual(result[:2],[None,None])
        self.assertAlmostEqual(result[2],D(200)/3)
        self.assertAlmostEqual(result[3],D(600)/7)
        self.assertAlmostEqual(result[4],D(600)/11)
    def test_rsi_extremes(self):
        for values,expected in (([D(i) for i in range(15)],D(100)),
                                ([D(i) for i in range(15,0,-1)],D(0)),([D(10)]*15,D(50))):
            self.assertEqual(rsi(values)[-1],expected)
    def test_macd_ramp(self):
        series=[D(i) for i in range(1,50)]
        m=macd(series)
        self.assertTrue(all(x is None for x in m["line"][:25]))
        self.assertTrue(all(x is None for x in m["signal"][:33]))
        self.assertEqual(m["line"][25],D(7))
        self.assertEqual(m["signal"][33],D(7))
        self.assertEqual(m["histogram"][-1],D(0))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            ema([D(1)],0)
        with self.assertRaises(ValueError):
            rsi([D("NaN")])
        with self.assertRaises(ValueError):
            macd([D(1)],26,12,9)

if __name__=="__main__":
    unittest.main()
