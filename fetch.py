"""Fetch today's and recent rates from the IBJA website and store them."""
import re
from datetime import datetime, timedelta, timezone

import requests
from bs4 import BeautifulSoup

import config
import db

IST = timezone(timedelta(hours=5, minutes=30))
DATE_RE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")


def to_int(text):
    digits = re.sub(r"[^\d.]", "", text or "")
    if not digits:
        return None
    try:
        return int(round(float(digits)))
    except ValueError:
        return None


def cell_texts(row):
    return [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]


def parse(html, today=None):
    """Return list of (date, session, metal, price) found on the IBJA homepage."""
    soup = BeautifulSoup(html, "html.parser")
    today = today or datetime.now(IST).date()
    rows_out = []

    # 1) Today's table: rows like ["Gold 999", "<AM>", "<PM>"]
    #    IBJA does not publish on weekends; on Sat/Sun the table still shows Friday's rates.
    if today.weekday() >= 5:
        today = today - timedelta(days=today.weekday() - 4)
    if True:
        for tr in soup.find_all("tr"):
            cells = cell_texts(tr)
            if len(cells) < 2:
                continue
            key = config.IBJA_LABELS.get(cells[0].lower().strip())
            if not key:
                continue
            for session, idx in (("AM", 1), ("PM", 2)):
                if idx < len(cells):
                    price = to_int(cells[idx])
                    if price:
                        rows_out.append((today.isoformat(), session, key, price))

    # 2) "Previous Dates Rate" tables: rows starting with dd/mm/yyyy.
    #    The first such table is AM, the second PM (order of the AM/PM tabs).
    dated_tables = []
    for table in soup.find_all("table"):
        if any(DATE_RE.match((cell_texts(tr) or [""])[0]) for tr in table.find_all("tr")):
            dated_tables.append(table)
    for table, session in zip(dated_tables, ("AM", "PM")):
        for tr in table.find_all("tr"):
            cells = cell_texts(tr)
            m = DATE_RE.match(cells[0]) if cells else None
            if not m:
                continue
            day, month, year = m.groups()
            date = f"{year}-{month}-{day}"
            for key, text in zip(config.IBJA_HISTORY_COLUMNS, cells[1:]):
                price = to_int(text)
                if price:
                    rows_out.append((date, session, key, price))

    # Dedupe: today's table wins over the history table for the same key
    seen, unique = set(), []
    for r in rows_out:
        k = r[:3]
        if k not in seen:
            seen.add(k)
            unique.append(r)
    return unique


def sanity_check(rows):
    """Reject obviously broken parses (e.g. site layout changed)."""
    by_key = {}
    for date, session, metal, price in rows:
        by_key[(date, session, metal)] = price
    for (date, session, metal), price in by_key.items():
        if metal == "gold_999" and not (20_000 < price < 1_000_000):
            raise ValueError(f"Implausible 24K price {price} on {date} {session}")
        if metal == "silver_999" and not (20_000 < price < 2_000_000):
            raise ValueError(f"Implausible silver price {price} on {date} {session}")


def fetch():
    resp = requests.get(
        config.IBJA_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; SonaRateBot/0.1)"},
        timeout=30,
    )
    resp.raise_for_status()
    rows = parse(resp.text)
    if not rows:
        raise RuntimeError("No rates found on the IBJA page. The page layout may have changed.")
    sanity_check(rows)
    conn = db.connect()
    db.upsert(conn, rows, is_demo=0)
    # Real data arrived: drop any sample data
    conn.execute("DELETE FROM rates WHERE is_demo = 1")
    conn.commit()
    dates = sorted({r[0] for r in rows})
    print(f"Saved {len(rows)} rates covering {dates[0]} to {dates[-1]}.")
    return rows


if __name__ == "__main__":
    fetch()
