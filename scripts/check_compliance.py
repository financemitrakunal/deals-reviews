#!/usr/bin/env python3
"""Automatic compliance check. Fails the build on any rule breach.

Checks: disclosure near the top of every page; Amazon links only as exact
matches from data/products.yml with the configured tag, "(paid link)" beside
the link, Amazon.in wording and rel="sponsored nofollow"; no prices, discount
claims, stock/expiry language, star ratings or review counts; no trackers;
no Amazon links in WhatsApp drafts. This script never opens or clicks a link.
"""
import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import yaml

ROOT = Path(__file__).resolve().parent.parent
DISCLOSURE = "As an Amazon Associate I earn from qualifying purchases."

BANNED_PATTERNS = [
    (r"₹", "rupee price"),
    (r"\bRs\.?\s*\d", "rupee price"),
    (r"\bINR\s*\d", "rupee price"),
    (r"\d+\s*%\s*off", "discount claim"),
    (r"lowest price", "lowest-price claim"),
    (r"\bin stock\b", "stock status"),
    (r"\bout of stock\b", "stock status"),
    (r"deal ends|offer ends|expires soon|limited time", "deal expiry / urgency"),
    (r"★|☆", "star rating"),
    (r"\d(\.\d)?\s*/\s*5\s*stars?", "star rating"),
    (r"\d[\d,]*\s+(customer\s+)?reviews\b", "review count"),
    (r"google-analytics|gtag\(|facebook\.net|connect\.facebook|hotjar|mixpanel", "tracker"),
    (r"images-amazon|m\.media-amazon|ssl-images-amazon", "Amazon product image"),
]
BANNED_PRODUCT_TERMS = [
    "medicine", "supplement", "weight loss", "alcohol", "tobacco",
    "weapon", "adult product",
]


class AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = []
        self._current = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._current = {"attrs": dict(attrs), "text": ""}

    def handle_data(self, data):
        if self._current is not None:
            self._current["text"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self._current is not None:
            self.anchors.append(self._current)
            self._current = None


def load_yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["draft", "production"], default="draft")
    parser.add_argument("--site-dir", default="_site",
                        help="built site folder to check (use docs for GitHub Pages output)")
    args = parser.parse_args()
    SITE = (ROOT / args.site_dir).resolve()
    errors = []

    config = load_yaml(ROOT / "config" / "site.yml")
    products = load_yaml(ROOT / "data" / "products.yml").get("products") or []
    tag = config.get("amazon_tracking_id", "")

    if args.mode == "production":
        email = (config.get("contact_email") or "").strip()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            errors.append("production: contact_email is empty or invalid in config/site.yml")
        if not str(config.get("site_url", "")).startswith("https://"):
            errors.append("production: site_url must be https")

    allowed_links = set()
    for i, p in enumerate(products):
        where = f"products.yml[{i}] {p.get('name', '?')}"
        for field in ("name", "affiliate_link", "category", "tested", "status"):
            if field not in p:
                errors.append(f"{where}: missing field {field}")
        if p.get("tested") and not str(p.get("my_notes", "")).strip():
            errors.append(f"{where}: tested=true requires owner's my_notes")
        if p.get("status") not in ("draft", "published"):
            errors.append(f"{where}: status must be draft or published")
        text = f"{p.get('name', '')} {p.get('category', '')}".lower()
        for term in BANNED_PRODUCT_TERMS:
            if term in text:
                errors.append(f"{where}: banned category term '{term}'")
        link = str(p.get("affiliate_link", "") or "")
        if not link:
            # Draft candidates may await the owner's verified link; they can
            # never be published in this state.
            if p.get("status") == "published":
                errors.append(f"{where}: published product needs owner's affiliate_link")
            if args.mode == "production":
                errors.append(f"{where}: draft candidate pending verified link blocks production")
            continue
        allowed_links.add(link)
        parsed = urlparse(link)
        if parsed.hostname not in ("amazon.in", "www.amazon.in"):
            errors.append(f"{where}: affiliate_link host must be amazon.in")
        if parse_qs(parsed.query).get("tag", [""])[0] != tag:
            errors.append(f"{where}: affiliate_link tag does not match configured tracking ID")

    if not SITE.exists():
        print(f"FAIL: {args.site_dir}/ does not exist; run scripts/build.py first")
        return 1

    base = config["base_path"].rstrip("/")
    for page in sorted(SITE.rglob("*.html")):
        rel = page.relative_to(SITE)
        raw = page.read_text(encoding="utf-8")
        if DISCLOSURE not in raw:
            errors.append(f"{rel}: missing affiliate disclosure")
        elif raw.index(DISCLOSURE) > raw.index("<h1"):
            errors.append(f"{rel}: disclosure is not near the top (must precede the heading)")
        for pattern, label in BANNED_PATTERNS:
            if re.search(pattern, raw, re.IGNORECASE):
                errors.append(f"{rel}: banned content found: {label}")
        for m in re.finditer(r"<script([^>]*)>", raw, re.IGNORECASE):
            if 'type="application/ld+json"' not in m.group(1):
                errors.append(f"{rel}: non-schema script tag found (no trackers / no JS policy)")

        anchors = AnchorParser()
        anchors.feed(raw)
        for a in anchors.anchors:
            href = a["attrs"].get("href", "")
            host = urlparse(href).hostname or ""
            if "amazon" in host or "amzn" in host:
                if href not in allowed_links:
                    errors.append(f"{rel}: Amazon link not an exact match from data/products.yml")
                rel_attr = a["attrs"].get("rel", "")
                if "sponsored" not in rel_attr or "nofollow" not in rel_attr:
                    errors.append(f"{rel}: affiliate link missing rel=\"sponsored nofollow\"")
                if "Amazon.in" not in a["text"]:
                    errors.append(f"{rel}: affiliate link text must say Amazon.in")
                # "(paid link)" must sit beside the link
                idx = raw.find(f'href="{href}"')
                if idx < 0:
                    idx = raw.find("href=\"" + href.replace("&", "&amp;") + "\"")
                window = raw[idx: idx + len(href) + 300] if idx >= 0 else ""
                if "(paid link)" not in window:
                    errors.append(f"{rel}: affiliate link missing adjacent (paid link)")
            elif href.startswith(base + "/"):
                target = href[len(base):].split("#")[0].split("?")[0]
                candidate = SITE / target.lstrip("/")
                if target.endswith("/"):
                    candidate = candidate / "index.html"
                if not candidate.exists():
                    errors.append(f"{rel}: internal link does not resolve: {href}")

    for draft in sorted((ROOT / "drafts" / "whatsapp").rglob("*.txt")):
        text = draft.read_text(encoding="utf-8")
        if re.search(r"amazon\.|amzn\.", text, re.IGNORECASE):
            errors.append(f"{draft.relative_to(ROOT)}: Amazon link in WhatsApp draft (rule 1)")

    if errors:
        print("COMPLIANCE CHECK FAILED:")
        for e in errors:
            print(f" - {e}")
        return 1
    print(f"Compliance check passed ({args.mode} mode): "
          f"{len(list(SITE.rglob('*.html')))} pages, {len(products)} products")
    return 0


if __name__ == "__main__":
    sys.exit(main())
