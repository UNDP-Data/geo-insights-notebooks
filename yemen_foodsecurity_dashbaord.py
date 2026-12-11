import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import base64
    import os
    from pathlib import Path

    import geopandas as gpd
    import marimo as mo
    import numpy as np
    import pandas as pd
    import plotly.graph_objects as go
    import pyogrio

    return Path, base64, go, gpd, mo, np, os, pd, pyogrio


@app.cell
def _(Path, mo, os):
    # ---- Configuration: paths can also be set with environment variables ----
    _base = mo.notebook_dir() or Path.cwd()
    _candidates = [os.environ.get("PRIO_GPKG"),
                   _base.parent / "shared" / "yemen_priority_index.gpkg",
                   Path("/app/shared/yemen_priority_index.gpkg"),
                   _base / "yemen_priority_index.gpkg"]
    GPKG = next((Path(p) for p in _candidates if p and Path(p).exists()), Path("/app/shared/yemen_priority_index.gpkg"))
    LOGO = Path(os.environ.get("PRIO_LOGO", str(_base.parent / "shared" / "undp_logo.png")))   # optional
    SUMMARY_URL = os.environ.get("PRIO_SUMMARY_URL", "")                # optional links on the method tab
    REPORT_URL = os.environ.get("PRIO_REPORT_URL", "")

    BLUE, DARK, GREY, LINE, BG = "#1568B2", "#1B1B1B", "#5A5A5A", "#DDE3EA", "#F3F5F8"

    # Priority tiers: labels shown to users (the GeoPackage keeps the analysis labels)
    T_VH, T_H, T_M, T_O = "Very high priority", "High priority", "Medium priority", "Other governorates"
    TIER_LABEL = {"Robust priority": T_VH, "Borderline": T_H, "Middle group": T_M, "Lower relative priority": T_O}
    TIERS = [T_VH, T_H, T_M, T_O]
    TIER_COLOR = {T_VH: "#1F5FBF", T_H: "#8FB8EC", T_M: "#CFCFCF", T_O: "#F0F0F0"}
    TIER_TEXT = {T_VH: "#FFFFFF", T_H: DARK, T_M: DARK, T_O: DARK}

    DIMS = [("pts_food", "Food insecurity", "#1F6FD1", 100 / 3),
            ("pts_conflict", "Conflict", "#E0832B", 100 / 3),
            ("pts_hosting", "IDPs hosted", "#7A5CC2", 100 / 6),
            ("pts_newdisp", "New and projected displacement", "#1F9E89", 100 / 6)]
    EO_RED = "#C0392B"
    FONT = "'Proxima Nova', Inter, 'Segoe UI', Arial, sans-serif"
    return (
        BG,
        BLUE,
        DARK,
        DIMS,
        EO_RED,
        FONT,
        GPKG,
        GREY,
        LINE,
        LOGO,
        REPORT_URL,
        SUMMARY_URL,
        TIERS,
        TIER_COLOR,
        TIER_LABEL,
        TIER_TEXT,
        T_H,
        T_M,
        T_O,
        T_VH,
    )


@app.cell
def _(GPKG, TIERS, TIER_LABEL, T_H, T_M, T_VH, gpd, mo, pyogrio):
    mo.stop(not GPKG.exists(), mo.callout(mo.md(
        f"**GeoPackage not found:** `{GPKG}`. Set `PRIO_GPKG` or put the file in /app/shared."), kind="danger"))
    SIMPLIFY_DEG = 0.01        # ~1 km: plenty for a national map; raise to 0.02 if the page is slow

    def _light(gdf):
        # fewer points + fewer decimals = a much smaller page; results are unaffected
        import shapely
        g = gdf.copy()
        g["geometry"] = g.geometry.simplify(SIMPLIFY_DEG, preserve_topology=True)
        g["geometry"] = shapely.set_precision(g.geometry.values, 0.0001)
        return g

    def _action(r):
        # user-facing guidance per tier (replaces the analysis wording stored in the GeoPackage)
        if r["tier"] == T_VH:
            return ("Very high priority: plan explosive ordnance clearance and risk education alongside programming"
                    if r.get("eo_flag") == "High" else "Very high priority: clearest entry point for programming")
        if r["tier"] == T_H:
            return "High priority: inclusion depends on the weight given to conflict relative to long-term IDP hosting"
        if r["tier"] == T_M:
            return "Medium priority: comparable needs; selection to be guided by access and operational criteria"
        return "Needs remain: continue monitoring and coordination with partners"

    gov = _light(gpd.read_file(GPKG, layer="governorate_priority").to_crs("EPSG:4326"))
    gov["tier"] = gov["tier"].map(TIER_LABEL).fillna(gov["tier"])
    gov["tier_rank"] = gov["tier"].map({t: i for i, t in enumerate(TIERS)})
    gov["action"] = gov.apply(_action, axis=1)
    gov = gov.sort_values(["tier_rank", "prio_index"], ascending=[True, False]).reset_index(drop=True)

    pts = gpd.read_file(GPKG, layer="governorate_points").to_crs("EPSG:4326")
    _layers = [l[0] for l in pyogrio.list_layers(GPKG)]
    dfa_lines = _light(gpd.read_file(GPKG, layer="dfa_outline").to_crs("EPSG:4326")) if "dfa_outline" in _layers else None
    rank_dist = pyogrio.read_dataframe(GPKG, layer="rank_distribution", read_geometry=False)
    factors = pyogrio.read_dataframe(GPKG, layer="factor_importance", read_geometry=False)
    meta = pyogrio.read_dataframe(GPKG, layer="indicator_metadata", read_geometry=False)
    data_as_of = str(gov["data_as_of"].iloc[0]) if "data_as_of" in gov else ""
    return data_as_of, dfa_lines, factors, gov, meta, pts, rank_dist


@app.cell
def _(BLUE, DARK, FONT, GREY, LINE, LOGO, Path, base64, data_as_of, mo):
    # ---- Header and footer (shared by all tabs) ----
    _here = mo.notebook_dir() or Path.cwd()
    _cands = [LOGO, Path("/app/shared/undp_logo.png"), _here.parent / "shared" / "undp_logo.png", _here / "undp_logo.png"]
    _logo_file = next((p for p in _cands if p and Path(p).exists()), None)
    _title = mo.Html(f"""
    <div style="font-family:{FONT};color:{DARK};padding:4px 0 6px 0;">
      <div style="font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:{BLUE};font-weight:700;">
        Preliminary · {data_as_of}</div>
      <div style="font-size:24px;font-weight:700;margin-top:2px;">
        Yemen: priority governorates for food security programming</div>
    </div>""")
    if _logo_file is not None:            # embedded, so it shows behind proxies and in HTML exports
        _b64 = base64.b64encode(Path(_logo_file).read_bytes()).decode()
        _logo = mo.Html(f'<img src="data:image/png;base64,{_b64}" alt="UNDP" style="height:84px;width:auto;display:block;">')
    else:
        _logo = mo.md(f"<span style='font-size:11px;color:{GREY};'>Logo not found: add undp_logo.png to /app/shared</span>")
    header = mo.hstack([_title, _logo], justify="space-between", align="start")
    footer = mo.Html(f"""<div style="font-family:{FONT};font-size:11px;color:{GREY};line-height:1.4;
        border-top:1px solid {LINE};padding-top:8px;margin-top:8px;">
        Food insecurity needs exist in every governorate; tiers indicate relative priority for this programme only.
        The boundaries and names shown and the designations used on this map do not imply official endorsement or
        acceptance by the United Nations. DFA status is provisional and reflects operational scope only.
        Sources: FEWS NET, ACLED, CSO/UN Population Taskforce, UNDP RAPIDA, Metis/Fenix, OCHA.</div>""")
    return footer, header


@app.cell
def _(DARK, FONT, LINE, TIER_COLOR, TIER_TEXT):
    # ---- small HTML helpers ----
    def card(body, pad="14px 16px"):
        return (f'<div style="font-family:{FONT};color:{DARK};background:#FFFFFF;border:1px solid {LINE};'
                f'border-radius:6px;padding:{pad};height:100%;box-sizing:border-box;">{body}</div>')

    def badge(tier):
        return (f'<span style="display:inline-block;padding:3px 8px;border-radius:3px;font-size:12px;font-weight:700;'
                f'background:{TIER_COLOR.get(tier, "#FFF")};color:{TIER_TEXT.get(tier, DARK)};border:1px solid #9AA4B2;">{tier}</span>')

    def names(series):
        lst = list(series)
        return ", ".join(lst) if lst else "none"

    return badge, card, names


@app.cell
def _(BLUE, EO_RED, FONT, GREY, T_H, T_VH, card, gov, mo, names):
    # ---- Key findings: the first thing users read ----
    _vh = gov[gov["tier"] == T_VH]
    _h = gov[gov["tier"] == T_H]
    _start = _vh[_vh["eo_flag"] != "High"]
    _clear = _vh[_vh["eo_flag"] == "High"]
    _f = lambda num, title, body: card(
        f'<div style="display:flex;gap:12px;align-items:flex-start;">'
        f'<div style="font-size:28px;font-weight:700;color:{BLUE};line-height:1;">{num}</div>'
        f'<div><div style="font-size:15px;font-weight:700;margin-bottom:4px;">{title}</div>'
        f'<div style="font-size:13px;line-height:1.45;">{body}</div></div></div>')
    key_findings = mo.hstack([
        mo.Html(_f("1", "Very high priority",
                   f"<b>{names(_vh['gov_name'])}</b>: in the top five in at least 80% of 5,000 alternative calculations.")),
        mo.Html(_f("2", "Where to start", " ".join(filter(None, [
                   f"<b>{names(_start['gov_name'])}</b>: clearest entry points, with no high explosive ordnance hazard recorded."
                   if len(_start) else "",
                   f"<b>{names(_clear['gov_name'])}</b>: <span style='color:{EO_RED};'>&#9650;</span> explosive ordnance "
                   f"clearance and risk education should come first." if len(_clear) else ""])))),
        mo.Html(_f("3", "Decision pending",
                   f"<b>{names(_h['gov_name'])}</b> (high priority): their inclusion depends on the weight given to "
                   f"conflict relative to long-term IDP hosting.")),
    ], widths=[1, 1, 1], gap=1, align="stretch")
    how_to = mo.Html(f'<div style="font-family:{FONT};font-size:13px;color:{GREY};margin:2px 0 0 2px;">'
                     f'Tick a governorate in the list to see what drives its score and how stable its position is.</div>')
    return how_to, key_findings


@app.cell
def _(TIER_COLOR, TIER_TEXT, gov, mo, pd):
    # ---- Priority governorates list (selection drives the details) ----
    _t = pd.DataFrame({"Priority": gov["tier"], "Governorate": gov["gov_name"], "DFA status": gov["dfa"]})

    def _style(row_id, column, value):
        if column == "Priority":
            return {"backgroundColor": TIER_COLOR.get(value, "#FFFFFF"), "color": TIER_TEXT.get(value, "#1B1B1B"),
                    "fontWeight": "600"}
        return {}

    gov_table = mo.ui.table(_t, selection="single", pagination=False, show_column_summaries=False,
                            show_data_types=False, show_download=False, show_search=False, style_cell=_style,
                            max_height=470, label="**Priority governorates** — tick one to explore")
    return (gov_table,)


@app.cell
def _(gov_table):
    _sel = gov_table.value
    selected_name = _sel["Governorate"].iloc[0] if _sel is not None and len(_sel) else None
    return (selected_name,)


@app.cell
def _(
    BLUE,
    EO_RED,
    FONT,
    TIERS,
    TIER_COLOR,
    dfa_lines,
    go,
    gov,
    np,
    pts,
    selected_name,
):
    # ---- Map: drawn as plain x/y shapes (lon/lat), so it works offline without a basemap ----
    def _rings(geom):
        out = []
        for part in getattr(geom, "geoms", [geom]):
            if part.geom_type == "Polygon":
                out.append(part.exterior.coords.xy)
            elif part.geom_type in ("LineString", "LinearRing"):
                out.append(part.coords.xy)
        return out

    fig_map = go.Figure()
    for _, _row in gov.iterrows():
        for _xs, _ys in _rings(_row.geometry):
            fig_map.add_trace(go.Scatter(
                x=list(_xs), y=list(_ys), mode="lines", fill="toself", fillcolor=TIER_COLOR.get(_row["tier"], "#FFF"),
                line=dict(color="white", width=0.8), hoveron="fills", showlegend=False, hoverinfo="text",
                text=f"<b>{_row['gov_name']}</b><br>{_row['tier']}"))
    if dfa_lines is not None:
        for _, _row in dfa_lines.iterrows():
            _lon, _lat = [], []
            for _xs, _ys in _rings(_row.geometry):
                if len(_xs) < 30:                     # skip tiny islands
                    continue
                _lon += list(_xs) + [None]
                _lat += list(_ys) + [None]
            fig_map.add_trace(go.Scatter(x=_lon, y=_lat, mode="lines", hoverinfo="skip", name=_row["dfa"],
                                         line=dict(color="#1B1B1B", width=1.4, dash="solid" if _row["dfa"] == "DFA" else "dash")))
    if selected_name:
        for _g in gov.loc[gov["gov_name"] == selected_name, "geometry"]:
            for _xs, _ys in _rings(_g):
                fig_map.add_trace(go.Scatter(x=list(_xs), y=list(_ys), mode="lines", line=dict(color=BLUE, width=4),
                                             hoverinfo="skip", showlegend=False))
    _p = pts[pts["gov_pcode"] != "YE32"]
    _hi = _p[_p["eo_flag"] == "High"]
    fig_map.add_trace(go.Scatter(x=_hi.geometry.x, y=_hi.geometry.y - 0.12, mode="markers", hoverinfo="skip",
                                 marker=dict(symbol="triangle-up", size=10, color=EO_RED, line=dict(color="white", width=1)),
                                 name="High explosive ordnance hazard"))
    fig_map.add_trace(go.Scatter(x=_p.geometry.x, y=_p.geometry.y + 0.1, mode="text", text=_p["gov_name"], hoverinfo="skip",
                                 textfont=dict(size=10, color="#1B1B1B", family=FONT), showlegend=False))
    for _t in TIERS:
        fig_map.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=_t,
                                     marker=dict(symbol="square", size=12, color=TIER_COLOR[_t], line=dict(color="#9AA4B2", width=1))))
    _main = gov[gov["gov_pcode"] != "YE32"]                       # Socotra kept off the frame
    _b = _main.total_bounds
    _ = fig_map.update_xaxes(visible=False, range=[_b[0] - 0.3, _b[2] + 0.3])
    _ = fig_map.update_yaxes(visible=False, range=[_b[1] - 0.3, _b[3] + 0.3],
                             scaleanchor="x", scaleratio=1 / np.cos(np.radians((_b[1] + _b[3]) / 2)))
    _ = fig_map.update_layout(height=520, margin=dict(l=0, r=0, t=0, b=0), font=dict(family=FONT),
                              legend=dict(orientation="h", y=-0.02, x=0, font=dict(size=11)),
                              paper_bgcolor="white", plot_bgcolor="white", dragmode=False)
    return (fig_map,)


@app.cell
def _(
    BLUE,
    DARK,
    DIMS,
    EO_RED,
    FONT,
    GREY,
    badge,
    card,
    go,
    gov,
    mo,
    rank_dist,
    selected_name,
):
    # ---- Details: shown only after a governorate is selected ----
    if not selected_name:
        details = mo.Html(card(f'<div style="font-size:14px;color:{GREY};">Select a governorate in the list above '
                               f'to see what drives its score, how stable its position is and the suggested approach.</div>'))
    else:
        _r = gov[gov["gov_name"] == selected_name].iloc[0]
        _eo = str(_r.get("eo_flag", "n/a"))
        _eo_html = (f'<span style="color:{EO_RED};font-weight:700;">&#9650; high</span>' if _eo == "High"
                    else f'<span style="color:{GREY};">{_eo.lower()}</span>')
        _summary = mo.Html(card(f"""
          <div style="font-size:22px;font-weight:700;">{_r['gov_name']}</div>
          <div style="font-size:12px;color:{GREY};margin-bottom:8px;">{_r['dfa']}</div>
          {badge(_r['tier'])}
          <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:12px 0;">
            <div><div style="font-size:22px;font-weight:700;">{_r['prio_index']:.0f}<span style="font-size:12px;color:{GREY};"> /100</span></div>
                 <div style="font-size:11px;color:{GREY};">Priority index</div></div>
            <div><div style="font-size:22px;font-weight:700;">{_r['p_top5']:.0f}%</div>
                 <div style="font-size:11px;color:{GREY};">Calculations placing it in the top five</div></div>
          </div>
          <div style="font-size:13px;line-height:1.45;margin-bottom:10px;">Explosive ordnance hazard: {_eo_html}.</div>
          <div style="font-size:13px;font-weight:700;color:#0E4A82;background:#E8F0FA;padding:8px 10px;border-radius:4px;">
            {_r['action']}</div>"""))

        _d = sorted(DIMS, key=lambda d: _r[d[0]])
        _lab = [d[1].replace(" and projected", "") for d in _d]
        _fd = go.Figure()
        _fd.add_trace(go.Bar(y=_lab, x=[d[3] for d in _d], orientation="h", marker_color="#EEF1F5",
                             hoverinfo="skip", showlegend=False, width=0.6))
        _fd.add_trace(go.Bar(y=_lab, x=[_r[d[0]] for d in _d], orientation="h", marker_color=[d[2] for d in _d],
                             width=0.6, showlegend=False, text=[f"{_r[d[0]]:.0f}" for d in _d], textposition="outside",
                             hovertemplate="%{y}: %{x:.1f} points<extra></extra>"))
        _ = _fd.update_yaxes(automargin=True)
        _ = _fd.update_layout(barmode="overlay", height=260, margin=dict(l=10, r=10, t=56, b=10), plot_bgcolor="white",
                              title=dict(text="What drives the score<br><sup>Index points by dimension; grey = maximum possible</sup>",
                                         font=dict(size=14), x=0),
                              xaxis=dict(range=[0, 36], visible=False), font=dict(family=FONT, size=12, color=DARK))

        _rd = rank_dist[rank_dist["gov_name"] == selected_name].sort_values("rank")
        _fr = go.Figure()
        _fr.add_vrect(x0=0.5, x1=5.5, fillcolor="#EEF4FC", line_width=0, layer="below")
        _fr.add_trace(go.Bar(x=_rd["rank"], y=_rd["pct_runs"], marker_color=BLUE,
                             hovertemplate="Rank %{x}: %{y:.1f}% of calculations<extra></extra>"))
        _ = _fr.update_layout(height=260, margin=dict(l=10, r=10, t=56, b=36), plot_bgcolor="white",
                              title=dict(text=f"How stable is the position?<br><sup>Rank in 5,000 calculations "
                                              f"(typical {_r['rank_median']:.0f}, range {_r['rank_p5']:.0f}–{_r['rank_p95']:.0f}); "
                                              f"shaded = top five</sup>", font=dict(size=14), x=0),
                              xaxis=dict(range=[0.5, 22.5], dtick=1, title="Rank (1 = highest priority)"),
                              yaxis=dict(title="% of calculations", showgrid=False), font=dict(family=FONT, color=DARK))
        details = mo.hstack([_summary, _fd, _fr], widths=[1, 1.1, 1.3], gap=1, align="start")
    return (details,)


@app.cell
def _(details, fig_map, gov_table, how_to, key_findings, mo):
    page_priorities = mo.vstack([
        key_findings,
        how_to,
        mo.hstack([mo.vstack([fig_map]).style({"padding-right": "14px", "min-width": "0"}),
                   mo.vstack([gov_table]).style({"min-width": "0"})],
                  widths=[1.9, 1], gap=0, align="start"),
        details,
    ], gap=1)
    return (page_priorities,)


@app.cell
def _(FONT, TIERS, TIER_COLOR, T_O, go, gov, np):
    # ---- Need and access: scatter of priority index against explosive ordnance hazard ----
    _d = gov.dropna(subset=["prio_index", "eo_active"]).copy()
    _d["eo_plot"] = _d["eo_active"].clip(lower=0.02)
    eo_cut = (float(gov.loc[gov["eo_flag"] == "High", "eo_active"].min()) if (gov["eo_flag"] == "High").any()
              else float(_d["eo_active"].quantile(2 / 3)))
    _top = gov[gov["tier"].isin(TIERS[:2])]
    need_cut = float(_top["prio_index"].min()) - 1 if len(_top) else 50.0
    _sym = {"DFA": "circle", "Partly DFA": "square", "Not DFA": "triangle-up"}
    _col = lambda t: TIER_COLOR[t] if t != T_O else "#BDBDBD"
    fig_scatter = go.Figure()
    for _t in TIERS:
        for _s, _m in _sym.items():
            _x = _d[(_d["tier"] == _t) & (_d["dfa"] == _s)]
            if not len(_x):
                continue
            fig_scatter.add_trace(go.Scatter(
                x=_x["prio_index"], y=_x["eo_plot"], mode="markers+text", text=_x["gov_name"], textposition="middle right",
                textfont=dict(size=11, family=FONT), showlegend=False,
                marker=dict(symbol=_m, size=8 + np.sqrt(_x["pop_2026"]) / 110, color=_col(_t), line=dict(color="#333", width=0.8)),
                customdata=_x[["gov_name", "dfa", "tier", "eo_flag"]],
                hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{customdata[2]}<br>Index %{x:.0f} · EO score %{y:.2f} (%{customdata[3]})<extra></extra>"))
    for _t in TIERS:
        fig_scatter.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=_t,
                                         marker=dict(symbol="square", size=11, color=_col(_t), line=dict(color="#333", width=0.8))))
    for _s, _m in _sym.items():
        fig_scatter.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=_s,
                                         marker=dict(symbol=_m, size=10, color="#DDDDDD", line=dict(color="#333", width=0.8))))
    fig_scatter.add_hline(y=eo_cut, line=dict(color="#888", width=1, dash="dot"))
    fig_scatter.add_vline(x=need_cut, line=dict(color="#888", width=1, dash="dot"))
    _note = dict(font=dict(size=11, color="#5A5A5A", family=FONT), showarrow=False)
    fig_scatter.add_annotation(xref="paper", yref="paper", x=0.99, y=0.99, xanchor="right", yanchor="top",
                               text="<i>Priority, high EO hazard:<br>plan clearance and risk education</i>", align="right", **_note)
    fig_scatter.add_annotation(xref="paper", yref="paper", x=0.99, y=0.01, xanchor="right", yanchor="bottom",
                               text="<i>Priority, EO hazard not high:<br>fewer access constraints</i>", align="right", **_note)
    fig_scatter.add_annotation(xref="paper", yref="paper", x=0.01, y=0.99, xanchor="left", yanchor="top",
                               text="<i>Outside the two top tiers, high EO hazard</i>", align="left", **_note)
    _ = fig_scatter.update_layout(height=560, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white",
                                  font=dict(family=FONT, color="#1B1B1B"),
                                  xaxis=dict(title="Priority index (0–100)", range=[10, 98], showgrid=False, zeroline=False, linecolor="#999"),
                                  yaxis=dict(title="Explosive ordnance active score (log scale)", type="log", showgrid=False, linecolor="#999"),
                                  legend=dict(orientation="h", y=-0.15, font=dict(size=11)))
    return (fig_scatter,)


@app.cell
def _(GREY, TIER_COLOR, T_H, T_M, T_VH, card, gov, mo, names):
    _vh = gov[gov["tier"] == T_VH]
    _rest = gov[gov["tier"] != T_VH].sort_values("eo_risk", ascending=False)
    _cards = [
        ("Entry points", _vh[_vh["eo_flag"] != "High"], TIER_COLOR[T_VH],
         "Very high priority with fewer recorded constraints. Verify at district level where incidents are spread over a large area."),
        ("Clearance first", _vh[_vh["eo_flag"] == "High"], TIER_COLOR[T_VH],
         "Very high priority and high contamination: build clearance planning and risk education into any intervention."),
        ("Weighting decision", gov[gov["tier"] == T_H], TIER_COLOR[T_H],
         "High priority: inclusion depends on the weight given to conflict relative to long-term IDP hosting."),
        ("Exposure watch", _rest.head(1), "#9AA4B2",
         "Highest hazard combined with population density outside the very high priority tier. Risk management would be essential if selected."),
    ]
    situation_cards = mo.vstack([mo.Html(card(
        f'<div style="display:flex;align-items:center;gap:8px;"><span style="width:12px;height:12px;border-radius:2px;'
        f'background:{c};border:1px solid #9AA4B2;"></span><b style="font-size:15px;">{t}</b></div>'
        f'<div style="font-size:13px;font-weight:700;margin:6px 0 4px;">{names(g["gov_name"])}</div>'
        f'<div style="font-size:13px;line-height:1.45;color:#3D3D3D;">{txt}</div>')) for t, g, c, txt in _cards], gap=0.8)

    _rows = ""
    for _t in [T_VH, T_H, T_M]:
        _g = gov[gov["tier"] == _t]
        _rows += (f'<tr><th style="text-align:left;padding:6px 4px;border-bottom:1px solid #EEF1F5;">{_t}</th>'
                  f'<td style="padding:6px 4px;border-bottom:1px solid #EEF1F5;">{names(_g[_g["eo_flag"] != "High"]["gov_name"])}</td>'
                  f'<td style="padding:6px 4px;border-bottom:1px solid #EEF1F5;">{names(_g[_g["eo_flag"] == "High"]["gov_name"])}</td></tr>')
    matrix = mo.Html(card(f'<div style="font-size:14px;font-weight:700;margin-bottom:6px;">Priority tier by EO hazard</div>'
                          f'<table style="width:100%;border-collapse:collapse;font-size:12px;"><thead><tr style="color:{GREY};text-align:left;">'
                          f'<th></th><th style="padding:6px 4px;">EO hazard not high</th><th style="padding:6px 4px;">High EO hazard</th></tr></thead>'
                          f'<tbody>{_rows}</tbody></table>'))
    return matrix, situation_cards


@app.cell
def _(card, fig_scatter, matrix, mo, situation_cards):
    _intro = mo.Html(card(
        '<div style="font-size:20px;font-weight:700;margin-bottom:6px;">Where can programmes start quickly, and where must safety come first?</div>'
        '<div style="font-size:14px;line-height:1.5;max-width:820px;">Explosive ordnance is not part of the priority index. It is set '
        'against it here as an indicator of access and safety. Governorates further right have higher need; those above the dotted '
        'line have high recorded contamination. Hover over a point for details.</div>'))
    page_access = mo.hstack([
        mo.vstack([_intro, fig_scatter], gap=1).style({"padding-right": "14px", "min-width": "0"}),
        mo.vstack([situation_cards, matrix], gap=1).style({"padding-left": "14px"}),
    ], widths=[2.6, 1], gap=0, align="start")
    return (page_access,)


@app.cell
def _(FONT, TIER_COLOR, T_H, T_VH, go, gov, mo):
    # ---- How robust: rank ranges across all calculations ----
    rr_dfa_only = mo.ui.switch(value=True, label="DFA and partly DFA only")

    def rank_range_fig(only_dfa):
        d = gov[gov["dfa"] != "Not DFA"] if only_dfa else gov
        d = d.sort_values(["rank_median", "prio_index"], ascending=[False, True])
        col = d["tier"].map(lambda t: TIER_COLOR[t] if t in (T_VH, T_H) else "#A9B1BC")
        f = go.Figure()
        f.add_vrect(x0=0.5, x1=5.5, fillcolor="#EEF4FC", line_width=0, layer="below")
        f.add_trace(go.Scatter(
            x=d["rank_median"], y=d["gov_name"], mode="markers",
            marker=dict(size=12, color=col, line=dict(color="white", width=1.5)),
            error_x=dict(type="data", symmetric=False, array=d["rank_p95"] - d["rank_median"],
                         arrayminus=d["rank_median"] - d["rank_p5"], color="#9AA4B2", thickness=2, width=0),
            customdata=d[["rank_p5", "rank_p95", "p_top5", "tier"]],
            hovertemplate="<b>%{y}</b> (%{customdata[3]})<br>Typical rank %{x:.0f} (range %{customdata[0]:.0f}–%{customdata[1]:.0f})"
                          "<br>Top five in %{customdata[2]:.0f}% of calculations<extra></extra>", showlegend=False))
        f.add_trace(go.Scatter(x=[23.3] * len(d), y=d["gov_name"], mode="text", text=[f"{p:.0f}%" for p in d["p_top5"]],
                               textfont=dict(size=12, family=FONT), hoverinfo="skip", showlegend=False))
        f.add_annotation(x=3, y=1.02, yref="paper", text="Top five", showarrow=False, font=dict(size=11, color="#5A5A5A"))
        f.add_annotation(x=23.3, y=1.02, yref="paper", text="In top five", showarrow=False, font=dict(size=11, color="#5A5A5A"))
        f.update_layout(height=28 * len(d) + 110, margin=dict(l=10, r=10, t=30, b=40), plot_bgcolor="white",
                        font=dict(family=FONT, color="#1B1B1B"),
                        xaxis=dict(range=[0.5, 24.5], tickvals=[1, 5, 10, 15, 20, 22],
                                   title="Rank across 5,000 calculations (1 = highest priority)", showgrid=False, zeroline=False),
                        yaxis=dict(showgrid=False))
        return f

    return rank_range_fig, rr_dfa_only


@app.cell
def _(FONT, factors, go):
    _f = factors.sort_values("pct_rank_variance")
    _c = ["#1568B2" if str(x).lower().startswith("weight: conflict") or "hosted" in str(x).lower() else "#A9B1BC"
          for x in _f["factor"]]
    fig_factors = go.Figure(go.Bar(y=_f["factor"], x=_f["pct_rank_variance"], orientation="h", marker_color=_c,
                                   text=[f"{v:.0f}%" for v in _f["pct_rank_variance"]], textposition="outside",
                                   hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    _ = fig_factors.update_layout(height=30 * len(_f) + 70, margin=dict(l=10, r=30, t=36, b=10), plot_bgcolor="white",
                                  title=dict(text="What moves the ranking (share of rank variation)", font=dict(size=14), x=0),
                                  xaxis=dict(visible=False, range=[0, _f["pct_rank_variance"].max() * 1.25]),
                                  font=dict(family=FONT, color="#1B1B1B", size=12))
    return (fig_factors,)


@app.cell
def _(card, fig_factors, mo, rank_range_fig, rr_dfa_only):
    _head = mo.Html(card('<div style="font-size:18px;font-weight:700;">How stable are the tiers?</div>'
                         '<div style="font-size:13px;color:#5A5A5A;margin-top:4px;">Dot = typical rank across 5,000 calculations; '
                         'line = 5–95% range; shaded band = top five.</div>'))
    _note = mo.Html(card('<div style="font-size:13px;line-height:1.5;">Technical choices each move the ranking by 2% or less. '
                         'The open question is a policy one: how much weight current conflict should carry relative to long-term hosting of IDPs.</div>'))
    page_robust = mo.hstack([
        mo.vstack([_head, rr_dfa_only, rank_range_fig(rr_dfa_only.value)], gap=0.8).style({"padding-right": "14px", "min-width": "0"}),
        mo.vstack([fig_factors, _note], gap=1).style({"padding-left": "14px", "min-width": "0"}),
    ], widths=[1.8, 1.2], gap=0, align="start")
    return (page_robust,)


@app.cell
def _(REPORT_URL, SUMMARY_URL, T_H, T_M, T_O, T_VH, badge, card, meta, mo):
    # ---- Method and data ----
    _m = meta.copy()
    _keep = [c for c in ["label", "dimension", "source", "selected"] if c in _m.columns]
    _m = _m[_keep].rename(columns={"label": "Indicator", "dimension": "Dimension", "source": "Source", "selected": "Selected"})
    if "Selected" in _m:
        _m["Selected"] = _m["Selected"].astype(str).str.lower().map({"true": "Yes", "1": "Yes"}).fillna("")
    _tiers = (f"<table style='font-size:13px;line-height:1.4;border-collapse:collapse;margin-top:6px;'>"
              f"<tr><td style='padding:4px 8px 4px 0;'>{badge(T_VH)}</td><td>In the top five in at least 80% of calculations</td></tr>"
              f"<tr><td style='padding:4px 8px 4px 0;'>{badge(T_H)}</td><td>In the top five in 20–80% of calculations</td></tr>"
              f"<tr><td style='padding:4px 8px 4px 0;'>{badge(T_M)}</td><td>Typical rank of 13 or better</td></tr>"
              f"<tr><td style='padding:4px 8px 4px 0;'>{badge(T_O)}</td><td>All other governorates; needs remain and are monitored</td></tr></table>")
    _method = mo.Html(card(f"""
      <div style="font-size:18px;font-weight:700;margin-bottom:10px;">How the index is built</div>
      <ol style="margin:0;padding-left:20px;font-size:13px;line-height:1.5;list-style:decimal;">
        <li><b>Four dimensions:</b> food insecurity (1/3), conflict (1/3), IDPs hosted (1/6), new and projected displacement (1/6).</li>
        <li><b>Indicator selection</b> from twelve candidates using correlation and principal component analysis.</li>
        <li><b>Scoring:</b> each dimension rescaled 0–1; weighted index 0–100 (OECD/JRC approach).</li>
        <li><b>Robustness:</b> 5,000 recalculations with different weights, scaling, aggregation and indicator sets.</li>
        <li><b>Explosive ordnance</b> is assessed alongside the index, as an access and safety indicator.</li>
      </ol>
      <div style="font-size:14px;font-weight:700;margin:14px 0 2px;">Priority tiers</div>{_tiers}
      <div style="font-size:14px;font-weight:700;margin:14px 0 6px;">Limitations</div>
      <div style="font-size:13px;line-height:1.5;color:#3D3D3D;">Governorate averages mask district differences; the IDP stock
        predates the June 2026 escalation; governorate food security figures are modelled; DFA status is provisional.</div>"""))
    _links = [mo.md(f"[Two-page summary]({SUMMARY_URL})") if SUMMARY_URL else None,
              mo.md(f"[Technical report]({REPORT_URL})") if REPORT_URL else None]
    _sources = mo.Html(card('<div style="font-size:13px;line-height:1.5;"><b>Sources:</b> FEWS NET (area classification, Oct 2026 and '
                            'Feb–May 2027) · ACLED (Nov 2025 – Nov 2026) · CSO/UN Population Taskforce (end-2024) · UNDP RAPIDA forecast · '
                            'IOM DTM (sensitivity test) · Metis/Fenix explosive ordnance · WorldPop · OCHA COD-AB boundaries</div>'))
    page_method = mo.vstack([
        mo.hstack([_method.style({"padding-right": "14px"}),
                   mo.vstack([mo.md("**Indicators tested**"),
                              mo.ui.table(_m, selection=None, pagination=False, show_column_summaries=False, show_data_types=False,
                                          show_download=False, show_search=False, wrapped_columns=["Indicator", "Source"])
                              ]).style({"padding-left": "14px", "min-width": "0", "overflow": "hidden"})],
                  widths=[1, 1.6], gap=0, align="start"),
        _sources,
        mo.hstack([l for l in _links if l is not None], justify="start", gap=1),
    ], gap=1)
    return (page_method,)


@app.cell
def _(
    BG,
    footer,
    header,
    mo,
    page_access,
    page_method,
    page_priorities,
    page_robust,
):
    mo.vstack([
        header,
        mo.ui.tabs({"Priorities": page_priorities, "Need and access": page_access,
                    "How stable": page_robust, "Method and data": page_method}),
        footer,
    ], gap=0.5).style({"background": BG, "padding": "12px 20px", "border-radius": "6px"})


if __name__ == "__main__":
    app.run()
