# Assignment 3: Graphical Calculator

Software Construction and Development, Fall 2026

A desktop calculator written in Python with Tkinter.

## Files

| File | Purpose |
|---|---|
| `calculator.py` | The window: buttons, display, mouse and keyboard events |
| `calculator_engine.py` | The rules: checks every key and calculates results |
| `tests/test_engine.py` | Tests for the rules |
| `tests/test_gui.py` | Tests that open and use the real window |
| `Assignment_3_Calculator_Report.pdf` | Report |

## Run

You need Python 3.9 or later with Tkinter. The standard Python installer for
Windows includes it. No other packages are needed.

```bash
python calculator.py
```

On Ubuntu, Tkinter is a separate package called `python3-tk`, and the command is
`python3 calculator.py`. The calculator has been tested on Windows 11 only.

## Keys

| Button | Keyboard | Action |
|---|---|---|
| `0` to `9` | `0` to `9` | Enter a digit |
| `.` | `.` or `,` | Decimal point |
| `+` `−` `×` `÷` | `+` `-` `*` `/` | Operator |
| `%` | `%` | Divide the number by 100 |
| `=` | Enter or `=` | Show the result |
| `⌫` | Backspace | Remove the last character, or a whole result |
| `C` | Esc or Delete | Clear everything |

## How it calculates

- **Order:** multiplication and division come first, so `2 + 3 × 4 = 14`.
- **Percentage:** `%` always divides the number before it by 100. `10%` is
  `0.1`, `200 × 10%` is `20`, and `200 + 10%` is `200.1`. Some calculators give
  `220` for the last one.
- **Precision:** calculations are exact, so `0.1 + 0.2` is `0.3`. A result is
  shown with up to 15 digits, and `≈` means that it was rounded.
- **Negative numbers:** press `−` first, or after `×` or `÷`, as in `6 × −7`.
- **Preview:** the result so far appears below the calculation while you type.

## Invalid input

The calculator shows a message and keeps what you typed, so you can correct it.

| Input | What happens |
|---|---|
| `5 ÷ 0` | "Cannot divide by zero" |
| `1.2.` | The second decimal point is refused |
| `5 + =` | "Enter a number after +" |
| `5 + ×` | The new operator replaces the old one |
| More than 15 digits in a number | The extra digits are refused |

## Test

```bash
python tests/test_engine.py
python tests/test_gui.py
```

The second command opens the calculator window several times for a few seconds.
Do not type while it runs.

## Limitations

- No brackets, memory keys or calculation history.
- A calculation can have up to 40 parts, and a result must be below 10^100.
