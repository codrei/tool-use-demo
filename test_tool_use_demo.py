"""Tests that need no API key: the model is replaced by a fake that follows the same message shapes."""
import unittest

from tool_use_demo import get_price, run


def fake_model(contents):
    last = contents[-1]["parts"][0]
    if "text" in last:  # first round: ask for the function
        return {"role": "model", "parts": [{"functionCall": {"name": "get_price", "args": {"product": "Iced Latte"}}}]}
    price = last["functionResponse"]["response"]["price_php"]  # second round: use my function's result
    return {"role": "model", "parts": [{"text": f"The iced latte costs {price} pesos."}]}


class GetPrice(unittest.TestCase):
    def test_known_product_ignores_case_and_spaces(self):
        self.assertEqual(get_price("  Iced LATTE "), {"product": "iced latte", "price_php": 120})

    def test_unknown_product_returns_an_error_not_a_crash(self):
        self.assertIn("error", get_price("pizza"))


class Loop(unittest.TestCase):
    def test_model_asks_then_answers_with_the_real_price(self):
        self.assertEqual(run("How much is the iced latte?", call_model=fake_model), "The iced latte costs 120 pesos.")

    def test_stops_if_the_model_never_stops_asking(self):
        always_asks = lambda _: {"role": "model", "parts": [{"functionCall": {"name": "get_price", "args": {"product": "x"}}}]}
        self.assertTrue(run("loop", call_model=always_asks).startswith("Stopped"))


if __name__ == "__main__":
    unittest.main()
