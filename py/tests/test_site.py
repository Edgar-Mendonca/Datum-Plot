"""docs/site.json feeds the Datum family site (FAMILY §10): it must never be empty or invalid (0.7.1 committed it
empty by mistake; restored in the fix after 0.7.2)."""
import json
import os
import unittest

SITE = os.path.join(os.path.dirname(__file__), "..", "..", "docs", "site.json")


class SiteJson(unittest.TestCase):
    def test_valid_and_complete(self):
        with open(SITE, encoding="utf-8") as f:
            d = json.load(f)
        for k in ("id", "name", "tagline", "about", "steps", "highlights", "screenshots", "roadmap"):
            self.assertTrue(d.get(k), k)
        self.assertGreaterEqual(len(d["highlights"]), 8)
        self.assertTrue(any(r["when"] == "Next" for r in d["roadmap"]))
        root = os.path.join(os.path.dirname(SITE), "..")
        for s in d["screenshots"]:
            self.assertTrue(os.path.isfile(os.path.join(root, s if isinstance(s, str) else s.get("src", ""))), s)


if __name__ == "__main__":
    unittest.main()
