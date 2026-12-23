"""Offline checks that run the notebook's own analysis cells on synthetic data."""
import ast
import json
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
from textblob import TextBlob

NOTEBOOK = Path(__file__).parents[1] / "Twitter Analizi-github.ipynb"
CELLS = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
CODE = ["".join(cell["source"]) for cell in CELLS if cell["cell_type"] == "code"]


def last_definition(name):
    """Load the final version of a notebook function, as a top-to-bottom run would leave it."""
    source = [code for code in CODE if code.lstrip().startswith("def ") and name + "(" in code.split(":")[0]][-1]
    scope = {"TextBlob": TextBlob}
    exec(source, scope)
    return scope[name]


def tweet(number, text, day):
    author = SimpleNamespace(screen_name=f"user{number}", followers_count=number * 10, location="Test")
    return SimpleNamespace(
        id=number, text=text, created_at=datetime(2024, 1, day, 9), retweeted=False, retweet_count=number,
        favorite_count=number * 2, source="synthetic", author=author, entities={"hashtags": [{"text": "test"}]},
    )


TWEETS = [tweet(1, "I love this great phone", 1), tweet(2, "This is a terrible, awful day", 2), tweet(3, "Phone 123", 3)]


class NotebookTest(unittest.TestCase):
    def test_credentials_come_only_from_the_environment(self):
        names = {"consumer_key", "consumer_secret", "access_token", "access_token_secret"}
        found = set()
        for code in CODE:
            if not any(name in code for name in names):
                continue
            for node in ast.walk(ast.parse(code)):
                if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) in names:
                    # Compare without echoing the value, so a leaked secret never reaches test output.
                    from_env = ast.unparse(node.value).startswith("os.environ[")
                    self.assertTrue(from_env, f"{node.targets[0].id} must be read from os.environ")
                    found.add(node.targets[0].id)
        self.assertEqual(found, names)

    def test_tweet_frames_keep_rows_and_author_fields(self):
        for name in ("tweets_df", "hashtag_df"):
            frame = last_definition(name)(TWEETS)
            self.assertEqual(frame["id"].tolist(), [1, 2, 3])
            self.assertEqual(frame["user_screen_name"].tolist(), ["user1", "user2", "user3"])
        self.assertEqual(last_definition("timeline_df")(TWEETS)["favorite_count"].tolist(), [2, 4, 6])

    def test_weekday_cells_run_on_current_pandas(self):
        cells = [code for code in CODE if code.startswith('df["gunler"] =')]
        self.assertEqual(len(cells), 2)
        for code in cells:
            frame = last_definition("hashtag_df")(TWEETS)
            exec(code, {"df": frame})
            self.assertEqual(frame["gunler"].tolist(), ["Monday", "Tuesday", "Wednesday"])

    def test_cleaning_lines_remove_punctuation_and_digits(self):
        lines = [line for code in CODE for line in code.splitlines() if "regex=True" in line]
        self.assertEqual(len(lines), 4)
        frame = pd.DataFrame({"text": ["phone, 123!"]})
        for line in lines[:2]:
            exec(line, {"df": frame})
        self.assertEqual(frame["text"].iloc[0].strip(), "phone")

    def test_sentiment_classes(self):
        frame = last_definition("sentiment_skorla")(last_definition("hashtag_df")(TWEETS))
        self.assertEqual(frame["duygu_sinifi"].tolist(), ["Pozitif", "Negatif", "Notr"])


if __name__ == "__main__":
    unittest.main()
