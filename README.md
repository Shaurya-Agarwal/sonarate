# SonaRate: gold & silver rates site (local version)

## Setup (once)
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt

## Run
    python run.py update   # fetch real IBJA rates + build site
    python run.py serve    # open http://localhost:8000

No internet or IBJA down? `python run.py demo` loads clearly-marked SAMPLE data so you can see the UI.
Real data from `update` automatically replaces sample data.

## Keep it updated
IBJA publishes Mon-Fri, morning (~12:30) and evening (~5:30). Schedule `update` twice a day, e.g. cron:

    45 12,17 * * 1-5  cd /path/to/sonarate && .venv/bin/python run.py update >> update.log 2>&1

## Files
- `config.py`   site name, cities, GST, IBJA labels
- `fetch.py`    scrapes ibjarates.com -> data/rates.db (SQLite)
- `build.py`    builds static pages into dist/
- `templates/`  page HTML,  `static/style.css` styling

## Notes
- If `update` fails, the site rebuilds from the last good data.
- If IBJA changes its page layout, `fetch.py` will say "No rates found"; the parser is in `parse()`.
- City pages currently show the national IBJA benchmark (labelled as such).
- Check IBJA's terms of use before going public with scraped data.
