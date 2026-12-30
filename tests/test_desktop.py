import unittest
from unittest.mock import Mock
from app import SecurePassApp, PRESETS


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.app = SecurePassApp()
        self.app.update()
        self.app.motion = False
        self.addCleanup(self.cleanup_app)

    def cleanup_app(self):
        for timer in self.app.tk.call("after", "info"):
            self.app.after_cancel(timer)
        self.app.destroy()

    def test_layout(self):
        a = self.app
        for geometry in ("680x490", "960x684", "1280x900"):
            a.geometry(geometry)
            a.update()
            a.set_theme("Arctic")
            self.assertEqual(len(a.targets), 21)
            for item in a.canvas.find_all():
                if a.canvas.type(item) == "text":
                    x, y, right, bottom = a.canvas.bbox(item)
                    self.assertGreaterEqual(min(x,y),0)
                    self.assertLessEqual(right,a.canvas.winfo_width())
                    self.assertLessEqual(bottom,a.canvas.winfo_height())

    def test_navigation(self):
        a = self.app
        for theme in ("Midnight", "Purple", "Black", "Arctic"):
            a.set_theme(theme)
            for page, count in (("Appearance",15), ("Shortcuts",11), ("Generator",21)):
                a.switch_page(page)
                self.assertEqual(len(a.targets), count)
                before = len(a.canvas.find_all())
                a.draw()
                self.assertEqual(len(a.canvas.find_all()), before)
        a.switch_page("Shortcuts")
        a.preset("Standard")
        self.assertEqual(a.page, "Generator")

    def test_presets(self):
        a = self.app
        for name, (length, _) in PRESETS.items():
            a.preset(name)
            self.assertEqual(len(a.password), length)
        self.assertTrue(a.password.isdigit())
        a.flip("digits")
        self.assertTrue(a.groups["digits"])
        a.set_length(14)
        self.assertEqual(len(a.password),14)
        a.conceal()
        a.generate()
        self.assertTrue(a.hidden)

    def test_clipboard(self):
        a = self.app
        a.clipboard_clear = Mock()
        a.clipboard_append = Mock()
        a.sequence = Mock(return_value=10)
        a.clipboard_get = Mock(return_value=a.password)
        a.copy()
        a.generate()
        a.seconds = 1
        a.after_cancel(a.clip_timer)
        a.countdown()
        self.assertEqual(a.clipboard_clear.call_count,2)
        a.copy()
        a.sequence.return_value = 11
        a.after_cancel(a.clip_timer)
        a.countdown()
        self.assertEqual(a.clipboard_clear.call_count,3)
        self.assertEqual(a.seconds,0)


if __name__ == "__main__":
    unittest.main()
