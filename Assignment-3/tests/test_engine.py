"""Tests for the calculation rules. No window is opened."""

import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from calculator_engine import (Calculator, CalculatorError, evaluate,
                               format_number)

# Easier to type in a test than the real key names.
KEYS = {"-": "−", "*": "×", "/": "÷", "<": "⌫"}


def enter(keys, calculator=None):
    calculator = calculator or Calculator()
    for key in keys.replace(" ", ""):
        calculator.press(KEYS.get(key, key))
    return calculator


class EngineTestCase(unittest.TestCase):
    def check(self, cases):
        for keys, expected in cases:
            with self.subTest(keys=keys):
                calculator = enter(keys)
                self.assertEqual(calculator.text, expected)
                self.assertEqual(calculator.message, "")

    def check_message(self, keys, message, text):
        calculator = enter(keys)
        self.assertEqual(calculator.message, message)
        self.assertEqual(calculator.text, text)
        return calculator


class CalculationTests(EngineTestCase):
    def test_four_operations(self):
        self.check([("5+3=", "8"), ("10-4=", "6"), ("6*7=", "42"),
                    ("20/5=", "4")])

    def test_decimals(self):
        self.check([("2.5+1.5=", "4"), ("0.1+0.2=", "0.3"),
                    ("1.05*3=", "3.15"), (".5+.5=", "1"), ("5.+1=", "6")])

    def test_percentage_divides_by_100(self):
        self.check([("10%=", "0.1"), ("200*10%=", "20"), ("50%+50%=", "1"),
                    ("200+10%=", "200.1"), ("5/50%=", "10")])

    def test_multiplication_and_division_come_first(self):
        self.check([("2+3*4=", "14"), ("20-6/2=", "17"), ("2*3+4*5=", "26"),
                    ("8/4/2=", "1"), ("10-2-3=", "5")])

    def test_negative_numbers(self):
        self.check([("3-5=", "−2"), ("-5+3=", "−2"), ("6*-7=", "−42"),
                    ("-6/-3=", "2"), ("-0.5*4=", "−2")])

    def test_results_are_not_rounded_between_steps(self):
        self.check([("1/3=*3=", "1"), ("1/3*3-1=", "0"), ("2/7=*7=", "2")])

    def test_repeated_calculations(self):
        self.check([("5+3=*2=-6=", "10"), ("5+3=2+2=", "4"),
                    ("5+3===", "8"), ("50=%=", "0.5")])

    def test_large_and_small_values(self):
        self.check([("999999999999999+1=", "1e+15"),
                    ("999999999999999*999999999999999=",
                     "9.99999999999998e+29"),
                    ("1/1000000=", "0.000001"),
                    ("1/100000000000=", "1e−11")])

    def test_result_that_is_too_large(self):
        keys = "*".join(["999999999999999"] * 7)
        calculator = enter(keys + "=")
        self.assertEqual(calculator.message, "The result is too large")

    def test_random_calculations_match_python(self):
        # eval() is safe here: the test itself builds the text.
        generator = random.Random(3)
        for _ in range(500):
            tokens = [str(generator.randint(1, 999))]
            for _ in range(generator.randint(1, 6)):
                tokens += [generator.choice("+-*/"),
                           str(generator.randint(1, 999))]
            expected = eval("".join(f"Fraction({token})" if token.isdigit()
                                    else token for token in tokens))
            with self.subTest(tokens=tokens):
                self.assertEqual(
                    evaluate([KEYS.get(token, token) for token in tokens]),
                    expected)


class InvalidInputTests(EngineTestCase):
    def test_division_by_zero_keeps_the_entry(self):
        for keys, text in (("5/0=", "5 ÷ 0"), ("0/0=", "0 ÷ 0"),
                           ("5/0.0=", "5 ÷ 0.0"), ("5/0%=", "5 ÷ 0%")):
            with self.subTest(keys=keys):
                self.check_message(keys, "Cannot divide by zero", text)

    def test_calculator_still_works_after_an_error(self):
        calculator = enter("5/0=")
        enter("<2=", calculator)
        self.assertEqual((calculator.text, calculator.message), ("2.5", ""))

    def test_second_decimal_point_is_refused(self):
        self.check_message("1.2.", "This number already has a decimal point",
                           "1.2")
        self.assertEqual(enter("1.2.3").text, "1.23")
        self.assertEqual(enter("1.2+3.4=").text, "4.6")

    def test_empty_and_incomplete_entries(self):
        self.check_message("=", "Enter a calculation first", "0")
        self.check_message("5+=", "Enter a number after +", "5 + ")
        self.check_message("5*-=", "Enter a number after ×", "5 × −")
        self.check_message("-=", "Enter a number first", "−")

    def test_new_operator_replaces_the_old_one(self):
        self.check([("5+*3=", "15"), ("5*-+3=", "8"), ("5--3=", "2"),
                    ("5+-3=", "2"), ("5*--3=", "−15")])

    def test_operator_or_percent_without_a_number(self):
        for key in "+*/":
            self.check_message(key, "Enter a number first", "0")
        self.check_message("-+", "Enter a number first", "−")
        self.check_message("%", "Enter a number before %", "0")
        self.check_message("5+%", "Enter a number before %", "5 + ")

    def test_percent_twice_or_followed_by_a_digit(self):
        self.check_message("5%%", "This number already has %", "5%")
        self.check_message("5%5", "Enter an operator after %", "5%")
        self.check_message("5%.", "Enter an operator after %", "5%")

    def test_leading_zeros(self):
        self.check([("007", "7"), ("000", "0"), ("0.05", "0.05"),
                    ("5*-07", "5 × −7")])

    def test_length_limits(self):
        self.check_message("1234567890123456", "The limit is 15 digits",
                           "123456789012345")
        self.assertEqual(enter("1+" * 20 + "1").message,
                         "This calculation is too long")

    def test_evaluate_refuses_a_malformed_calculation(self):
        for tokens in ([], ["+"], ["5", "+"], ["5", "5"], ["5", "%", "%"],
                       ["+", "5"], ["abc"], ["5", "×", "-"], ["1.2.3"],
                       ["__import__('os')"]):
            with self.subTest(tokens=tokens):
                with self.assertRaises(CalculatorError):
                    evaluate(tokens)

    def test_random_keys_never_break_the_calculator(self):
        generator = random.Random(7)
        for _ in range(3000):
            calculator = Calculator()
            for _ in range(25):
                calculator.press(generator.choice("0123456789.+−×÷%=C⌫"))
                self.assertIsInstance(calculator.text + calculator.preview,
                                      str)
            enter("C 5+3=", calculator)
            self.assertEqual((calculator.text, calculator.message), ("8", ""))


class ClearAndBackspaceTests(EngineTestCase):
    def test_clear_resets_everything(self):
        for keys in ("12+3C", "5+3=C", "5/0=C"):
            with self.subTest(keys=keys):
                calculator = enter(keys)
                self.assertEqual((calculator.text, calculator.history,
                                  calculator.message, calculator.preview),
                                 ("0", "", "", ""))

    def test_backspace_removes_the_last_character(self):
        self.check([("123<", "12"), ("1.5<", "1."), ("5+<", "5"),
                    ("5%<", "5"), ("5+12<<", "5 + "), ("5*-<", "5 × "),
                    ("7<", "0"), ("<", "0")])

    def test_backspace_after_a_result_removes_the_result(self):
        self.check([("5+7=<", "0")])

    def test_digit_after_removing_the_operator_from_a_result(self):
        self.check([("5+3=+<2", "2"), ("5+3=%<2", "2"), ("5+3=+<.5", "0.5"),
                    ("5+3=+<+1=", "9")])


class DisplayTextTests(EngineTestCase):
    def test_preview_and_history(self):
        self.assertEqual(enter("2+3").preview, "= 5")
        self.assertEqual(enter("10%").preview, "= 0.1")
        for keys in ("2", "2+", "5/0", "2+3="):
            self.assertEqual(enter(keys).preview, "")
        self.assertEqual(enter("2+3=").history, "2 + 3 =")

    def test_rounded_results_are_marked(self):
        self.assertEqual(enter("1/3").preview, "≈ 0.333333333333333")
        self.assertEqual(enter("1/3=").history, "1 ÷ 3 ≈")

    def test_format_number(self):
        for value, expected in ((Fraction(5, 2), ("2.5", True)),
                                (Fraction(100), ("100", True)),
                                (Fraction(0), ("0", True)),
                                (Fraction(2, 3), ("0.666666666666667", False)),
                                (Fraction(10) ** 20, ("1e+20", True))):
            with self.subTest(value=value):
                self.assertEqual(format_number(value), expected)


if __name__ == "__main__":
    unittest.main()
