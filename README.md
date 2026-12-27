# Egypt: how much faster did food prices rise than headline inflation?

An analysis of monthly Egyptian consumer price data from January 2010 to September 2024,
using the World Bank's *A Global Database of Inflation*.

**The question:** between January 2022 and September 2024, Egyptian food prices rose
faster than the headline consumer price index every single month. How big was the gap,
when was it widest, and was Egypt unusual in the region?

**The headline finding:** the food price index rose **166%** in that window while the
all-items index rose **96%**, a gap of **70 percentage points**. Food inflation was above
headline inflation in **all 33 months** of the window, peaking at **73.6%** in September
2023 against a headline peak of 37.9% in the same month. No other economy in the twelve
MENA countries plus Turkey compared here had a wider food-versus-headline gap: Turkey's
prices rose further in total, but its food index outran its own headline index by only
25.7 points.

A basket of food that cost EGP 1,000 in January 2022 cost about **EGP 2,655** in
September 2024. The same EGP 1,000 spread across the whole basket would have needed
**EGP 1,959**.

![Food versus headline inflation in Egypt](outputs/charts/01_headline_vs_food.png)

## Three things the data says that are not obvious

**1. The gap closed as fast as it opened.** By the last month in the data (September 2024)
food inflation had fallen to 27.7% against headline inflation of 26.4%, a gap of 1.3
points, down from 35.7 points a year earlier. Food led the shock in 2022 and 2023; by late
2024 inflation had become a broad-based problem rather than a food-specific one. Core
inflation was still running at 25.1% when the food series ends.

![Price level since January 2022](outputs/charts/02_price_level_since_2022.png)

**2. Egypt's gap is the outlier, not Egypt's inflation rate.** Three of the twelve
comparators saw food prices rise more slowly than their own headline index (Jordan, Qatar
and Saudi Arabia). Egypt is the only country in the group where food rose more than 60
points faster than the headline index.

![Regional comparison](outputs/charts/03_regional_comparison.png)

**3. The calendar matters as much as the crisis.** February has been the fastest month for
Egyptian prices in every period covered, and January the second fastest. What changed in
2022–2024 is the level: February went from an average +1.0% month-on-month before 2022 to
+6.5% in the shock years. November and December, the only months that were roughly flat
before 2022 (December averaged −0.3%, November +0.3%), also rose by about 1.8% a month
during the shock.

![Seasonality](outputs/charts/04_seasonality.png)

## Method

```
World Bank workbook  ──fetch_data.py──▶  data/raw/inflation-data.xlsx
                     ──clean_data.py──▶  data/processed/*.csv + outputs/cleaning_log.json
                     ──analyze.py────▶  outputs/findings.json + outputs/egypt_series.csv
                     ──make_charts.py─▶  outputs/charts/*.png
                     ──build_dashboard.py─▶ docs/index.html
```

* **Source.** World Bank, *A Global Database of Inflation* (Ha, Kose and Ohnsorge),
  <https://www.worldbank.org/en/research/brief/inflation-database>. The workbook was
  downloaded on **27 December 2026**; `src/fetch_data.py` records the exact URL, byte size
  and SHA-256 of the file it retrieves in `data/raw/source.json`.
* **What the source provides.** Monthly consumer price *index levels* for headline, food,
  energy and core CPI, one sheet per measure, countries in rows, months in columns. This
  project uses the `hcpi_m` (headline), `fcpi_m` (food) and `ccpi_m` (core) sheets.
* **What this project computes.** Every percentage in this README is derived here from
  those index levels: year-on-year changes, month-on-month changes, cumulative changes and
  index ratios. No pre-computed inflation rate from the source is used directly.
* **Index base years differ by country.** That does not affect any result on this page,
  because only ratios between two months of the same series are used.
* **The comparison window is fixed at January 2022 to September 2024.** Egypt's headline
  and food series in this file end in September 2024, so every country in the regional
  comparison is measured over exactly the same 33 months. Countries that did not have data
  on both dates would have been dropped and logged; none were.

## Cleaning decisions

`src/clean_data.py` writes every step and every flag to `outputs/cleaning_log.json`.
The decisions that changed the data:

| Decision | What happened | Why |
| --- | --- | --- |
| Numeric coercion | 0 cells needed coercing; no text in any data cell | the workbook is clean, and that is verified rather than assumed |
| Month columns | 663 columns parsed as `YYYYMM`, 1970-01 to 2025-03 | Excel headers arrive as integers, so they are matched by pattern, not by name |
| Missing months | none inside any series range used | a gap would have silently produced a wrong year-on-year rate |
| Core series break | core used only to **January 2025**; the February 2025 value is excluded | the core index falls 3.9% in a month when inflation was still in double digits, which is not a plausible price index move. Flagged in the cleaning log rather than silently dropped |
| Outlier months | kept as published, flagged | February 2024 (+11.3% headline, +16.7% food) is the largest single month in the record. Removing it would misrepresent the shock |
| Country names | `Egypt, Arab Rep.` → `Egypt`, `Türkiye` → `Turkey` | presentation only |

## Limitations

* **The data ends in September 2024.** Egyptian headline and food series in this file stop
  there; core runs one quarter further. Anything after that, including the 2025 slowdown
  in Egyptian inflation, is outside this dataset and is not claimed here.
* **No expenditure weights, so no attribution.** The file carries price indices, not the
  weights of the CPI basket. This analysis can say food prices rose faster than the
  headline index; it cannot say how many points of headline inflation food "caused". Doing
  that needs the CAPMAS basket weights for the relevant base year.
* **National averages only.** The source gives one national CPI. It cannot separate urban
  from rural households, or low-income from high-income ones, who spend very different
  shares of income on food. A 70-point gap between food and headline inflation does not
  translate into one number for "how much worse off households are".
* **No exchange-rate series.** Egypt's currency regime changed several times in this
  period and pass-through is the obvious candidate explanation for the food gap, but this
  dataset carries no FX series, so the link is not tested here. Testing it needs a monthly
  EGP/USD series joined to the same months.
* **Compiled data, not primary data.** The World Bank database harmonises figures reported
  by national statistical offices; revisions by CAPMAS or the World Bank can change
  historical values between releases. The retrieval date and file hash are recorded so a
  later run can tell whether the numbers moved.
* **CPI is a fixed-basket measure.** It tracks the price of a representative basket, not
  what any particular household buys, and it does not capture quality change or
  substitution.

## Repository layout

```
egypt-food-inflation/
├── src/
│   ├── fetch_data.py        download the source workbook and record its provenance
│   ├── clean_data.py        extract, validate, log, write tidy CSVs
│   ├── analyze.py           compute every number quoted in the README
│   ├── make_charts.py       four static charts for the README
│   └── build_dashboard.py   self-contained interactive HTML dashboard
├── data/
│   ├── raw/                 source workbook (not committed, re-fetchable)
│   └── processed/           egypt_monthly.csv, peer_monthly.csv
├── outputs/
│   ├── charts/              PNGs used above
│   ├── cleaning_log.json    every cleaning decision and data-quality flag
│   ├── findings.json        machine-readable results
│   ├── egypt_series.csv     monthly series with derived rates
│   └── peer_summary.csv     regional comparison table
├── docs/index.html          interactive dashboard (published with GitHub Pages)
├── requirements.txt
└── README.md
```

## Reproduce it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/fetch_data.py     # downloads the World Bank workbook (~5.5 MB)
python src/clean_data.py
python src/analyze.py
python src/make_charts.py
python src/build_dashboard.py
```

The dashboard is plain static HTML with Plotly embedded, so `docs/index.html` opens
straight from disk with no server and no network connection.

## Data dictionary

`data/processed/egypt_monthly.csv` (one row per month, 2010-01 to 2025-03):

| Column | Meaning |
| --- | --- |
| `date` | first day of the month |
| `headline` | headline consumer price index, all items |
| `food` | food and non-alcoholic beverages price index |
| `core` | official core consumer price index (used to 2025-01 only) |

`data/processed/peer_monthly.csv`: `country`, `iso3`, `date`, `headline`, `food` for the
twelve compared economies over the same window.

## What I would do next

Join a monthly EGP/USD series to test the pass-through story, add CAPMAS basket weights to
turn the food gap into a contribution to headline inflation, and extend the window with
CAPMAS releases after September 2024.
