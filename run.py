"""One entry point for everything.

  python run.py update   fetch latest IBJA rates, then rebuild the site
  python run.py build    rebuild the site from saved data only
  python run.py serve    open the site at http://localhost:8000
  python run.py demo     load SAMPLE data (for trying the UI offline)
"""
import functools
import http.server
import random
import sys
from datetime import date, timedelta

import build
import db


def demo():
    """Fill the DB with clearly-marked sample data so the site can be previewed offline."""
    random.seed(7)
    conn = db.connect()
    rows = []
    gold, silver = 150_000.0, 250_000.0
    day = date.today() - timedelta(days=60)
    while day <= date.today():
        if day.weekday() < 5:
            for session in ("AM", "PM"):
                gold *= 1 + random.gauss(0.0004, 0.004)
                silver *= 1 + random.gauss(0.0005, 0.007)
                g = round(gold)
                for key, factor in (("gold_999", 1), ("gold_995", 0.996), ("gold_916", 0.917),
                                    ("gold_750", 0.751), ("gold_585", 0.586)):
                    rows.append((day.isoformat(), session, key, round(g * factor)))
                rows.append((day.isoformat(), session, "silver_999", round(silver)))
        day += timedelta(days=1)
    db.upsert(conn, rows, is_demo=1)
    print(f"Loaded {len(rows)} SAMPLE rates. These are not real prices.")


def serve(port=8000):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(build.DIST))
    print(f"Serving on http://localhost:{port}  (Ctrl+C to stop)")
    http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "update":
        import fetch
        try:
            fetch.fetch()
        except Exception as e:  # keep the last good site if fetching fails
            print(f"Fetch failed: {e}\nRebuilding from saved data.")
        build.build()
    elif cmd == "build":
        build.build()
    elif cmd == "serve":
        serve()
    elif cmd == "demo":
        demo()
        build.build()
    else:
        print(__doc__)
