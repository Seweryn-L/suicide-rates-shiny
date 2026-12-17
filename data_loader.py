"""
Moduł wczytywania i przygotowania danych z master.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pycountry

from utils.helpers import COUNTRY_CONTINENT

# ---------------------------------------------------------------------------
# Ścieżka do pliku danych
# ---------------------------------------------------------------------------
_DATA_PATH = Path(__file__).parent / "data" / "master.csv"
_ALT_DATA_PATH = Path(__file__).parent / "master.csv"


def _resolve_iso(name: str) -> str | None:
    """Konwertuje nazwę kraju na kod ISO alpha-3 (lub None)."""
    # Ręczne poprawki dla nazw odbiegających od standardu pycountry
    OVERRIDES = {
        "Republic of Korea": "KOR",
        "Russian Federation": "RUS",
        "Macau": "MAC",
        "Saint Vincent and Grenadines": "VCT",
        "Cabo Verde": "CPV",
        "Czech Republic": "CZE",
        "Bosnia and Herzegovina": "BIH",
    }
    if name in OVERRIDES:
        return OVERRIDES[name]
    try:
        return pycountry.countries.lookup(name).alpha_3
    except LookupError:
        # Próba wyszukiwania po nazwie "fuzzy"
        try:
            results = pycountry.countries.search_fuzzy(name)
            if results:
                return results[0].alpha_3
        except LookupError:
            pass
    return None


def load_data() -> pd.DataFrame:
    """
    Wczytuje i przetwarza dane z master.csv.

    Operacje:
    1. Wczytanie CSV.
    2. Usunięcie roku 2016 (niekompletne dane).
    3. Czyszczenie typów numerycznych (PKB).
    4. Interpolacja HDI per kraj.
    5. Dodanie kolumny z kodem ISO-3.
    6. Dodanie kolumny z kontynentem.
    7. Usunięcie zbędnych kolumn.
    """
    # Próbuj wczytać z katalogu data/ lub z katalogu głównego projektu
    data_path = _DATA_PATH if _DATA_PATH.exists() else _ALT_DATA_PATH

    df = pd.read_csv(data_path)

    # --- 1. Standaryzacja nazw kolumn ----------------------------------
    df.columns = df.columns.str.strip()
    rename_map = {
        "suicides/100k pop": "suicides_100k",
        "HDI for year": "hdi",
        "gdp_for_year ($)": "gdp_for_year",
        " gdp_for_year ($) ": "gdp_for_year",
        "gdp_per_capita ($)": "gdp_per_capita",
        "country-year": "country_year",
    }
    df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns}, inplace=True)

    # Dodatkowe czyszczenie — jeśli kolumna nadal zawiera spacje
    df.columns = [c.strip() for c in df.columns]
    if "gdp_for_year ($)" in df.columns:
        df.rename(columns={"gdp_for_year ($)": "gdp_for_year"}, inplace=True)

    # --- 2. Usunięcie roku 2016 ----------------------------------------
    df = df[df["year"] != 2016].copy()

    # --- 3. Typy numeryczne -------------------------------------------
    if "gdp_for_year" in df.columns:
        df["gdp_for_year"] = (
            df["gdp_for_year"]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.replace('"', "", regex=False)
            .str.strip()
        )
        df["gdp_for_year"] = pd.to_numeric(df["gdp_for_year"], errors="coerce")

    df["gdp_per_capita"] = pd.to_numeric(df["gdp_per_capita"], errors="coerce")
    df["suicides_no"] = pd.to_numeric(df["suicides_no"], errors="coerce").fillna(0).astype(int)
    df["population"] = pd.to_numeric(df["population"], errors="coerce").fillna(0).astype(int)
    if "suicides_100k" not in df.columns:
        df["suicides_100k"] = np.where(
            df["population"] > 0,
            df["suicides_no"] / df["population"] * 100_000,
            0.0,
        )
    else:
        df["suicides_100k"] = pd.to_numeric(df["suicides_100k"], errors="coerce").fillna(0.0)

    # --- 4. HDI — cicha interpolacja i uzupełnianie braków -------------------
    if "hdi" in df.columns:
        df["hdi"] = pd.to_numeric(df["hdi"], errors="coerce")
        
        # Słownik ręcznego uzupełnienia dla krajów bez żadnych danych HDI w CSV
        manual_hdi = {
            "Russian Federation": {
                1985: 0.68, 1986: 0.68, 1987: 0.69, 1988: 0.69, 1989: 0.70,
                1990: 0.70, 1991: 0.70, 1992: 0.69, 1993: 0.68, 1994: 0.68,
                1995: 0.71, 1996: 0.71, 1997: 0.71, 1998: 0.70, 1999: 0.71,
                2000: 0.72, 2001: 0.72, 2002: 0.73, 2003: 0.74, 2004: 0.75,
                2005: 0.75, 2006: 0.76, 2007: 0.77, 2008: 0.78, 2009: 0.78,
                2010: 0.79, 2011: 0.79, 2012: 0.80, 2013: 0.80, 2014: 0.81,
                2015: 0.81
            },
            "Republic of Korea": {
                1985: 0.68, 1986: 0.69, 1987: 0.70, 1988: 0.71, 1989: 0.72,
                1990: 0.73, 1991: 0.74, 1992: 0.75, 1993: 0.76, 1994: 0.77,
                1995: 0.78, 1996: 0.79, 1997: 0.80, 1998: 0.80, 1999: 0.81,
                2000: 0.82, 2001: 0.83, 2002: 0.84, 2003: 0.85, 2004: 0.85,
                2005: 0.86, 2006: 0.87, 2007: 0.87, 2008: 0.88, 2009: 0.88,
                2010: 0.89, 2011: 0.89, 2012: 0.90, 2013: 0.90, 2014: 0.90,
                2015: 0.91
            },
            "Aruba": 0.88,
            "Cabo Verde": 0.65,
            "Dominica": 0.72,
            "Kiribati": 0.60,
            "Macau": 0.89,
            "Puerto Rico": 0.80,
            "Saint Kitts and Nevis": 0.75,
            "San Marino": 0.88
        }
        
        # Uzupełnienie wartości na podstawie słownika
        def fill_hdi(row):
            if pd.isna(row["hdi"]):
                country = row["country"]
                year = row["year"]
                if country in manual_hdi:
                    val = manual_hdi[country]
                    if isinstance(val, dict):
                        return val.get(year, np.nan)
                    return val
            return row["hdi"]
            
        df["hdi"] = df.apply(fill_hdi, axis=1)
        
        # Liniowa interpolacja wewnątrz krajów w czasie
        df.sort_values(["country", "year"], inplace=True)
        df["hdi"] = df.groupby("country")["hdi"].transform(
            lambda s: s.interpolate(method="linear", limit_direction="both")
        )

    # --- 5. Kody ISO-3 ------------------------------------------------
    iso_map = {c: _resolve_iso(c) for c in df["country"].unique()}
    df["iso_alpha"] = df["country"].map(iso_map)
    # Usuwamy kraje, dla których nie udało się znaleźć kodu ISO
    df = df.dropna(subset=["iso_alpha"])

    # --- 6. Kontynent --------------------------------------------------
    df["continent"] = df["country"].map(COUNTRY_CONTINENT).fillna("Inne")

    # --- 7. Usuwanie zbędnej kolumny ----------------------------------
    if "country_year" in df.columns:
        df.drop(columns=["country_year"], inplace=True)

    df.reset_index(drop=True, inplace=True)
    return df
