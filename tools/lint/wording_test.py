"""Tests wording.py: the texts it rejects and the ones it leaves alone."""

import unittest

from tools.lint import wording

REJECTED = [
    (".md", "## How caching works"),  # wording: allow
    (".md", "## Why one target\n\nIs it fast?"),  # wording: allow
    (".md", "| Name | What it does |"),  # wording: allow
    (".md", "- **Why:** it is fast"),  # wording: allow
    (".md", "It is fast. How it does that is secret."),  # wording: allow
    (".rst", ".. dec:: Why one target"),  # wording: allow
    (".rst", "Where the files are\n-------------------"),  # wording: allow
    (".py", '"""What the parser does."""'),  # wording: allow
    (".py", "x = 1  # Whether it is on"),  # wording: allow
    (".rs", "/// Which files\n/// it reads."),  # wording: allow
    (".ts", 'const title = "How it works";'),  # wording: allow
    (".tsx", "<h1>Who may sign in</h1>"),  # wording: allow
    (".yaml", "title: What happens next"),  # wording: allow
]

ACCEPTED = [
    (".md", "## How does caching work?"),
    (".md", "Which of the two\nis faster? The first."),
    (".md", 'No heading ("What the parser does",\n"How it works") is allowed.'),  # wording: allow
    (".md", "The file shows What is new."),
    (".md", "It tells how caching works."),
    (".py", '# No text like "What it does".'),
    (".py", 'words = ["What", "How"]'),
    (".py", 'print("Why is it slow?")'),
    (".ts", 'ask("Who is it?", "Nobody.");'),
    (".ts", "const pick = (w: Which) => w;"),
    (".tsx", "<How how={steps} />"),
    (".rs", 'let s = "What a day"; // wording: allow'),
]


class WordingTest(unittest.TestCase):
    def test_rejects_text_that_asks_nothing(self):
        for suffix, text in REJECTED:
            with self.subTest(text):
                self.assertEqual([number for number, _ in wording.findings(text, suffix)], [1])

    def test_accepts_questions_examples_and_names(self):
        for suffix, text in ACCEPTED:
            with self.subTest(text):
                self.assertEqual(wording.findings(text, suffix), [])


if __name__ == "__main__":
    unittest.main()
