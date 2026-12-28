#!/usr/bin/env python3
"""Polite small scraper: list pages -> CSV / JSON.

Examples:
  python3 scraper.py --start https://quotes.toscrape.com/ --out quotes.csv --max-pages 3
  python3 scraper.py --start https://quotes.toscrape.com/ --out quotes.json --format json --max-pages 3
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import random
import re
import time
from dataclasses import asdict, dataclass
from typing import Iterable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; SampleScraper/1.0)"}


@dataclass
class Item:
    text: str
    author: str
    tags: str
    page: int


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def parse_page(html: str, page: int, base_url: str) -> tuple[list[Item], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    items: list[Item] = []
    for q in soup.select("div.quote"):
        text = q.select_one(".text")
        author = q.select_one(".author")
        tags = q.select(".tag")
        items.append(
            Item(
                text=clean(text.get_text() if text else ""),
                author=clean(author.get_text() if author else ""),
                tags=", ".join(clean(t.get_text()) for t in tags),
                page=page,
            )
        )
    nxt = soup.select_one("li.next a")
    next_url = urljoin(base_url, nxt["href"]) if nxt and nxt.get("href") else None
    return items, next_url


def fetch(session, url: str, retries: int = 3, timeout: int = 20) -> str:
    last = None
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, headers=HEADERS, timeout=timeout)
            resp.raise_for_status()
            return resp.text
        except Exception as exc:  # noqa: BLE001 - surface after retries
            last = exc
            wait = 1.5 * attempt
            logging.warning("GET %s failed (%s/%s): %s; retry in %.1fs", url, attempt, retries, exc, wait)
            if attempt < retries:
                time.sleep(wait)
    raise RuntimeError(f"GET {url} failed after {retries} attempts: {last}")


def dedupe(items: Iterable[Item]) -> list[Item]:
    seen, out = set(), []
    for it in items:
        key = (it.text, it.author)
        if key not in seen:
            seen.add(key)
            out.append(it)
    return out


def crawl(start: str, max_pages: int = 3, delay: float = 0.5, session=None) -> list[Item]:
    session = session or requests.Session()
    url, page, items = start, 0, []
    while url and page < max_pages:
        page += 1
        page_items, next_url = parse_page(fetch(session, url), page, url)
        items.extend(page_items)
        url = next_url
        if url and page < max_pages:
            time.sleep(delay + random.random() * delay)
    return dedupe(items)


def write_csv(path: str, items: list[Item]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["text", "author", "tags", "page"])
        writer.writeheader()
        writer.writerows(asdict(it) for it in items)


def write_json(path: str, items: list[Item]) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump([asdict(it) for it in items], fh, ensure_ascii=False, indent=2)


def main() -> int:
    ap = argparse.ArgumentParser(description="Scrape a paginated list into CSV/JSON")
    ap.add_argument("--start", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--format", choices=["csv", "json"], default="csv")
    ap.add_argument("--max-pages", type=int, default=3)
    ap.add_argument("--delay", type=float, default=0.5)
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    items = crawl(args.start, max_pages=args.max_pages, delay=args.delay)
    if args.format == "json":
        write_json(args.out, items)
    else:
        write_csv(args.out, items)
    print(f"wrote {len(items)} rows -> {args.out}")
    for it in items[:3]:
        print(f"- {it.author}: {it.text[:70]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
