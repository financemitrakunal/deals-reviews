# FinanceMitraKunal — Deals & Reviews

Independent deals and product reviews for readers in India aged 28 to 50 who
want to spend less and buy well.

- Site: https://financemitrakunal.github.io/deals-reviews
- Brand, URL, base path and Amazon tracking ID: `config/site.yml`
  (tracking ID is configurable and used for validation only — links are never
  built or rewritten from it)
- Standing compliance and editorial rules: `RULES.md` — read before any change

## How it works

- `content/*.html` — page content fragments (Home, Today's Picks, Reviews,
  Buying Guides, Saving Tips, About, How We Choose, Affiliate Disclosure,
  Privacy Policy, Terms, Contact)
- `data/products.yml` — the ONLY source of Amazon affiliate links. The owner
  pastes links exactly as supplied by Amazon Associates. Nobody builds, edits,
  shortens or clicks them.
- `data/published-log.csv` — one row per published article
- `drafts/whatsapp/` — WhatsApp Channel draft text only. Drafts link to this
  website, never to Amazon. Nothing is created or posted on WhatsApp from here.
- `reports/` — internal reports; never deployed
- `scripts/build.py` — builds the static site. `docs/` is the committed
  GitHub Pages output: `docs/index.html` is the home page GitHub serves.
  Only `docs/` is published, so data/drafts/reports stay off the public site
- `scripts/check_compliance.py` — automatic compliance check; the build fails
  if a page lacks the disclosure near the top, an Amazon link is not an exact
  match from `data/products.yml`, lacks the configured tag, "(paid link)",
  Amazon.in wording or `rel="sponsored nofollow"`, or if prices, discount
  claims, stock/expiry language, star ratings or review counts appear.

No trackers, no cookies, no JavaScript required. Large readable text,
mobile-first.

## Local build and check

```bash
pip install -r requirements.txt
python scripts/build.py --mode draft
python scripts/check_compliance.py --mode draft
```

To refresh the GitHub Pages output in `docs/` (production mode additionally
requires a real `contact_email` in `config/site.yml` before publishing):

```bash
python scripts/build.py --mode production --output docs
python scripts/check_compliance.py --mode production --site-dir docs
```

Commit the updated `docs/` folder on your branch. Never edit `docs/` by hand;
edit `content/`, `config/` or `data/` and rebuild.

## Publishing (owner steps)

1. Fill `contact_email` in `config/site.yml`.
2. Add products to `data/products.yml` (owner-supplied links only).
3. Work on a branch and open a pull request. The check workflow runs on the PR;
   there is no preview deployment, so affiliate links never appear on a
   preview URL.
4. In repo Settings → Pages, set Source to "Deploy from a branch", Branch
   `main`, Folder `/docs`. GitHub then serves `docs/index.html` at
   https://financemitrakunal.github.io/deals-reviews/ — no build runs on
   GitHub; the HTML is already built and committed in `docs/`.
   Note: GitHub Pages from a private repository requires a paid GitHub plan;
   on Free the repository must be public. The published site is public either
   way. GitHub Pages terms also restrict using Pages as free hosting for a
   business site primarily facilitating commercial transactions — the owner
   accepts/decides this risk, or moves the same `docs/` output to a free
   `*.pages.dev` subdomain with no code change except `site_url`/`base_path`.
5. Merge only after the owner says "APPROVED". Merging to `main` publishes
   `docs/` on GitHub Pages, so fill the contact email and rebuild `docs/`
   before approving the merge.
6. Declare the exact site URL in Amazon Associates (owner only; never log in
   to Associates from automation).

## Adding a product

Copy the commented shape in `data/products.yml`. Set `tested: true` only with
the owner's own notes in `my_notes` (article label "Hands-on"); otherwise the
label is "Research-based, not tested by us". Keep `status: draft` until the
article is ready, then set `status: published` and add a row to
`data/published-log.csv`.
