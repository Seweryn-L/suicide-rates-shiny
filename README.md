# Suicide Rates Overview 1985–2016: interaktywna analiza danych

Projekt z przedmiotu **Analiza i Wizualizacja Danych** (WAT, WCY). Interaktywna aplikacja w **Shiny for Python** do eksploracji danych o liczbie samobójstw na świecie w latach 1985–2016, w podziale na kraje, płeć, wiek, pokolenia i wskaźniki ekonomiczne.

## Dane

`master.csv` – zbiór [Suicide Rates Overview 1985 to 2016](https://www.kaggle.com/datasets/russellyates88/suicide-rates-overview-1985-to-2016) (Kaggle), łączący dane WHO, Banku Światowego i UNDP (HDI).

## Moduły aplikacji

| Moduł | Zawartość |
|---|---|
| `map` | mapa świata ze wskaźnikiem na 100 tys. mieszkańców |
| `global_trend` | trend globalny w czasie |
| `gender_gap` | różnice między kobietami a mężczyznami |
| `demography` | grupy wiekowe |
| `generations` | pokolenia |
| `economics` | zależność od PKB per capita i HDI |
| `continents` | porównanie kontynentów |
| `risk_matrix` | macierz ryzyka (płeć × wiek) |
| `ranking` | ranking krajów |
| `profile` | profil wybranego kraju |

## Uruchomienie

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
shiny run --reload app.py
```

Aplikacja będzie dostępna pod adresem http://127.0.0.1:8000.

## Struktura

```
app.py              # punkt wejściowy aplikacji
data_loader.py      # wczytanie i przygotowanie danych
modules/            # zakładki aplikacji (UI + logika serwera)
utils/              # funkcje pomocnicze i wykresy
master.csv          # dane
AWD_Projekt_Raport_Seweryn_Lipski.pdf / .docx   # raport z projektu
```

## Autor

Seweryn Lipski
