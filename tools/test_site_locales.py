"""Offline contract checks for static bilingual pages and indexing."""
import unittest
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import xml.etree.ElementTree as ET

SITE = Path(__file__).resolve().parents[1] / "site"
ORIGIN = "https://jstudios.pages.dev"
S = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
X = "{http://www.w3.org/1999/xhtml}"

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.canonical = []
        self.alternates = {}
        self.noindex = False
        self.links = []
        self.ids = set()
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "meta" and a.get("name", "").lower() == "robots":
            self.noindex |= "noindex" in a.get("content", "").lower()
        if tag == "link":
            if a.get("rel") == "canonical":
                self.canonical.append(a.get("href"))
            if a.get("rel") == "alternate" and "hreflang" in a:
                self.alternates[a["hreflang"]] = a.get("href")
        if "id" in a:
            self.ids.add(a["id"])
        for attr in ("href", "src"):
            v = a.get(attr, "")
            if v.startswith("/") and not v.startswith("//"):
                self.links.append(v)

def route(path):
    rel = path.relative_to(SITE).as_posix()
    return "/" + (rel[:-10] if rel.endswith("index.html") else rel)

def alternate(de):
    return {"de": ORIGIN + de, "en": ORIGIN + "/en" + de, "x-default": ORIGIN + de}

class Locales(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {route(p): Page(p) for p in SITE.rglob("*.html")}

    def test_pairs_and_canonical(self):
        for r, page in self.pages.items():
            en = r.startswith("/en/")
            de = r[3:] if en else r
            counterpart = de if en else "/en" + de
            with self.subTest(route=r):
                self.assertIn(counterpart, self.pages)
                self.assertEqual(page.lang, "en" if en else "de")
                self.assertEqual(page.noindex, self.pages[counterpart].noindex)
                if not page.noindex:
                    self.assertEqual(page.canonical, [ORIGIN + r])
                    self.assertEqual(page.alternates, alternate(de))

    def test_sitemap(self):
        root = ET.parse(SITE / "sitemap.xml").getroot()
        entries = {}
        for node in root.findall(S + "url"):
            url = node.findtext(S + "loc")
            self.assertTrue(url.startswith(ORIGIN + "/"))
            self.assertNotIn(url, entries)
            entries[url] = {n.get("hreflang"): n.get("href") for n in node.findall(X + "link")}
        self.assertEqual(set(entries), {ORIGIN + r for r, p in self.pages.items() if not p.noindex})
        for url, links in entries.items():
            r = url.removeprefix(ORIGIN)
            self.assertEqual(links, alternate(r[3:] if r.startswith("/en/") else r))

    def test_local_references(self):
        for r, page in self.pages.items():
            for link in page.links:
                u = urlsplit(link)
                path = unquote(u.path)
                with self.subTest(route=r, link=link):
                    target = SITE / path.lstrip("/")
                    self.assertTrue(target.is_file() or (target / "index.html").is_file())
                    if path in self.pages and u.fragment:
                        self.assertIn(unquote(u.fragment), self.pages[path].ids)

    def test_major_project_links(self):
        for prefix in ("", "en/"):
            s = (SITE / prefix / "index.html").read_text(encoding="utf-8")
            cards = re.findall(r'<article\b[^>]*>.*?</article>', s, re.S)
            linked = []
            for card in cards:
                title = re.search(r'<h3[^>]*>\s*<a class="product-name-link" href="([^"]+)"', card)
                if title:
                    linked.append(title[1])
                if re.search(r'class="product [^"]*major', card):
                    self.assertIsNotNone(title)
                    actions = re.search(r'<div class="product-primary-actions"><a class="button" href="([^"]+)"', card)
                    self.assertIsNotNone(actions)
                    self.assertEqual(actions[1], title[1])
            self.assertEqual(len(linked), 10)
            self.assertEqual(len(set(linked)), 10)

    def test_unified_desktop_hero(self):
        for prefix in ("", "en/"):
            for project, marker in (("lenslink", "s25-rear-silverblue.svg"), ("metaclear", "tablet-frame.webp")):
                s = (SITE / prefix / "projects" / project / "index.html").read_text(encoding="utf-8")
                hero = re.search(r'<figure class="unified-stage">.*?</figure>', s, re.S)
                self.assertIsNotNone(hero)
                self.assertIn(marker, hero[0])
                self.assertNotIn("monitor-frame.webp", hero[0])
                self.assertIn('data-desktop-open=', hero[0])
                self.assertIn('id="desktop-showcase"', s)
                if project == "metaclear":
                    self.assertIn("metaclear-wordmark-white.svg", hero[0])


if __name__ == "__main__":
    unittest.main()
