# =============================================================================
# app.py  —  CustIntel™ Customer Intelligence Platform
# Routes: / | /api/run/sample | /api/upload | /api/columns | /api/status
#         /api/summary | /api/charts/plotly | /api/table | /api/insights
#         /api/clv | /api/churn | /api/cohort | /api/whatif | /api/pareto
#         /api/campaign | /api/quality | /api/export/csv | /api/export/report
#         /api/ai/insights | /api/recommendations | /api/forecast
#         /api/geo | /api/category | /api/migration | /api/chat
# =============================================================================
import io, os, json, traceback, warnings
warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from flask import Flask, jsonify, render_template, request, Response

from rfm_engine import (RFMEngine, SEGMENT_ORDER, SEGMENT_META,
                        MARKETING_ACTIONS, CAMPAIGN_CALENDAR)
from generate_data import generate_ecommerce_data

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB

_state = {"rfm": None, "raw": None, "engine": None, "source": None}

SEG_COLORS = {s: SEGMENT_META[s]["color"] for s in SEGMENT_ORDER}
BG   = "rgba(0,0,0,0)"
FC   = "#cbd5e1"
GC   = "#1e293b"
FONT = "Inter, Segoe UI, system-ui"

# ── helpers ──────────────────────────────────────────────────────────────────
def _err(msg, code=400): return jsonify({"error": msg}), code

def _layout(title="", height=None):
    d = dict(
        title=dict(text=title, font=dict(size=14, color=FC, family=FONT)),
        paper_bgcolor=BG, plot_bgcolor=BG,
        font=dict(color=FC, family=FONT, size=12),
        margin=dict(l=50, r=20, t=50, b=50),
        xaxis=dict(gridcolor=GC, linecolor=GC, zerolinecolor=GC,
                   autorange=True, automargin=True),
        yaxis=dict(gridcolor=GC, linecolor=GC, zerolinecolor=GC,
                   autorange=True, automargin=True),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
        autosize=True,
    )
    if height: d["height"] = height
    return d

def _run(df, cust, date, val, oid=None, src="upload"):
    e = RFMEngine()
    e.load_dataframe(df, customer_col=cust, date_col=date, value_col=val, order_id_col=oid)
    rfm = e.run()
    rfm.to_csv("rfm_segments.csv", index=False)
    _state.update(rfm=rfm, raw=e._raw, engine=e, source=src)
    return {"customers": len(rfm), "orders": len(e._raw), "source": src}

def _rfm():  return _state.get("rfm")
def _chart(fig): return json.loads(fig.to_json())

# ── chart builders ───────────────────────────────────────────────────────────
def c_bar(rfm):
    counts = rfm["Segment"].value_counts().reindex(SEGMENT_ORDER).fillna(0)
    fig = go.Figure(go.Bar(x=SEGMENT_ORDER, y=counts.values,
        marker=dict(color=[SEG_COLORS[s] for s in SEGMENT_ORDER],
                    line=dict(color="rgba(255,255,255,.1)", width=1)),
        text=[str(int(v)) for v in counts.values], textposition="outside",
        hovertemplate="<b>%{x}</b><br>%{y} customers<extra></extra>"))
    fig.update_layout(**_layout("Customers per Segment"),
                      yaxis_title="Customers", showlegend=False,
                      bargap=0.35)
    return _chart(fig)

def c_donut(rfm):
    counts = rfm["Segment"].value_counts().reindex(SEGMENT_ORDER).fillna(0)
    fig = go.Figure(go.Pie(labels=SEGMENT_ORDER, values=counts.values, hole=0.6,
        marker=dict(colors=[SEG_COLORS[s] for s in SEGMENT_ORDER],
                    line=dict(color="rgba(255,255,255,.15)", width=2)),
        textinfo="label+percent", textfont_size=11,
        hovertemplate="<b>%{label}</b><br>%{value} customers (%{percent})<extra></extra>"))
    fig.update_layout(**_layout("Segment Distribution"), showlegend=False)
    return _chart(fig)

def c_scatter(rfm):
    fig = go.Figure()
    for seg in SEGMENT_ORDER:
        sub = rfm[rfm["Segment"]==seg]
        if sub.empty: continue
        fig.add_trace(go.Scatter(x=sub["Frequency"], y=sub["Monetary"], mode="markers",
            name=seg, marker=dict(color=SEG_COLORS[seg], size=9, opacity=0.75,
                line=dict(color="rgba(255,255,255,.2)", width=0.5)),
            customdata=sub[["CustomerID","Recency","RFM_Score","ChurnRisk"]].values,
            hovertemplate=("<b>%{customdata[0]}</b><br>Freq: %{x}  Mon: $%{y:,.0f}<br>"
                           "Recency: %{customdata[1]}d  Score: %{customdata[2]}<br>"
                           "Churn Risk: %{customdata[3]:.0f}%<extra></extra>")))
    fig.update_layout(**_layout("Frequency vs Monetary  —  hover for details"),
                      xaxis_title="Order Frequency", yaxis_title="Total Spend ($)")
    return _chart(fig)

def c_box_r(rfm):
    fig = go.Figure()
    for seg in SEGMENT_ORDER:
        sub = rfm[rfm["Segment"]==seg]
        if sub.empty: continue
        fig.add_trace(go.Box(y=sub["Recency"], name=seg,
            marker_color=SEG_COLORS[seg], boxmean="sd", line_width=1.5,
            hovertemplate="<b>"+seg+"</b><br>%{y} days<extra></extra>"))
    fig.update_layout(**_layout("Recency Distribution by Segment"),
                      yaxis_title="Days since last purchase", showlegend=False)
    return _chart(fig)

def c_box_m(rfm):
    fig = go.Figure()
    for seg in SEGMENT_ORDER:
        sub = rfm[rfm["Segment"]==seg]
        if sub.empty: continue
        fig.add_trace(go.Box(y=sub["Monetary"], name=seg,
            marker_color=SEG_COLORS[seg], boxmean="sd", line_width=1.5,
            hovertemplate="<b>"+seg+"</b><br>$%{y:,.0f}<extra></extra>"))
    fig.update_layout(**_layout("Monetary Distribution by Segment"),
                      yaxis_title="Total Spend", showlegend=False)
    return _chart(fig)

def c_heatmap(rfm):
    hm = (rfm.groupby("Segment")[["R_Score","F_Score","M_Score"]]
          .mean().round(2).reindex(SEGMENT_ORDER))
    hm.columns = ["Recency","Frequency","Monetary"]
    fig = go.Figure(go.Heatmap(z=hm.values,
        x=["Recency Score","Frequency Score","Monetary Score"], y=SEGMENT_ORDER,
        colorscale=[[0,"#1e293b"],[0.5,"#f59e0b"],[1,"#10b981"]],
        zmin=1, zmax=5, text=hm.values.round(2), texttemplate="%{text}",
        textfont=dict(size=13), colorbar=dict(tickfont=dict(color=FC))))
    lay = _layout("Avg RFM Scores per Segment  (1=worst · 5=best)")
    lay["xaxis"] = dict(side="bottom", gridcolor=GC)
    lay["yaxis"] = dict(autorange="reversed", gridcolor=GC)
    fig.update_layout(**lay)
    return _chart(fig)

def c_treemap(rfm):
    s = rfm.groupby("Segment").agg(Revenue=("Monetary","sum"),
                                    Count=("CustomerID","count")).reset_index()
    fig = px.treemap(s, path=["Segment"], values="Revenue", color="Segment",
        color_discrete_map=SEG_COLORS, custom_data=["Count"])
    fig.update_traces(textinfo="label+value+percent root", textfont_size=13,
        hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.0f}<br>Customers: %{customdata[0]}<extra></extra>")
    fig.update_layout(paper_bgcolor=BG, font=dict(color=FC, family=FONT),
        margin=dict(l=8,r=8,t=36,b=8),
        title=dict(text="Revenue Treemap by Segment", font=dict(size=14, color=FC)))
    return _chart(fig)

def c_clv(rfm):
    seg_clv = rfm.groupby("Segment")[["CLV_1Y","CLV_3Y"]].mean().round(0).reindex(SEGMENT_ORDER)
    fig = go.Figure()
    fig.add_trace(go.Bar(name="CLV 1-Year", x=SEGMENT_ORDER, y=seg_clv["CLV_1Y"],
        marker_color="#60a5fa", text=["$"+str(int(v)) for v in seg_clv["CLV_1Y"]], textposition="auto"))
    fig.add_trace(go.Bar(name="CLV 3-Year", x=SEGMENT_ORDER, y=seg_clv["CLV_3Y"],
        marker_color="#34d399", text=["$"+str(int(v)) for v in seg_clv["CLV_3Y"]], textposition="auto"))
    fig.update_layout(**_layout("Avg Customer Lifetime Value by Segment"),
                      yaxis_title="Estimated CLV ($)", barmode="group")
    return _chart(fig)

def c_churn(rfm):
    bins  = [0, 30, 60, 100]
    labels = ["Low (<30%)", "Medium (30-60%)", "High (>60%)"]
    rfm2 = rfm.copy()
    rfm2["ChurnBin"] = pd.cut(rfm2["ChurnRisk"], bins=bins, labels=labels)
    ct = rfm2.groupby(["Segment","ChurnBin"], observed=True).size().reset_index(name="Count")
    colors = {"Low (<30%)":"#10b981","Medium (30-60%)":"#f59e0b","High (>60%)":"#ef4444"}
    fig = go.Figure()
    for lb in labels:
        sub = ct[ct["ChurnBin"]==lb]
        fig.add_trace(go.Bar(name=lb, x=sub["Segment"], y=sub["Count"],
            marker_color=colors[lb]))
    fig.update_layout(**_layout("Churn Risk Distribution by Segment"),
                      barmode="stack", yaxis_title="Customers")
    return _chart(fig)

def c_pareto(rfm):
    s = rfm.sort_values("Monetary", ascending=False).copy()
    s["CumRevPct"] = (s["Monetary"].cumsum() / s["Monetary"].sum() * 100)
    s["CustPct"]   = (np.arange(1, len(s)+1) / len(s) * 100)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s["CustPct"], y=s["CumRevPct"], mode="lines",
        fill="tozeroy", fillcolor="rgba(96,165,250,.15)",
        line=dict(color="#60a5fa", width=2),
        hovertemplate="Top %{x:.1f}% customers → %{y:.1f}% of revenue<extra></extra>"))
    fig.add_hline(y=80, line_dash="dash", line_color="#f59e0b", annotation_text="80% Revenue",
                  annotation_font_color="#f59e0b")
    fig.update_layout(**_layout("Pareto  —  Revenue Concentration Curve"),
                      xaxis_title="Cumulative % of Customers",
                      yaxis_title="Cumulative % of Revenue")
    return _chart(fig)

def c_cohort(engine):
    ret = engine.cohort
    if ret is None or ret.empty: return None
    ret2 = ret.iloc[:, :12]  # first 12 months
    fig = go.Figure(go.Heatmap(
        z=ret2.values, x=[f"Month {i}" for i in ret2.columns],
        y=[str(p) for p in ret2.index],
        colorscale=[[0,"#0f172a"],[0.3,"#1e3a5f"],[0.7,"#3b82f6"],[1,"#10b981"]],
        zmin=0, zmax=100,
        text=np.where(np.isnan(ret2.values), "", ret2.values.round(0).astype(object)),
        texttemplate="%{text}%", textfont=dict(size=10),
        hovertemplate="Cohort: %{y}<br>%{x}<br>Retention: %{z:.1f}%<extra></extra>",
        colorbar=dict(title="Retention %", tickfont=dict(color=FC))))
    lay = _layout("Cohort Retention Matrix  —  % of original cohort still buying")
    lay["yaxis"] = dict(autorange="reversed", gridcolor=GC)
    fig.update_layout(**lay)
    return _chart(fig)

# ── routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index(): return render_template("index.html")

@app.route("/api/run/sample", methods=["POST"])
def api_sample():
    try:
        p  = request.get_json(silent=True) or {}
        nc = max(20,  min(int(p.get("num_customers", 300)), 5000))
        no = max(200, min(int(p.get("num_orders",   1800)), 50000))
        df = generate_ecommerce_data(num_customers=nc, num_orders=no)
        r  = _run(df,"CustomerID","OrderDate","Amount","OrderID","Sample Dataset")
        r["quality"] = _state["engine"].quality_report.to_dict()
        return jsonify(r)
    except Exception as e: traceback.print_exc(); return _err(str(e))

@app.route("/api/upload", methods=["POST"])
def api_upload():
    try:
        if "file" not in request.files: return _err("No file provided.")
        f = request.files["file"]
        if not f.filename.lower().endswith(".csv"): return _err("CSV files only.")
        try:    df = pd.read_csv(f, encoding="utf-8")
        except: f.seek(0); df = pd.read_csv(f, encoding="latin-1")
        if df.empty: return _err("File is empty.")
        cc = request.form.get("customer_col","").strip()
        dc = request.form.get("date_col","").strip()
        vc = request.form.get("value_col","").strip()
        oc = request.form.get("order_id_col","").strip() or None
        cols = list(df.columns)
        for label, col in [("Customer ID",cc),("Order Date",dc),("Order Value",vc)]:
            if not col:      return _err(f"{label} column not specified.")
            if col not in cols: return _err(f"'{col}' not found. Available: {cols}")
        r = _run(df, cc, dc, vc, oc, f.filename)
        r["quality"] = _state["engine"].quality_report.to_dict()
        return jsonify(r)
    except Exception as e: traceback.print_exc(); return _err(str(e))

@app.route("/api/columns", methods=["POST"])
def api_columns():
    try:
        if "file" not in request.files: return _err("No file.")
        f = request.files["file"]
        try:    df = pd.read_csv(f, nrows=5, encoding="utf-8")
        except: f.seek(0); df = pd.read_csv(f, nrows=5, encoding="latin-1")
        return jsonify({"columns": list(df.columns),
                        "preview": df.fillna("").to_dict(orient="records")})
    except Exception as e: return _err(str(e))

@app.route("/api/status")
def api_status():
    rfm = _rfm()
    if rfm is None: return jsonify({"ready": False})
    e  = _state["engine"]; qr = e.quality_report
    return jsonify({"ready":True,"source":_state["source"],"customers":len(rfm),
                    "orders":qr.rows_after_cleaning,"analysis_date":str(e.analysis_date.date()),
                    "date_min":qr.date_min,"date_max":qr.date_max})

@app.route("/api/summary")
def api_summary():
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    engine = _state["engine"]
    raw    = _state["raw"]
    seg_agg = rfm.groupby("Segment").agg(
        avg_recency=("Recency","mean"), avg_frequency=("Frequency","mean"),
        avg_monetary=("Monetary","mean"), avg_total=("RFM_Total","mean"),
        total_revenue=("Monetary","sum"), count=("CustomerID","count"),
        avg_clv_1y=("CLV_1Y","mean"), avg_churn=("ChurnRisk","mean")).round(1).to_dict(orient="index")
    tr = float(rfm["Monetary"].sum())
    for seg, d in seg_agg.items():
        d["revenue_pct"] = round(d["total_revenue"]/tr*100,1) if tr else 0
    vc = rfm["Segment"].value_counts()
    total = len(rfm)
    # -- new fields --
    df = raw.copy()
    df["month"] = df["order_date"].dt.to_period("M")
    monthly = df.groupby("month")["order_value"].sum().sort_index()
    if len(monthly) >= 2:
        last = float(monthly.iloc[-1]); prev = float(monthly.iloc[-2])
        rev_trend = round((last - prev) / prev * 100, 1) if prev else 0
    else:
        rev_trend = 0
    avg_tenure   = round(float(rfm["Tenure"].mean()), 1) if "Tenure" in rfm.columns else 0
    total_orders = len(raw)
    health       = engine.health_score()
    at_risk_pct  = round(int(vc.get("At Risk",0))/total*100,1) if total else 0
    champ_pct    = round(int(vc.get("Champions",0))/total*100,1) if total else 0
    high_churn   = int((rfm["ChurnRisk"]>=60).sum())
    alerts = []
    if at_risk_pct > 20:
        alerts.append(f"⚠️ At Risk customers represent {at_risk_pct}% of your base — above the 20% warning threshold.")
    if high_churn > 0:
        alerts.append(f"🚨 High churn risk: {high_churn} customers need immediate attention.")
    if champ_pct >= 15:
        alerts.append(f"✅ Champions segment is healthy at {champ_pct}% of customers.")
    elif champ_pct < 5:
        alerts.append(f"📉 Champions segment is low at only {champ_pct}% — consider upgrading Potential Loyalists.")
    return jsonify({"kpis":{"total_customers":total,"total_revenue":round(tr,2),
        "champions":int(vc.get("Champions",0)),"at_risk":int(vc.get("At Risk",0)),
        "avg_rfm_total":round(float(rfm["RFM_Total"].mean()),1),
        "avg_order_value":round(float(_state["engine"]._raw["order_value"].mean()),2),
        "avg_clv_1y":round(float(rfm["CLV_1Y"].mean()),2),
        "high_churn":high_churn,
        "revenue_trend":rev_trend, "avg_tenure_days":avg_tenure,
        "total_orders":total_orders, "health_score":health},
        "segment_summary":seg_agg,"source":_state["source"],"alerts":alerts})

@app.route("/api/charts/plotly")
def api_charts():
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    e   = _state["engine"]
    coh = c_cohort(e)
    # build forecast chart inline
    forecast_chart = None
    try:
        fc = e.revenue_forecast()
        if "actuals" in fc:
            actuals = fc["actuals"]; forecast = fc["forecast"]
            fig = go.Figure()
            fig.add_trace(go.Bar(x=[a["month"] for a in actuals], y=[a["revenue"] for a in actuals],
                name="Actual", marker_color="#3b82f6",
                hovertemplate="<b>%{x}</b><br>$%{y:,.0f}<extra></extra>"))
            fig.add_trace(go.Scatter(x=[f["month"] for f in forecast], y=[f["revenue"] for f in forecast],
                name="Forecast", mode="lines+markers",
                line=dict(color="#10b981",width=3,dash="dash"),
                marker=dict(size=10,color="#10b981"),
                hovertemplate="<b>%{x}</b><br>Forecast: $%{y:,.0f}<extra></extra>"))
            if actuals and forecast:
                fig.add_trace(go.Scatter(
                    x=[actuals[-1]["month"],forecast[0]["month"]],
                    y=[actuals[-1]["revenue"],forecast[0]["revenue"]],
                    mode="lines",line=dict(color="#10b981",width=2,dash="dot"),
                    showlegend=False,hoverinfo="skip"))
            fig.update_layout(**_layout("Monthly Revenue — Actual + 3-Month Forecast"),
                              yaxis_title="Revenue ($)")
            forecast_chart = _chart(fig)
    except Exception:
        pass
    return jsonify({"bar":c_bar(rfm),"donut":c_donut(rfm),"scatter":c_scatter(rfm),
                    "recency":c_box_r(rfm),"monetary":c_box_m(rfm),"heatmap":c_heatmap(rfm),
                    "treemap":c_treemap(rfm),"clv":c_clv(rfm),"churn":c_churn(rfm),
                    "pareto":c_pareto(rfm),"cohort":coh,"forecast":forecast_chart})

@app.route("/api/table")
def api_table():
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    page=max(1,int(request.args.get("page",1)))
    pp  =max(5,min(int(request.args.get("per_page",25)),200))
    seg =request.args.get("segment","All").strip()
    srch=request.args.get("search","").strip().upper()
    sc  =request.args.get("sort","RFM_Total")
    sd  =request.args.get("dir","desc")
    df  =rfm.copy()
    if seg!="All": df=df[df["Segment"]==seg]
    if srch: df=df[df["CustomerID"].astype(str).str.upper().str.contains(srch,na=False)]
    valid={"CustomerID","Recency","Frequency","Monetary","R_Score","F_Score","M_Score",
           "RFM_Total","CLV_1Y","CLV_3Y","ChurnRisk"}
    if sc in valid: df=df.sort_values(sc,ascending=(sd=="asc"))
    total=len(df); start=(page-1)*pp
    cols=["CustomerID","Recency","Frequency","Monetary","R_Score","F_Score","M_Score",
          "RFM_Score","RFM_Total","CLV_1Y","CLV_3Y","ChurnRisk","ChurnLabel","Segment"]
    return jsonify({"total":total,"page":page,"per_page":pp,
                    "total_pages":max(1,-(-total//pp)),
                    "data":df[cols].iloc[start:start+pp].to_dict(orient="records")})

@app.route("/api/insights")
def api_insights():
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    vc=rfm["Segment"].value_counts(); am=rfm.groupby("Segment")["Monetary"].mean().round(2)
    total=len(rfm); tr=float(rfm["Monetary"].sum())
    segs=[]
    for seg in SEGMENT_ORDER:
        cnt=int(vc.get(seg,0)); sub=rfm[rfm["Segment"]==seg]
        segs.append({"name":seg,"count":cnt,"pct":round(cnt/total*100,1) if total else 0,
            "avg_monetary":round(float(am.get(seg,0)),2),
            "revenue_pct":round(float(sub["Monetary"].sum()/tr*100),1) if tr else 0,
            "avg_recency":round(float(sub["Recency"].mean()),1) if cnt else 0,
            "avg_clv_1y":round(float(sub["CLV_1Y"].mean()),2) if cnt else 0,
            "avg_churn":round(float(sub["ChurnRisk"].mean()),1) if cnt else 0,
            "color":SEGMENT_META[seg]["color"],"icon":SEGMENT_META[seg]["icon"],
            "action":MARKETING_ACTIONS.get(seg,""),
            "campaign":[{"day": e[0] if isinstance(e,(list,tuple)) else e.get("day",""),
                          "subject": e[1] if isinstance(e,(list,tuple)) else e.get("subject","")}
                         for e in CAMPAIGN_CALENDAR.get(seg,[])]})
    return jsonify({"largest_segment":vc.idxmax() if len(vc) else "—",
        "top_revenue_segment":am.idxmax() if len(am) else "—",
        "at_risk_count":int(vc.get("At Risk",0)),
        "at_risk_pct":round(int(vc.get("At Risk",0))/total*100,1),
        "total_revenue":round(tr,2),"segments":segs})

@app.route("/api/clv")
def api_clv():
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    top10 = rfm.nlargest(10,"CLV_3Y")[["CustomerID","Segment","CLV_1Y","CLV_3Y","Monetary","Frequency"]].to_dict(orient="records")
    return jsonify({"avg_clv_1y":round(float(rfm["CLV_1Y"].mean()),2),
        "avg_clv_3y":round(float(rfm["CLV_3Y"].mean()),2),
        "total_clv_1y":round(float(rfm["CLV_1Y"].sum()),2),
        "top10":top10})

@app.route("/api/churn")
def api_churn():
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    high=rfm[rfm["ChurnLabel"]=="High"][["CustomerID","Segment","ChurnRisk","Recency","Monetary"]].nlargest(20,"ChurnRisk").to_dict(orient="records")
    dist=rfm["ChurnLabel"].value_counts().to_dict()
    return jsonify({"distribution":dist,"high_risk_customers":high,
        "avg_risk":round(float(rfm["ChurnRisk"].mean()),1)})

@app.route("/api/cohort")
def api_cohort():
    e = _state.get("engine")
    if e is None: return _err("No data.", 404)
    ret = e.cohort
    if ret is None: return _err("Cohort not available.", 404)
    return jsonify({"cohort": ret.to_dict()})

@app.route("/api/whatif")
def api_whatif():
    r=int(request.args.get("r",3)); f=int(request.args.get("f",3)); m=int(request.args.get("m",3))
    r=max(1,min(r,5)); f=max(1,min(f,5)); m=max(1,min(m,5))
    total=r+f+m
    from rfm_engine import SEGMENT_RULES
    seg="Lost Customers"
    for name,lo,hi,*_ in SEGMENT_RULES:
        if lo<=total<=hi: seg=name; break
    return jsonify({"R":r,"F":f,"M":m,"RFM_Total":total,"Segment":seg,
        "color":SEGMENT_META[seg]["color"],"icon":SEGMENT_META[seg]["icon"],
        "action":MARKETING_ACTIONS.get(seg,"")})

@app.route("/api/pareto")
def api_pareto():
    rfm=_rfm()
    if rfm is None: return _err("No data.",404)
    s=rfm.sort_values("Monetary",ascending=False)
    cumrev=s["Monetary"].cumsum()/s["Monetary"].sum()*100
    top20_pct=float(cumrev.iloc[max(0,int(len(s)*0.2)-1)])
    top10_pct=float(cumrev.iloc[max(0,int(len(s)*0.1)-1)])
    return jsonify({"top10_revenue_pct":round(top10_pct,1),"top20_revenue_pct":round(top20_pct,1),
        "gini":round(float(1-2*np.trapz(cumrev.values/100, dx=1/len(s))),3)})

@app.route("/api/campaign")
def api_campaign():
    rfm=_rfm()
    if rfm is None: return _err("No data.",404)
    vc=rfm["Segment"].value_counts()
    result=[]
    for seg,emails in CAMPAIGN_CALENDAR.items():
        result.append({"segment":seg,"count":int(vc.get(seg,0)),
            "color":SEGMENT_META[seg]["color"],"icon":SEGMENT_META[seg]["icon"],
            "emails":[{"day": e[0] if isinstance(e,(list,tuple)) else e.get("day",""),
                       "subject": e[1] if isinstance(e,(list,tuple)) else e.get("subject","")}
                      for e in emails]})
    return jsonify({"campaign":result})

@app.route("/api/quality")
def api_quality():
    e=_state.get("engine")
    if e is None: return _err("No data.",404)
    return jsonify(e.quality_report.to_dict())

@app.route("/api/export/csv")
def api_export_csv():
    rfm=_rfm()
    if rfm is None: return _err("No data.",404)
    buf=io.StringIO(); rfm.to_csv(buf,index=False); buf.seek(0)
    return Response(buf.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition":"attachment;filename=rfm_segments.csv"})

# =============================================================================
# NEW FEATURES (v4)
# =============================================================================

# ── 1. AI Insights ────────────────────────────────────────────────────────────
@app.route("/api/ai/insights")
def api_ai_insights():
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    vc   = rfm["Segment"].value_counts()
    total = len(rfm)
    tr   = float(rfm["Monetary"].sum())
    avg_freq = float(rfm["Frequency"].mean())
    insights = []
    # Champion insight
    champ_n   = int(vc.get("Champions", 0))
    champ_rev = float(rfm[rfm["Segment"]=="Champions"]["Monetary"].sum())
    if champ_n > 0 and tr > 0:
        champ_rev_pct = round(champ_rev/tr*100, 1)
        champ_cust_pct = round(champ_n/total*100, 1)
        insights.append(f"🏆 Your Champions segment drives {champ_rev_pct}% of revenue with only {champ_cust_pct}% of customers — a textbook 80/20 effect worth protecting.")
    # At-risk insight
    at_risk_n = int(vc.get("At Risk", 0))
    if at_risk_n > 0:
        at_risk_rev = float(rfm[rfm["Segment"]=="At Risk"]["Monetary"].sum())
        insights.append(f"⚠️ {at_risk_n} customers have moved to At Risk, representing ${round(at_risk_rev/1000,1)}k in historical spend — an immediate win-back campaign is recommended within 7 days.")
    # Frequency insight
    freq_threshold = round(avg_freq + 2, 1)
    high_freq = rfm[rfm["Frequency"] >= freq_threshold]
    high_champ_pct = round(len(high_freq[high_freq["Segment"]=="Champions"]) / max(len(high_freq),1) * 100, 0)
    insights.append(f"📈 Average order frequency is {round(avg_freq,1)} orders — customers who buy more than {freq_threshold} times are {high_champ_pct:.0f}% more likely to be in your Champions segment.")
    # Lost customers
    lost_n = int(vc.get("Lost Customers", 0))
    if lost_n > 0:
        insights.append(f"💔 {lost_n} customers are now classified as Lost — consider one final high-incentive reactivation email before suppressing them from active lists.")
    # High churn
    high_churn_n = int((rfm["ChurnRisk"] >= 60).sum())
    if high_churn_n > 0:
        insights.append(f"🚨 {high_churn_n} customers have >60% churn probability — prioritise personal outreach or strong offers to retain this group before they lapse.")
    # Potential loyalists
    pot_loy_n = int(vc.get("Potential Loyalists", 0))
    if pot_loy_n > 0:
        pl_avg_clv = float(rfm[rfm["Segment"]=="Potential Loyalists"]["CLV_1Y"].mean())
        insights.append(f"🌱 {pot_loy_n} Potential Loyalists average ${round(pl_avg_clv,0):.0f} CLV (1-year) — a targeted nurture sequence could upgrade many to Loyal Customers within 60 days.")
    # Overall health
    engine = _state["engine"]
    score  = engine.health_score()
    return jsonify({"insights": insights, "score": score})

# ── 2. Customer 360 Profile ───────────────────────────────────────────────────
@app.route("/api/customer/<customer_id>")
def api_customer_profile(customer_id):
    engine = _state.get("engine")
    if engine is None: return _err("No data.", 404)
    profile = engine.get_customer_profile(customer_id)
    if profile is None: return _err(f"Customer '{customer_id}' not found.", 404)
    return jsonify(profile)

# ── 3. Revenue Forecasting ────────────────────────────────────────────────────
@app.route("/api/forecast")
def api_forecast():
    engine = _state.get("engine")
    if engine is None: return _err("No data.", 404)
    result = engine.revenue_forecast()
    if "error" in result: return _err(result["error"])
    # Build chart
    actuals  = result["actuals"]
    forecast = result["forecast"]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=[a["month"] for a in actuals], y=[a["revenue"] for a in actuals],
        name="Actual", marker_color="#3b82f6",
        hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=[f["month"] for f in forecast], y=[f["revenue"] for f in forecast],
        name="Forecast", mode="lines+markers",
        line=dict(color="#10b981", width=3, dash="dash"),
        marker=dict(size=10, color="#10b981"),
        hovertemplate="<b>%{x}</b><br>Forecast: $%{y:,.0f}<extra></extra>"))
    # Connect last actual to first forecast
    if actuals and forecast:
        fig.add_trace(go.Scatter(
            x=[actuals[-1]["month"], forecast[0]["month"]],
            y=[actuals[-1]["revenue"], forecast[0]["revenue"]],
            mode="lines", line=dict(color="#10b981", width=2, dash="dot"),
            showlegend=False, hoverinfo="skip"))
    fig.update_layout(**_layout("Monthly Revenue — Actual + 3-Month Forecast"),
                      yaxis_title="Revenue ($)", xaxis_title="Month",
                      barmode="overlay")
    result["chart"] = _chart(fig)
    return jsonify(result)

# ── 4. Geographic Analytics ───────────────────────────────────────────────────
@app.route("/api/geo")
def api_geo():
    engine = _state.get("engine")
    if engine is None: return _err("No data.", 404)
    result = engine.geo_analytics()
    if not result.get("available"):
        return jsonify({"available": False, "message": "No 'city' column found in dataset."})
    # Build chart
    cities  = [r["city"] for r in result["top_cities"]]
    revenues = [r["revenue"] for r in result["top_cities"]]
    fig = go.Figure(go.Bar(
        y=cities, x=revenues, orientation="h",
        marker=dict(color=revenues, colorscale=[[0,"#1e3a5f"],[1,"#3b82f6"]]),
        text=["$"+str(round(v/1000,1))+"k" for v in revenues], textposition="auto",
        hovertemplate="<b>%{y}</b><br>Revenue: $%{x:,.0f}<extra></extra>"))
    fig.update_layout(**_layout("Top 10 Cities by Revenue"), height=380,
                      xaxis_title="Revenue ($)", yaxis=dict(autorange="reversed",gridcolor=GC))
    result["chart"] = _chart(fig)
    return jsonify(result)

# ── 5. Product Category Analytics ────────────────────────────────────────────
@app.route("/api/category")
def api_category():
    engine = _state.get("engine")
    if engine is None: return _err("No data.", 404)
    result = engine.category_analytics()
    if not result.get("available"):
        return jsonify({"available": False, "message": "No category column found in dataset."})
    cats = [r["category"] for r in result["categories"]]
    revs = [r["revenue"] for r in result["categories"]]
    fig = go.Figure(go.Bar(
        x=cats, y=revs,
        marker=dict(color=revs, colorscale=[[0,"#1e293b"],[1,"#8b5cf6"]]),
        text=["$"+str(round(v/1000,1))+"k" for v in revs], textposition="outside",
        hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.0f}<extra></extra>"))
    fig.update_layout(**_layout("Revenue by Product Category"),
                      yaxis_title="Revenue ($)", showlegend=False, bargap=0.3)
    result["chart"] = _chart(fig)
    return jsonify(result)

# ── 6. Segment Migration Tracker ─────────────────────────────────────────────
@app.route("/api/migration")
def api_migration():
    engine = _state.get("engine")
    if engine is None: return _err("No data.", 404)
    result = engine.segment_migration()
    if "error" in result: return _err(result["error"])
    flows = result.get("flows", [])
    if not flows:
        return jsonify({"available": False})
    # Build Sankey
    seg_list = SEGMENT_ORDER
    node_labels = [s+" (before)" for s in seg_list] + [s+" (after)" for s in seg_list]
    source_idx, target_idx, values, link_colors = [], [], [], []
    SANKEY_COLORS = {
        "Champions":"rgba(110,231,183,0.5)","Loyal Customers":"rgba(96,165,250,0.5)",
        "Potential Loyalists":"rgba(251,191,36,0.5)","At Risk":"rgba(248,113,113,0.5)",
        "Lost Customers":"rgba(148,163,184,0.5)"}
    for f in flows:
        sb = f["Segment_before"]; sa = f["Segment_after"]; cnt = f["count"]
        if sb in seg_list and sa in seg_list:
            source_idx.append(seg_list.index(sb))
            target_idx.append(len(seg_list) + seg_list.index(sa))
            values.append(cnt)
            link_colors.append(SANKEY_COLORS.get(sb,"rgba(100,100,200,0.4)"))
    node_colors = [SEG_COLORS.get(s.replace(" (before)","").replace(" (after)",""),"#718096") for s in node_labels]
    fig = go.Figure(go.Sankey(
        node=dict(pad=18, thickness=22, line=dict(color="rgba(255,255,255,.1)",width=0.5),
                  label=node_labels, color=node_colors),
        link=dict(source=source_idx, target=target_idx, value=values, color=link_colors)))
    fig.update_layout(**_layout("Segment Migration — First Half → Second Half"),
                      height=420, font_size=12)
    result["chart"] = _chart(fig)
    result["available"] = True
    return jsonify(result)

# ── 8/11. Enhanced Summary (revenue_trend, avg_tenure, total_orders, alerts, health_score) ─
# Override api_summary to add the new fields
@app.route("/api/summary/v2")
def api_summary_v2():
    """Extended summary — used by frontend for the new KPI fields."""
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    engine = _state["engine"]
    raw    = _state["raw"]
    # -- revenue trend --
    df = raw.copy()
    df["month"] = df["order_date"].dt.to_period("M")
    monthly = df.groupby("month")["order_value"].sum().sort_index()
    if len(monthly) >= 2:
        last  = float(monthly.iloc[-1])
        prev  = float(monthly.iloc[-2])
        rev_trend = round((last - prev) / prev * 100, 1) if prev else 0
    else:
        rev_trend = 0
    avg_tenure   = round(float(rfm.get("Tenure", pd.Series([0])).mean()), 1) if "Tenure" in rfm.columns else 0
    total_orders = len(raw)
    health       = engine.health_score()
    vc = rfm["Segment"].value_counts(); total = len(rfm)
    # -- alerts --
    alerts = []
    at_risk_pct = round(int(vc.get("At Risk",0))/total*100,1) if total else 0
    champ_pct   = round(int(vc.get("Champions",0))/total*100,1) if total else 0
    high_churn  = int((rfm["ChurnRisk"]>=60).sum())
    if at_risk_pct > 20:
        alerts.append(f"⚠️ At Risk customers represent {at_risk_pct}% of your base — above the 20% warning threshold.")
    if high_churn > 0:
        alerts.append(f"🚨 High churn risk: {high_churn} customers need immediate attention.")
    if champ_pct >= 15:
        alerts.append(f"✅ Champions segment is healthy at {champ_pct}% of customers.")
    elif champ_pct < 5:
        alerts.append(f"📉 Champions segment is low at only {champ_pct}% — consider upgrading high-potential Loyal Customers.")
    return jsonify({"revenue_trend": rev_trend, "avg_tenure_days": avg_tenure,
                    "total_orders": total_orders, "health_score": health, "alerts": alerts})

# ── 10. PDF/HTML Report Export ────────────────────────────────────────────────
@app.route("/api/export/report")
def api_export_report():
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    engine = _state["engine"]
    vc     = rfm["Segment"].value_counts()
    total  = len(rfm); tr = float(rfm["Monetary"].sum())
    top10  = rfm.nlargest(10, "CLV_1Y")
    seg_rows = ""
    for seg in SEGMENT_ORDER:
        cnt = int(vc.get(seg,0))
        if cnt == 0: continue
        sub = rfm[rfm["Segment"]==seg]
        rev = float(sub["Monetary"].sum())
        seg_rows += f"<tr><td>{seg}</td><td>{cnt}</td><td>{round(cnt/total*100,1)}%</td><td>${round(rev/1000,1)}k</td><td>${round(float(sub['CLV_1Y'].mean()),0):.0f}</td></tr>"
    top_rows = ""
    for _, r in top10.iterrows():
        top_rows += f"<tr><td>{r['CustomerID']}</td><td>{r['Segment']}</td><td>${round(r['CLV_1Y'],0):.0f}</td><td>${round(r['Monetary'],0):.0f}</td><td>{int(r['Frequency'])}</td><td>{round(r['ChurnRisk'],1)}%</td></tr>"
    health = engine.health_score()
    html = f"""<!DOCTYPE html><html><head><meta charset='UTF-8'/>
<title>CustIntel™ — Customer Intelligence Report</title>
<style>body{{font-family:Arial,sans-serif;background:#f8fafc;color:#1e293b;padding:32px;max-width:900px;margin:0 auto}}
h1{{color:#1d4ed8;border-bottom:3px solid #3b82f6;padding-bottom:8px}}
h2{{color:#1e40af;margin-top:24px}}
table{{width:100%;border-collapse:collapse;margin-top:12px;font-size:13px}}
th{{background:#1e3a5f;color:#fff;padding:8px 12px;text-align:left}}
td{{padding:7px 12px;border-bottom:1px solid #e2e8f0}}
tr:nth-child(even){{background:#f1f5f9}}
.kpi-grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px}}
.kpi{{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:14px;text-align:center}}
.kpi-v{{font-size:1.5rem;font-weight:800;color:#1d4ed8}}
.kpi-l{{font-size:.75rem;color:#64748b;text-transform:uppercase}}
.health{{background:#dcfce7;border:2px solid #16a34a;border-radius:12px;padding:16px;text-align:center;margin-bottom:20px}}
.brand{{display:flex;align-items:center;gap:10px;margin-bottom:16px}}
.brand-name{{font-size:1.4rem;font-weight:900;color:#1e3a8a}}
.brand-intel{{color:#7c3aed}}
.tagline{{font-size:.8rem;color:#64748b;font-style:italic}}
</style></head><body>
<div class='brand'><div><span class='brand-name'>Cust<span class='brand-intel'>Intel</span>™</span><div class='tagline'>Understand Customers. Drive Growth. Stay Ahead.</div></div></div>
<h1>📊 Customer Intelligence Report</h1>
<p style='color:#64748b;font-size:.85rem'>Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')} · Source: {_state['source']}</p>
<div class='health'><div style='font-size:1.8rem;font-weight:800;color:#16a34a'>{health}/100</div><div>Customer Base Health Score</div></div>
<div class='kpi-grid'>
  <div class='kpi'><div class='kpi-v'>{total:,}</div><div class='kpi-l'>Customers</div></div>
  <div class='kpi'><div class='kpi-v'>${round(tr/1000,1)}k</div><div class='kpi-l'>Total Revenue</div></div>
  <div class='kpi'><div class='kpi-v'>{int(vc.get('Champions',0))}</div><div class='kpi-l'>Champions</div></div>
  <div class='kpi'><div class='kpi-v'>{int(vc.get('At Risk',0))}</div><div class='kpi-l'>At Risk</div></div>
</div>
<h2>Segment Summary</h2>
<table><thead><tr><th>Segment</th><th>Customers</th><th>Share</th><th>Revenue</th><th>Avg CLV 1Y</th></tr></thead><tbody>{seg_rows}</tbody></table>
<h2>Top 10 Highest-Value Customers</h2>
<table><thead><tr><th>CustomerID</th><th>Segment</th><th>CLV 1Y</th><th>Total Spend</th><th>Orders</th><th>Churn Risk</th></tr></thead><tbody>{top_rows}</tbody></table>
<footer style='margin-top:32px;font-size:.75rem;color:#94a3b8;text-align:center'>RFM Analytics Platform · Automated Report</footer>
</body></html>"""
    return Response(html, mimetype="text/html",
        headers={"Content-Disposition": "attachment;filename=rfm_report.html"})

# ── 13. AI Chatbot (human-like, powered by chat_engine.py) ───────────────────
from chat_engine import chat as _aria_chat, clear_history as _clear_history

@app.route("/api/chat", methods=["POST"])
def api_chat():
    body    = request.get_json(silent=True) or {}
    message = str(body.get("message", "")).strip()
    if not message:
        return jsonify({"reply": "I didn't catch that — could you say it again?", "data": None})
    rfm    = _rfm()
    result = _aria_chat(message=message, rfm=rfm)
    return jsonify(result)

@app.route("/api/chat/clear", methods=["POST"])
def api_chat_clear():
    _clear_history()
    return jsonify({"status": "ok", "message": "Conversation history cleared."})

# ── 15. Smart Recommendations ─────────────────────────────────────────────────
@app.route("/api/recommendations")
def api_recommendations():
    rfm = _rfm()
    if rfm is None: return _err("No data.", 404)
    vc    = rfm["Segment"].value_counts()
    total = len(rfm); tr = float(rfm["Monetary"].sum())
    recs  = []
    priority = 1
    # At Risk win-back
    at_risk_sub = rfm[rfm["Segment"]=="At Risk"]
    if len(at_risk_sub) > 0:
        ar_rev = float(at_risk_sub["Monetary"].sum())
        recs.append({"priority": priority, "segment": "At Risk",
            "color": "#f87171", "icon": "⚠️",
            "title": f"Win back {len(at_risk_sub)} At Risk customers",
            "description": f"These {len(at_risk_sub)} customers represent ${round(ar_rev/1000,1)}k in historical revenue. Launch a 7-day win-back campaign with a 15% limited-time discount.",
            "action": "Launch Win-Back Campaign", "impact": "High"})
        priority += 1
    # Champion retention
    champ_sub = rfm[rfm["Segment"]=="Champions"]
    if len(champ_sub) > 0:
        ch_rev = float(champ_sub["Monetary"].sum())
        recs.append({"priority": priority, "segment": "Champions",
            "color": "#6ee7b7", "icon": "🏆",
            "title": f"Enrol {len(champ_sub)} Champions in VIP programme",
            "description": f"Your {len(champ_sub)} Champions drive ${round(ch_rev/1000,1)}k ({round(ch_rev/tr*100,1) if tr else 0}%) of revenue. Protect them with early access, exclusive perks, and referral incentives.",
            "action": "Launch VIP Programme", "impact": "High"})
        priority += 1
    # Potential loyalists upgrade
    pl_sub = rfm[rfm["Segment"]=="Potential Loyalists"]
    if len(pl_sub) > 0:
        pl_clv = float(pl_sub["CLV_1Y"].mean())
        recs.append({"priority": priority, "segment": "Potential Loyalists",
            "color": "#fbbf24", "icon": "🌱",
            "title": f"Nurture {len(pl_sub)} Potential Loyalists to upgrade",
            "description": f"Average CLV of ${round(pl_clv,0):.0f}/year each. A targeted email sequence with 10% discount can move many into Loyal Customers within 60 days.",
            "action": "Send Nurture Sequence", "impact": "Medium"})
        priority += 1
    # High churn intervention
    high_churn = rfm[rfm["ChurnRisk"] >= 60]
    if len(high_churn) > 0:
        recs.append({"priority": priority, "segment": "Multi-segment",
            "color": "#ef4444", "icon": "🚨",
            "title": f"Intervene on {len(high_churn)} high churn-risk customers",
            "description": f"{len(high_churn)} customers have >60% predicted churn probability. Personalised outreach or a strong re-engagement offer now can save significant revenue.",
            "action": "Personal Outreach", "impact": "High"})
        priority += 1
    # Lost customers reactivation
    lost_sub = rfm[rfm["Segment"]=="Lost Customers"]
    if len(lost_sub) > 0:
        recs.append({"priority": priority, "segment": "Lost Customers",
            "color": "#94a3b8", "icon": "💔",
            "title": f"One final reactivation push for {len(lost_sub)} Lost Customers",
            "description": f"Send a single high-incentive email (20% off). If no engagement within 14 days, suppress from active lists to protect email deliverability.",
            "action": "Send Reactivation Email", "impact": "Low"})
    return jsonify({"recommendations": recs, "total": len(recs)})



if __name__=="__main__":
    print("[*] Starting CustIntel™ — Customer Intelligence Platform …")
    df=generate_ecommerce_data(num_customers=300, num_orders=1800)
    _run(df,"CustomerID","OrderDate","Amount","OrderID","Sample Dataset")
    print(f"[✓] {len(_state['rfm'])} customers segmented and ready.")
    print("[✓] Open http://127.0.0.1:5000")
    app.run(debug=False, port=5000, use_reloader=False)
