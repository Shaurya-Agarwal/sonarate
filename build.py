"""Build the static site from the database into ./dist"""
import json
import shutil
from datetime import date as Date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

import config
import db

ROOT = Path(__file__).parent
DIST = ROOT / "dist"


def inr(n, decimals=0):
    """Indian number format: 1234567 -> 12,34,567"""
    if n is None:
        return "-"
    neg = n < 0
    n = abs(n)
    s = f"{n:.{decimals}f}"
    whole, _, frac = s.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    out = whole + ("." + frac if frac else "")
    return ("-" if neg else "") + out


def nice_date(iso):
    return Date.fromisoformat(iso).strftime("%d %b %Y")


def chart_svg(points, width=640, height=180, pad=24):
    """points: list of (iso_date, value). Returns an inline SVG line chart."""
    if len(points) < 2:
        return ""
    values = [v for _, v in points]
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1
    step = (width - 2 * pad) / (len(points) - 1)
    xy = [
        (pad + i * step, height - pad - (v - lo) / span * (height - 2 * pad))
        for i, (_, v) in enumerate(points)
    ]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in xy)
    area = f"{pad},{height - pad} " + line + f" {xy[-1][0]:.1f},{height - pad}"
    up = values[-1] >= values[0]
    color = "#1a7f37" if up else "#c62828"
    return (
        f'<svg viewBox="0 0 {width} {height}" class="chart" role="img" '
        f'aria-label="Price trend from {nice_date(points[0][0])} to {nice_date(points[-1][0])}">'
        f'<polygon points="{area}" fill="{color}" fill-opacity="0.08"/>'
        f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2.5" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
        f'<text x="{pad}" y="14" class="chart-label">High ₹{inr(hi)}</text>'
        f'<text x="{pad}" y="{height - 4}" class="chart-label">Low ₹{inr(lo)} · '
        f'{nice_date(points[0][0])} to {nice_date(points[-1][0])}</text>'
        f"</svg>"
    )


def load():
    conn = db.connect()
    dates, data, sessions, any_demo = db.daily_closing(conn)
    if not dates:
        raise SystemExit("No data yet. Run: python run.py update   (or: python run.py demo)")
    latest = dates[-1]
    prev = dates[-2] if len(dates) > 1 else None
    # If today's data is partial, carry missing metals forward from the previous day
    if prev:
        for k, v in data[prev].items():
            data[latest].setdefault(k, v)

    cards = {}
    for key, (name, short, unit_g) in config.METALS.items():
        price = data[latest].get(key)
        if price is None:
            continue
        before = data[prev].get(key) if prev else None
        change = price - before if before else None
        cards[key] = {
            "key": key,
            "name": name,
            "short": short,
            "unit": "10 g" if unit_g == 10 else "1 kg",
            "price": price,
            "with_gst": round(price * (1 + config.GST_RATE)),
            "per_gram": price / unit_g,
            "change": change,
            "pct": (change / before * 100) if before else None,
        }

    def series(key, n=30):
        return [(d, data[d][key]) for d in dates[-n:] if key in data[d]]

    history = [
        {"date": d, "nice": nice_date(d), **{k: data[d].get(k) for k in config.METALS}}
        for d in reversed(dates[-90:])
    ]
    return {
        "latest": latest,
        "latest_nice": nice_date(latest),
        "session": sessions[latest],
        "cards": cards,
        "series": series,
        "history": history,
        "is_demo": any_demo,
    }


def weight_table(card, grams):
    return [
        {
            "g": g,
            "label": f"{g} g" if g < 1000 else "1 kg",
            "price": round(card["per_gram"] * g),
            "with_gst": round(card["per_gram"] * g * (1 + config.GST_RATE)),
        }
        for g in grams
    ]


def build():
    d = load()
    env = Environment(
        loader=FileSystemLoader(ROOT / "templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    env.filters["inr"] = inr
    common = {
        "site": config,
        "cities": config.CITIES,
        "gst_pct": int(config.GST_RATE * 100),
        **d,
    }
    cards = d["cards"]
    gold_grams = [1, 8, 10, 100]
    silver_grams = [1, 10, 100, 1000]
    gold_tables = {
        k: weight_table(cards[k], gold_grams) for k in ("gold_999", "gold_916", "gold_750") if k in cards
    }
    silver_table = weight_table(cards["silver_999"], silver_grams) if "silver_999" in cards else []
    gold_chart = chart_svg(d["series"]("gold_999"))
    silver_chart = chart_svg(d["series"]("silver_999"))

    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "static", DIST / "static")
    pages = []

    def render(template, path, **ctx):
        out = DIST / path / "index.html" if path else DIST / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(env.get_template(template).render(**common, path=path, **ctx), encoding="utf-8")
        pages.append(path)

    gold_ctx = dict(gold_tables=gold_tables, silver_table=silver_table,
                    gold_chart=gold_chart, silver_chart=silver_chart)

    render("home.html", "", city=None, **gold_ctx)
    for slug, name, state in config.CITIES:
        render("home.html", f"gold-rate-today/{slug}", city={"slug": slug, "name": name, "state": state},
               **gold_ctx)
    render("silver.html", "silver-rate-today", **gold_ctx)
    render("history.html", "gold-rate-history")
    render("calculator.html", "gold-calculator",
           rates_json=json.dumps({k: v["per_gram"] for k, v in cards.items()}))
    for slug, title in (("about", "About"), ("disclaimer", "Disclaimer"),
                        ("privacy-policy", "Privacy Policy"), ("contact", "Contact")):
        render(f"page_{slug.replace('-', '_')}.html", slug, title=title)

    # sitemap + robots
    urls = "\n".join(
        f"  <url><loc>{config.BASE_URL}/{p}{'/' if p else ''}</loc><lastmod>{d['latest']}</lastmod></url>"
        for p in pages
    )
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n'
    )
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {config.BASE_URL}/sitemap.xml\n")
    print(f"Built {len(pages)} pages into {DIST} (latest rates: {d['latest_nice']} {d['session']})"
          + ("  [SAMPLE DATA]" if d["is_demo"] else ""))


if __name__ == "__main__":
    build()
