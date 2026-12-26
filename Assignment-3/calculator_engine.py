"""calculator_engine.py - Assignment 3: the rules of the calculator

This module has no window. It stores what the user has entered, checks every
key and calculates results, so it can be tested on its own.

An entry is a list of tokens. For example, 5 + 10% is ["5", "+", "10", "%"].
"""

from decimal import Context, Decimal
from fractions import Fraction

DECIMAL_POINT = "."
PERCENT = "%"
EQUALS = "="
CLEAR = "C"
BACKSPACE = "⌫"

# The minus operator and the sign of a negative number are different characters
# here, so that "5 − 3" and "5 × -3" cannot be confused.
MINUS = "−"
SIGN = "-"
OPERATORS = ("+", MINUS, "×", "÷")

MAX_DIGITS = 15           # In one typed number, and in a displayed result.
MAX_TOKENS = 40
LARGEST_RESULT = 10 ** 100


class CalculatorError(Exception):
    """A problem whose message can be shown to the user."""


def evaluate(tokens):
    """Return the exact value of the tokens as a Fraction.

    Multiplication and division are done before addition and subtraction.
    """
    if not tokens:
        raise CalculatorError("Enter a calculation first")

    total = Fraction(0)       # Sum of the finished terms.
    term = None               # The term being multiplied or divided.
    operator = "+"
    position = 0

    while True:
        number, position = _read_number(tokens, position, operator)

        if operator == "+":
            total, term = total + (term or 0), number
        elif operator == MINUS:
            total, term = total + (term or 0), -number
        elif operator == "×":
            term *= number
        elif number == 0:
            raise CalculatorError("Cannot divide by zero")
        else:
            term /= number

        if position == len(tokens):
            break
        operator = tokens[position]
        if operator not in OPERATORS:
            raise CalculatorError("This calculation is not valid")
        position += 1

    result = total + term
    if abs(result) >= LARGEST_RESULT:
        raise CalculatorError("The result is too large")
    return result


def _read_number(tokens, position, operator):
    """Read one number and any % after it. Return it and the next position."""
    if position == len(tokens) or tokens[position] == SIGN:
        raise CalculatorError(f"Enter a number after {operator}"
                              if position > 1 else "Enter a number first")
    try:
        number = Fraction(tokens[position])
    except ValueError:
        raise CalculatorError("This calculation is not valid") from None

    position += 1
    if position < len(tokens) and tokens[position] == PERCENT:
        number /= 100
        position += 1
    return number, position


def format_number(value):
    """Return the text for a result, and whether that text is exact."""
    # The value is rounded only here, once, and never during a calculation.
    rounded = Context(prec=MAX_DIGITS).divide(Decimal(value.numerator),
                                              Decimal(value.denominator))
    is_exact = Fraction(rounded) == value
    if rounded == 0:
        return "0", is_exact

    if -10 <= rounded.adjusted() < MAX_DIGITS:
        text = f"{rounded:f}"
        if "." in text:
            text = text.rstrip("0").rstrip(".")
    else:
        digits, exponent = f"{rounded:e}".split("e")
        if "." in digits:
            digits = digits.rstrip("0").rstrip(".")
        text = f"{digits}e{exponent}"
    return text, is_exact


class Calculator:
    """The state of the calculator. Every key goes through press()."""

    def __init__(self):
        self._clear()

    def _clear(self):
        self.tokens = []          # A result is stored as an exact Fraction.
        self.history = ""         # The calculation that gave this result.
        self.message = ""         # An error for the user, or nothing.

    # What the window shows

    @property
    def showing_result(self):
        return bool(self.history)

    @property
    def text(self):
        """The entry as the user should see it."""
        parts = []
        for token in self.tokens:
            if isinstance(token, Fraction):
                token = format_number(token)[0]
            if token in OPERATORS:
                parts.append(f" {token} ")
            else:
                parts.append(token.replace(SIGN, MINUS))
        return "".join(parts) or "0"

    @property
    def preview(self):
        """The result so far, or nothing if there is no result to show yet."""
        if self.showing_result or len(self.tokens) < 2:
            return ""
        try:
            text, is_exact = format_number(evaluate(self.tokens))
        except CalculatorError:
            return ""
        return f"{'=' if is_exact else '≈'} {text.replace(SIGN, MINUS)}"

    # Input

    def press(self, key):
        """Handle one key. A key that is not allowed only sets the message."""
        self.message = ""
        try:
            if key == CLEAR:
                self._clear()
            elif key == BACKSPACE:
                self._backspace()
            elif key == EQUALS:
                self._equals()
            elif key == PERCENT:
                self._percent()
            elif key in OPERATORS:
                self._operator(key)
            elif key == DECIMAL_POINT:
                self._decimal_point()
            elif len(key) == 1 and key in "0123456789":
                self._digit(key)
            else:
                raise ValueError(f"Unknown key: {key!r}")
        except CalculatorError as error:
            self.message = str(error)

    def _last(self):
        return self.tokens[-1] if self.tokens else None

    def _add(self, token):
        if len(self.tokens) >= MAX_TOKENS:
            raise CalculatorError("This calculation is too long")
        self.tokens.append(token)

    def _number_to_extend(self):
        """Return the number being typed, or "" if a new one should start."""
        if isinstance(self._last(), Fraction):
            self._clear()         # Typing after a result starts again.
        last = self._last()
        if last == PERCENT:
            raise CalculatorError("Enter an operator after %")
        return "" if last is None or last in OPERATORS else last

    def _set_number(self, old, new):
        if old:
            self.tokens[-1] = new
        else:
            self._add(new)

    def _digit(self, digit):
        number = self._number_to_extend()
        if sum(character.isdigit() for character in number) >= MAX_DIGITS:
            raise CalculatorError(f"The limit is {MAX_DIGITS} digits")
        if number in ("0", "-0"):
            self._set_number(number, number[:-1] + digit)    # 05 becomes 5
        else:
            self._set_number(number, number + digit)

    def _decimal_point(self):
        number = self._number_to_extend()
        if DECIMAL_POINT in number:
            raise CalculatorError("This number already has a decimal point")
        if number in ("", SIGN):
            self._set_number(number, number + "0.")
        else:
            self._set_number(number, number + ".")

    def _percent(self):
        last = self._last()
        if last is None or last == SIGN or last in OPERATORS:
            raise CalculatorError("Enter a number before %")
        if last == PERCENT:
            raise CalculatorError("This number already has %")
        self._add(PERCENT)
        self._tidy_number(-2)
        self.history = ""

    def _operator(self, operator):
        last = self._last()
        if last is None or self.tokens == [SIGN]:
            if operator != MINUS:
                raise CalculatorError("Enter a number first")
            self.tokens = [SIGN]
        elif last == SIGN:                      # 6 × - and another operator
            if operator != MINUS:
                self.tokens[-2:] = [operator]
        elif last in ("×", "÷") and operator == MINUS:
            self._add(SIGN)                     # 6 × -7
        elif last in OPERATORS:
            self.tokens[-1] = operator          # The new operator replaces it.
        else:
            self._add(operator)
            self._tidy_number(-2)
            self.history = ""

    def _tidy_number(self, index):
        """Remove a decimal point that has no digits after it."""
        if isinstance(self.tokens[index], str):
            self.tokens[index] = self.tokens[index].removesuffix(".")

    def _backspace(self):
        last = self._last()
        self.history = ""
        if isinstance(last, str) and len(last) > 1:
            self.tokens[-1] = last[:-1]
        elif self.tokens:
            self.tokens.pop()     # One character, or a whole result.

    def _equals(self):
        if self.showing_result:
            return
        result = evaluate(self.tokens)    # On an error the entry is kept.
        sign = "=" if format_number(result)[1] else "≈"
        self.history = f"{self.text} {sign}"
        self.tokens = [result]
