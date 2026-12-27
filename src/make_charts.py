"""Draw the four charts used in the README.

Reads : outputs/egypt_series.csv, outputs/peer_summary.csv, outputs/findings.json
Writes: outputs/charts/01_headline_vs_food.png
        outputs/charts/02_price_level_since_2022.png
        outputs/charts/03_regional_comparison.png
        outputs/charts/04_seasonality.png

Run: python src/make_charts.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
CHARTS = OUTPUTS / "charts"

INK = "#14293d"
GREY = "#8a949c"
LIGHT = "#e8ecef"
HEADLINE = "#1f4e79"
FOOD = "#c1440e"
CORE = "#4f7c6a"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": LIGHT,
            "axes.labelcolor": INK,
            "axes.titlecolor": INK,
            "text.color": INK,
            "xtick.color": GREY,
            "ytick.color": GREY,
            "font.size": 11,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": LIGHT,
            "grid.linewidth": 0.9,
            "legend.frameon": False,
        }
    )


def titles(ax, title: str, subtitle: str) -> None:
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", pad=26)
    ax.text(
        0.0, 1.03, subtitle, transform=ax.transAxes, fontsize=10.5,
        color="#4a5b6a", va="bottom", ha="left",
    )


def footer(fig, text: str) -> None:
    fig.text(0.01, 0.01, text, fontsize=8.5, color=GREY)


def chart_headline_vs_food(series: pd.DataFrame, findings: dict) -> Path:
    fig, ax = plt.subplots(figsize=(11, 5.8))
    style()

    # All three series are cut to the same 2010 start so the comparison is like for like.
    series = series[series["date"] >= "2010-01-01"]
    start, end = pd.Timestamp("2022-01-01"), pd.Timestamp("2024-09-01")
    ax.axvspan(start, end, color="#f3f0ea", zorder=0)
    ax.text(start, 80, " Jan 2022 – Sep 2024", fontsize=9, color="#8b7d63", va="top")

    ax.plot(series["date"], series["food_yoy"], color=FOOD, lw=2.2, label="Food")
    ax.plot(series["date"], series["headline_yoy"], color=HEADLINE, lw=2.2, label="All items (headline)")
    core = series.dropna(subset=["core_yoy"])
    ax.plot(core["date"], core["core_yoy"], color=CORE, lw=1.6, ls="--", label="Core")

    peak_food = findings["peaks"]["food"]
    peak_head = findings["peaks"]["headline"]
    ax.scatter([pd.Timestamp(peak_food["peak_month"] + "-01")], [peak_food["peak_yoy_pct"]],
               color=FOOD, s=28, zorder=5)
    ax.annotate(
        f"Food peaked at {peak_food['peak_yoy_pct']:.1f}%\n({peak_food['peak_month']})",
        xy=(pd.Timestamp(peak_food["peak_month"] + "-01"), peak_food["peak_yoy_pct"]),
        xytext=(-150, -6), textcoords="offset points", fontsize=9.5, color=FOOD,
        arrowprops=dict(arrowstyle="-", color=FOOD, lw=0.9),
    )
    ax.scatter([pd.Timestamp(peak_head["peak_month"] + "-01")], [peak_head["peak_yoy_pct"]],
               color=HEADLINE, s=28, zorder=5)
    ax.annotate(
        f"Headline peaked at {peak_head['peak_yoy_pct']:.1f}%\n({peak_head['peak_month']})",
        xy=(pd.Timestamp(peak_head["peak_month"] + "-01"), peak_head["peak_yoy_pct"]),
        xytext=(-118, 34), textcoords="offset points", fontsize=9.5, color=HEADLINE, ha="right",
        arrowprops=dict(arrowstyle="-", color=HEADLINE, lw=0.9),
    )

    ax.axhline(0, color=GREY, lw=0.9)
    ax.set_ylim(-5, 82)
    ax.set_xlim(pd.Timestamp("2010-01-01"), pd.Timestamp("2024-12-31"))
    ax.set_ylabel("Change from a year earlier (%)")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.legend(loc="upper left", ncols=3, fontsize=9.5)
    titles(
        ax,
        "Egyptian food prices rose more than twice as fast as headline inflation",
        "Year-on-year change in the consumer price index, January 2010 – September 2024",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    footer(fig, "Source: World Bank, A Global Database of Inflation (monthly CPI, Egypt). Retrieved 27 Dec 2026.")
    path = CHARTS / "01_headline_vs_food.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_price_level(series: pd.DataFrame, findings: dict) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.6))
    style()

    window = series[(series["date"] >= "2022-01-01") & (series["date"] <= "2024-09-01")]
    base = window.iloc[0]
    for col, colour, label in (
        ("food_index", FOOD, "Food"),
        ("core_index", CORE, "Core"),
        ("headline_index", HEADLINE, "All items (headline)"),
    ):
        indexed = window[col] / base[col] * 100
        ax.plot(window["date"], indexed, color=colour, lw=2.4 if col != "core_index" else 1.6,
                ls="--" if col == "core_index" else "-", label=label)
        offset = {"food_index": 4, "core_index": 9, "headline_index": -9}[col]
        ax.annotate(
            f" {label}: {indexed.iloc[-1]:.0f}",
            xy=(window["date"].iloc[-1], indexed.iloc[-1]),
            xytext=(6, offset), textcoords="offset points", fontsize=10, color=colour, va="center",
        )

    ax.set_ylim(95, 285)
    ax.set_xlim(window["date"].iloc[0], pd.Timestamp("2024-12-20"))
    ax.set_ylabel("Price level, January 2022 = 100")
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    titles(
        ax,
        "Food prices outran every other part of the basket",
        "Price level, January 2022 = 100. A food basket costing EGP 1,000 in January 2022 cost EGP 2,655 in September 2024.",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    footer(fig, "Source: World Bank, A Global Database of Inflation (monthly CPI, Egypt). Retrieved 27 Dec 2026.")
    path = CHARTS / "02_price_level_since_2022.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_regional(peers: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    style()

    data = peers.sort_values("food_cum_pct")
    y = range(len(data))
    ax.barh([i + 0.2 for i in y], data["food_cum_pct"], height=0.38, color=FOOD, label="Food")
    ax.barh([i - 0.2 for i in y], data["headline_cum_pct"], height=0.38, color=HEADLINE,
            label="All items (headline)")

    for i, row in enumerate(data.itertuples()):
        ax.text(row.food_cum_pct + 5, i + 0.2, f"{row.food_cum_pct:.0f}%", va="center",
                fontsize=9, color=FOOD)
        ax.text(row.headline_cum_pct + 5, i - 0.2, f"{row.headline_cum_pct:.0f}%", va="center",
                fontsize=9, color=HEADLINE)

    ax.set_yticks(list(y))
    ax.set_yticklabels(data["country"], fontsize=10.5, color=INK)
    ax.set_xlim(0, 300)
    ax.set_xlabel("Cumulative change, January 2022 – September 2024 (%)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=9.5)
    titles(
        ax,
        "Egypt had the widest food-versus-headline gap in the region",
        "Cumulative change in the food and headline CPI, January 2022 – September 2024",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    footer(fig, "Source: World Bank, A Global Database of Inflation. Twelve MENA economies plus Turkey; "
                "all have data on both dates.")
    path = CHARTS / "03_regional_comparison.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_seasonality(findings: dict) -> Path:
    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    style()

    table = pd.DataFrame(findings["momentum"]["seasonality_by_calendar_month"])
    wide = table.pivot(index="month", columns="period", values="mean").sort_index()
    x = range(1, 13)
    ax.bar([i - 0.2 for i in x], wide["2010-2021"], width=0.38, color="#9fb0bd",
           label="2010–2021 (before the shock)")
    ax.bar([i + 0.2 for i in x], wide["2022-2024"], width=0.38, color=FOOD,
           label="2022–2024 (shock years)")

    ax.set_xticks(list(x))
    ax.set_xticklabels(MONTHS)
    ax.set_ylabel("Average change from the previous month (%)")
    ax.set_ylim(-0.6, 7.4)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.axhline(0, color=GREY, lw=0.9)
    ax.legend(loc="upper right", fontsize=9.5)
    titles(
        ax,
        "February was always the expensive month. The shock years made it extreme",
        "Average month-on-month change in the headline CPI by calendar month",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    footer(fig, "Source: World Bank, A Global Database of Inflation (monthly CPI, Egypt). "
                "February's 2022–2024 average is pulled up by January and February 2023 and February 2024.")
    path = CHARTS / "04_seasonality.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    series = pd.read_csv(OUTPUTS / "egypt_series.csv", parse_dates=["date"])
    peers = pd.read_csv(OUTPUTS / "peer_summary.csv")
    findings = json.loads((OUTPUTS / "findings.json").read_text())

    for path in (
        chart_headline_vs_food(series, findings),
        chart_price_level(series, findings),
        chart_regional(peers),
        chart_seasonality(findings),
    ):
        print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
