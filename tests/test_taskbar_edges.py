"""Taskbars on any edge: which edge a bar hugs, its full rect, and the Win+N button order (pure functions, no Windows calls)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from foldy.winutil import bar_rect, pick_button, taskbar_edge

MON = (0, 0, 1920, 1080)


class Edges(unittest.TestCase):
    def test_edge(self):
        self.assertEqual(taskbar_edge((0, 1032, 1920, 1080), MON), "bottom")
        self.assertEqual(taskbar_edge((0, 0, 1920, 48), MON), "top")
        self.assertEqual(taskbar_edge((0, 0, 62, 1080), MON), "left")
        self.assertEqual(taskbar_edge((1858, 0, 1920, 1080), MON), "right")
        self.assertEqual(taskbar_edge((1920, 1040, 3840, 1080), (1920, 0, 3840, 1080)), "bottom")   # second monitor

    def test_auto_hide_bar_still_sliding_in(self):
        self.assertEqual(bar_rect((0, 1060, 1920, 1108), MON, "bottom"), (0, 1032, 1920, 1080))
        self.assertEqual(bar_rect((0, -30, 1920, 18), MON, "top"), (0, 0, 1920, 48))
        self.assertEqual(bar_rect((-40, 0, 22, 1080), MON, "left"), (0, 0, 62, 1080))
        self.assertEqual(bar_rect((1900, 0, 1962, 1080), MON, "right"), (1858, 0, 1920, 1080))


def btn(aid, l, t, r, b):
    return {"aid": aid, "name": "", "cls": "", "rect": (l, t, r, b)}


class WinNumberOrder(unittest.TestCase):
    def test_vertical_bar_counts_top_to_bottom(self):
        buttons = [btn("appid:c", 0, 300, 62, 350), btn("appid:a", 0, 100, 62, 150), btn("appid:b", 0, 200, 62, 250)]
        self.assertEqual(pick_button(buttons, None, None, digit=1, vertical=True), (0, 100, 62, 150))
        self.assertEqual(pick_button(buttons, None, None, digit=3, vertical=True), (0, 300, 62, 350))

    def test_horizontal_bar_counts_left_to_right(self):
        buttons = [btn("appid:b", 300, 1032, 350, 1080), btn("appid:a", 100, 1032, 150, 1080)]
        self.assertEqual(pick_button(buttons, None, None, digit=1), (100, 1032, 150, 1080))


if __name__ == "__main__":
    unittest.main()
