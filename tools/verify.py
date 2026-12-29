#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verify the built WellNote Lab site in dist/ (stdlib only).

Checks:
  - required pages and feed files exist
  - every HTML page has <title>, meta description, canonical, og:*, twitter:*
  - exactly one <h1> per page
  - every internal link / asset resolves to a file in dist/
  - hreflang alternates are reciprocal and point to existing pages
  - header language switch resolves and is reciprocal
  - JSON-LD blocks parse and contain @context/@type
  - sitemap URLs exist; RSS files are well-formed XML; robots.txt lists sitemap

Exit code 0 if everything passes, 1 otherwise.
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
CFG = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8"))
SITE = CFG["site_url"].rstrip("/")
PARSED = urlparse(SITE)
ORIGIN = f"{PARSED.scheme}://{PARSED.netloc}"
PREFIX = PARSED.path.rstrip("/")

REQUIRED = [
    "index.html",
    "en/index.html",
    "ko/magnesium-types-comparison/index.html",
    "en/magnesium-types-comparison/index.html",
    "ko/about/index.html",
    "en/about/index.html",
    "ko/category/supplement-comparisons/index.html",
    "en/category/supplement-comparisons/index.html",
    "sitemap.xml",
    "robots.txt",
    "rss.xml",
    "en/rss.xml",
    "ads.txt",
    "404.html",
]

errors: list[str] = []
warnings: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


def resolve(path: str) -> Path | None:
    """Map an internal URL path (no origin) to a file in dist/."""
    p = path
    if PREFIX and p.startswith(PREFIX):
        p = p[len(PREFIX):]
    if not p.startswith("/"):
        p = "/" + p
    rel = p.lstrip("/")
    if rel == "":
        rel = "index.html"
    elif rel.endswith("/"):
        rel = rel + "index.html"
    target = DIST / rel
    if target.is_file():
        return target
    if (target / "index.html").is_file():
        return target / "index.html"
    return None


def url_from_abs(value: str) -> str | None:
    if value.startswith(SITE):
        return value[len(SITE):] or "/"
    return None


def main() -> int:
    if not DIST.is_dir():
        print("dist/ not found — run python3 build.py first")
        return 1

    for rel in REQUIRED:
        if not (DIST / rel).is_file():
            fail(f"missing required file: dist/{rel}")

    html_files = sorted(DIST.rglob("*.html"))
    page_info: dict[str, dict] = {}

    for fp in html_files:
        rel = "/" + fp.relative_to(DIST).as_posix()
        url_path = rel[: -len("index.html")] if rel.endswith("/index.html") else rel
        text = fp.read_text(encoding="utf-8")
        info = {"path": url_path, "file": fp}

        title = re.search(r"<title>(.*?)</title>", text, re.S)
        if not title or not title.group(1).strip():
            fail(f"{url_path}: missing <title>")
        desc = re.search(r'<meta name="description" content="(.*?)">', text)
        if not desc or not desc.group(1).strip():
            fail(f"{url_path}: missing meta description")
        canon = re.search(r'<link rel="canonical" href="(.*?)">', text)
        if not canon:
            fail(f"{url_path}: missing canonical")
        else:
            expected = f"{SITE}{url_path}"
            if canon.group(1) != expected and not (url_path == "/404.html" and canon.group(1).endswith("/404.html")):
                fail(f"{url_path}: canonical {canon.group(1)} != {expected}")
        for prop in ("og:title", "og:description", "og:url", "og:type", "og:image"):
            if f'property="{prop}"' not in text:
                fail(f"{url_path}: missing {prop}")
        for name in ("twitter:card", "twitter:title", "twitter:description"):
            if f'name="{name}"' not in text:
                fail(f"{url_path}: missing {name}")
        if '<link rel="alternate" type="application/rss+xml"' not in text:
            fail(f"{url_path}: missing RSS alternate link")

        h1s = re.findall(r"<h1[^>]*>", text)
        if len(h1s) != 1:
            fail(f"{url_path}: expected exactly one <h1>, found {len(h1s)}")

        html_lang = re.search(r'<html lang="([^"]+)"', text)
        if not html_lang:
            fail(f"{url_path}: missing html lang")

        # hreflang block
        hr = {}
        for m in re.finditer(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', text):
            code, href = m.group(1), m.group(2)
            path = url_from_abs(href)
            if path is None:
                fail(f"{url_path}: hreflang {code} href not under site_url: {href}")
                continue
            hr[code] = path
            if code != "x-default" and resolve(path) is None:
                fail(f"{url_path}: hreflang {code} target missing: {path}")
        if url_path != "/404.html":
            if "ko" not in hr and "en" not in hr:
                fail(f"{url_path}: no hreflang alternates")

        # language switch
        sw = re.search(r'<a class="lang-switch" href="([^"]+)" hreflang="([^"]+)"', text)
        if not sw:
            fail(f"{url_path}: missing lang-switch")
        else:
            sw_path = sw.group(1)
            if resolve(sw_path) is None:
                fail(f"{url_path}: lang-switch target missing: {sw_path}")
            info["lang_switch"] = sw_path

        # JSON-LD
        types = []
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                data = json.loads(m.group(1))
            except json.JSONDecodeError as exc:
                fail(f"{url_path}: invalid JSON-LD ({exc})")
                continue
            blocks = data if isinstance(data, list) else [data]
            for b in blocks:
                if "@context" not in b or "@type" not in b:
                    fail(f"{url_path}: JSON-LD block missing @context/@type")
                types.append(b.get("@type"))
        info["jsonld_types"] = types
        info["hreflang"] = hr
        page_info[url_path] = info

        # internal links + assets
        for m in re.finditer(r'(?:href|src)="([^"]+)"', text):
            value = m.group(1)
            if value.startswith(("http://", "https://", "mailto:", "#", "data:", "javascript:")):
                continue
            path = value.split("#")[0].split("?")[0]
            if not path:
                continue
            if resolve(path) is None:
                fail(f"{url_path}: broken internal link/asset: {value}")

    # hreflang reciprocity: ko <-> en and x-default == default lang
    for url_path, info in page_info.items():
        hr = info.get("hreflang", {})
        for code, target in hr.items():
            if code == "x-default":
                continue
            other = page_info.get(target)
            if not other:
                fail(f"{url_path}: hreflang {code} target is not a built page: {target}")
                continue
            back = other.get("hreflang", {})
            own_lang = "ko" if url_path == "/" or url_path.startswith("/ko/") else "en"
            if back.get(own_lang) != url_path:
                fail(f"{url_path}: hreflang not reciprocal with {target} (got {back.get(own_lang)})")
        if "x-default" in hr and "ko" in hr and hr["x-default"] != hr["ko"]:
            fail(f"{url_path}: x-default does not point to ko alternate")

    # language switch reciprocity
    for url_path, info in page_info.items():
        sw = info.get("lang_switch")
        if sw and sw in page_info:
            back = page_info[sw].get("lang_switch")
            if back != url_path:
                warnings.append(f"{url_path}: lang-switch to {sw} but back switch is {back}")

    # sitemap
    sm_path = DIST / "sitemap.xml"
    if sm_path.is_file():
        try:
            tree = ET.parse(sm_path)
            ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            locs = [e.text for e in tree.findall(".//s:loc", ns)]
            if not locs:
                fail("sitemap.xml has no <loc> entries")
            for loc in locs:
                path = url_from_abs(loc)
                if path is None or resolve(path) is None:
                    fail(f"sitemap.xml: loc does not resolve: {loc}")
            print(f"sitemap URLs checked: {len(locs)}")
        except ET.ParseError as exc:
            fail(f"sitemap.xml parse error: {exc}")

    # RSS
    for rel in ("rss.xml", "en/rss.xml"):
        p = DIST / rel
        if p.is_file():
            try:
                tree = ET.parse(p)
                items = tree.findall(".//item")
                for item in items:
                    link = item.findtext("link")
                    path = url_from_abs(link or "")
                    if path is None or resolve(path) is None:
                        fail(f"{rel}: item link does not resolve: {link}")
                print(f"{rel} items checked: {len(items)}")
            except ET.ParseError as exc:
                fail(f"{rel} parse error: {exc}")

    # robots.txt
    robots = (DIST / "robots.txt").read_text(encoding="utf-8") if (DIST / "robots.txt").is_file() else ""
    for bot in ("Googlebot", "Yeti", "Daumoa", "Bingbot", "Yandex"):
        if f"User-agent: {bot}" not in robots:
            fail(f"robots.txt: missing {bot} block")
    if f"Sitemap: {SITE}/sitemap.xml" not in robots:
        fail("robots.txt: missing Sitemap line")

    print(f"HTML pages checked: {len(html_files)}")
    if warnings:
        print("WARNINGS:")
        for w in warnings:
            print(" -", w)
    if errors:
        print("ERRORS:")
        for e in errors:
            print(" -", e)
        print(f"FAILED: {len(errors)} error(s)")
        return 1
    print("OK: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
