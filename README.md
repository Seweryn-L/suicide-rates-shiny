# Suicide Rates Overview 1985–2016: Interactive Data Analysis

**Data Analysis and Visualization** course project (Military University of Technology, Faculty of Cybernetics). An interactive **Shiny for Python** app for exploring global suicide statistics from 1985–2016, broken down by country, sex, age, generation and economic indicators.

## Data

`master.csv` – the [Suicide Rates Overview 1985 to 2016](https://www.kaggle.com/datasets/russellyates88/suicide-rates-overview-1985-to-2016) dataset (Kaggle), combining data from the WHO, the World Bank and the UNDP (HDI).

## App modules

| Module | Contents |
|---|---|
| `map` | world map of suicides per 100k population |
| `global_trend` | global trend over time |
| `gender_gap` | differences between women and men |
| `demography` | age groups |
| `generations` | generations |
| `economics` | relationship with GDP per capita and HDI |
| `continents` | comparison of continents |
| `risk_matrix` | risk matrix (sex × age) |
| `ranking` | country ranking |
| `profile` | profile of a selected country |

## How to run

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
shiny run --reload app.py
```

The app will be available at http://127.0.0.1:8000.

## Structure

```
app.py              # app entry point
data_loader.py      # data loading and preparation
modules/            # app tabs (UI + server logic)
utils/              # helper functions and charts
master.csv          # data
AWD_Projekt_Raport_Seweryn_Lipski.pdf / .docx   # project report (in Polish)
```

## Author

Seweryn Lipski
