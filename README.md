# Overnight Dev — delivery samples (2026-12-29)

Small, fixed-scope software delivered with proof (tests + run output).

![test evidence](evidence_board.png)

| Sample | What it proves |
|---|---|
| `scraper.py` + `test_scraper.py` | Paginated scraper with retries, dedupe, CSV/JSON output |
| `clean_data.py` + `test_clean_data.py` + `sample_messy.csv` | Messy CSV → clean rows + rejected log + Excel/Markdown report |
| `money.js` / `money.buggy.js` + `money.test.js` + `money_fix.patch` | Bug vs fix: `3 fail → 6 pass` |
| `index.html` | One-page static landing site |

## Run

```bash
# scraper (needs: pip install requests beautifulsoup4 pytest)
python3 -m pytest -q test_scraper.py
python3 scraper.py --start https://quotes.toscrape.com/ --out quotes.csv --max-pages 2

# data cleaner (needs: pip install openpyxl pytest)
python3 -m pytest -q test_clean_data.py
python3 clean_data.py --in sample_messy.csv --out-dir out

# money bugfix (needs: node >= 18)
node --test money.test.js
```

## Fixed prices
- Bug fix + regression test — $30 (24h)
- Scraper → CSV/JSON — $40 (24–48h)
- Spreadsheet clean-up + report — $35 (24h)
- Landing page / static site — $50 (48h)

Send the task + link; you get a fixed price and the acceptance test before any work.
Contact: GitHub @eathug-c9mm · Reddit u/Jos_celil
