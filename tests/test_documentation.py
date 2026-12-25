"""Guard published Markdown against GitHub math/diagram regressions."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "projects/project01_digital_modulation"
GUIDE = ROOT / "docs/technical-guide.html"
MARKDOWN = [ROOT / "README.md", *sorted(PROJECT.rglob("*.md"))]
MATH = re.compile(r"\$\$\s*(.*?)\s*\$\$|\$([^\n$]+)\$", re.S)


def prose(path):
    return re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)


def math_expressions(path):
    return [block or inline for block, inline in MATH.findall(prose(path))]


class GuideParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.images = []
        self.math_count = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
        if tag == "img":
            self.images.append(attrs.get("src", ""))
        if tag == "math":
            self.math_count += 1


class DocumentationTests(unittest.TestCase):
    def test_github_math_compatibility(self):
        for path in MARKDOWN:
            source = path.read_text(encoding="utf-8")
            self.assertNotIn("```mermaid", source, path)
            for equation in math_expressions(path):
                with self.subTest(path=path.name, equation=equation):
                    # Markdown unescapes punctuation before handing it to its
                    # math renderer. Prefer explicit LaTeX letter commands.
                    self.assertIsNone(re.search(r"\\[^A-Za-z\s]", equation))
                    self.assertNotIn("%", equation)
                    self.assertNotIn(r"\operatorname", equation)
                    depth = 0
                    for char in equation:
                        depth += (char == "{") - (char == "}")
                        self.assertGreaterEqual(depth, 0)
                    self.assertEqual(depth, 0)

    def test_relative_markdown_targets_exist(self):
        for path in MARKDOWN:
            for target in re.findall(r"!?\[[^\]]+\]\(([^)]+)\)", prose(path)):
                if target.startswith(("https://", "http://", "#", "mailto:")):
                    continue
                with self.subTest(path=path.name, target=target):
                    self.assertTrue((path.parent / unquote(target.split("#")[0])).exists())

    def test_reading_edition_math_and_links(self):
        guide = GuideParser()
        guide.feed(GUIDE.read_text(encoding="utf-8"))
        expected = sum(len(math_expressions(path)) for path in
                       [PROJECT / "README.md", *sorted((PROJECT / "theory").glob("*.md")),
                        PROJECT / "interview_review.md"])
        self.assertEqual(guide.math_count, expected)
        self.assertTrue(guide.images)
        self.assertTrue(all(src.startswith("data:image/") for src in guide.images))
        self.assertIn("index.html", guide.links)
        self.assertFalse([href for href in guide.links if
                          href.startswith("#") and unquote(href[1:]) not in guide.ids])


if __name__ == "__main__":
    unittest.main()
