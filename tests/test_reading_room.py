"""Contract checks for the public reading room, independent of the database."""
import json
import re
from unittest import TestCase

import country_sourcing
import materials
import professional_tools
import reference_library
import server
import ui


class Capture:
    def reply(self, status, body, *args):
        self.status, self.body = status, body


class ReadingRoom(TestCase):
    def test_main_collections(self):
        home = server.homepage()
        for items, unit in [(materials.DATA, "profiles"), (reference_library.GUIDE_DATA, "articles"),
                            (professional_tools.TOOLS, "tools"), (country_sourcing.COUNTRIES, "markets")]:
            self.assertIn(f"{len(items)} {unit}", home)
        graph = json.loads(re.search(r'application/ld\+json">(.*?)</script>', home)[1])["@graph"]
        group = next(n for n in graph if n["@type"] == "ItemList")
        for entry in group["itemListElement"]:
            self.assertIn('href="' + entry["url"][len(server.SITE):] + '"', home)
        for name in ("folio.webp", "folio-small.webp"):
            self.assertIn(name, ui.IMAGES)
            self.assertIn(name, home)

    def test_public_alternates(self):
        h = Capture()
        for module, prefix, keys, field in [
            (reference_library, "/guides/", reference_library.GUIDE_DATA, "title"),
            (country_sourcing, "/sourcing/", country_sourcing.COUNTRIES, "countries"),
            (materials, "/materials/", materials.DATA, "material")
        ]:
            for key in keys:
                path = prefix + key
                module.get(h, path, {})
                self.assertEqual(h.status, 200, path)
                html = h.body
                self.assertEqual(html.count("<h1>"), 1, path)
                for anchor in re.findall(r'href="#([^"]+)"', html):
                    self.assertIn('id="' + anchor + '"', html, path)
                url = re.search(r'rel="alternate" type="application/json" href="([^"]+)"', html)[1]
                parsed = server.urlsplit(url)
                module.get(h, parsed.path, server.parse_qs(parsed.query))
                self.assertEqual(h.status, 200)
                row = json.loads(h.body)[field]
                if field == "material":
                    self.assertEqual(row["slug"], key)
                elif field == "countries":
                    self.assertEqual(row[0]["code"], key)
                else:
                    self.assertEqual(row, keys[key]["title"])
