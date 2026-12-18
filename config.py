"""Site settings. Edit this file to change name, cities or taxes."""
import os

SITE_NAME = "SonaRate"
TAGLINE = "Today's gold and silver rates, updated every market day"
BASE_URL = os.environ.get("SITE_URL", "http://localhost:8000")  # set SITE_URL when deploying

GST_RATE = 0.03  # 3% GST on gold and silver

IBJA_URL = "https://www.ibjarates.com/"

# key: (display name, short label, grams per quoted unit)
# IBJA quotes gold per 10 g and silver per 1 kg.
METALS = {
    "gold_999":   ("24K Gold (999)",   "24K", 10),
    "gold_995":   ("23K Gold (995)",   "23K", 10),
    "gold_916":   ("22K Gold (916)",   "22K", 10),
    "gold_750":   ("18K Gold (750)",   "18K", 10),
    "gold_585":   ("14K Gold (585)",   "14K", 10),
    "silver_999": ("Silver (999)",     "Silver", 1000),
}

# Labels used on the IBJA page, mapped to our keys
IBJA_LABELS = {
    "gold 999": "gold_999",
    "gold 995": "gold_995",
    "gold 916": "gold_916",
    "gold 750": "gold_750",
    "gold 585": "gold_585",
    "silver 999": "silver_999",
}

# Column order in IBJA's "Previous Dates Rate" tables (after the date column)
IBJA_HISTORY_COLUMNS = ["gold_999", "gold_995", "gold_916", "gold_750", "gold_585", "silver_999"]

# (slug, city name, state)
# Prices shown for each city are the IBJA national benchmark. Local jewellers
# add their own premium; a per-city premium can be added here later.
CITIES = [
    ("bangalore", "Bangalore", "Karnataka"),
    ("mumbai", "Mumbai", "Maharashtra"),
    ("delhi", "Delhi", "Delhi"),
    ("chennai", "Chennai", "Tamil Nadu"),
    ("hyderabad", "Hyderabad", "Telangana"),
    ("kolkata", "Kolkata", "West Bengal"),
    ("pune", "Pune", "Maharashtra"),
    ("ahmedabad", "Ahmedabad", "Gujarat"),
    ("jaipur", "Jaipur", "Rajasthan"),
    ("lucknow", "Lucknow", "Uttar Pradesh"),
    ("kochi", "Kochi", "Kerala"),
    ("thiruvananthapuram", "Thiruvananthapuram", "Kerala"),
    ("coimbatore", "Coimbatore", "Tamil Nadu"),
    ("surat", "Surat", "Gujarat"),
    ("chandigarh", "Chandigarh", "Punjab & Haryana"),
]
