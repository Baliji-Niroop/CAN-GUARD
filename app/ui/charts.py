"""Plotly chart builders. Rules (dataviz skill): <= 3 categorical series per chart in fixed order, one y-axis,
recessive grid, legend + direct labels, verdict colours only with text labels, one-hue sequential heatmap,
hover tooltips everywhere."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from canguard.physics.checks import CHECKS
from ui.content import CHECKS_INFO, SIGNALS_INFO, VERDICTS

SERIES = ["#003A5C", "#767777", "#B0B3B8"]  # steel blue lead series, rest neutral steps
TEXT, TEXT2, GRID = "#1A1C1C", "#454747", "#E8E8E8"
BG = "#FFFFFF"
MONO = "Spline Sans Mono, monospace"
BLUES = [[0.0, "#FFFFFF"], [0.3, "#D6E6F2"], [0.5, "#8FB8D6"], [0.7, "#2F7FB0"], [0.85, "#00527F"], [1.0, "#003A5C"]]


def _layout(fig: go.Figure, height: int, title: str = "", xtitle: str = "", ytitle: str = "") -> go.Figure:
    fig.update_layout(
        height=height, margin={"l": 8, "r": 48, "t": 36 if title else 8, "b": 8},
        title={"text": title, "font": {"size": 14, "color": TEXT}, "x": 0, "xanchor": "left"},
        plot_bgcolor=BG, paper_bgcolor=BG, font={"color": TEXT2, "size": 12, "family": MONO},
        hoverlabel={"bgcolor": "#FFFFFF", "font_color": TEXT, "bordercolor": "#D4D4D8"}, transition_duration=0,
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 1, "xanchor": "right"},
    )
    fig.update_xaxes(title=xtitle, gridcolor=GRID, zeroline=False, showline=True, linecolor="#D4D4D8")
    fig.update_yaxes(title=ytitle, gridcolor=GRID, zeroline=False)
    return fig


def signals(grid: pd.DataFrame, names: list[str], verdicts: list[dict], labels: dict | None,
            window: tuple[float, float] | None = None, selected: int | None = None) -> go.Figure:
    g = grid if window is None else grid[(grid["t"] >= window[0]) & (grid["t"] <= window[1])]
    step = max(1, len(g) // 4000)  # thin for speed; 100 Hz is far more than the eye needs
    g = g.iloc[::step]
    fig = go.Figure()
    unit = SIGNALS_INFO.get(names[0], ("", ""))[1] if names else ""
    for i, s in enumerate(names[:3]):
        lab = SIGNALS_INFO.get(s, (s, ""))[0]
        fig.add_trace(go.Scattergl(x=g["t"], y=g[s], name=lab, mode="lines", line={"width": 2, "color": SERIES[i]},
                                   hovertemplate=f"{lab}: %{{y:.2f}} {SIGNALS_INFO.get(s, ('', ''))[1]}"
                                                 "<br>t = %{x:.1f} s<extra></extra>"))
        if len(g):
            fig.add_annotation(x=g["t"].iloc[-1], y=g[s].iloc[-1], text=lab.split(" wheel")[0], showarrow=False,
                               xanchor="left", font={"size": 11, "color": TEXT2})
    x0, x1 = (g["t"].iloc[0], g["t"].iloc[-1]) if len(g) else (0, 1)
    for s in (labels or {}).get("scenarios", []):
        if s["end"] < x0 or s["start"] > x1:
            continue
        fig.add_vrect(x0=s["start"], x1=s["end"], fillcolor="#767777", opacity=0.10, line_width=0, layer="below",
                      annotation_text=f"actual: {s['family'].replace('_', ' ')}", annotation_position="top left",
                      annotation_font={"size": 11, "color": TEXT2})
    for k, v in enumerate(verdicts):
        if v["t_off"] < x0 or v["t_on"] > x1:
            continue
        meta = VERDICTS[v["verdict"]]
        fig.add_vrect(x0=v["t_on"], x1=max(v["t_off"], v["t_on"] + 0.3), fillcolor=meta["color"],
                      opacity=0.28 if k == selected else 0.14, line_width=2 if k == selected else 0,
                      line_color=meta["color"], layer="below")
    return _layout(fig, 320, "", "time [s]", unit)


def residual_heatmap(grid: pd.DataFrame, z: np.ndarray, window: tuple[float, float] | None = None) -> go.Figure:
    t = grid["t"].to_numpy()
    m = np.ones(len(t), dtype=bool) if window is None else (t >= window[0]) & (t <= window[1])
    step = max(1, int(m.sum() // 600))
    zz = np.abs(z[m][::step]).T
    names = [CHECKS_INFO[c][0] for c in CHECKS]
    fig = go.Figure(go.Heatmap(
        z=np.clip(zz, 0, 10), x=t[m][::step], y=names, colorscale=BLUES, zmin=0, zmax=10,
        colorbar={"title": {"text": "σ", "side": "top"}, "tickvals": [0, 3, 10], "ticktext": ["0", "3", "10+"], "outlinewidth": 0,
                  "thickness": 12},
        hovertemplate="%{y}<br>t = %{x:.1f} s<br>deviation %{z:.1f}σ<extra></extra>", xgap=0, ygap=2))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", tickfont={"family": "Instrument Sans"})
    return _layout(fig, 280, "", "time [s]", "")


def suspect_bars(ranking: list[tuple[str, float]], culprit: str | None) -> go.Figure:
    rk = ranking[:6][::-1]
    labels = [SIGNALS_INFO.get(s, (s, ""))[0] for s, _ in rk]
    vals = [float(x) for _, x in rk]
    colors = [SERIES[0] if s == culprit else "#C4C7CC" for s, _ in rk]
    fig = go.Figure(go.Bar(x=vals, y=labels, orientation="h", marker={"color": colors, "cornerradius": 3},
                           text=[f"{v:.2f}" for v in vals], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: fingerprint match %{x:.2f}<extra></extra>"))
    fig.update_xaxes(range=[0, 1.15], tickvals=[0, 0.5, 1])
    return _layout(fig, 250, "", "fingerprint match (0–1)", "")


def probability_bars(probs: dict) -> go.Figure:
    order = ["attack", "fault", "benign_disturbance", "normal"]
    labels = [VERDICTS[c]["label"] for c in order][::-1]
    vals = [float(probs.get(c, 0)) for c in order][::-1]
    colors = [VERDICTS[c]["color"] for c in order][::-1]
    fig = go.Figure(go.Bar(x=vals, y=labels, orientation="h", marker={"color": colors, "cornerradius": 3},
                           text=[f"{v:.0%}" for v in vals], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:.0%}<extra></extra>"))
    fig.update_xaxes(range=[0, 1.15], tickformat=".0%", tickvals=[0, 0.5, 1])
    return _layout(fig, 200, "", "probability", "")


def timeline(verdicts: list[dict], labels: dict | None, duration: float, selected: int | None = None) -> go.Figure:
    fig = go.Figure()
    rows = ["CAN-Guard said"] + (["Actually happened"] if labels is not None else [])
    for s in (labels or {}).get("scenarios", []):
        fig.add_trace(go.Bar(x=[max(s["end"] - s["start"], 0.4)], base=[s["start"]], y=["Actually happened"],
                             orientation="h", marker={"color": "#767777", "cornerradius": 3}, showlegend=False,
                             hovertemplate=f"{s['family'].replace('_', ' ')} ({s['class']})<br>"
                                           f"{s['start']:.1f}–{s['end']:.1f} s<extra></extra>"))
    seen = set()
    for k, v in enumerate(verdicts):
        meta = VERDICTS[v["verdict"]]
        fig.add_trace(go.Bar(
            x=[max(v["t_off"] - v["t_on"], 0.4)], base=[v["t_on"]], y=["CAN-Guard said"], orientation="h",
            name=meta["label"], legendgroup=v["verdict"], showlegend=v["verdict"] not in seen,
            marker={"color": meta["color"], "line": {"width": 2 if k == selected else 0, "color": TEXT},
                    "cornerradius": 3},
            hovertemplate=f"#{k + 1} {meta['label']} ({v['confidence']:.0%})<br>{v['t_on']:.1f}–{v['t_off']:.1f} s"
                          "<extra></extra>"))
        seen.add(v["verdict"])
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(range=[0, duration])
    fig.update_yaxes(categoryorder="array", categoryarray=rows[::-1])
    return _layout(fig, 150 if len(rows) == 2 else 110, "", "time [s]", "")


def metric_bars(df: pd.DataFrame, col: str, highlight: str | None, fmt: str = ".2f", xmax: float | None = None,
                label_map: dict | None = None) -> go.Figure:
    d = df[[col]].dropna().iloc[::-1]
    names = [(label_map or {}).get(i, i) for i in d.index]
    colors = [SERIES[0] if highlight is None or i == highlight else "#C4C7CC" for i in d.index]
    vals = d[col].astype(float).tolist()
    fig = go.Figure(go.Bar(x=vals, y=names, orientation="h", marker={"color": colors, "cornerradius": 3},
                           text=[format(v, fmt) for v in vals], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:" + fmt + "}<extra></extra>"))
    top = xmax if xmax is not None else max(vals + [1e-9]) * 1.25
    fig.update_xaxes(range=[0, top], tickformat=fmt if "%" in fmt else None)
    return _layout(fig, 60 + 34 * len(d), "", "", "")


def line_xy(x: list, ys: dict[str, list], xtitle: str, ytitle: str, height: int = 260) -> go.Figure:
    fig = go.Figure()
    for i, (name, y) in enumerate(list(ys.items())[:3]):
        fig.add_trace(go.Scatter(x=x, y=y, name=name, mode="lines+markers", line={"width": 2, "color": SERIES[i]},
                                 marker={"size": 8, "line": {"width": 2, "color": "#FFFFFF"}},
                                 hovertemplate=f"{name}: %{{y:.2f}}<br>{xtitle} %{{x}}<extra></extra>"))
    return _layout(fig, height, "", xtitle, ytitle)
