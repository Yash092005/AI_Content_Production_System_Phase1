
import unittest

from app.strategy.predict import heuristic_predict
from app.strategy.router import route


class FrameworkRoutingTests(unittest.TestCase):

    def check_framework(self, prompt, expected):
        strategy = heuristic_predict(prompt)
        result = route(strategy)
        self.assertEqual(
            result["framework"],
            expected,
            f"Prompt: {prompt}\nStrategy: {strategy}\nRoute: {result}"
        )

    def test_educational_blog_uses_bluf(self):
        self.check_framework(
            "Write an educational Python blog for beginners", "BLUF"
        )

    def test_saas_lead_generation_uses_aida(self):
        self.check_framework(
            "Create a SaaS landing page to generate leads for businesses",
            "AIDA"
        )

    def test_comparison_article_uses_bluf(self):
        self.check_framework(
            "Write a comparison article about Python vs Java", "BLUF"
        )

    def test_product_purchase_uses_aida(self):
        self.check_framework(
            "Create a product page encouraging customers to buy headphones",
            "AIDA"
        )

    def test_outcome_focused_homepage_uses_bab(self):
        self.check_framework(
            "Create a homepage for a company helping people grow their business",
            "BAB"
        )

    def test_problem_solving_article_uses_pas(self):
        self.check_framework(
            "Write an article explaining how to fix common SQL errors",
            "PAS"
        )


if __name__ == "__main__":
    unittest.main()
