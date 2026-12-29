"""Automated validation tests for Prachi Zala's Portfolio Website.

Validates semantic HTML5 structure, SEO/OpenGraph meta tags, JSON-LD schema
integrity, accessibility (a11y), markup hygiene, and internal asset integrity
using the Python standard library.
"""

import json
import os
import re
import unittest
from html.parser import HTMLParser

PORTFOLIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(PORTFOLIO_DIR, "index.html")
STRUCTURED_DATA_PATH = os.path.join(PORTFOLIO_DIR, "structured-data.jsonld")


def _no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key detected: {key!r}")
        result[key] = value
    return result


class HTMLValidator(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.meta = {}
        self.images = []
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attr_dict = dict(attrs)
        self.tags.append((tag, attr_dict))

        if tag == "meta":
            name = attr_dict.get("name") or attr_dict.get("property")
            if name:
                self.meta[name.lower()] = attr_dict.get("content", "")

        if tag == "img":
            self.images.append(attr_dict)

        if tag == "a":
            self.links.append(attr_dict)

        if "id" in attr_dict:
            self.ids.add(attr_dict["id"])


class TestPortfolio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.exists(INDEX_PATH):
            raise FileNotFoundError(f"index.html not found at {INDEX_PATH}")
        with open(INDEX_PATH, "rb") as f:
            cls.raw_bytes = f.read()
        cls.content = cls.raw_bytes.decode("utf-8")
        cls.parser = HTMLValidator()
        cls.parser.feed(cls.content)

    def test_index_file_exists_and_not_empty(self):
        self.assertGreater(len(self.content.strip()), 500, "index.html is unexpectedly small or empty")

    def test_essential_meta_tags(self):
        self.assertIn("viewport", self.parser.meta, "Missing responsive viewport meta tag")
        self.assertIn("description", self.parser.meta, "Missing description meta tag for SEO")
        self.assertIn("author", self.parser.meta, "Missing author meta tag")

    def test_open_graph_social_cards(self):
        self.assertIn("og:title", self.parser.meta, "Missing og:title OpenGraph tag")
        self.assertIn("og:description", self.parser.meta, "Missing og:description OpenGraph tag")
        self.assertIn("og:type", self.parser.meta, "Missing og:type OpenGraph tag")

    def test_semantic_sections_exist(self):
        tags = [t[0] for t in self.parser.tags]
        self.assertTrue("header" in tags or "nav" in tags, "Missing semantic header or nav element")
        self.assertTrue("main" in tags or "section" in tags, "Missing main or section tags")
        self.assertIn("footer", tags, "Missing semantic footer tag")

    def test_image_accessibility_alt_attributes(self):
        for img in self.parser.images:
            self.assertIn("alt", img, f"Image missing required alt attribute for screen readers: {img}")

    def test_internal_anchor_integrity(self):
        for link in self.parser.links:
            href = link.get("href", "")
            if href.startswith("#") and len(href) > 1:
                target_id = href[1:]
                self.assertIn(target_id, self.parser.ids, f"Internal anchor #{target_id} has no matching element ID")

    def test_resume_file_present(self):
        resume_path = os.path.join(PORTFOLIO_DIR, "resume.pdf")
        self.assertTrue(os.path.exists(resume_path), "resume.pdf file is missing from portfolio root")
        self.assertGreater(os.path.getsize(resume_path), 1000, "resume.pdf appears corrupt or empty")

    def test_json_ld_valid_and_no_duplicate_keys(self):
        match = re.search(
            r'<script\s+type="application/ld\+json">(.*?)</script>',
            self.content,
            flags=re.S | re.I,
        )
        self.assertIsNotNone(match, "Missing inline JSON-LD structured data block")
        inline_data = json.loads(match.group(1), object_pairs_hook=_no_duplicate_keys)
        self.assertEqual(inline_data.get("@type"), "Person")

        if os.path.exists(STRUCTURED_DATA_PATH):
            with open(STRUCTURED_DATA_PATH, "r", encoding="utf-8") as f:
                external_data = json.load(f, object_pairs_hook=_no_duplicate_keys)
            self.assertEqual(external_data.get("@type"), "Person")

    def test_no_raw_latex_or_todo_comments(self):
        for forbidden in ("$R^2", "$MAE", "PASTE_CODE_HERE", "TODO:"):
            self.assertNotIn(forbidden, self.content, f"Unexpected placeholder or raw markup found: {forbidden}")

    def test_line_endings_and_blank_line_hygiene(self):
        self.assertNotIn(b"\r\r\n", self.raw_bytes, "Corrupted double-CR line endings detected")
        self.assertIsNone(
            re.search(r"\n{4,}", self.content.replace("\r\n", "\n")),
            "Excessive consecutive blank lines detected in index.html",
        )

    def test_link_schemes_and_known_redirects(self):
        for link in self.parser.links:
            href = link.get("href", "").strip()
            if not href or href.startswith("#") or href.endswith(".pdf"):
                continue
            self.assertTrue(
                href.startswith(("https://", "http://", "mailto:")),
                f"Unexpected link scheme in href={href!r}",
            )
            self.assertNotIn(
                "enterprise-knowledge-graph-engine",
                href,
                "Deprecated 404 repository link detected; use enterprise-knowledge-copilot",
            )


if __name__ == "__main__":
    unittest.main()
