"""Compute the findings from the cleaned data.

Reads : data/processed/egypt_monthly.csv, data/processed/peer_monthly.csv
Writes: outputs/findings.json, outputs/egypt_series.csv, outputs/peer_summary.csv

Every number quoted in the README and drawn on the dashboard comes from here.
Run: python src/analyze.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"

COMPARE_START = "2022-01"
COMPARE_END = "2024-09"
PRE_CRISIS_END = "2021-12"


def yoy(series: pd.Series) -> pd.Series:
    return series.pct_change(12, fill_method=None) * 100


def month_on_month(series: pd.Series) -> pd.Series:
    return series.pct_change(fill_method=None) * 100


def at(series: pd.Series, month: str) -> float:
    """Value at one month, addressed as an exact timestamp ('2022-01')."""
    return float(series.loc[pd.Timestamp(f"{month}-01")])


def pct_change_between(series: pd.Series, start: str, end: str) -> float:
    return (at(series, end) / at(series, start) - 1) * 100


def main() -> None:
    egypt = pd.read_csv(PROCESSED / "egypt_monthly.csv", parse_dates=["date"], index_col="date")
    peers = pd.read_csv(PROCESSED / "peer_monthly.csv", parse_dates=["date"])

    # Core is only used up to 2025-01; the 2025-02 value is a series break
    # recorded in the cleaning log.
    core = egypt["core"].dropna().loc[: pd.Timestamp("2025-01-01")]

    findings: dict = {
        "window": {"start": COMPARE_START, "end": COMPARE_END},
        "coverage": {
            "headline_last_month": egypt["headline"].dropna().index.max().strftime("%Y-%m"),
            "food_last_month": egypt["food"].dropna().index.max().strftime("%Y-%m"),
            "core_last_month": core.index.max().strftime("%Y-%m"),
        },
    }

    # ---- 1. how far prices travelled ---------------------------------------
    levels = {
        "headline": at(egypt["headline"], COMPARE_START),
        "food": at(egypt["food"], COMPARE_START),
        "core": at(egypt["core"], COMPARE_START),
    }
    cumulative = {
        "headline": pct_change_between(egypt["headline"], COMPARE_START, COMPARE_END),
        "food": pct_change_between(egypt["food"], COMPARE_START, COMPARE_END),
        "core": pct_change_between(egypt["core"], COMPARE_START, "2024-09"),
    }
    multiple = {k: at(egypt[k], COMPARE_END) / at(egypt[k], COMPARE_START) for k in levels}
    findings["price_level"] = {
        "index_level_2022_01": {k: round(v, 1) for k, v in levels.items()},
        "cumulative_change_pct": {k: round(v, 1) for k, v in cumulative.items()},
        "multiple_of_jan_2022_price": {k: round(v, 2) for k, v in multiple.items()},
        "egp_1000_basket_value_in_2024_09": {k: round(1000 * v) for k, v in multiple.items()},
        "food_minus_headline_pp": round(cumulative["food"] - cumulative["headline"], 1),
    }

    # ---- 2. the peaks -------------------------------------------------------
    peaks = {}
    for name, series in (
        ("headline", egypt["headline"]),
        ("food", egypt["food"]),
        ("core", egypt["core"]),
    ):
        y = yoy(series).dropna()
        peaks[name] = {
            "peak_yoy_pct": round(float(y.max()), 1),
            "peak_month": y.idxmax().strftime("%Y-%m"),
        }
    findings["peaks"] = peaks

    # ---- 3. did food lead? --------------------------------------------------
    h, f = yoy(egypt["headline"]), yoy(egypt["food"])
    crisis = pd.DataFrame({"headline": h, "food": f}).loc[COMPARE_START:COMPARE_END].dropna()
    before = pd.DataFrame({"headline": h, "food": f}).loc[:PRE_CRISIS_END].dropna()
    gap = crisis["food"] - crisis["headline"]
    findings["food_lead"] = {
        "months_compared": int(len(crisis)),
        "months_food_above_headline": int((gap > 0).sum()),
        "months_food_above_headline_pct": round(float((gap > 0).mean() * 100), 1),
        "average_gap_pp": round(float(gap.mean()), 1),
        "widest_gap_pp": round(float(gap.max()), 1),
        "widest_gap_month": gap.idxmax().strftime("%Y-%m"),
        "pre_2022_months_food_above_headline_pct": round(
            float((before["food"] > before["headline"]).mean() * 100), 1
        ),
        "pre_2022_average_yoy": {
            "headline": round(float(before["headline"].mean()), 1),
            "food": round(float(before["food"].mean()), 1),
        },
    }

    # ---- 4. monthly momentum and seasonality -------------------------------
    mm = month_on_month(egypt["headline"]).dropna()
    crisis_mm = mm.loc[COMPARE_START:COMPARE_END]
    food_mm = month_on_month(egypt["food"]).dropna()

    seasonal = pd.DataFrame(
        {
            "month": mm.index.month,
            "headline_mm": mm.values,
        }
    )
    seasonal["period"] = ["2022-2024" if y >= 2022 else "2010-2021" for y in mm.index.year]
    by_month = (
        seasonal.groupby(["period", "month"])["headline_mm"]
        .agg(["mean", "median", "count"])
        .round(2)
        .reset_index()
    )

    findings["momentum"] = {
        "months_with_move_above_2pct": int((crisis_mm > 2).sum()),
        "months_in_window": int(crisis_mm.notna().sum()),
        "average_monthly_move_pct": round(float(crisis_mm.mean()), 2),
        "median_monthly_move_pct": round(float(crisis_mm.median()), 2),
        "largest_headline_months": [
            {"month": d.strftime("%Y-%m"), "mm_pct": round(float(v), 1)}
            for d, v in mm.sort_values(ascending=False).head(3).items()
        ],
        "largest_food_months": [
            {"month": d.strftime("%Y-%m"), "mm_pct": round(float(v), 1)}
            for d, v in food_mm.sort_values(ascending=False).head(3).items()
        ],
        "seasonality_by_calendar_month": by_month.to_dict(orient="records"),
        "quietest_months_pre_crisis": [
            int(m)
            for m, v in mm.loc[:PRE_CRISIS_END].groupby(mm.loc[:PRE_CRISIS_END].index.month).mean().sort_values().items()
        ][:2],
        "dearest_months_pre_crisis": [
            int(m)
            for m, v in mm.loc[:PRE_CRISIS_END].groupby(mm.loc[:PRE_CRISIS_END].index.month).mean().sort_values(ascending=False).items()
        ][:2],
    }

    # ---- 5. regional comparison -------------------------------------------
    rows = []
    for iso3, group in peers.groupby("iso3"):
        group = group.set_index("date").sort_index()
        if COMPARE_START not in group.index.strftime("%Y-%m").tolist():
            continue
        h_cum = (at(group["headline"], COMPARE_END) / at(group["headline"], COMPARE_START) - 1) * 100
        f_cum = (at(group["food"], COMPARE_END) / at(group["food"], COMPARE_START) - 1) * 100
        rows.append(
            {
                "iso3": iso3,
                "country": group["country"].iloc[0],
                "headline_cum_pct": round(float(h_cum), 1),
                "food_cum_pct": round(float(f_cum), 1),
                "gap_pp": round(float(f_cum - h_cum), 1),
            }
        )
    peer_summary = pd.DataFrame(rows).sort_values("food_cum_pct", ascending=False)
    peer_summary["food_rank"] = peer_summary["food_cum_pct"].rank(ascending=False).astype(int)
    peer_summary["gap_rank"] = peer_summary["gap_pp"].rank(ascending=False).astype(int)

    egypt_row = peer_summary[peer_summary["iso3"] == "EGY"].iloc[0]
    findings["regional"] = {
        "window": f"{COMPARE_START} to {COMPARE_END}",
        "countries": int(len(peer_summary)),
        "egypt_food_rank": int(egypt_row["food_rank"]),
        "egypt_gap_rank": int(egypt_row["gap_rank"]),
        "egypt_food_cum_pct": float(egypt_row["food_cum_pct"]),
        "egypt_headline_cum_pct": float(egypt_row["headline_cum_pct"]),
        "next_highest_food": peer_summary[peer_summary["iso3"] != "EGY"]
        .sort_values("food_cum_pct", ascending=False)
        .head(1)[["country", "food_cum_pct"]]
        .to_dict(orient="records")[0],
        "table": peer_summary.to_dict(orient="records"),
    }

    # ---- outputs -----------------------------------------------------------
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    (OUTPUTS / "findings.json").write_text(json.dumps(findings, indent=2) + "\n")

    core_cutoff = pd.Timestamp("2025-01-01")
    series = pd.DataFrame(
        {
            "date": egypt.index,
            "headline_index": egypt["headline"].to_numpy(),
            "food_index": egypt["food"].to_numpy(),
            "core_index": egypt["core"].where(egypt.index <= core_cutoff).to_numpy(),
            "headline_yoy": yoy(egypt["headline"]).to_numpy(),
            "food_yoy": yoy(egypt["food"]).to_numpy(),
            "core_yoy": yoy(egypt["core"]).where(egypt.index <= core_cutoff).to_numpy(),
            "headline_mm": month_on_month(egypt["headline"]).to_numpy(),
            "food_mm": month_on_month(egypt["food"]).to_numpy(),
        }
    )
    series.to_csv(OUTPUTS / "egypt_series.csv", index=False)
    peer_summary.to_csv(OUTPUTS / "peer_summary.csv", index=False)

    print(json.dumps({k: findings[k] for k in ("price_level", "peaks", "food_lead")}, indent=2))
    print("\nRegional food inflation ranking:")
    print(peer_summary.to_string(index=False))
    print("\nSeasonality (headline, monthly % change):")
    print(by_month.pivot(index="month", columns="period", values="mean").round(2).to_string())


if __name__ == "__main__":
    main()
