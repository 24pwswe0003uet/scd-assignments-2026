"""calculator.py - Assignment 3: the calculator window

Run with: python calculator.py

The window only passes keys to the Calculator class and shows its state. All
the rules are in calculator_engine.py.
"""

import sys
import tkinter as tk
from tkinter import font as tkfont

from calculator_engine import (BACKSPACE, CLEAR, DECIMAL_POINT, EQUALS, MINUS,
                               OPERATORS, PERCENT, Calculator)

BACKGROUND = "#F5F3EF"
CARD = "#FFFFFF"
BORDER = "#E4DFD6"
TEXT = "#1A1A1A"
MUTED = "#6B6760"
ERROR = "#B3261E"

# Button colours: normal, under the mouse, pressed, text.
DIGIT_STYLE = ("#FFFFFF", "#F0EDE7", "#E2DDD3", TEXT)
OPERATOR_STYLE = ("#DCE5F7", "#CDD9F2", "#B9C9EA", TEXT)
TOOL_STYLE = ("#E9E4DA", "#DED8CB", "#D0C8B8", TEXT)
CLEAR_STYLE = ("#F8DDD5", "#F3CDC2", "#EAB8AA", TEXT)
EQUALS_STYLE = ("#1A1A1A", "#383838", "#555555", "#FFFFFF")

FONT = "Segoe UI"
HEADING_FONT = "Segoe UI Semibold"

# Each row: key and the number of columns it fills.
KEYPAD = (
    ((CLEAR, 1), (BACKSPACE, 1), (PERCENT, 1), ("÷", 1)),
    (("7", 1), ("8", 1), ("9", 1), ("×", 1)),
    (("4", 1), ("5", 1), ("6", 1), (MINUS, 1)),
    (("1", 1), ("2", 1), ("3", 1), ("+", 1)),
    (("0", 2), (DECIMAL_POINT, 1), (EQUALS, 1)),
)

KEYS_BY_CHARACTER = {
    "+": "+", "-": MINUS, "*": "×", "x": "×", "X": "×", "/": "÷",
    ".": DECIMAL_POINT, ",": DECIMAL_POINT, "%": PERCENT, "=": EQUALS,
    **{digit: digit for digit in "0123456789"},
}
KEYS_BY_NAME = {
    "Return": EQUALS, "KP_Enter": EQUALS, "BackSpace": BACKSPACE,
    "Escape": CLEAR, "Delete": CLEAR,
}


def style_for(key):
    if key == CLEAR:
        return CLEAR_STYLE
    if key == EQUALS:
        return EQUALS_STYLE
    if key in OPERATORS:
        return OPERATOR_STYLE
    if key in (BACKSPACE, PERCENT):
        return TOOL_STYLE
    return DIGIT_STYLE


def draw_rounded_box(canvas, radius, fill, outline):
    """Fill the canvas with a box that has rounded corners."""
    right, bottom = canvas.winfo_width() - 2, canvas.winfo_height() - 2
    left = top = 1
    points = []
    for x, y, next_x, next_y in (
            (left, top, right, top), (right, top, right, bottom),
            (right, bottom, left, bottom), (left, bottom, left, top)):
        step_x = radius * ((next_x > x) - (next_x < x))
        step_y = radius * ((next_y > y) - (next_y < y))
        # Repeating a point makes the smoothed line straight there.
        points += [x, y] + [x + step_x, y + step_y] * 2
        points += [next_x - step_x, next_y - step_y] * 2
    canvas.create_polygon(points, smooth=True, fill=fill, outline=outline)


def blend(widget, first, second):
    """Return the colour halfway between two, used to soften an edge."""
    pairs = zip(widget.winfo_rgb(first), widget.winfo_rgb(second))
    return "#" + "".join(f"{(a + b) // 514:02x}" for a, b in pairs)


class KeyButton(tk.Canvas):
    """A rounded button. Tkinter's own buttons cannot have round corners."""

    def __init__(self, parent, key, command, scale):
        super().__init__(parent, width=round(68 * scale),
                         height=round(58 * scale), background=BACKGROUND,
                         highlightthickness=0, cursor="hand2")
        self.key = key
        self.command = command
        self.radius = round(20 * scale)
        self.normal, self.hover, self.pressed, self.text_colour = style_for(key)
        self.colour = self.normal
        self.flash_timer = None

        self.bind("<Configure>", lambda event: self.draw())
        self.bind("<Enter>", lambda event: self.show(self.hover))
        self.bind("<Leave>", lambda event: self.show(self.normal))
        self.bind("<ButtonPress-1>", lambda event: self.show(self.pressed))
        self.bind("<ButtonRelease-1>", self.release)

    def draw(self):
        self.delete("all")
        outline = (BORDER if self.normal == CARD
                   else blend(self, self.colour, BACKGROUND))
        draw_rounded_box(self, self.radius, self.colour, outline)
        self.create_text(self.winfo_width() / 2, self.winfo_height() / 2,
                         text=self.key, fill=self.text_colour,
                         font=(HEADING_FONT, 17))

    def show(self, colour):
        self.colour = colour
        self.draw()

    def release(self, event):
        """Act only if the mouse is still on the button, like other buttons."""
        inside = (0 <= event.x < self.winfo_width()
                  and 0 <= event.y < self.winfo_height())
        self.show(self.hover if inside else self.normal)
        if inside:
            self.command(self.key)

    def flash(self):
        """Show briefly that this button's key was used on the keyboard."""
        self.stop_flash()
        self.show(self.pressed)
        self.flash_timer = self.after(110, lambda: self.show(self.normal))

    def stop_flash(self):
        if self.flash_timer:
            self.after_cancel(self.flash_timer)
            self.flash_timer = None

    def destroy(self):
        self.stop_flash()         # A timer must not run on a closed window.
        super().destroy()


class Display(tk.Canvas):
    """Shows the last calculation, the entry or result, and a message."""

    LARGEST_FONT, SMALLEST_FONT = 32, 15

    def __init__(self, parent, scale):
        super().__init__(parent, width=round(300 * scale),
                         height=round(134 * scale), background=BACKGROUND,
                         highlightthickness=0)
        self.scale = scale
        self.main_font = tkfont.Font(self, family=HEADING_FONT)
        self.history = self.main = self.note = ""
        self.note_colour = MUTED
        self.bind("<Configure>", lambda event: self.draw())

    def update_from(self, calculator):
        self.history = calculator.history
        self.main = calculator.text
        self.note = calculator.message or calculator.preview
        self.note_colour = ERROR if calculator.message else MUTED
        self.draw()

    def draw(self):
        self.delete("all")
        draw_rounded_box(self, round(24 * self.scale), CARD, BORDER)
        margin = round(18 * self.scale)
        right = self.winfo_width() - margin
        height = self.winfo_height()
        space = self.winfo_width() - 2 * margin

        small = tkfont.Font(self, family=FONT, size=11)
        self.create_text(right, height * 0.18, anchor="e", fill=MUTED,
                         font=small, text=shorten(self.history, small, space))
        self.create_text(right, height * 0.50, anchor="e", fill=TEXT,
                         font=self.main_font, text=self.fit_main_text(space))
        self.create_text(right, height * 0.83, anchor="e",
                         fill=self.note_colour, font=small,
                         text=shorten(self.note, small, space))

    def fit_main_text(self, space):
        """Use the largest font that fits, then hide the oldest characters."""
        for size in range(self.LARGEST_FONT, self.SMALLEST_FONT - 1, -1):
            self.main_font.configure(size=size)
            if self.main_font.measure(self.main) <= space:
                return self.main
        return shorten(self.main, self.main_font, space)


def shorten(text, font, space):
    if font.measure(text) <= space:
        return text
    while text and font.measure("…" + text) > space:
        text = text[1:]
    return "…" + text


class CalculatorApp:
    def __init__(self, root):
        self.root = root
        self.calculator = Calculator()
        scale = root.winfo_fpixels("1i") / 96     # Larger on a scaled screen.

        root.title("Calculator")
        root.configure(background=BACKGROUND)

        page = tk.Frame(root, background=BACKGROUND)
        page.pack(fill="both", expand=True,
                  padx=round(14 * scale), pady=round(14 * scale))
        for column in range(4):
            page.columnconfigure(column, weight=1, uniform="key")

        gap = round(4 * scale)
        self.display = Display(page, scale)
        self.display.grid(row=0, column=0, columnspan=4, sticky="nsew",
                          padx=gap, pady=(gap, round(12 * scale)))
        page.rowconfigure(0, weight=2)

        self.buttons = {}
        for row, keys in enumerate(KEYPAD, start=1):
            page.rowconfigure(row, weight=1, uniform="key")
            column = 0
            for key, span in keys:
                button = KeyButton(page, key, self.press, scale)
                button.grid(row=row, column=column, columnspan=span,
                            sticky="nsew", padx=gap, pady=gap)
                self.buttons[key] = button
                column += span

        root.bind("<Key>", self.on_key)
        root.update_idletasks()
        root.minsize(root.winfo_reqwidth(), root.winfo_reqheight())
        self.display.update_from(self.calculator)

    def press(self, key):
        self.calculator.press(key)
        self.display.update_from(self.calculator)

    def on_key(self, event):
        key = (KEYS_BY_NAME.get(event.keysym)
               or KEYS_BY_CHARACTER.get(event.char))
        if key:
            self.buttons[key].flash()
            self.press(key)


def main():
    if sys.platform == "win32":
        # Ask Windows for sharp text on screens that use display scaling.
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    root = tk.Tk()
    CalculatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
