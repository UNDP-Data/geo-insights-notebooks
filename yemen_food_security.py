import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import os
    from pathlib import Path
    import time
    import geopandas as gpd
    import marimo as mo
    import numpy as np
    import pandas as pd
    import plotly.graph_objects as go
    import pyogrio
    import shutil, tempfile
    import json
    from anymap import MapLibreMap

    return Path, go, gpd, json, mo, np, os, pd, pyogrio, shutil, tempfile, time


@app.cell
def _(Path, mo, os):
    # ---- Configuration: paths can also be set with environment variables ----
    _base = mo.notebook_dir() or Path.cwd()
    _candidates = [os.environ.get("PRIO_GPKG"),
                   _base.parent / "shared" / "yemen_priority_index.gpkg",
                   Path("/app/shared/yemen_priority_index.gpkg"),
                   _base / "yemen_priority_index.gpkg"]
    GPKG1 = next((Path(p) for p in _candidates if p and Path(p).exists()), Path("/app/shared/yemen_priority_index.gpkg"))
    LOGO = Path(os.environ.get("PRIO_LOGO", str(_base.parent / "shared" / "undp_logo.png")))   # optional
    SUMMARY_URL = os.environ.get("PRIO_SUMMARY_URL", "")                # optional links on page 4
    REPORT_URL = os.environ.get("PRIO_REPORT_URL", "")

    BLUE, DARK, GREY, LINE, BG = "#1568B2", "#1B1B1B", "#5A5A5A", "#DDE3EA", "#F3F5F8"
    TIERS = ["Robust priority", "Borderline", "Middle group", "Lower relative priority"]
    TIER_COLOR = {"Robust priority": "#1F5FBF", "Borderline": "#8FB8EC",
                  "Middle group": "#CFCFCF", "Lower relative priority": "#F0F0F0"}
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
        GPKG1,
        GREY,
        LINE,
        LOGO,
        REPORT_URL,
        SUMMARY_URL,
        TIERS,
        TIER_COLOR,
    )


@app.cell
def _(GPKG1, Path, gpd, mo, pyogrio, shutil, tempfile, time):
    mo.stop(not GPKG1.exists(), mo.callout(mo.md(
        f"**GeoPackage not found:** `{GPKG1}`. Set `PRIO_GPKG` or put the file next to this notebook."), kind="danger"))
    SIMPLIFY_DEG = 0.01        # ~1 km: plenty for a national map; raise to 0.02 if the page is still slow
    t = time.perf_counter()

    def _light(gdf):
        # fewer points + fewer decimals = a much smaller page; analysis results are unaffected
        import shapely
        if (len(gdf) and gdf.geom_type.isin(["Polygon", "MultiPolygon"]).all() and hasattr(shapely, "coverage_simplify")):

                geoms = shapely.coverage_simplify(gdf.geometry.to_numpy(), SIMPLIFY_DEG)
                return gdf.set_geometry(geoms)
        return gdf.set_geometry(
                gdf.geometry.simplify(SIMPLIFY_DEG, preserve_topology=False),
                #crs=g.crs,
            )
    GPKG = Path(tempfile.gettempdir()) / GPKG1.name
    if not GPKG.exists() or GPKG.stat().st_size != GPKG1.stat().st_size:
        shutil.copyfile(GPKG1, GPKG)

    gov_raw = gpd.read_file(GPKG, layer="governorate_priority")
    print(f"read gov: {time.perf_counter() - t:.2f}s"); t = time.perf_counter()
    gov = _light(gov_raw)
    print(f"simplify gov: {time.perf_counter() - t:.2f}s"); t = time.perf_counter()
    pts = gpd.read_file(GPKG, layer="governorate_points")
    _layers = [l[0] for l in pyogrio.list_layers(GPKG)]
    dfa_lines = _light(gpd.read_file(GPKG, layer="dfa_outline")) if "dfa_outline" in _layers else None
    rank_dist = pyogrio.read_dataframe(GPKG, layer="rank_distribution", read_geometry=False)
    factors = pyogrio.read_dataframe(GPKG, layer="factor_importance", read_geometry=False)
    meta = pyogrio.read_dataframe(GPKG, layer="indicator_metadata", read_geometry=False)
    gov = gov.sort_values("prio_index", ascending=False).reset_index(drop=True)
    data_as_of = str(gov["data_as_of"].iloc[0]) if "data_as_of" in gov else ""
    return data_as_of, dfa_lines, factors, gov, meta, pts, rank_dist


@app.cell
def _(BLUE, DARK, FONT, GREY, LINE, LOGO, data_as_of, mo):
    # ---- Header (shared by all pages) ----
    _title = mo.Html(f"""
    <div style="font-family:{FONT};color:{DARK};padding:4px 0 6px 0;">
      <div style="font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:{BLUE};font-weight:700;">
        Preliminary · {data_as_of}</div>
      <div style="font-size:24px;font-weight:700;margin-top:2px;">
        Yemen: priority governorates for food security programming</div>
    </div>""")
    _logo = mo.image(src=str(LOGO), height=84) if LOGO.exists() else mo.md("")
    header = mo.hstack([_title, _logo], justify="space-between", align="start")
    footer = mo.Html(f"""<div style="font-family:{FONT};font-size:11px;color:{GREY};line-height:1.4;
        border-top:1px solid {LINE};padding-top:8px;margin-top:8px;">
        The boundaries and names shown and the designations used on this map do not imply official endorsement or
        acceptance by the United Nations. DFA status is provisional and reflects operational scope only.
        Sources: FEWS NET, ACLED, CSO/UN Population Taskforce, UNDP RAPIDA, Metis/Fenix, OCHA.</div>""")
    return footer, header


@app.cell
def _(BLUE, DARK, FONT, GREY, LINE):
    # ---- small HTML helpers for cards ----
    def card(body, pad="14px 16px"):
        return (f'<div style="font-family:{FONT};color:{DARK};background:#FFFFFF;border:1px solid {LINE};'
                f'border-radius:6px;padding:{pad};">{body}</div>')

    def tag(text):
        return (f'<span style="font-size:10px;letter-spacing:.06em;text-transform:uppercase;color:{BLUE};'
                f'background:#E8F0FA;padding:2px 6px;border-radius:3px;">{text}</span>')

    def names(series):
        lst = list(series)
        return ", ".join(lst) if lst else "none"

    grey_note = f"font-size:12px;color:{GREY};line-height:1.4;"
    return card, grey_note, names


@app.cell
def _(TIERS, gov, mo):
    f_dfa = mo.ui.dropdown(options=["All"] + sorted(gov["dfa"].dropna().unique().tolist()),
                           value="All", label="DFA status (provisional)")
    f_tier = mo.ui.multiselect(options=[t for t in TIERS if t in set(gov["tier"])], label="Priority tier")
    f_eo = mo.ui.switch(label="High explosive ordnance hazard only")
    return f_dfa, f_eo, f_tier


@app.cell
def _(f_dfa, f_eo, f_tier, gov):
    shown = gov.copy()
    if f_dfa.value != "All":
        shown = shown[shown["dfa"] == f_dfa.value]
    if f_tier.value:
        shown = shown[shown["tier"].isin(f_tier.value)]
    if f_eo.value:
        shown = shown[shown["eo_flag"] == "High"]
    return (shown,)


@app.cell
def _(mo, pd, shown):
    _cols = {"gov_name": "Governorate", "tier": "Tier", "prio_index": "Index",
             "p_top5": "Top 5 %", "eo_flag": "EO hazard"}
    _t = pd.DataFrame(shown[list(_cols)]).rename(columns=_cols)
    _t["Index"] = _t["Index"].round(0).astype("Int64")
    _t["Top 5 %"] = _t["Top 5 %"].round(0).astype("Int64")
    gov_table = mo.ui.table(_t, selection="single", page_size=8, show_column_summaries=False, show_data_types=False,
                            show_download=False, show_search=False,
                            label="Governorates, sorted by priority index (click a row)")
    return (gov_table,)


@app.cell
def _(gov, mo):
    gov_pick = mo.ui.dropdown(options=gov["gov_name"].tolist(), value=gov["gov_name"].iloc[0], label="Governorate")
    return (gov_pick,)


@app.cell
def _(gov_pick, gov_table):
    _sel = gov_table.value
    selected_name = _sel["Governorate"].iloc[0] if _sel is not None and len(_sel) else gov_pick.value
    return (selected_name,)


@app.cell
def _(BLUE, EO_RED, TIER_COLOR, dfa_lines, json, mo, pts, shown):
    #import json
    import anywidget
    import traitlets


    def _to_geojson(gdf, cols):
        sub = gdf[[c for c in cols if c in gdf.columns] + ["geometry"]].copy()
        if "prio_index" in sub.columns:
            sub["prio_index"] = sub["prio_index"].round(0).astype("Int64")
        return json.loads(sub.to_json())


    _p = pts[pts["gov_pcode"].isin(shown["gov_pcode"]) & (pts["gov_pcode"] != "YE32")]
    _main = shown[shown["gov_pcode"] != "YE32"]
    _b = _main.total_bounds if len(_main) else (shown.total_bounds if len(shown) else [42.5, 12.5, 54.0, 19.0])


    class _YemenMap(anywidget.AnyWidget):
        _esm = """
        import maplibregl from "https://esm.sh/maplibre-gl@4.7.1";

        export function render({ model, el }) {
          const cfg = model.get("cfg");

          const link = document.createElement("link");
          link.rel = "stylesheet";
          link.href = "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css";
          el.appendChild(link);

          el.style.width = "100%";
          el.style.height = "520px";

          const div = document.createElement("div");
          div.style.cssText = "position:relative;width:100%;height:520px;overflow:hidden;";
          el.appendChild(div);

          const tip = document.createElement("div");
          tip.style.cssText = [
            "position:absolute",
            "pointer-events:none",
            "display:none",
            "z-index:20",
            `background:${cfg.blue}`,
            "color:#FFFFFF",
            "padding:6px 10px",
            "border-radius:4px",
            "font-family:'Proxima Nova',Inter,'Segoe UI',Arial,sans-serif",
            "font-size:12px",
            "line-height:1.35",
            "box-shadow:0 2px 6px rgba(0,0,0,0.22)",
            "white-space:nowrap",
          ].join(";");
          div.appendChild(tip);

          let pinned = false;
          let clickCount = 0;

          function showTip(pt, p) {
            tip.innerHTML = `<b>${p.gov_name}</b><br>${p.tier}<br>Index ${p.prio_index}`;
            tip.style.display = "block";
            const x = pt.x + 14 + tip.offsetWidth > div.clientWidth ? pt.x - tip.offsetWidth - 10 : pt.x + 14;
            const y = pt.y + 14 + tip.offsetHeight > div.clientHeight ? pt.y - tip.offsetHeight - 10 : pt.y + 14;
            tip.style.left = `${Math.max(4, x)}px`;
            tip.style.top = `${Math.max(4, y)}px`;
          }

          const map = new maplibregl.Map({
            container: div,
            style: "https://unpkg.com/@undp-data/style@latest/dist/style.json",
            bounds: cfg.bounds,
            fitBoundsOptions: { padding: 20 },
          });

          map.addControl(new maplibregl.NavigationControl({ showCompass: true }), "top-right");
          map.addControl(new maplibregl.FullscreenControl(), "top-right");
          map.addControl(new maplibregl.ScaleControl({ maxWidth: 100, unit: "metric" }), "bottom-left");

          // Reset-extent button
          map.addControl({
            onAdd(m) {
              this._c = document.createElement("div");
              this._c.className = "maplibregl-ctrl maplibregl-ctrl-group";
              const btn = document.createElement("button");
              btn.type = "button";
              btn.title = "Reset view";
              btn.innerHTML = "&#8962;";
              btn.style.cssText = "font-size:16px;line-height:29px;font-weight:700;";
              btn.onclick = () => m.fitBounds(cfg.bounds, { padding: 20 });
              this._c.appendChild(btn);
              return this._c;
            },
            onRemove() { this._c.remove(); }
          }, "top-right");

          // Collapsible basemap & layer widget
          map.addControl({
            onAdd(m) {
              const wrap = document.createElement("div");
              wrap.className = "maplibregl-ctrl";
              wrap.style.cssText = [
                "background:#FFFFFF",
                "border:1px solid #DDE3EA",
                "border-radius:6px",
                "box-shadow:0 1px 4px rgba(0,0,0,0.12)",
                "font-family:'Proxima Nova',Inter,'Segoe UI',Arial,sans-serif",
                "font-size:12px",
                "color:#1B1B1B",
                "overflow:hidden",
              ].join(";");

              const hdr = document.createElement("button");
              hdr.type = "button";
              hdr.textContent = "Layers";
              hdr.style.cssText = [
                "display:block",
                "width:100%",
                "padding:5px 10px",
                "border:none",
                "background:#FFFFFF",
                "font-weight:700",
                "font-size:12px",
                "text-align:left",
                "cursor:pointer",
              ].join(";");

              const body = document.createElement("div");
              body.style.cssText = "display:none;padding:8px 10px;border-top:1px solid #EEF1F5;min-width:155px;";

              hdr.onclick = () => {
                body.style.display = body.style.display === "none" ? "block" : "none";
              };

              body.innerHTML = `
                <div style="font-weight:700;margin-bottom:4px;color:#5A5A5A;font-size:11px;">BASEMAP</div>
                <label style="display:flex;align-items:center;gap:6px;margin-bottom:3px;cursor:pointer;">
                  <input type="radio" name="bm-${Date.now()}" value="voyager" checked> Carto Voyager
                </label>
                <label style="display:flex;align-items:center;gap:6px;margin-bottom:8px;cursor:pointer;">
                  <input type="radio" name="bm-${Date.now()}" value="white"> Clean white
                </label>
                <div style="font-weight:700;margin-bottom:3px;color:#5A5A5A;font-size:11px;">FILL OPACITY</div>
                <input type="range" min="0.25" max="1" step="0.05" value="0.80" style="width:100%;margin-bottom:8px;">
                <div style="font-weight:700;margin-bottom:4px;color:#5A5A5A;font-size:11px;">OVERLAYS</div>
                ${cfg.dfa ? `<label style="display:flex;align-items:center;gap:6px;margin-bottom:3px;cursor:pointer;">
                  <input type="checkbox" data-layer="dfa" checked> DFA status
                </label>` : ""}
                ${cfg.pts ? `<label style="display:flex;align-items:center;gap:6px;cursor:pointer;">
                  <input type="checkbox" data-layer="eo" checked> EO hazard
                </label>` : ""}
              `;

              const radios = body.querySelectorAll("input[type=radio]");
              const slider = body.querySelector("input[type=range]");

              radios.forEach((r) => {
                r.onchange = () => {
                  const isWhite = r.value === "white";
                  if (m.getLayer("bg-white")) {
                    m.setLayoutProperty("bg-white", "visibility", isWhite ? "visible" : "none");
                  }
                  const op = isWhite ? 1.0 : 0.80;
                  slider.value = String(op);
                  if (m.getLayer("govs-fill")) m.setPaintProperty("govs-fill", "fill-opacity", op);
                };
              });

              slider.oninput = () => {
                if (m.getLayer("govs-fill")) {
                  m.setPaintProperty("govs-fill", "fill-opacity", parseFloat(slider.value));
                }
              };

              body.querySelectorAll("input[type=checkbox]").forEach((cb) => {
                cb.onchange = () => {
                  const vis = cb.checked ? "visible" : "none";
                  const targets = cb.dataset.layer === "dfa" ? ["dfa-solid", "dfa-dashed"] : ["eo-markers"];
                  targets.forEach((id) => {
                    if (m.getLayer(id)) m.setLayoutProperty(id, "visibility", vis);
                  });
                };
              });

              wrap.appendChild(hdr);
              wrap.appendChild(body);
              this._c = wrap;
              return wrap;
            },
            onRemove() { this._c.remove(); }
          }, "top-left");

          map.on("load", () => {
            const initialSel = model.get("selected") || cfg.default_selected || "";

            // Toggleable white mask sitting above Voyager tiles and below thematic layers
            map.addLayer({
              id: "bg-white",
              type: "background",
              layout: { visibility: "none" },
              paint: { "background-color": "#FFFFFF" },
            });

            map.addSource("govs", { type: "geojson", data: cfg.govs });
            map.addLayer({
              id: "govs-fill",
              type: "fill",
              source: "govs",
              paint: {
                "fill-color": [
                  "match", ["get", "tier"],
                  "Robust priority", cfg.colors["Robust priority"],
                  "Borderline", cfg.colors["Borderline"],
                  "Middle group", cfg.colors["Middle group"],
                  "Lower relative priority", cfg.colors["Lower relative priority"],
                  "#FFFFFF",
                ],
                "fill-opacity": 0.80,
              },
            });
            map.addLayer({
              id: "govs-border",
              type: "line",
              source: "govs",
              paint: { "line-color": "#FFFFFF", "line-width": 1.0 },
            });
            map.addLayer({
              id: "gov-selected",
              type: "line",
              source: "govs",
              filter: ["==", ["get", "gov_name"], initialSel],
              paint: { "line-color": cfg.blue, "line-width": 3.5 },
            });

            model.on("change:selected", () => {
              const s = model.get("selected") || "";
              map.setFilter("gov-selected", ["==", ["get", "gov_name"], s]);
            });

            if (cfg.dfa) {
              map.addSource("dfa", { type: "geojson", data: cfg.dfa });
              map.addLayer({
                id: "dfa-solid",
                type: "line",
                source: "dfa",
                filter: ["==", ["get", "dfa"], "DFA"],
                paint: { "line-color": "#1B1B1B", "line-width": 1.8 },
              });
              map.addLayer({
                id: "dfa-dashed",
                type: "line",
                source: "dfa",
                filter: ["==", ["get", "dfa"], "Partly DFA"],
                paint: { "line-color": "#1B1B1B", "line-width": 1.8, "line-dasharray": [3, 2] },
              });
            }

            if (cfg.pts) {
              map.addSource("pts", { type: "geojson", data: cfg.pts });
              map.addLayer({
                id: "eo-markers",
                type: "symbol",
                source: "pts",
                filter: ["==", ["get", "eo_flag"], "High"],
                layout: {
                  "text-field": "▲",
                  "text-font": ["Open Sans Regular", "Arial Unicode MS Regular"],
                  "text-size": 13,
                  "text-offset": [0, 0.75],
                  "text-allow-overlap": true,
                },
                paint: { "text-color": cfg.eo_red, "text-halo-color": "#FFFFFF", "text-halo-width": 1.8 },
              });
              map.addLayer({
                id: "gov-labels",
                type: "symbol",
                source: "pts",
                layout: {
                  "text-field": ["get", "gov_name"],
                  "text-font": ["Open Sans Regular", "Arial Unicode MS Regular"],
                  "text-size": 11,
                  "text-offset": [0, -0.55],
                },
                paint: { "text-color": "#1B1B1B", "text-halo-color": "#FFFFFF", "text-halo-width": 1.8 },
              });
            }

            map.on("mousemove", "govs-fill", (e) => {
              map.getCanvas().style.cursor = "pointer";
              if (!pinned) showTip(e.point, e.features[0].properties);
            });
            map.on("mouseleave", "govs-fill", () => {
              map.getCanvas().style.cursor = "";
              if (!pinned) tip.style.display = "none";
            });
            map.on("click", "govs-fill", (e) => {
              const p = e.features[0].properties;
              pinned = true;
              clickCount += 1;
              map.setFilter("gov-selected", ["==", ["get", "gov_name"], p.gov_name]);
              showTip(e.point, p);
              model.set("click_event", { name: p.gov_name, n: clickCount });
              model.save_changes();
            });
            map.on("click", (e) => {
              const hits = map.queryRenderedFeatures(e.point, { layers: ["govs-fill"] });
              if (!hits.length) {
                pinned = false;
                tip.style.display = "none";
              }
            });
          });

          return () => map.remove();
        }
        """
        cfg = traitlets.Dict().tag(sync=True)
        selected = traitlets.Unicode("").tag(sync=True)
        click_event = traitlets.Dict().tag(sync=True)


    fig_map = mo.ui.anywidget(
        _YemenMap(
            cfg={
                "govs": _to_geojson(shown, ["gov_name", "gov_pcode", "tier", "prio_index"]),
                "dfa": _to_geojson(dfa_lines, ["dfa"]) if dfa_lines is not None and len(dfa_lines) else None,
                "pts": _to_geojson(_p, ["gov_name", "eo_flag"]) if len(_p) else None,
                "default_selected": shown["gov_name"].iloc[0] if len(shown) else "",
                "bounds": [[float(_b[0]), float(_b[1])], [float(_b[2]), float(_b[3])]],
                "colors": TIER_COLOR,
                "blue": BLUE,
                "eo_red": EO_RED,
            }
        )
    )
    return (fig_map,)


@app.cell
def _(
    DARK,
    DIMS,
    EO_RED,
    FONT,
    GREY,
    TIER_COLOR,
    card,
    go,
    gov,
    selected_name,
):
    r = gov[gov["gov_name"] == selected_name].iloc[0]  # selected row
    _tier = r["tier"]
    _fg = "#FFFFFF" if _tier == "Robust priority" else DARK
    _eo = str(r.get("eo_flag", "n/a"))
    _eo_html = (f'<span style="color:{EO_RED};font-weight:700;">&#9650; high</span>' if _eo == "High"
                else f'<span style="color:{GREY};">{_eo.lower()}</span>')
    detail_card = card(f"""
      <div style="font-size:22px;font-weight:700;">{r['gov_name']}</div>
      <div style="font-size:12px;color:{GREY};">{r['dfa']}</div>
      <div style="display:inline-block;margin:8px 0 10px;padding:3px 8px;border-radius:3px;font-size:12px;
           font-weight:700;background:{TIER_COLOR[_tier]};color:{_fg};border:1px solid #9AA4B2;">{_tier}</div>
      <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-bottom:10px;">
        <div><div style="font-size:22px;font-weight:700;">{r['prio_index']:.0f}</div>
             <div style="font-size:11px;color:{GREY};">Priority index</div></div>
        <div><div style="font-size:22px;font-weight:700;">{r['rank_median']:.0f}</div>
             <div style="font-size:11px;color:{GREY};">Rank (range {r['rank_p5']:.0f}–{r['rank_p95']:.0f})</div></div>
        <div><div style="font-size:22px;font-weight:700;">{r['p_top5']:.0f}%</div>
             <div style="font-size:11px;color:{GREY};">Runs in top 5</div></div>
      </div>
      <div style="font-size:13px;line-height:1.45;margin-bottom:10px;">
        Largest contribution: {str(r['main_driver']).lower()} ({max(r[d[0]] for d in DIMS):.0f} points).<br>
        Explosive ordnance hazard: {_eo_html}.</div>
      <div style="font-size:13px;font-weight:700;color:#0E4A82;background:#E8F0FA;padding:8px 10px;border-radius:4px;">
        {r['action_note']}</div>""")

    _d = sorted(DIMS, key=lambda d: r[d[0]])
    fig_dims = go.Figure()
    fig_dims.add_trace(go.Bar(y=[d[1].replace(" and projected", "") for d in _d], x=[d[3] for d in _d], orientation="h", marker_color="#EEF1F5",
                              hoverinfo="skip", showlegend=False, width=0.6))
    fig_dims.add_trace(go.Bar(y=[d[1].replace(" and projected", "") for d in _d], x=[r[d[0]] for d in _d], orientation="h",
                              marker_color=[d[2] for d in _d], width=0.6, showlegend=False,
                              text=[f"{r[d[0]]:.0f}" for d in _d], textposition="outside",
                              hovertemplate="%{y}: %{x:.1f} points<extra></extra>"))
    _ = fig_dims.update_yaxes(automargin=True)
    _ = fig_dims.update_layout(barmode="overlay", height=210, margin=dict(l=10, r=10, t=30, b=0),
                           title=dict(text="Index points by dimension", font=dict(size=14), x=0),
                           xaxis=dict(range=[0, 36], showgrid=False, visible=False), plot_bgcolor="white",
                           font=dict(family=FONT, size=12, color=DARK))
    return detail_card, fig_dims


@app.cell
def _(
    BLUE,
    EO_RED,
    FONT,
    TIERS,
    TIER_COLOR,
    card,
    f_dfa,
    f_eo,
    f_tier,
    gov,
    grey_note,
    mo,
    names,
):
    _robust = gov[gov["tier"] == "Robust priority"]
    _entry = _robust[_robust["eo_flag"] != "High"]
    _clear = _robust[_robust["eo_flag"] == "High"]
    key_message = mo.Html(card(f"""
      <div style="font-size:17px;font-weight:700;margin-bottom:8px;">Where is food security programming most needed?</div>
      <p style="margin:0 0 8px;font-size:13px;line-height:1.45;"><b>{names(_robust['gov_name'])}</b> are robust priorities,
        in the top five in at least 80% of 5,000 calculations.</p>
      <p style="margin:0 0 8px;font-size:13px;line-height:1.45;"><b>{names(_entry['gov_name'])}</b> offer the clearest entry points;
        in <b>{names(_clear['gov_name'])}</b>, clearance and risk education come first.</p>
      <p style="margin:0;{grey_note}">Click a row in the table, or pick a governorate on the right, to see why it ranks where it does.</p>"""))
    _legend = "".join(f'<div style="display:flex;align-items:center;gap:8px;margin:3px 0;"><span style="width:14px;height:14px;'
                      f'background:{TIER_COLOR[t]};border:1px solid #9AA4B2;border-radius:2px;"></span>{t}</div>' for t in TIERS)
    legend = mo.Html(card(f"""<div style="font-family:{FONT};font-size:12px;">{_legend}
      <div style="display:flex;align-items:center;gap:8px;margin:3px 0;"><span style="width:22px;border-top:2px solid #1B1B1B;"></span>DFA</div>
      <div style="display:flex;align-items:center;gap:8px;margin:3px 0;"><span style="width:22px;border-top:2px dashed #1B1B1B;"></span>Partly DFA</div>
      <div style="display:flex;align-items:center;gap:8px;margin:3px 0;"><span style="color:{EO_RED};">&#9650;</span>High explosive ordnance hazard</div>
      <div style="display:flex;align-items:center;gap:8px;margin:3px 0;"><span style="width:22px;border-top:3px solid {BLUE};"></span>Selected governorate</div></div>"""))
    filters = mo.vstack([mo.md("**Filters**"), f_dfa, f_tier, f_eo], gap=0.6)
    return filters, key_message, legend


@app.cell
def _(
    detail_card,
    fig_dims,
    fig_map,
    filters,
    gov_pick,
    gov_table,
    key_message,
    legend,
    mo,
):
    page_priorities = mo.hstack([
        mo.vstack([key_message, filters, legend], gap=1).style({"padding-right": "14px"}),
        mo.vstack([fig_map, gov_table], gap=1).style({"padding": "0 7px", "min-width": "0", "overflow": "hidden"}),
        mo.vstack([gov_pick, mo.Html(detail_card), fig_dims], gap=1).style({"padding-left": "14px", "min-width": "0"}),
    ], widths=[1, 2.6, 1.4], gap=0, align="start")
    return (page_priorities,)


@app.cell
def _(FONT, TIERS, TIER_COLOR, go, gov, np):
    _d = gov.dropna(subset=["prio_index", "eo_active"]).copy()
    _d["eo_plot"] = _d["eo_active"].clip(lower=0.02)
    eo_cut = float(gov.loc[gov["eo_flag"] == "High", "eo_active"].min()) if (gov["eo_flag"] == "High").any() else float(_d["eo_active"].quantile(2 / 3))
    _top = gov[gov["tier"].isin(TIERS[:2])]
    need_cut = float(_top["prio_index"].min()) - 1 if len(_top) else 50.0
    _sym = {"DFA": "circle", "Partly DFA": "square", "Not DFA": "triangle-up"}
    fig_scatter = go.Figure()
    for _t in TIERS:
        for _s, _m in _sym.items():
            _x = _d[(_d["tier"] == _t) & (_d["dfa"] == _s)]
            if not len(_x):
                continue
            fig_scatter.add_trace(go.Scatter(
                x=_x["prio_index"], y=_x["eo_plot"], mode="markers+text", text=_x["gov_name"], textposition="middle right",
                textfont=dict(size=11, family=FONT), name=f"{_t} · {_s}", legendgroup=_t, showlegend=False,
                marker=dict(symbol=_m, size=8 + np.sqrt(_x["pop_2026"]) / 110, color=TIER_COLOR[_t] if _t != TIERS[3] else "#BDBDBD",
                            line=dict(color="#333", width=0.8)),
                customdata=_x[["gov_name", "dfa", "tier", "eo_flag"]],
                hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{customdata[2]}<br>Index %{x:.0f} · EO score %{y:.2f} (%{customdata[3]})<extra></extra>"))
    for _t in TIERS:
        fig_scatter.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=_t,
                                         marker=dict(symbol="square", size=11, color=TIER_COLOR[_t] if _t != TIERS[3] else "#BDBDBD",
                                                     line=dict(color="#333", width=0.8))))
    for _s, _m in _sym.items():
        fig_scatter.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=_s,
                                         marker=dict(symbol=_m, size=10, color="#DDDDDD", line=dict(color="#333", width=0.8))))
    fig_scatter.add_hline(y=eo_cut, line=dict(color="#888", width=1, dash="dot"))
    fig_scatter.add_vline(x=need_cut, line=dict(color="#888", width=1, dash="dot"))
    _note = dict(font=dict(size=11, color="#5A5A5A", family=FONT), showarrow=False)
    fig_scatter.add_annotation(xref="paper", yref="paper", x=0.99, y=0.99, xanchor="right", yanchor="top",
                               text="<i>Priority, high EO hazard:<br>plan clearance and risk education</i>", align="right", **_note)
    fig_scatter.add_annotation(xref="paper", yref="paper", x=0.99, y=0.01, xanchor="right", yanchor="bottom",
                               text="<i>Priority, lower EO hazard:<br>fewer access constraints</i>", align="right", **_note)
    fig_scatter.add_annotation(xref="paper", yref="paper", x=0.01, y=0.99, xanchor="left", yanchor="top",
                               text="<i>Lower priority, high EO hazard</i>", align="left", **_note)
    _ = fig_scatter.update_layout(height=560, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white",
                              font=dict(family=FONT, color="#1B1B1B"),
                              xaxis=dict(title="Priority index (0–100)", range=[10, 98], showgrid=False, zeroline=False,
                                         linecolor="#999"),
                              yaxis=dict(title="Explosive ordnance active score (log scale)", type="log", showgrid=False,
                                         linecolor="#999"),
                              legend=dict(orientation="h", y=-0.15, font=dict(size=11)))
    return (fig_scatter,)


@app.cell
def _(GREY, TIER_COLOR, card, gov, mo, names):
    _rob = gov[gov["tier"] == "Robust priority"]
    _bord = gov[gov["tier"] == "Borderline"]
    _rest = gov[~gov["tier"].isin(["Robust priority"])].sort_values("eo_risk", ascending=False)
    _expo = _rest.head(1)
    _cards = [
        ("Entry points", _rob[_rob["eo_flag"] != "High"], TIER_COLOR["Robust priority"],
         "Highest need with fewer recorded constraints. Verify at district level where incidents are spread over a large area."),
        ("Clearance first", _rob[_rob["eo_flag"] == "High"], TIER_COLOR["Robust priority"],
         "High need and high contamination: build clearance planning and risk education into any intervention."),
        ("Weighting decision", _bord, TIER_COLOR["Borderline"],
         "In or out of the top group depending on the weight of conflict relative to long-term IDP hosting."),
        ("Exposure watch", _expo, "#9AA4B2",
         "Highest hazard combined with population density outside the robust group. Risk management would be essential if selected."),
    ]
    situation_cards = mo.vstack([mo.Html(card(
        f'<div style="display:flex;align-items:center;gap:8px;"><span style="width:12px;height:12px;border-radius:2px;'
        f'background:{c};border:1px solid #9AA4B2;"></span><b style="font-size:15px;">{t}</b></div>'
        f'<div style="font-size:13px;font-weight:700;margin:6px 0 4px;">{names(g["gov_name"])}</div>'
        f'<div style="font-size:13px;line-height:1.45;color:#3D3D3D;">{txt}</div>')) for t, g, c, txt in _cards], gap=0.8)

    _rows = ""
    for _t, _lab in [("Robust priority", "Robust"), ("Borderline", "Borderline"), ("Middle group", "Middle")]:
        _g = gov[gov["tier"] == _t]
        _rows += (f'<tr><th style="text-align:left;padding:6px 4px;border-bottom:1px solid #EEF1F5;">{_lab}</th>'
                  f'<td style="padding:6px 4px;border-bottom:1px solid #EEF1F5;">{names(_g[_g["eo_flag"] != "High"]["gov_name"])}</td>'
                  f'<td style="padding:6px 4px;border-bottom:1px solid #EEF1F5;">{names(_g[_g["eo_flag"] == "High"]["gov_name"])}</td></tr>')
    matrix = mo.Html(card(f'<div style="font-size:14px;font-weight:700;margin-bottom:6px;">Priority by EO hazard</div>'
                          f'<table style="width:100%;border-collapse:collapse;font-size:12px;"><thead><tr style="color:{GREY};text-align:left;">'
                          f'<th></th><th style="padding:6px 4px;">Lower EO hazard</th><th style="padding:6px 4px;">High EO hazard</th></tr></thead>'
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
def _(FONT, TIER_COLOR, go, gov, mo):
    rr_dfa_only = mo.ui.switch(value=True, label="DFA and partly DFA only")
    rank_pick = mo.ui.dropdown(options=gov["gov_name"].tolist(), value=gov["gov_name"].iloc[0], label="Governorate")

    def rank_range_fig(only_dfa):
        d = gov[gov["dfa"] != "Not DFA"] if only_dfa else gov
        d = d.sort_values(["rank_median", "prio_index"], ascending=[False, True])
        col = d["tier"].map(lambda t: TIER_COLOR[t] if t in ("Robust priority", "Borderline") else "#A9B1BC")
        f = go.Figure()
        f.add_vrect(x0=0.5, x1=5.5, fillcolor="#EEF4FC", line_width=0, layer="below")
        f.add_trace(go.Scatter(
            x=d["rank_median"], y=d["gov_name"], mode="markers",
            marker=dict(size=12, color=col, line=dict(color="white", width=1.5)),
            error_x=dict(type="data", symmetric=False, array=d["rank_p95"] - d["rank_median"],
                         arrayminus=d["rank_median"] - d["rank_p5"], color="#9AA4B2", thickness=2, width=0),
            customdata=d[["rank_p5", "rank_p95", "p_top5"]],
            hovertemplate="<b>%{y}</b><br>Median rank %{x:.0f} (range %{customdata[0]:.0f}–%{customdata[1]:.0f})"
                          "<br>Top 5 in %{customdata[2]:.0f}% of runs<extra></extra>", showlegend=False))
        f.add_trace(go.Scatter(x=[23.3] * len(d), y=d["gov_name"], mode="text", text=[f"{p:.0f}%" for p in d["p_top5"]],
                               textfont=dict(size=12, family=FONT), hoverinfo="skip", showlegend=False))
        f.add_annotation(x=3, y=1.02, yref="paper", text="Top 5", showarrow=False, font=dict(size=11, color="#5A5A5A"))
        f.add_annotation(x=23.3, y=1.02, yref="paper", text="In top 5", showarrow=False, font=dict(size=11, color="#5A5A5A"))
        f.update_layout(height=28 * len(d) + 110, margin=dict(l=10, r=10, t=30, b=40), plot_bgcolor="white",
                        font=dict(family=FONT, color="#1B1B1B"),
                        xaxis=dict(range=[0.5, 24.5], tickvals=[1, 5, 10, 15, 20, 22], title="Rank across 5,000 runs (1 = highest priority)",
                                   showgrid=False, zeroline=False),
                        yaxis=dict(showgrid=False))
        return f

    return rank_pick, rank_range_fig, rr_dfa_only


@app.cell
def _(BLUE, FONT, factors, go, rank_dist, rank_pick):
    _r = rank_dist[rank_dist["gov_name"] == rank_pick.value].sort_values("rank")
    fig_rankdist = go.Figure(go.Bar(x=_r["rank"], y=_r["pct_runs"], marker_color=BLUE,
                                    hovertemplate="Rank %{x}: %{y:.1f}% of runs<extra></extra>"))
    _ = fig_rankdist.update_layout(height=230, margin=dict(l=10, r=10, t=36, b=40), plot_bgcolor="white",
                               title=dict(text=f"{rank_pick.value}: share of runs at each rank", font=dict(size=14), x=0),
                               xaxis=dict(range=[0.5, 22.5], dtick=1, title="Rank"), yaxis=dict(title="% of runs", showgrid=False),
                               font=dict(family=FONT, color="#1B1B1B"))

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
    return fig_factors, fig_rankdist


@app.cell
def _(
    card,
    fig_factors,
    fig_rankdist,
    mo,
    rank_pick,
    rank_range_fig,
    rr_dfa_only,
):
    _head = mo.Html(card('<div style="font-size:18px;font-weight:700;">How robust is the ranking?</div>'
                         '<div style="font-size:13px;color:#5A5A5A;margin-top:4px;">Dot = median rank across 5,000 runs; line = 5–95% range; '
                         'shaded band = top five.</div>'))
    _note = mo.Html(card('<div style="font-size:13px;line-height:1.5;">Technical choices each move the ranking by 2% or less. '
                         'The open question is a policy one: how much weight current conflict should carry relative to long-term hosting of IDPs.</div>'))
    page_robust = mo.hstack([
        mo.vstack([_head, rr_dfa_only, rank_range_fig(rr_dfa_only.value)], gap=0.8).style({"padding-right": "14px", "min-width": "0"}),
        mo.vstack([rank_pick, fig_rankdist, fig_factors, _note], gap=1).style({"padding-left": "14px", "min-width": "0"}),
    ], widths=[1.8, 1.2], gap=0, align="start")
    return (page_robust,)


@app.cell
def _(REPORT_URL, SUMMARY_URL, card, meta, mo):
    _m = meta.copy()
    _keep = [c for c in ["label", "dimension", "source", "selected"] if c in _m.columns]
    _m = _m[_keep].rename(columns={"label": "Indicator", "dimension": "Dimension", "source": "Source", "selected": "Selected"})
    if "Selected" in _m:
        _m["Selected"] = _m["Selected"].astype(str).str.lower().map({"true": "Yes", "1": "Yes"}).fillna("")
    _method = mo.Html(card("""
      <div style="font-size:18px;font-weight:700;margin-bottom:10px;">How the index is built</div>
      <ol style="margin:0;padding-left:20px;font-size:13px;line-height:1.5;list-style:decimal;">
        <li><b>Four dimensions:</b> food insecurity (1/3), conflict (1/3), IDPs hosted (1/6), new and projected displacement (1/6).</li>
        <li><b>Indicator selection</b> from twelve candidates using correlation and principal component analysis.</li>
        <li><b>Scoring:</b> each dimension rescaled 0–1; weighted index 0–100 (OECD/JRC approach).</li>
        <li><b>Robustness:</b> 5,000 recalculations with different weights, scaling, aggregation and indicator sets; tiers by share of runs in the top five.</li>
        <li><b>Explosive ordnance</b> is assessed alongside the index, as an access and safety indicator.</li>
      </ol>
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
                   mo.vstack([mo.md("**Indicators tested**"), mo.ui.table(_m, selection=None, page_size=12, show_column_summaries=False, show_data_types=False, show_download=False, show_search=False, wrapped_columns=["Indicator", "Source"])]).style({"padding-left": "14px", "min-width": "0", "overflow": "hidden"})],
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
                    "How robust": page_robust, "Method and data": page_method}),
        footer,
    ], gap=0.5).style({"background": BG, "padding": "12px 20px", "border-radius": "6px"})


if __name__ == "__main__":
    app.run()
