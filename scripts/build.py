#!/usr/bin/env python3
"""Build the FinanceMitraKunal deals & reviews static site.

Default output is _site/ for local checks. The committed docs/ folder is the
GitHub Pages publishing source (Settings > Pages > Deploy from a branch >
main > /docs), so docs/index.html is the live home page after merge.
data/, drafts/, reports/ and RULES.md are never copied into the output.
Affiliate links are copied verbatim from data/products.yml; this script never
builds, edits, shortens or rewrites an Amazon link.
"""
import argparse
import html
from urllib.parse import quote
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DISCLOSURE = "As an Amazon Associate I earn from qualifying purchases."

PAGES = [
    ("", "Today's Deals", "Today's researched deals in India: New Year resolution picks for home, fitness, kitchen and work, ranked by score with drawbacks, who should buy and who should skip."),
    ("todays-picks", "Today's Picks", "Today's researched product picks in India, compared in a table by score, best use, drawbacks and running cost. No copied prices or ratings."),
    ("gift-vouchers", "Gift Vouchers", "Gift voucher deals researched with drawbacks, balance-use limits and double-dip cautions. Check current offer at checkout."),
    ("reviews", "Reviews", "Research-based and hands-on product reviews with drawbacks stated plainly."),
    ("buying-guides", "Buying Guides", "How to choose well across home, work, family and everyday tech."),
    ("saving-tips", "Saving Tips", "Practical ways to spend less and buy well, without hype."),
    ("about", "About", "About FinanceMitraKunal Deals & Reviews."),
    ("how-we-choose", "How We Choose", "Our scoring method and editorial independence rules."),
    ("affiliate-disclosure", "Affiliate Disclosure", "How affiliate links work on this website."),
    ("privacy-policy", "Privacy Policy", "What this website does and does not collect."),
    ("terms", "Terms", "Terms of use for this website."),
    ("contact", "Contact", "Contact FinanceMitraKunal Deals & Reviews."),
]

NAV = [
    ("", "Home"),
    ("todays-picks", "Today's Picks"),
    ("gift-vouchers", "Gift Vouchers"),
    ("reviews", "Reviews"),
    ("buying-guides", "Buying Guides"),
    ("saving-tips", "Saving Tips"),
    ("about", "About"),
    ("how-we-choose", "How We Choose"),
    ("contact", "Contact"),
]


def load_yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _esc(v):
    return html.escape(str(v or ""))


ICONS = {
    "Gift vouchers": '<rect x="10" y="18" width="44" height="30" rx="5"/><path d="M10 28h44M20 40h14"/>',
    "Fitness gear": '<circle cx="18" cy="32" r="9"/><circle cx="46" cy="32" r="9"/><rect x="24" y="28" width="16" height="8" rx="3"/>',
    "Home and kitchen": '<rect x="14" y="20" width="36" height="28" rx="5"/><rect x="11" y="14" width="42" height="8" rx="4"/>',
    "Work and ergonomics": '<rect x="14" y="16" width="36" height="24" rx="3"/><path d="M10 48h44l-4-6H14z"/>',
}
DEFAULT_ICON = '<rect x="14" y="18" width="36" height="30" rx="5"/><path d="M14 28h36M32 18v30"/>'


def product_cards(products, config=None):
    cards = []
    products = sorted(products, key=lambda x: -sum(v for v in (x.get("score") or {}).values() if isinstance(v, (int, float))))
    for rank, p in enumerate(products, 1):
        status = p.get("status")
        if status not in ("published", "draft"):
            continue
        label = "Hands-on" if p.get("tested") else "Research-based, not tested by us"
        score = p.get("score") or {}
        total = sum(v for v in score.values() if isinstance(v, (int, float)))
        score_html = f'<span class="score">{total:g} / 100</span>' if score else ""
        theme = f'<p class="theme">{_esc(p.get("theme"))}</p>' if p.get("theme") else ""
        hook = f'<p class="hook">{_esc(p.get("hook"))}</p>' if p.get("hook") else ""
        details = ""
        if p.get("who_buy"):
            drawbacks = "".join(f"<li>{_esc(d)}</li>" for d in p.get("drawbacks") or [])
            sources = "".join(
                f'<li><a href="{_esc(u)}" target="_blank" rel="nofollow noopener">Research source</a></li>'
                for u in p.get("sources") or []
            )
            details = (
                "<details><summary>Who should buy, who should skip, and the drawbacks</summary>"
                f"<p><strong>Who should buy:</strong> {_esc(p.get('who_buy'))}</p>"
                f"<p><strong>Who should skip:</strong> {_esc(p.get('who_skip'))}</p>"
                f"<p><strong>Drawbacks:</strong></p><ul>{drawbacks}</ul>"
                f"<p><strong>Simpler alternative:</strong> {_esc(p.get('alternative'))}</p>"
                f"<p><strong>{_esc(p.get('need_question'))}</strong></p>"
                f"<p><strong>Sources:</strong></p><ul>{sources}</ul></details>"
            )
        if status == "published":
            # affiliate_link is emitted verbatim, exactly as the owner supplied it.
            link = html.escape(str(p["affiliate_link"]), quote=True)
            action = (
                f'<p><a class="btn" href="{link}" target="_blank" rel="sponsored nofollow noopener">View on Amazon.in</a>'
                '<span class="paid">(paid link)</span></p>'
            )
        else:
            action = ""  # no label shown; direct paid-link button appears once owner adds verified link
        icon = ICONS.get(str(p.get("category")), DEFAULT_ICON)
        cards.append(
            '<article class="deal-card">'
            f'<div class="deal-media"><span class="rank">{rank}</span>{score_html}'
            f'<svg viewBox="0 0 64 64" aria-hidden="true">{icon}</svg>'
            f'<div class="deal-hover"><p>{_esc(p.get("hook"))}</p>'
            f'<p><strong>Skip if:</strong> {_esc(p.get("who_skip"))}</p></div></div>'
            '<div class="deal-body">'
            f"{theme}<h3><a href=\"{(config or {}).get('base_path','').rstrip('/')}/deals/{p['slug']}/\">{_esc(p['name'])}</a></h3>"
            f'<p class="meta">{_esc(p.get("category"))} · {label}</p>'
            f"<p><strong>Best for:</strong> {_esc(p.get('who_buy'))}</p>"
            f"{action}{details}{share_row(p, config)}</div></article>"
        )
    if not cards:
        return (
            '<div class="empty"><p><strong>No picks published yet.</strong></p>'
            "<p>We publish a pick only after research is complete: who should "
            "buy, who should skip, at least two drawbacks, and whether you "
            "need it at all. Please check back.</p></div>"
        )
    return '<div class="deal-grid">' + "".join(cards) + "</div>"

def share_row(p, config):
    if not config:
        return ""
    deal_url = config["site_url"].rstrip("/") + f"/deals/{p['slug']}/"
    text = quote(f"{p['name']} - researched deal, drawbacks stated first: {deal_url}")
    return (f'<p class="share-row"><a href="{config["base_path"].rstrip("/")}/deals/{p["slug"]}/">Read this deal</a>'
            f'<a class="wa-share" href="https://wa.me/?text={text}" rel="nofollow">Share on WhatsApp</a></p>')


def deal_body(p, config):
    label = "Hands-on" if p.get("tested") else "Research-based, not tested by us"
    score = sum(v for v in (p.get("score") or {}).values() if isinstance(v, (int, float)))
    drawbacks = "".join(f"<li>{_esc(d)}</li>" for d in p.get("drawbacks") or [])
    sources = "".join(f'<li><a href="{_esc(u)}" target="_blank" rel="nofollow noopener">Research source</a></li>' for u in p.get("sources") or [])
    action = ""
    if p.get("status") == "published" and p.get("affiliate_link"):
        link = html.escape(str(p["affiliate_link"]), quote=True)
        action = f'<p><a class="btn" href="{link}" target="_blank" rel="sponsored nofollow noopener">View on Amazon.in</a><span class="paid">(paid link)</span></p>'
    return (
        f'<p class="theme">{_esc(p.get("theme"))}</p>'
        f'<p class="hook">{_esc(p.get("hook"))}</p>'
        f'<p class="meta">{_esc(p.get("category"))} · {label} · Score {score:g} / 100</p>'
        f"<p>{_esc(p.get('summary'))}</p>{action}"
        f"<h2>Who should buy</h2><p>{_esc(p.get('who_buy'))}</p>"
        f"<h2>Who should skip</h2><p>{_esc(p.get('who_skip'))}</p>"
        f"<h2>Drawbacks</h2><ul>{drawbacks}</ul>"
        f"<h2>Simpler alternative</h2><p>{_esc(p.get('alternative'))}</p>"
        f"<h2>{_esc(p.get('need_question'))}</h2>"
        f"<h2>Sources</h2><ul>{sources}</ul>{action}{share_row(p, config)}"
        f'<p><a href="{config["base_path"].rstrip("/")}/">Back to all deals</a></p>'
    )


def render(config, slug, title, description, body, mode):
    base = config["base_path"].rstrip("/")
    brand = html.escape(config["brand"])
    canonical = config["site_url"].rstrip("/") + (f"/{slug}/" if slug else "/")
    robots = '<meta name="robots" content="noindex,nofollow">' if mode == "draft" else ""
    nav = "\n".join(
        f'<a href="{base}/{s}/">{label}</a>' if s else f'<a href="{base}/">{label}</a>'
        for s, label in NAV
    )
    email = (config.get("contact_email") or "").strip()
    contact_block = (
        f'<p>Email: <a href="mailto:{html.escape(email)}">{html.escape(email)}</a></p>'
        if email
        else "<p>Contact email will be added before launch.</p>"
    )
    body = (
        body.replace("{{brand}}", brand)
        .replace("{{site_url}}", config["site_url"].rstrip("/"))
        .replace("{{base_path}}", base)
        .replace("{{contact_block}}", contact_block)
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} | {brand} Deals &amp; Reviews</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:title" content="{html.escape(title)} | {brand} Deals &amp; Reviews">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{html.escape(title)} | {brand} Deals &amp; Reviews">
<meta name="twitter:description" content="{html.escape(description)}">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"WebPage","name":"{html.escape(title)}","description":"{html.escape(description)}","url":"{canonical}","isPartOf":{{"@type":"WebSite","name":"{brand} Deals & Reviews"}}}}</script>
{robots}
<link rel="stylesheet" href="{base}/assets/style.css">
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header"><div class="header-inner">
<p class="brand"><a href="{base}/">{brand}</a> <span>Deals &amp; Reviews</span></p>
<nav aria-label="Main">{nav}</nav>
</div></header>
<main id="main">
<p class="disclosure">{DISCLOSURE}</p>
<h1>{html.escape(title)}</h1>
{body}
</main>
<footer><div class="footer-inner">
<p>{DISCLOSURE}</p>
<p><a href="{base}/affiliate-disclosure/">Affiliate Disclosure</a> ·
<a href="{base}/privacy-policy/">Privacy Policy</a> ·
<a href="{base}/terms/">Terms</a> ·
<a href="{base}/contact/">Contact</a></p>
<p>Independent research. Commission never affects our ranking.</p>
</div></footer>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["draft", "production"], default="draft")
    parser.add_argument("--output", default="_site",
                        help="output folder inside the repo (use docs for GitHub Pages)")
    args = parser.parse_args()
    OUT = (ROOT / args.output).resolve()
    if OUT == ROOT or ROOT not in OUT.parents:
        raise SystemExit("output must be a folder inside the repo")

    config = load_yaml(ROOT / "config" / "site.yml")
    products = load_yaml(ROOT / "data" / "products.yml").get("products") or []
    cards = product_cards(products, config)
    gv_cards = product_cards([x for x in products if x.get("category") == "Gift vouchers"], config)

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    shutil.copy(ROOT / "assets" / "style.css", OUT / "assets" / "style.css")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    urls = []
    for slug, title, description in PAGES:
        fragment = (ROOT / "content" / f"{slug or 'home'}.html").read_text(encoding="utf-8")
        fragment = fragment.replace("{{product_cards}}", cards).replace("{{gv_cards}}", gv_cards)
        page = render(config, slug, title, description, fragment, args.mode)
        target = OUT / slug / "index.html" if slug else OUT / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
        urls.append(config["site_url"].rstrip("/") + (f"/{slug}/" if slug else "/"))

    for p in products:
        if p.get("status") not in ("published", "draft"):
            continue
        slug = f"deals/{p['slug']}"
        page = render(config, slug, p["name"], p.get("hook") or p.get("summary") or p["name"],
                      deal_body(p, config), args.mode)
        target = OUT / "deals" / p["slug"] / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
        urls.append(config["site_url"].rstrip("/") + f"/deals/{p['slug']}/")

    not_found = render(
        config, "404", "Page not found", "This page does not exist.",
        "<p>The page you are looking for does not exist. "
        f'<a href="{config["base_path"].rstrip("/")}/">Go to the home page</a>.</p>',
        args.mode,
    )
    (OUT / "404.html").write_text(not_found, encoding="utf-8")

    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap += [f"<url><loc>{u}</loc></url>" for u in urls]
    sitemap.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {config['site_url'].rstrip('/')}/sitemap.xml\n",
        encoding="utf-8",
    )
    print(f"Built {len(PAGES)} pages into {args.output}/ ({args.mode} mode)")


if __name__ == "__main__":
    main()
