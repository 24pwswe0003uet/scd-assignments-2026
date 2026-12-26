"""Tests that open the real window and use its buttons and keyboard events."""

import sys
import tkinter as tk
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from calculator import ERROR, KEYPAD, CalculatorApp, KeyButton


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        # An error inside a callback must fail the test, not only be printed.
        self.callback_errors = []
        self.root.report_callback_exception = (
            lambda *error: self.callback_errors.append(error))
        self.app = CalculatorApp(self.root)
        self.root.update()

    def tearDown(self):
        self.assertEqual(self.callback_errors, [])

    def click(self, keys):
        """Send mouse events to the middle of each button."""
        for key in keys:
            button = self.app.buttons[key]
            x, y = button.winfo_width() // 2, button.winfo_height() // 2
            button.event_generate("<ButtonPress-1>", x=x, y=y)
            button.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.root.update()

    def shown(self):
        """Return the three lines that are drawn on the display."""
        display = self.app.display
        return [display.itemcget(item, "text") for item in display.find_all()
                if display.type(item) == "text"]

    def test_window_opens_with_every_button_visible(self):
        self.assertTrue(self.root.winfo_viewable())
        self.assertEqual(self.root.title(), "Calculator")
        self.assertEqual(self.shown(), ["", "0", ""])
        self.assertEqual(set(self.app.buttons), set("0123456789.+−×÷%=C⌫"))
        for key, button in self.app.buttons.items():
            with self.subTest(key=key):
                self.assertTrue(button.winfo_viewable())
                self.assertGreaterEqual(button.winfo_width(), 48)
                self.assertGreaterEqual(button.winfo_height(), 48)
                self.assertLessEqual(button.winfo_rootx() + button.winfo_width(),
                                     self.root.winfo_rootx()
                                     + self.root.winfo_width())

    def test_every_digit_button(self):
        self.click("1234567890")
        self.assertEqual(self.shown()[1], "1234567890")

    def test_calculations_with_the_mouse(self):
        for keys, history, result in (
                ("5+3=", "5 + 3 =", "8"), ("10−4=", "10 − 4 =", "6"),
                ("6×7=", "6 × 7 =", "42"), ("20÷5=", "20 ÷ 5 =", "4"),
                ("2.5+1.5=", "2.5 + 1.5 =", "4"), ("10%=", "10% =", "0.1")):
            with self.subTest(keys=keys):
                self.click("C" + keys)
                self.assertEqual(self.shown(), [history, result, ""])

    def test_division_by_zero_is_shown_in_the_error_colour(self):
        self.click("5÷0=")
        self.assertEqual(self.shown(),
                         ["", "5 ÷ 0", "Cannot divide by zero"])
        note = self.app.display.find_all()[-1]
        self.assertEqual(self.app.display.itemcget(note, "fill"), ERROR)

    def test_clear_and_backspace(self):
        self.click("123⌫")
        self.assertEqual(self.shown()[1], "12")
        self.click("C")
        self.assertEqual(self.shown(), ["", "0", ""])

    def test_releasing_outside_a_button_does_nothing(self):
        button = self.app.buttons["7"]
        button.event_generate("<ButtonPress-1>", x=5, y=5)
        button.event_generate("<ButtonRelease-1>", x=-40, y=5)
        self.assertEqual(self.shown()[1], "0")

    def test_keyboard(self):
        self.root.focus_force()
        self.root.update()

        def type_keys(*names):
            for name in names:
                self.root.event_generate(f"<KeyPress-{name}>")
            self.root.update()

        type_keys("6", "asterisk", "7", "Return")
        self.assertEqual(self.shown()[:2], ["6 × 7 =", "42"])
        type_keys("Escape")
        self.assertEqual(self.shown()[1], "0")
        type_keys("1", "2", "period", "5", "BackSpace", "minus", "4", "slash",
                  "2", "plus", "8", "percent")
        self.assertEqual(self.shown()[1], "12 − 4 ÷ 2 + 8%")
        type_keys("a", "space", "F1", "Tab")
        self.assertEqual(self.shown()[1], "12 − 4 ÷ 2 + 8%")

    def test_closing_just_after_a_key_cancels_the_flash(self):
        window = tk.Toplevel(self.root)
        button = KeyButton(window, "5", print, 1)
        button.flash()
        timer = button.flash_timer
        self.assertIn(timer, self.root.tk.call("after", "info"))
        window.destroy()
        self.assertNotIn(timer, self.root.tk.call("after", "info"))

    def test_long_entry_stays_inside_the_display(self):
        self.click("123456789012345×" * 4)
        display = self.app.display
        for item in display.find_all():
            if display.type(item) != "text":
                continue
            left, _, right, _ = display.bbox(item)
            self.assertGreaterEqual(left, 0)
            self.assertLessEqual(right, display.winfo_width())
        self.assertTrue(self.shown()[1].startswith("…"))

    def test_buttons_grow_with_the_window(self):
        button = self.app.buttons["5"]
        before = button.winfo_width(), button.winfo_height()
        self.root.geometry("600x800")
        self.root.update()
        self.assertGreater(button.winfo_width(), before[0])
        self.assertGreater(button.winfo_height(), before[1])

    def test_keypad_has_no_empty_cells(self):
        for row in KEYPAD:
            self.assertEqual(sum(span for _, span in row), 4)


if __name__ == "__main__":
    unittest.main()
