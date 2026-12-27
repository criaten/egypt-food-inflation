"""Turn the raw World Bank workbook into two tidy CSVs and a cleaning log.

Input : data/raw/inflation-data.xlsx  (from fetch_data.py)
Output: data/processed/egypt_monthly.csv   date, headline, food, core
        data/processed/peers_monthly.csv   country, iso3, date, headline, food
        outputs/cleaning_log.json          every decision and every change made

The workbook is one sheet per measure, with countries in rows and one column
per month (YYYYMM). Cells are index levels, not inflation rates: every number
this project reports is derived from ratios of those levels, so the fact that
different countries use different index base years does not affect the results.

Run: python src/clean_data.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "inflation-data.xlsx"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"

EGYPT = "EGY"

# MENA economies plus Turkey, used for the regional comparison.
# Any country missing a food series, or whose data stops before the comparison
# end month, is dropped and recorded in the cleaning log.
PEER_CODES = [
    "EGY", "MAR", "TUN", "DZA", "JOR", "SAU",
    "ARE", "KWT", "QAT", "BHR", "OMN", "TUR",
]

# The comparison window. Both ends are chosen so that every country used has
# data on both dates; see compare_end below.
COMPARE_START = "2022-01"
COMPARE_END = "2024-09"

SHEETS = {"headline": "hcpi_m", "food": "fcpi_m", "core": "ccpi_m"}

MONTH_RE = re.compile(r"^\d{6}$")


def month_columns(df: pd.DataFrame) -> list:
    """Column labels that look like YYYYMM, in workbook order.

    Excel headers such as 197001 arrive as integers, so the labels are kept
    exactly as pandas parsed them and only stringified for matching.
    """
    cols, seen = [], set()
    for c in df.columns:
        key = str(c)
        if MONTH_RE.match(key) and key not in seen:
            seen.add(key)
            cols.append(c)
    return cols


def month_index(cols: list) -> pd.DatetimeIndex:
    return pd.to_datetime([f"{str(c)[:4]}-{str(c)[4:]}-01" for c in cols])


def extract(df: pd.DataFrame, code: str, cols: list) -> pd.Series | None:
    """One country's series, numeric, indexed by month, missing months dropped."""
    rows = df[df["Country Code"].astype(str).str.strip() == code]
    if rows.empty:
        return None
    values = pd.to_numeric(rows.iloc[0][cols], errors="coerce")
    values.index = month_index(cols)
    return values.dropna().sort_index()


def gaps(series: pd.Series) -> list[str]:
    expected = pd.date_range(series.index.min(), series.index.max(), freq="MS")
    return [d.strftime("%Y-%m") for d in expected.difference(series.index)]


def non_numeric_cells(df: pd.DataFrame, cols: list) -> list[dict]:
    out = []
    for code_row in df.itertuples(index=False):
        row = pd.Series(code_row, index=df.columns)
        for c in cols:
            raw = row.get(c)
            if pd.isna(raw):
                continue
            if pd.to_numeric(pd.Series([raw]), errors="coerce").isna().iloc[0]:
                out.append(
                    {
                        "country": str(row.get("Country Code")),
                        "month": str(c),
                        "raw": str(raw)[:80],
                    }
                )
    return out


def main() -> None:
    if not RAW_FILE.exists():
        raise SystemExit("Raw file missing. Run: python src/fetch_data.py")

    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)

    log: dict = {
        "source_file": str(RAW_FILE.relative_to(ROOT)),
        "sheets_read": SHEETS,
        "steps": [],
        "flags": [],
    }

    book = pd.ExcelFile(RAW_FILE)
    frames: dict[str, pd.DataFrame] = {}
    for measure, sheet in SHEETS.items():
        df = book.parse(sheet, dtype=str)
        cols = month_columns(df)
        bad = non_numeric_cells(df, cols)
        frames[measure] = df
        log["steps"].append(
            {
                "step": f"read sheet {sheet!r} for {measure}",
                "rows": int(len(df)),
                "month_columns": len(cols),
                "first_month": month_index(cols)[0].strftime("%Y-%m"),
                "last_month": month_index(cols)[-1].strftime("%Y-%m"),
                "non_numeric_cells_dropped": len(bad),
                "non_numeric_examples": bad[:5],
            }
        )

    cols = {m: month_columns(frames[m]) for m in frames}

    # ---- Egypt -------------------------------------------------------------
    egy = {}
    for measure in ("headline", "food", "core"):
        s = extract(frames[measure], EGYPT, cols[measure])
        if s is None:
            raise SystemExit(f"Egypt missing from {measure} sheet")
        log["steps"].append(
            {
                "step": f"extract Egypt {measure}",
                "observations": int(len(s)),
                "first_month": s.index.min().strftime("%Y-%m"),
                "last_month": s.index.max().strftime("%Y-%m"),
                "missing_months_inside_range": gaps(s),
            }
        )
        egy[measure] = s

    egypt = pd.DataFrame(egy).sort_index()
    egypt.index.name = "date"
    egypt = egypt.round(3)

    # ---- peers -------------------------------------------------------------
    peer_rows = []
    dropped = []
    for code in PEER_CODES:
        h = extract(frames["headline"], code, cols["headline"])
        f = extract(frames["food"], code, cols["food"])
        if h is None or f is None:
            dropped.append({"country_code": code, "reason": "headline or food series missing"})
            continue
        last_common = min(h.index.max(), f.index.max())
        if last_common < pd.Timestamp(COMPARE_END + "-01"):
            dropped.append(
                {
                    "country_code": code,
                    "reason": f"data ends {last_common:%Y-%m}, before the {COMPARE_END} comparison end",
                }
            )
            continue
        name = str(frames["headline"].loc[
            frames["headline"]["Country Code"].astype(str).str.strip() == code, "Country"
        ].iloc[0])
        window = pd.date_range(COMPARE_START + "-01", last_common, freq="MS")
        for d in window:
            if d in h.index and d in f.index:
                peer_rows.append(
                    {"country": name, "iso3": code, "date": d,
                     "headline": float(h.loc[d]), "food": float(f.loc[d])}
                )

    peers = pd.DataFrame(peer_rows)
    if peers.empty:
        raise SystemExit("No peer data extracted")
    peers["date"] = pd.to_datetime(peers["date"])
    peers = peers.sort_values(["iso3", "date"]).reset_index(drop=True)
    peers["country"] = peers["country"].replace(
        {"Egypt, Arab Rep.": "Egypt", "Turkiye": "Turkey", "Türkiye": "Turkey"}
    )

    log["steps"].append(
        {
            "step": "build peer comparison panel",
            "window": f"{COMPARE_START} to {COMPARE_END}",
            "countries_kept": sorted(peers["iso3"].unique().tolist()),
            "countries_dropped": dropped,
            "rows": int(len(peers)),
        }
    )

    # ---- data quality flags -------------------------------------------------
    for measure in ("headline", "food", "core"):
        s = egy[measure].dropna()
        mom = s.pct_change() * 100
        big = mom[abs(mom) > 10]
        for when, value in big.items():
            log["flags"].append(
                {
                    "measure": measure,
                    "month": when.strftime("%Y-%m"),
                    "month_on_month_pct": round(float(value), 2),
                    "note": "single-month move above 10%; kept as published, treated as an outlier month",
                }
            )

    core = egy["core"].dropna()
    feb25 = float((core.loc["2025-02-01"] / core.loc["2025-01-01"] - 1) * 100)
    log["flags"].append(
        {
            "measure": "core",
            "month": "2025-02",
            "month_on_month_pct": round(feb25, 2),
            "note": (
                "the core index falls in a month when headline inflation was still "
                "reported in double digits, which is not consistent with a price index. "
                "Treated as a series break: core is used up to 2025-01 only."
            ),
        }
    )

    # ---- write --------------------------------------------------------------
    egypt_out = PROCESSED / "egypt_monthly.csv"
    peers_out = PROCESSED / "peer_monthly.csv"
    egypt.to_csv(egypt_out)
    peers.to_csv(peers_out, index=False)

    log["outputs"] = {
        "egypt_monthly.csv": {
            "rows": int(len(egypt)),
            "columns": list(egypt.columns),
            "start": egypt.index.min().strftime("%Y-%m"),
            "end": egypt.index.max().strftime("%Y-%m"),
        },
        "peer_monthly.csv": {
            "rows": int(len(peers)),
            "countries": int(peers["iso3"].nunique()),
            "start": peers["date"].min().strftime("%Y-%m"),
            "end": peers["date"].max().strftime("%Y-%m"),
        },
    }

    (OUTPUTS / "cleaning_log.json").write_text(json.dumps(log, indent=2) + "\n")

    print(f"Wrote {egypt_out.relative_to(ROOT)}  ({len(egypt)} months)")
    print(f"Wrote {peers_out.relative_to(ROOT)}  ({len(peers)} rows, {peers['iso3'].nunique()} countries)")
    print(f"Wrote outputs/cleaning_log.json  ({len(log['flags'])} flags)")
    for step in log["steps"]:
        print(" -", step["step"], {k: v for k, v in step.items() if k != "step"})


if __name__ == "__main__":
    main()
