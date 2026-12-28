from decimal import Decimal

from clean_data import clean_rows, parse_amount, parse_date


def test_parse_amount_variants():
    assert parse_amount("$1,234.50") == Decimal("1234.50")
    assert parse_amount("(1,000.00)") == Decimal("-1000.00")
    assert parse_amount(" 12 ") == Decimal("12")
    assert parse_amount("abc") is None
    assert parse_amount("") is None


def test_parse_date_variants():
    assert parse_date("2026-11-03") == "2026-11-03"
    assert parse_date("03/12/2026") == "2026-12-03"
    assert parse_date("Nov 20, 2026") == "2026-11-20"
    assert parse_date("not a date") is None


def test_clean_rows_normalizes_dedupes_and_rejects():
    rows = [
        {" name ": "Alice", " EMAIL ": " Alice@Example.com", "joined": "2026-11-03", "amount": "$1,234.50", "Status": " PAID "},
        {" name ": "Alice", " EMAIL ": "alice@example.com", "joined": "2026-11-03", "amount": "$1,234.50", "Status": "paid"},
        {"name": "Carol", "email": "carol@example", "joined": "Nov 20, 2026", "amount": "$9", "status": "open"},
        {"name": "Dave", "email": "dave@example.com", "joined": "2026-12-01", "amount": "abc", "status": "open"},
    ]
    clean, rejected = clean_rows(rows)
    assert len(clean) == 1
    assert clean[0] == {"name": "Alice", "email": "alice@example.com", "joined": "2026-11-03",
                        "amount": "1234.50", "status": "paid"}
    reasons = sorted(r["reason"] for r in rejected)
    assert reasons == ["duplicate", "invalid amount", "invalid email"]
