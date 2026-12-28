#!/usr/bin/env python3
"""Clean a messy lead/payment CSV into a tidy CSV + Excel report.

Usage:
  python3 clean_data.py --in sample_messy.csv --out-dir out
Outputs: out/clean.csv, out/rejected.csv, out/report.xlsx, out/report.md
"""
from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y", "%Y/%m/%d", "%m/%d/%Y")


def norm_header(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def parse_amount(raw: str) -> Decimal | None:
    """'$1,234.50' -> 1234.50 ; '(1,000.00)' -> -1000.00 ; '' -> None"""
    if raw is None:
        return None
    text = raw.strip()
    if not text:
        return None
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()").replace("$", "").replace(",", "").replace(" ", "")
    if text.startswith("+"):
        text = text[1:]
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    if not value.is_finite():
        return None
    return -abs(value) if negative else value


def parse_date(raw: str) -> str | None:
    text = (raw or "").strip()
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            d = datetime.strptime(text, fmt)
            if 1990 <= d.year <= 2100:
                return d.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def clean_row(row: dict[str, str]) -> tuple[dict[str, str] | None, str | None]:
    name = (row.get("name") or "").strip()
    email = (row.get("email") or "").strip().lower()
    if not name:
        return None, "missing name"
    if not EMAIL_RE.match(email):
        return None, "invalid email"
    joined = parse_date(row.get("joined") or "")
    if joined is None:
        return None, "invalid date"
    amount = parse_amount(row.get("amount") or "")
    if amount is None:
        return None, "invalid amount"
    status = (row.get("status") or "").strip().lower() or "unknown"
    return {"name": name, "email": email, "joined": joined,
            "amount": f"{amount.quantize(Decimal('0.01'))}", "status": status}, None


def clean_rows(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    clean, rejected, seen = [], [], set()
    for raw in rows:
        norm = {norm_header(k): (v if v is not None else "") for k, v in raw.items() if k}
        out, err = clean_row(norm)
        if err:
            rejected.append({**norm, "reason": err})
            continue
        key = (out["email"], out["joined"], out["amount"])
        if key in seen:
            rejected.append({**norm, "reason": "duplicate"})
            continue
        seen.add(key)
        clean.append(out)
    return clean, rejected


def write_outputs(clean: list[dict[str, str]], rejected: list[dict[str, str]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    fields = ["name", "email", "joined", "amount", "status"]
    with open(out_dir / "clean.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(clean)
    with open(out_dir / "rejected.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields + ["reason"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rejected)

    total = sum((Decimal(r["amount"]) for r in clean), Decimal("0"))
    by_month: dict[str, Decimal] = defaultdict(Decimal)
    by_status = Counter(r["status"] for r in clean)
    for r in clean:
        by_month[r["joined"][:7]] += Decimal(r["amount"])

    wb = Workbook()
    ws = wb.active
    ws.title = "Clean"
    ws.append(fields)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for r in clean:
        ws.append([r[f] for f in fields])
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 30

    summary = wb.create_sheet("Summary")
    summary.append(["metric", "value"])
    for cell in summary[1]:
        cell.font = Font(bold=True)
    summary.append(["clean_rows", len(clean)])
    summary.append(["rejected_rows", len(rejected)])
    summary.append(["total_amount", float(total)])
    for month in sorted(by_month):
        summary.append([f"amount_{month}", float(by_month[month])])
    for status, count in sorted(by_status.items()):
        summary.append([f"count_{status}", count])
    wb.save(out_dir / "report.xlsx")

    lines = ["# Data cleaning report", "",
             f"- clean rows: **{len(clean)}**",
             f"- rejected rows: **{len(rejected)}**",
             f"- total amount: **{total.quantize(Decimal('0.01'))}**", "",
             "## By month", "", "| month | amount |", "|---|---|"]
    lines += [f"| {m} | {by_month[m].quantize(Decimal('0.01'))} |" for m in sorted(by_month)]
    lines += ["", "## Rejections", "", "| reason | n |", "|---|---|"]
    lines += [f"| {r} | {n} |" for r, n in Counter(x["reason"] for x in rejected).most_common()]
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out-dir", default="out")
    args = ap.parse_args()
    with open(args.src, encoding="utf-8-sig") as fh:
        text = fh.read().replace("，", ",").replace("\u3000", " ")
    rows = list(csv.DictReader(text.splitlines()))
    clean, rejected = clean_rows(rows)
    write_outputs(clean, rejected, Path(args.out_dir))
    print(f"clean={len(clean)} rejected={len(rejected)} -> {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
