# =============================================================================
# rfm_engine.py  —  Core RFM + CLV + Churn + Cohort analytics engine
# =============================================================================
from __future__ import annotations
import warnings
from dataclasses import dataclass, field
from typing import Optional
import pandas as pd
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Segment definitions
# ---------------------------------------------------------------------------
SEGMENT_RULES = [
    ("Champions",            13, 15, "#6ee7b7", "🏆", 1),
    ("Loyal Customers",      10, 12, "#60a5fa", "⭐", 2),
    ("Potential Loyalists",   7,  9, "#fbbf24", "🌱", 3),
    ("At Risk",               4,  6, "#f87171", "⚠️",  4),
    ("Lost Customers",        3,  3, "#94a3b8", "💔", 5),
]
SEGMENT_META = {s[0]: {"color": s[3], "icon": s[4], "priority": s[5]} for s in SEGMENT_RULES}
SEGMENT_ORDER = [s[0] for s in SEGMENT_RULES]

MARKETING_ACTIONS = {
    "Champions":           "Enroll in VIP loyalty tier. Offer early access to new launches. Ask for reviews & referrals — they love your brand.",
    "Loyal Customers":     "Introduce a points/cashback scheme. Run a referral program with mutual rewards. Send personalised thank-you emails.",
    "Potential Loyalists": "Send targeted offers based on purchase history. Nudge with 'You might also like…' emails. Give a small discount on next order.",
    "At Risk":             "Launch a win-back campaign within 7 days. Offer a time-limited 15% discount code. Survey them to learn why they went quiet.",
    "Lost Customers":      "One final reactivation email with a strong incentive. If no response, suppress from active lists to protect deliverability.",
}

CAMPAIGN_CALENDAR = {
    "Champions":           [("Day 1",  "Welcome to VIP Club — exclusive benefits inside"),
                            ("Day 7",  "Early access: new arrivals just for you"),
                            ("Day 21", "Refer a friend, earn $20 credit"),
                            ("Day 30", "Your monthly VIP digest")],
    "Loyal Customers":     [("Day 1",  "You've earned Loyalty Points — here's your balance"),
                            ("Day 10", "Unlock Silver tier — you're almost there"),
                            ("Day 20", "Recommend us and get $10 off your next order")],
    "Potential Loyalists": [("Day 1",  "You might also love these picks"),
                            ("Day 8",  "10% off your next purchase — valid 7 days"),
                            ("Day 20", "Back in stock: items from your last browse")],
    "At Risk":             [("Day 1",  "We miss you — here's 15% off, no minimum"),
                            ("Day 7",  "Last chance: your discount expires Sunday"),
                            ("Day 14", "Quick survey: how can we do better?")],
    "Lost Customers":      [("Day 1",  "It's been a while — 20% off to welcome you back"),
                            ("Day 14", "Final reminder: your reactivation offer expires soon")],
}

# ---------------------------------------------------------------------------
# Data quality report
# ---------------------------------------------------------------------------
@dataclass
class DataQualityReport:
    total_rows: int = 0
    duplicate_orders: int = 0
    missing_customer: int = 0
    missing_date: int = 0
    missing_amount: int = 0
    negative_amounts: int = 0
    rows_after_cleaning: int = 0
    unique_customers: int = 0
    date_min: str = ""
    date_max: str = ""
    amount_min: float = 0.0
    amount_max: float = 0.0
    amount_mean: float = 0.0
    completeness_pct: float = 100.0
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}

# ---------------------------------------------------------------------------
# Main RFM Engine
# ---------------------------------------------------------------------------
class RFMEngine:
    def __init__(self, analysis_date: Optional[pd.Timestamp] = None, n_quantiles: int = 5):
        self.analysis_date = analysis_date or pd.Timestamp.now().normalize()
        self.n_quantiles   = n_quantiles
        self._raw:          Optional[pd.DataFrame] = None
        self._rfm:          Optional[pd.DataFrame] = None
        self._cohort:       Optional[pd.DataFrame] = None
        self.quality_report = DataQualityReport()

    # ------------------------------------------------------------------ public
    def load_dataframe(self, df: pd.DataFrame, customer_col: str, date_col: str,
                       value_col: str, order_id_col: Optional[str] = None) -> "RFMEngine":
        rename = {customer_col: "customer_id", date_col: "order_date", value_col: "order_value"}
        if order_id_col:
            rename[order_id_col] = "order_id"
        self._raw = self._clean(df.rename(columns=rename).copy())
        return self

    def run(self) -> pd.DataFrame:
        if self._raw is None:
            raise RuntimeError("Call load_dataframe() first.")
        rfm = self._calc_rfm()
        rfm = self._score(rfm)
        rfm = self._segment(rfm)
        rfm = self._add_clv(rfm)
        rfm = self._add_churn_score(rfm)
        self._rfm = rfm
        self._cohort = self._calc_cohort()
        return rfm.copy()

    @property
    def rfm(self) -> pd.DataFrame:
        if self._rfm is None: raise RuntimeError("Call run() first.")
        return self._rfm.copy()

    @property
    def cohort(self) -> Optional[pd.DataFrame]:
        return self._cohort

    # ----------------------------------------------------------------- private
    def _clean(self, df: pd.DataFrame) -> pd.DataFrame:
        qr = self.quality_report
        qr.total_rows = len(df)
        before = len(df); df = df.drop_duplicates(); qr.duplicate_orders = before - len(df)
        qr.missing_customer = int(df["customer_id"].isna().sum())
        qr.missing_date     = int(df["order_date"].isna().sum())
        qr.missing_amount   = int(df["order_value"].isna().sum())
        df = df.dropna(subset=["customer_id", "order_date", "order_value"])
        df["order_date"]  = pd.to_datetime(df["order_date"], errors="coerce")
        df = df.dropna(subset=["order_date"])
        # Strip currency symbols and commas from amount column
        if df["order_value"].dtype == object:
            df["order_value"] = df["order_value"].astype(str).str.replace(r"[^\d.\-]", "", regex=True)
        df["order_value"] = pd.to_numeric(df["order_value"], errors="coerce")
        df = df.dropna(subset=["order_value"])
        neg = int((df["order_value"] <= 0).sum())
        qr.negative_amounts = neg
        if neg: qr.warnings.append(f"{neg} rows with zero/negative amounts removed.")
        df = df[df["order_value"] > 0]
        latest = df["order_date"].max()
        if latest > self.analysis_date:
            self.analysis_date = latest + pd.Timedelta(days=1)
            qr.warnings.append(f"Analysis date auto-set to {self.analysis_date.date()}.")
        qr.rows_after_cleaning = len(df)
        qr.unique_customers    = df["customer_id"].nunique()
        qr.date_min            = str(df["order_date"].min().date())
        qr.date_max            = str(df["order_date"].max().date())
        qr.amount_min          = round(float(df["order_value"].min()), 2)
        qr.amount_max          = round(float(df["order_value"].max()), 2)
        qr.amount_mean         = round(float(df["order_value"].mean()), 2)
        qr.completeness_pct    = round(qr.rows_after_cleaning / qr.total_rows * 100, 1) if qr.total_rows else 0
        if qr.unique_customers < 10:
            qr.warnings.append("Fewer than 10 unique customers — quintile bins may be unreliable.")
        return df.reset_index(drop=True)

    def _calc_rfm(self) -> pd.DataFrame:
        df = self._raw
        rfm = (df.groupby("customer_id")
               .agg(LastOrderDate=("order_date","max"), Frequency=("order_date","count"),
                    Monetary=("order_value","sum"), FirstOrderDate=("order_date","min"))
               .reset_index().rename(columns={"customer_id":"CustomerID"}))
        rfm["Recency"]  = (self.analysis_date - rfm["LastOrderDate"]).dt.days
        rfm["Monetary"] = rfm["Monetary"].round(2)
        rfm["Tenure"]   = (rfm["LastOrderDate"] - rfm["FirstOrderDate"]).dt.days
        return rfm[["CustomerID","Recency","Frequency","Monetary","Tenure"]]

    def _score(self, rfm: pd.DataFrame) -> pd.DataFrame:
        q  = self.n_quantiles
        ld = list(range(q, 0, -1)); la = list(range(1, q+1))
        rfm["R_Score"] = pd.qcut(rfm["Recency"], q=q, labels=ld, duplicates="drop").astype(int)
        rfm["F_Score"] = pd.qcut(rfm["Frequency"].rank(method="first"), q=q, labels=la, duplicates="drop").astype(int)
        rfm["M_Score"] = pd.qcut(rfm["Monetary"].rank(method="first"),  q=q, labels=la, duplicates="drop").astype(int)
        rfm["RFM_Score"] = rfm["R_Score"].astype(str)+rfm["F_Score"].astype(str)+rfm["M_Score"].astype(str)
        rfm["RFM_Total"] = rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]
        return rfm

    def _segment(self, rfm: pd.DataFrame) -> pd.DataFrame:
        def label(t):
            for name, lo, hi, *_ in SEGMENT_RULES:
                if lo <= t <= hi: return name
            return "Lost Customers"
        rfm["Segment"] = rfm["RFM_Total"].apply(label)
        return rfm

    def _add_clv(self, rfm: pd.DataFrame) -> pd.DataFrame:
        """
        Simple CLV estimate: avg_order_value * purchase_frequency * avg_lifespan_years
        purchase_frequency = orders per year (annualised from tenure)
        avg_lifespan = driven by recency score (higher R = longer expected life)
        """
        avg_order = rfm["Monetary"] / rfm["Frequency"].clip(lower=1)
        days_active = rfm["Tenure"].clip(lower=1)
        freq_per_year = (rfm["Frequency"] / days_active * 365).clip(lower=0.1, upper=52)
        # Expected lifespan in years based on recency score (1–5 → 0.5–3 years)
        lifespan_years = (rfm["R_Score"] * 0.5).clip(lower=0.5, upper=3.0)
        rfm["CLV_1Y"]  = (avg_order * freq_per_year * 1).round(2)
        rfm["CLV_3Y"]  = (avg_order * freq_per_year * lifespan_years).round(2)
        return rfm

    def _add_churn_score(self, rfm: pd.DataFrame) -> pd.DataFrame:
        """
        Gradient-boosting churn classifier trained on RFM scores.
        Label: churn = 1 if R_Score <= 2 (hasn't bought in a long time).
        Returns a 0-100 churn probability per customer.
        """
        features = ["R_Score","F_Score","M_Score","RFM_Total","Recency","Frequency","Monetary"]
        X = rfm[features].values
        y = (rfm["R_Score"] <= 2).astype(int).values
        if y.sum() < 2 or (1 - y).sum() < 2:
            rfm["ChurnRisk"] = (rfm["R_Score"] <= 2).astype(int) * 80
            rfm["ChurnLabel"] = rfm["ChurnRisk"].apply(lambda v: "High" if v >= 60 else ("Medium" if v >= 30 else "Low"))
            return rfm
        pipe = Pipeline([("scaler", StandardScaler()),
                         ("clf", GradientBoostingClassifier(n_estimators=80, max_depth=3, random_state=42))])
        pipe.fit(X, y)
        proba = pipe.predict_proba(X)[:, 1]
        rfm["ChurnRisk"]  = (proba * 100).round(1)
        rfm["ChurnLabel"] = rfm["ChurnRisk"].apply(
            lambda v: "High" if v >= 60 else ("Medium" if v >= 30 else "Low"))
        return rfm

    # ----------------------------------------------------------------- new methods
    def get_customer_profile(self, customer_id: str) -> Optional[dict]:
        """Return full 360 profile for a single customer."""
        if self._rfm is None or self._raw is None:
            return None
        cid = str(customer_id)
        row = self._rfm[self._rfm["CustomerID"].astype(str) == cid]
        if row.empty:
            return None
        r = row.iloc[0].to_dict()
        orders = self._raw[self._raw["customer_id"].astype(str) == cid].copy()
        orders["order_date"] = orders["order_date"].astype(str)
        orders_list = orders[["order_date","order_value"]].sort_values("order_date",ascending=False).to_dict(orient="records")
        action = MARKETING_ACTIONS.get(r.get("Segment",""), "")
        for k in ["CLV_1Y","CLV_3Y","Monetary","Recency","Frequency","RFM_Total","ChurnRisk","R_Score","F_Score","M_Score"]:
            if k in r:
                try: r[k] = round(float(r[k]), 2)
                except: pass
        return {"profile": r, "orders": orders_list, "action": action,
                "total_orders": len(orders_list), "color": SEGMENT_META.get(r.get("Segment",""),{}).get("color","#718096"),
                "icon": SEGMENT_META.get(r.get("Segment",""),{}).get("icon","❓")}

    def revenue_forecast(self) -> dict:
        """Linear regression forecast of next 3 months."""
        if self._raw is None:
            return {}
        from sklearn.linear_model import LinearRegression
        df = self._raw.copy()
        df["month"] = df["order_date"].dt.to_period("M")
        monthly = df.groupby("month")["order_value"].sum().reset_index()
        monthly.columns = ["month","revenue"]
        monthly = monthly.sort_values("month").tail(18)
        if len(monthly) < 3:
            return {"error": "Not enough monthly data for forecast."}
        monthly["t"] = range(len(monthly))
        X = monthly["t"].values.reshape(-1,1)
        y = monthly["revenue"].values
        from sklearn.linear_model import LinearRegression
        model = LinearRegression().fit(X, y)
        last_t = monthly["t"].max()
        future_t = [last_t+1, last_t+2, last_t+3]
        last_month = monthly["month"].iloc[-1]
        future_months = [(last_month + i).strftime("%Y-%m") for i in [1,2,3]]
        forecast_vals = model.predict(np.array(future_t).reshape(-1,1)).tolist()
        slope = float(model.coef_[0])
        avg_rev = float(y.mean()) if y.mean() != 0 else 1
        growth_rate = round(slope / avg_rev * 100, 2)
        trend = "up" if slope > 0 else "down"
        actuals = [{"month": str(r["month"]), "revenue": round(float(r["revenue"]),2)}
                   for _, r in monthly.iterrows()]
        return {"actuals": actuals,
                "forecast": [{"month": m, "revenue": round(max(0,v),2)}
                              for m, v in zip(future_months, forecast_vals)],
                "trend": trend, "growth_rate": growth_rate, "slope": round(slope,2)}

    def geo_analytics(self) -> dict:
        """Top cities by revenue (requires 'city' column in raw data)."""
        if self._raw is None or "city" not in self._raw.columns:
            return {"available": False}
        df = self._raw.copy()
        rfm = self._rfm
        # merge segment/rfm info
        merged = df.merge(rfm[["CustomerID","Segment","RFM_Total"]].rename(columns={"CustomerID":"customer_id"}),
                          on="customer_id", how="left")
        city_rev = merged.groupby("city")["order_value"].sum().nlargest(10).reset_index()
        city_rev.columns = ["city","revenue"]
        city_avg_rfm = merged.groupby("city")["RFM_Total"].mean().round(1)
        city_rev["avg_rfm"] = city_rev["city"].map(city_avg_rfm).fillna(0).round(1)
        seg_dist = merged.groupby(["city","Segment"]).size().reset_index(name="count")
        return {"available": True,
                "top_cities": city_rev.to_dict(orient="records"),
                "segment_by_city": seg_dist.to_dict(orient="records")}

    def category_analytics(self) -> dict:
        """Category analytics (requires 'category' or 'product_category' column)."""
        if self._raw is None:
            return {"available": False}
        col = None
        for c in ["category","product_category","Category","ProductCategory"]:
            if c in self._raw.columns:
                col = c; break
        if col is None:
            return {"available": False}
        df = self._raw.copy()
        df["cat"] = df[col]
        cat_rev   = df.groupby("cat")["order_value"].sum().nlargest(10).reset_index()
        cat_rev.columns = ["category","revenue"]
        cat_aov   = df.groupby("cat")["order_value"].mean().round(2)
        cat_freq  = df.groupby("customer_id")["cat"].value_counts().reset_index(name="count")
        cat_freq2 = cat_freq.groupby("cat")["count"].mean().round(2)
        cat_rev["avg_order_value"] = cat_rev["category"].map(cat_aov).fillna(0).round(2)
        cat_rev["avg_purchase_freq"] = cat_rev["category"].map(cat_freq2).fillna(0).round(2)
        return {"available": True, "categories": cat_rev.to_dict(orient="records")}

    def segment_migration(self) -> dict:
        """Simulate segment migration between first-half and second-half of date range."""
        if self._raw is None:
            return {}
        df = self._raw.copy()
        mid = df["order_date"].min() + (df["order_date"].max() - df["order_date"].min()) / 2
        df1 = df[df["order_date"] <= mid]
        df2 = df[df["order_date"] > mid]
        if df1.empty or df2.empty:
            return {"error": "Not enough date range for migration analysis."}
        def quick_rfm(data, analysis_dt):
            r = data.groupby("customer_id").agg(
                LastDate=("order_date","max"), Frequency=("order_date","count"),
                Monetary=("order_value","sum")).reset_index()
            r["Recency"] = (analysis_dt - r["LastDate"]).dt.days
            for score_col, base_col, ascending in [("R_Score","Recency",False),("F_Score","Frequency",True),("M_Score","Monetary",True)]:
                labels = [5,4,3,2,1] if not ascending else [1,2,3,4,5]
                try:
                    r[score_col] = pd.qcut(r[base_col].rank(method="first"), q=5, labels=labels, duplicates="drop").astype(int)
                except Exception:
                    r[score_col] = 3
            r["RFM_Total"] = r["R_Score"] + r["F_Score"] + r["M_Score"]
            def seg(t):
                for name,lo,hi,*_ in SEGMENT_RULES:
                    if lo<=t<=hi: return name
                return "Lost Customers"
            r["Segment"] = r["RFM_Total"].apply(seg)
            return r[["customer_id","Segment"]]
        try:
            s1 = quick_rfm(df1, mid)
            s2 = quick_rfm(df2, df["order_date"].max() + pd.Timedelta(days=1))
            merged = s1.merge(s2, on="customer_id", suffixes=("_before","_after"))
            flow = merged.groupby(["Segment_before","Segment_after"]).size().reset_index(name="count")
            return {"flows": flow.to_dict(orient="records"),
                    "period1_end": str(mid.date()),
                    "period2_end": str(df["order_date"].max().date())}
        except Exception as ex:
            return {"error": str(ex)}

    def health_score(self) -> int:
        """Calculate 0-100 customer base health score."""
        if self._rfm is None:
            return 0
        rfm = self._rfm
        total = len(rfm)
        if total == 0:
            return 0
        vc = rfm["Segment"].value_counts()
        champ_pct   = vc.get("Champions",0) / total * 100
        loyal_pct   = vc.get("Loyal Customers",0) / total * 100
        at_risk_pct = vc.get("At Risk",0) / total * 100
        lost_pct    = vc.get("Lost Customers",0) / total * 100
        avg_rfm     = float(rfm["RFM_Total"].mean())
        # champions: up to 40 pts (max at 30%+)
        s_champ  = min(40, champ_pct / 30 * 40)
        # loyal bonus: up to 15 pts
        s_loyal  = min(15, loyal_pct / 30 * 15)
        # at-risk/lost penalty: up to -30 pts
        s_risk   = max(-30, -(at_risk_pct + lost_pct) / 50 * 30)
        # avg RFM: up to 25 pts (max=15)
        s_rfm    = min(25, avg_rfm / 15 * 25)
        score = 50 + s_champ + s_loyal + s_risk + (s_rfm - 12.5)
        return max(0, min(100, round(score)))

    def _calc_cohort(self) -> pd.DataFrame:
        """Monthly cohort retention matrix."""
        df = self._raw.copy()
        df["CohortMonth"]  = df.groupby("customer_id")["order_date"].transform("min").dt.to_period("M")
        df["OrderMonth"]   = df["order_date"].dt.to_period("M")
        df["CohortIndex"]  = (df["OrderMonth"] - df["CohortMonth"]).apply(lambda x: x.n)
        cohort = (df.groupby(["CohortMonth","CohortIndex"])["customer_id"]
                  .nunique().reset_index())
        cohort_pivot = cohort.pivot(index="CohortMonth", columns="CohortIndex", values="customer_id")
        cohort_size  = cohort_pivot[0]
        retention    = cohort_pivot.divide(cohort_size, axis=0).round(3) * 100
        return retention
