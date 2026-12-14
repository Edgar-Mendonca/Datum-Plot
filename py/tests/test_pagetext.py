"""0.5.23 (#109): a page's text has its own size, font and rotation (about the middle of its box); text without them
is drawn as before. Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

from matplotlib.figure import Figure

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import graph  # noqa: E402


def texts(items):
    keep = {}
    orig = Figure.savefig

    def save(self, *a, **k):
        keep["f"] = self
        return orig(self, *a, **k)
    Figure.savefig = save
    try:
        graph.page({"width": 100, "height": 60, "letters": "none", "fontSize": 9, "items": items}, {})
    finally:
        Figure.savefig = orig
    return [t for t in keep["f"].texts if t.get_text()]


class PageText(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_size_font_rotation(self):
        t, = texts([{"kind": "text", "text": "Dose (mg)", "x": 2, "y": 10, "w": 8, "h": 40, "size": 14, "angle": 90, "font": "DejaVu Serif", "bold": True}])
        self.assertEqual((t.get_rotation(), t.get_fontsize(), t.get_fontweight()), (90.0, 14.0, "bold"))
        self.assertEqual(t.get_fontfamily()[0], "DejaVu Serif")
        self.assertAlmostEqual(t.get_position()[0], 6 / 100)  # the middle of its box
        self.assertAlmostEqual(t.get_position()[1], 1 - 30 / 60)
        self.assertEqual(texts([{"kind": "text", "text": "x", "x": 0, "y": 0, "w": 10, "h": 5, "angle": -90}])[0].get_rotation(), 270.0)

    def test_plain_text_as_before(self):
        t, = texts([{"kind": "text", "text": "Figure 1.", "x": 2, "y": 50, "w": 96, "h": 8, "size": 0, "bold": False}])
        self.assertEqual((t.get_rotation(), t.get_fontsize(), t.get_ha(), t.get_va()), (0.0, 9.0, "left", "top"))
        self.assertAlmostEqual(t.get_position()[0], 0.02)


if __name__ == "__main__":
    unittest.main()
