"""
Moduł pomocniczy — formatowanie, tłumaczenia, mapowanie kontynentów.
"""

# ---------------------------------------------------------------------------
# Mapowanie krajów na kontynenty
# ---------------------------------------------------------------------------
COUNTRY_CONTINENT = {
    "Albania": "Europa", "Antigua and Barbuda": "Ameryka Północna",
    "Argentina": "Ameryka Południowa", "Armenia": "Azja",
    "Aruba": "Ameryka Północna", "Australia": "Oceania",
    "Austria": "Europa", "Azerbaijan": "Azja",
    "Bahamas": "Ameryka Północna", "Bahrain": "Azja",
    "Barbados": "Ameryka Północna", "Belarus": "Europa",
    "Belgium": "Europa", "Belize": "Ameryka Północna",
    "Bosnia and Herzegovina": "Europa", "Brazil": "Ameryka Południowa",
    "Bulgaria": "Europa", "Cabo Verde": "Afryka",
    "Canada": "Ameryka Północna", "Chile": "Ameryka Południowa",
    "Colombia": "Ameryka Południowa", "Costa Rica": "Ameryka Północna",
    "Croatia": "Europa", "Cuba": "Ameryka Północna",
    "Cyprus": "Europa", "Czech Republic": "Europa",
    "Denmark": "Europa", "Dominica": "Ameryka Północna",
    "Ecuador": "Ameryka Południowa", "El Salvador": "Ameryka Północna",
    "Estonia": "Europa", "Fiji": "Oceania",
    "Finland": "Europa", "France": "Europa",
    "Georgia": "Azja", "Germany": "Europa",
    "Greece": "Europa", "Grenada": "Ameryka Północna",
    "Guatemala": "Ameryka Północna", "Guyana": "Ameryka Południowa",
    "Hungary": "Europa", "Iceland": "Europa",
    "Ireland": "Europa", "Israel": "Azja",
    "Italy": "Europa", "Jamaica": "Ameryka Północna",
    "Japan": "Azja", "Kazakhstan": "Azja",
    "Kiribati": "Oceania", "Kuwait": "Azja",
    "Kyrgyzstan": "Azja", "Latvia": "Europa",
    "Lithuania": "Europa", "Luxembourg": "Europa",
    "Macau": "Azja", "Maldives": "Azja",
    "Malta": "Europa", "Mauritius": "Afryka",
    "Mexico": "Ameryka Północna", "Mongolia": "Azja",
    "Montenegro": "Europa", "Netherlands": "Europa",
    "New Zealand": "Oceania", "Nicaragua": "Ameryka Północna",
    "Norway": "Europa", "Oman": "Azja",
    "Panama": "Ameryka Północna", "Paraguay": "Ameryka Południowa",
    "Philippines": "Azja", "Poland": "Europa",
    "Portugal": "Europa", "Puerto Rico": "Ameryka Północna",
    "Qatar": "Azja", "Republic of Korea": "Azja",
    "Romania": "Europa", "Russian Federation": "Europa",
    "Saint Kitts and Nevis": "Ameryka Północna",
    "Saint Lucia": "Ameryka Północna",
    "Saint Vincent and Grenadines": "Ameryka Północna",
    "San Marino": "Europa", "Serbia": "Europa",
    "Seychelles": "Afryka", "Singapore": "Azja",
    "Slovakia": "Europa", "Slovenia": "Europa",
    "South Africa": "Afryka", "Spain": "Europa",
    "Sri Lanka": "Azja", "Suriname": "Ameryka Południowa",
    "Sweden": "Europa", "Switzerland": "Europa",
    "Thailand": "Azja", "Trinidad and Tobago": "Ameryka Północna",
    "Turkey": "Azja", "Turkmenistan": "Azja",
    "Ukraine": "Europa", "United Arab Emirates": "Azja",
    "United Kingdom": "Europa", "United States": "Ameryka Północna",
    "Uruguay": "Ameryka Południowa", "Uzbekistan": "Azja",
}

# ---------------------------------------------------------------------------
# Tłumaczenia na język polski
# ---------------------------------------------------------------------------
SEX_LABELS = {"male": "Mężczyźni", "female": "Kobiety"}

AGE_ORDER = [
    "5-14 years",
    "15-24 years",
    "25-34 years",
    "35-54 years",
    "55-74 years",
    "75+ years",
]

AGE_LABELS = {
    "5-14 years": "5–14 lat",
    "15-24 years": "15–24 lat",
    "25-34 years": "25–34 lat",
    "35-54 years": "35–54 lat",
    "55-74 years": "55–74 lat",
    "75+ years": "75+ lat",
}

GENERATION_ORDER = [
    "G.I. Generation",
    "Silent",
    "Boomers",
    "Generation X",
    "Millenials",
    "Generation Z",
]

# ---------------------------------------------------------------------------
# Funkcje formatujące
# ---------------------------------------------------------------------------

def format_number(n: float | int) -> str:
    """Formatuje liczbę z separatorem tysięcy (spacja)."""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n:,.0f}".replace(",", " ")
    return str(int(n))


def format_rate(rate: float) -> str:
    """Formatuje współczynnik na 100k do 2 miejsc po przecinku."""
    return f"{rate:.2f}"
