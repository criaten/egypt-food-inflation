"""Build the standalone interactive dashboard at docs/index.html.

Reads : outputs/egypt_series.csv, outputs/peer_summary.csv, outputs/findings.json
Writes: docs/index.html  (self-contained: plotly.js is embedded, no network needed)

The page is published through GitHub Pages, so it is plain static HTML with no
build step and no server.

Run: python src/build_dashboard.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
DOCS = ROOT / "docs"

INK = "#14293d"
GREY = "#8a949c"
GRID = "#e8ecef"
HEADLINE = "#1f4e79"
FOOD = "#c1440e"
CORE = "#4f7c6a"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

FONT = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"


def base_layout(fig: go.Figure, height: int = 420) -> None:
    fig.update_layout(
        template="plotly_white",
        height=height,
        font=dict(family=FONT, size=13, color=INK),
        margin=dict(l=60, r=30, t=20, b=50),
        paper_bgcolor="white",
        plot_bgcolor="white",
        hoverlabel=dict(font_size=12, font_family=FONT),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=12)),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color="#5b6b78"))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(color="#5b6b78"))


def fig_yoy(series: pd.DataFrame, findings: dict) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=series["date"], y=series["headline_yoy"], name="All items (headline)",
            line=dict(color=HEADLINE, width=2.6), hovertemplate="%{y:.1f}%<extra>Headline</extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=series["date"], y=series["food_yoy"], name="Food",
            line=dict(color=FOOD, width=2.6), hovertemplate="%{y:.1f}%<extra>Food</extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=series["date"], y=series["core_yoy"], name="Core",
            line=dict(color=CORE, width=1.8, dash="dot"), hovertemplate="%{y:.1f}%<extra>Core</extra>",
        )
    )
    fig.add_vrect(
        x0="2022-01-01", x1="2024-09-30", fillcolor="#f3f0ea", opacity=0.9,
        layer="below", line_width=0,
        annotation_text="Jan 2022 – Sep 2024", annotation_position="top left",
        annotation_font_size=11, annotation_font_color="#8b7d63",
    )
    fig.add_hline(y=0, line_color=GREY, line_width=1)
    base_layout(fig, 460)
    fig.update_layout(
        hovermode="x unified",
        yaxis_title="Change from a year earlier (%)",
        yaxis_ticksuffix="%",
        xaxis=dict(showgrid=False, range=["2010-01-01", "2024-12-31"]),
    )
    return fig


def fig_level(series: pd.DataFrame) -> go.Figure:
    window = series[(series["date"] >= "2022-01-01") & (series["date"] <= "2024-09-01")]
    fig = go.Figure()
    for col, colour, label, width in (
        ("food_index", FOOD, "Food", 2.8),
        ("core_index", CORE, "Core", 1.8),
        ("headline_index", HEADLINE, "All items (headline)", 2.8),
    ):
        indexed = window[col] / window[col].iloc[0] * 100
        fig.add_trace(
            go.Scatter(
                x=window["date"], y=indexed, name=label,
                line=dict(color=colour, width=width,
                          dash="dot" if label == "Core" else "solid"),
                hovertemplate="%{y:.0f}<extra>" + label + "</extra>",
            )
        )
    fig.add_hline(y=100, line_color=GREY, line_width=1, line_dash="dot")
    base_layout(fig, 430)
    fig.update_layout(
        hovermode="x unified",
        yaxis_title="Price level, January 2022 = 100",
        yaxis_range=[95, 275],
    )
    return fig


def fig_regional(peers: pd.DataFrame) -> go.Figure:
    data = peers.sort_values("food_cum_pct")
    labels = [f"<b>{c}</b>" if c == "Egypt" else c for c in data["country"]]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=labels, x=data["food_cum_pct"], orientation="h",
            name="Food", marker_color=FOOD,
            text=[f"{v:.0f}%" for v in data["food_cum_pct"]], textposition="outside",
            hovertemplate="%{y}: food %{x:.0f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=labels, x=data["headline_cum_pct"], orientation="h",
            name="All items (headline)", marker_color=HEADLINE,
            hovertemplate="%{y}: headline %{x:.0f}%<extra></extra>",
        )
    )
    base_layout(fig, 560)
    fig.update_layout(
        barmode="group", bargap=0.3, bargroupgap=0.12,
        xaxis_title="Cumulative change, January 2022 to September 2024 (%)",
        xaxis_ticksuffix="%", xaxis_range=[0, 330],
        yaxis=dict(showgrid=False, tickfont=dict(size=12)),
    )
    return fig


def fig_seasonality(findings: dict) -> go.Figure:
    table = pd.DataFrame(findings["momentum"]["seasonality_by_calendar_month"])
    wide = table.pivot(index="month", columns="period", values="mean").sort_index()
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=MONTHS, y=wide["2010-2021"].round(2), name="2010–2021 (before the shock)",
            marker_color="#9fb0bd", hovertemplate="%{x}: %{y:.2f}%<extra>2010–2021</extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=MONTHS, y=wide["2022-2024"].round(2), name="2022–2024 (shock years)",
            marker_color=FOOD, hovertemplate="%{x}: %{y:.2f}%<extra>2022–2024</extra>",
        )
    )
    base_layout(fig, 400)
    fig.update_layout(
        barmode="group", bargap=0.25, bargroupgap=0.08,
        yaxis_title="Average change from the previous month (%)",
        yaxis_ticksuffix="%",
    )
    return fig


def fig_heatmap(series: pd.DataFrame) -> go.Figure:
    data = series.dropna(subset=["headline_mm"]).copy()
    data["year"] = data["date"].dt.year
    data["month"] = data["date"].dt.month
    grid = data.pivot(index="year", columns="month", values="headline_mm").reindex(columns=range(1, 13))

    fig = go.Figure(
        go.Heatmap(
            z=grid.values,
            x=MONTHS,
            y=[str(y) for y in grid.index],
            colorscale=[
                [0.0, "#f6f7f8"], [0.45, "#f3d9c8"], [0.7, "#e08a5a"],
                [0.85, "#c1440e"], [1.0, "#7d2b09"],
            ],
            zmin=-2, zmax=8,
            colorbar=dict(title="% m/m", thickness=12, len=0.8),
            hovertemplate="%{y} %{x}: %{z:.2f}%<extra></extra>",
        )
    )
    base_layout(fig, 620)
    fig.update_layout(
        yaxis=dict(showgrid=False, autorange="reversed"),
        margin=dict(l=60, r=30, t=20, b=50),
    )
    return fig


def kpi(label: str, value: str, note: str) -> str:
    return (
        f'<div class="kpi"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-note">{note}</div></div>'
    )


def build_html(figures: list[go.Figure], findings: dict) -> str:
    price = findings["price_level"]
    peaks = findings["peaks"]
    lead = findings["food_lead"]

    cards = "".join(
        [
            kpi("Food price change", f"+{price['cumulative_change_pct']['food']:.0f}%",
                "January 2022 to September 2024"),
            kpi("Headline inflation", f"+{price['cumulative_change_pct']['headline']:.0f}%",
                "Same window, all items"),
            kpi("Food minus headline", f"{price['food_minus_headline_pp']:.0f} pts",
                "The gap this project is about"),
            kpi("Peak food inflation", f"{peaks['food']['peak_yoy_pct']:.1f}%",
                f"Year on year, {peaks['food']['peak_month']}"),
        ]
    )

    divs = []
    for i, fig in enumerate(figures):
        divs.append(
            fig.to_html(
                full_html=False,
                include_plotlyjs="inline" if i == 0 else False,
                config={"displayModeBar": False, "responsive": True},
                div_id=f"chart-{i}",
            )
        )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Egypt: food prices and the 2022–2024 inflation shock</title>
<meta name="description" content="How much faster Egyptian food prices rose than headline inflation between January 2022 and September 2024, using World Bank monthly CPI data.">
<style>
  :root {{ --ink: {INK}; --grey: {GREY}; --line: {GRID}; --food: {FOOD}; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: #fbfbfa; color: var(--ink);
    font-family: {FONT}; line-height: 1.55; -webkit-font-smoothing: antialiased;
  }}
  .wrap {{ max-width: 1080px; margin: 0 auto; padding: 48px 24px 72px; }}
  header {{ border-bottom: 3px solid var(--ink); padding-bottom: 22px; margin-bottom: 32px; }}
  .eyebrow {{
    text-transform: uppercase; letter-spacing: .12em; font-size: 12px;
    color: var(--grey); font-weight: 600; margin-bottom: 10px;
  }}
  h1 {{ font-size: 38px; line-height: 1.15; margin: 0 0 12px; letter-spacing: -0.02em; }}
  .standfirst {{ font-size: 18px; color: #3d4f5d; max-width: 780px; margin: 0; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin: 32px 0 8px; }}
  .kpi {{ background: white; border: 1px solid var(--line); border-radius: 10px; padding: 16px 18px; }}
  .kpi-label {{ font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: var(--grey); font-weight: 600; }}
  .kpi-value {{ font-size: 30px; font-weight: 700; margin: 6px 0 2px; letter-spacing: -0.02em; }}
  .kpi-note {{ font-size: 12.5px; color: #6b7a86; }}
  section {{ background: white; border: 1px solid var(--line); border-radius: 12px; padding: 22px 22px 10px; margin: 22px 0; }}
  h2 {{ font-size: 21px; margin: 0 0 4px; letter-spacing: -0.01em; }}
  .sub {{ color: #5b6b78; font-size: 14px; margin: 0 0 6px; max-width: 820px; }}
  .reading {{ font-size: 14.5px; color: #33454f; background: #f7f5f1; border-left: 3px solid var(--food); padding: 12px 16px; margin: 10px 0 4px; border-radius: 0 8px 8px 0; }}
  footer {{ margin-top: 36px; font-size: 13px; color: #5b6b78; border-top: 1px solid var(--line); padding-top: 18px; }}
  a {{ color: {HEADLINE}; }}
  code {{ background: #f1f3f4; padding: 1px 5px; border-radius: 4px; font-size: 12.5px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="eyebrow">Egypt · Consumer prices · 2010–2024</div>
    <h1>Egyptian food prices rose more than twice as fast as headline inflation</h1>
    <p class="standfirst">
      Between January 2022 and September 2024, the food price index rose
      {price['cumulative_change_pct']['food']:.0f}% while the all-items index rose
      {price['cumulative_change_pct']['headline']:.0f}%. Food inflation was higher than
      headline inflation in all {lead['months_compared']} months of that window, and the
      gap between them widened to {lead['widest_gap_pp']:.1f} points in
      {lead['widest_gap_month']}.
    </p>
  </header>

  <div class="kpis">{cards}</div>

  <section>
    <h2>Food inflation broke away from everything else</h2>
    <p class="sub">Year-on-year change in the consumer price index, 2010 to 2024. Hover for any month.</p>
    {divs[0]}
    <p class="reading">
      Food inflation peaked at {peaks['food']['peak_yoy_pct']:.1f}% in {peaks['food']['peak_month']},
      almost double the headline peak of {peaks['headline']['peak_yoy_pct']:.1f}% in the same month.
      Before 2022, food ran above the headline rate in
      {lead['pre_2022_months_food_above_headline_pct']:.0f}% of months; inside the window it ran
      above it in every month.
    </p>
  </section>

  <section>
    <h2>What that did to the price level</h2>
    <p class="sub">Each index rebased to January 2022 = 100, so the lines show how far a basket of each kind got.</p>
    {divs[1]}
    <p class="reading">
      A food basket that cost EGP 1,000 in January 2022 cost about
      EGP {price['egp_1000_basket_value_in_2024_09']['food']:,} in September 2024.
      The same EGP 1,000 spent across the whole basket would have needed
      EGP {price['egp_1000_basket_value_in_2024_09']['headline']:,}.
    </p>
  </section>

  <section>
    <h2>Egypt had the widest food-versus-headline gap in the region</h2>
    <p class="sub">Cumulative change in the food and headline CPI, January 2022 to September 2024, for twelve MENA economies and Turkey.</p>
    {divs[2]}
    <p class="reading">
      Turkey's prices rose further in total, but Egypt's food prices outran its own headline index
      by more than any other country here: {price['food_minus_headline_pp']:.1f} points, against
      25.7 for Turkey and 13.2 for Tunisia. In Jordan, Qatar and Saudi Arabia food rose no faster
      than the headline basket.
    </p>
  </section>

  <section>
    <h2>The calendar matters as much as the crisis</h2>
    <p class="sub">Average month-on-month change in the headline CPI by calendar month, before and during the shock.</p>
    {divs[3]}
    <p class="reading">
      February has always been the expensive month, and January the second most expensive.
      November and December were the only months that were close to flat before 2022, and in the
      shock years even they rose by about 1.8% a month.
    </p>
  </section>

  <section>
    <h2>Every month, one cell</h2>
    <p class="sub">Month-on-month change in the headline CPI, 2010 to 2024. Darker cells are faster price rises.</p>
    {divs[4]}
    <p class="reading">
      The two darkest cells are February 2023 (+6.5%) and February 2024 (+11.3%), the fastest
      single months in the fifteen-year record.
    </p>
  </section>

  <footer>
    <p>
      <strong>Source.</strong> World Bank, <em>A Global Database of Inflation</em> (Ha, Kose and Ohnsorge),
      monthly headline, food and core consumer price index for Egypt and comparators.
      File retrieved 27 December 2026 from
      <a href="https://www.worldbank.org/en/research/brief/inflation-database">worldbank.org</a>.
      Egypt's headline and food series in this file end in September 2024; core ends in January 2025.
    </p>
    <p>
      <strong>Method and caveats.</strong> All figures are computed from index levels in the source file,
      not from pre-computed inflation rates. Index base years differ by country, which does not affect
      growth rates or ratios. The dataset carries no expenditure weights, so this page does not claim
      how much of headline inflation food "caused"; it measures how much faster food prices moved.
      See <code>README.md</code> and <code>outputs/cleaning_log.json</code> in the repository for the
      full method and the data-quality flags.
    </p>
  </footer>
</div>
</body>
</html>
"""


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    series = pd.read_csv(OUTPUTS / "egypt_series.csv", parse_dates=["date"])
    peers = pd.read_csv(OUTPUTS / "peer_summary.csv")
    findings = json.loads((OUTPUTS / "findings.json").read_text())

    figures = [
        fig_yoy(series, findings),
        fig_level(series),
        fig_regional(peers),
        fig_seasonality(findings),
        fig_heatmap(series),
    ]
    html = build_html(figures, findings)
    out = DOCS / "index.html"
    out.write_text(html)
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1_000_000:.1f} MB)")


if __name__ == "__main__":
    main()
