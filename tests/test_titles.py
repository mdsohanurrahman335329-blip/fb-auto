import unittest

from fb_auto.titles import _clean_title


class TitleValidationTests(unittest.TestCase):
    def test_strips_title_prefix(self):
        self.assertEqual(_clean_title("Title: A clear video title"), "A clear video title")

    def test_rejects_empty_title(self):
        with self.assertRaises(ValueError):
            _clean_title(" ")

    def test_rejects_overlong_title(self):
        with self.assertRaises(ValueError):
            _clean_title("x" * 101)


if __name__ == "__main__":
    unittest.main()
