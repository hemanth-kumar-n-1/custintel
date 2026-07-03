"""
RFM Customer Segmentation Project
===================================
Industry use case: E-Commerce Customer Analytics
Mimics real analyst work at companies like Flipkart, Nykaa, Meesho

What this script does:
  1. Generates a realistic e-commerce dataset (1000 customers, 5000 orders)
  2. Calculates RFM scores for each customer
  3. Segments customers into 5 business groups
  4. Visualizes the segments with charts
  5. Prints business insights and recommendations

RFM stands for:
  R = Recency   → How recently did the customer buy?
  F = Frequency → How often do they buy?
  M = Monetary  → How much money do they spend?
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────
# STEP 1: CREATE A REALISTIC E-COMMERCE DATASET
# ─────────────────────────────────────────────
print("=" * 60)
print("  RFM CUSTOMER SEGMENTATION — E-COMMERCE ANALYTICS")
print("=" * 60)
print("\n[Step 1] Generating e-commerce transaction dataset...")

np.random.seed(42)

NUM_CUSTOMERS = 1000
NUM_ORDERS    = 5000
ANALYSIS_DATE = datetime(2024, 12, 31)   # snapshot date (end of year)

customer_ids = [f"CUST{str(i).zfill(4)}" for i in range(1, NUM_CUSTOMERS + 1)]
cities       = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai",
                "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Surat"]
categories   = ["Electronics", "Fashion", "Beauty", "Home & Kitchen",
                "Books", "Sports", "Grocery", "Toys"]

orders = []
for _ in range(NUM_ORDERS):
    customer = np.random.choice(customer_ids)
    days_ago = np.random.exponential(scale=120)       # most orders recent
    days_ago = min(days_ago, 365)
    order_date = ANALYSIS_DATE - timedelta(days=days_ago)
    amount = np.random.lognormal(mean=6.5, sigma=0.8) # realistic INR amounts
    amount = round(max(amount, 99), 2)
    orders.append({
        "customer_id": customer,
        "order_date":  order_date,
        "order_value": amount,
        "city":        np.random.choice(cities),
        "category":    np.random.choice(categories),
    })

df = pd.DataFrame(orders)
df["order_date"] = pd.to_datetime(df["order_date"])

print(f"   ✓ {len(df)} orders generated for {df['customer_id'].nunique()} customers")
print(f"   ✓ Date range: {df['order_date'].min().date()} → {df['order_date'].max().date()}")
print(f"   ✓ Avg order value: ₹{df['order_value'].mean():.0f}")


# ─────────────────────────────────────────────
# STEP 2: CALCULATE RFM VALUES
# ─────────────────────────────────────────────
print("\n[Step 2] Calculating RFM values per customer...")

rfm = df.groupby("customer_id").agg(
    last_order_date=("order_date", "max"),
    frequency      =("order_date", "count"),
    monetary       =("order_value", "sum"),
).reset_index()

# Recency = days since last purchase (lower = better)
rfm["recency"] = (ANALYSIS_DATE - rfm["last_order_date"]).dt.days

rfm = rfm[["customer_id", "recency", "frequency", "monetary"]]
rfm["monetary"] = rfm["monetary"].round(2)

print(f"\n   RFM Summary Stats:")
print(f"   {'Metric':<12} {'Min':>8} {'Mean':>10} {'Max':>10}")
print(f"   {'-'*42}")
print(f"   {'Recency':<12} {rfm['recency'].min():>8.0f} {rfm['recency'].mean():>10.1f} {rfm['recency'].max():>10.0f} days")
print(f"   {'Frequency':<12} {rfm['frequency'].min():>8.0f} {rfm['frequency'].mean():>10.1f} {rfm['frequency'].max():>10.0f} orders")
print(f"   {'Monetary':<12} ₹{rfm['monetary'].min():>7.0f} ₹{rfm['monetary'].mean():>9.0f} ₹{rfm['monetary'].max():>9.0f}")


# ─────────────────────────────────────────────
# STEP 3: SCORE EACH DIMENSION (1 to 5)
# ─────────────────────────────────────────────
print("\n[Step 3] Scoring R, F, M on a 1–5 scale...")

# For Recency: LOWER days = BETTER score (5 = bought very recently)
rfm["R_score"] = pd.qcut(rfm["recency"],    q=5, labels=[5, 4, 3, 2, 1]).astype(int)
# For Frequency and Monetary: HIGHER = BETTER score
rfm["F_score"] = pd.qcut(rfm["frequency"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm["M_score"] = pd.qcut(rfm["monetary"],   q=5, labels=[1, 2, 3, 4, 5]).astype(int)

rfm["RFM_score"] = rfm["R_score"] + rfm["F_score"] + rfm["M_score"]

print("   ✓ R score: 5 = bought in last few days, 1 = bought a year ago")
print("   ✓ F score: 5 = orders frequently, 1 = bought once")
print("   ✓ M score: 5 = high spender, 1 = low spender")


# ─────────────────────────────────────────────
# STEP 4: ASSIGN CUSTOMER SEGMENTS
# ─────────────────────────────────────────────
print("\n[Step 4] Assigning business segments...")

def assign_segment(row):
    r, f, m = row["R_score"], row["F_score"], row["M_score"]
    score   = row["RFM_score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    elif r >= 3 and f >= 3 and score >= 10:
        return "Loyal Customers"
    elif r >= 4 and f <= 2:
        return "New Customers"
    elif r <= 2 and f >= 3 and m >= 3:
        return "At-Risk"
    else:
        return "Lost / Inactive"

rfm["Segment"] = rfm.apply(assign_segment, axis=1)

segment_summary = rfm.groupby("Segment").agg(
    count    =("customer_id", "count"),
    avg_recency  =("recency",   "mean"),
    avg_frequency=("frequency", "mean"),
    avg_monetary =("monetary",  "mean"),
    total_revenue=("monetary",  "sum"),
).round(1).reset_index()

segment_summary["revenue_share_%"] = (
    segment_summary["total_revenue"] / segment_summary["total_revenue"].sum() * 100
).round(1)

print("\n   SEGMENT BREAKDOWN:")
print(f"   {'Segment':<20} {'Customers':>10} {'Avg Spend':>12} {'Revenue Share':>14}")
print(f"   {'-'*58}")
for _, row in segment_summary.iterrows():
    print(f"   {row['Segment']:<20} {row['count']:>10} ₹{row['avg_monetary']:>10.0f} {row['revenue_share_%']:>13.1f}%")


# ─────────────────────────────────────────────
# STEP 5: VISUALIZATIONS
# ─────────────────────────────────────────────
print("\n[Step 5] Building charts...")

COLORS = {
    "Champions":       "#1D9E75",
    "Loyal Customers": "#378ADD",
    "New Customers":   "#7F77DD",
    "At-Risk":         "#EF9F27",
    "Lost / Inactive": "#E24B4A",
}

fig = plt.figure(figsize=(18, 14))
fig.patch.set_facecolor("#F8F9FA")
fig.suptitle("RFM Customer Segmentation — E-Commerce Analytics Dashboard",
             fontsize=18, fontweight="bold", color="#1a1a1a", y=0.98)

axes = [
    fig.add_subplot(3, 3, 1),
    fig.add_subplot(3, 3, 2),
    fig.add_subplot(3, 3, 3),
    fig.add_subplot(3, 3, 4),
    fig.add_subplot(3, 3, 5),
    fig.add_subplot(3, 3, 6),
    fig.add_subplot(3, 1, 3),
]

seg_counts  = rfm["Segment"].value_counts()
seg_colors  = [COLORS[s] for s in seg_counts.index]

# Chart 1 – Pie chart
ax = axes[0]
wedges, texts, autotexts = ax.pie(
    seg_counts.values, labels=seg_counts.index,
    colors=seg_colors, autopct="%1.1f%%",
    startangle=140, pctdistance=0.8,
    wedgeprops={"linewidth": 1.5, "edgecolor": "white"}
)
for t in texts:    t.set_fontsize(8)
for t in autotexts: t.set_fontsize(8); t.set_color("white"); t.set_fontweight("bold")
ax.set_title("Customer distribution by segment", fontsize=11, fontweight="bold", pad=10)

# Chart 2 – Revenue share bar
ax = axes[1]
rev_seg = segment_summary.sort_values("revenue_share_%", ascending=True)
bars = ax.barh(rev_seg["Segment"], rev_seg["revenue_share_%"],
               color=[COLORS[s] for s in rev_seg["Segment"]], edgecolor="white", linewidth=0.5)
for bar, val in zip(bars, rev_seg["revenue_share_%"]):
    ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
            f"{val:.1f}%", va="center", fontsize=9, fontweight="bold")
ax.set_title("Revenue share by segment", fontsize=11, fontweight="bold")
ax.set_xlabel("Revenue share (%)")
ax.set_xlim(0, rev_seg["revenue_share_%"].max() + 8)
ax.spines[["top","right"]].set_visible(False)
ax.set_facecolor("#F8F9FA")

# Chart 3 – Avg spend
ax = axes[2]
spend_seg = segment_summary.sort_values("avg_monetary", ascending=False)
bars = ax.bar(spend_seg["Segment"], spend_seg["avg_monetary"],
              color=[COLORS[s] for s in spend_seg["Segment"]], edgecolor="white", linewidth=0.5)
for bar, val in zip(bars, spend_seg["avg_monetary"]):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 50,
            f"₹{val:.0f}", ha="center", fontsize=8, fontweight="bold")
ax.set_title("Average spend per customer", fontsize=11, fontweight="bold")
ax.set_ylabel("Avg spend (₹)")
ax.tick_params(axis="x", labelsize=7, rotation=15)
ax.spines[["top","right"]].set_visible(False)
ax.set_facecolor("#F8F9FA")

# Chart 4 – Recency distribution
ax = axes[3]
for seg, grp in rfm.groupby("Segment"):
    ax.hist(grp["recency"], bins=20, alpha=0.6, label=seg, color=COLORS[seg])
ax.set_title("Recency distribution by segment", fontsize=11, fontweight="bold")
ax.set_xlabel("Days since last order")
ax.set_ylabel("Number of customers")
ax.spines[["top","right"]].set_visible(False)
ax.set_facecolor("#F8F9FA")

# Chart 5 – Frequency vs Monetary scatter
ax = axes[4]
for seg, grp in rfm.groupby("Segment"):
    ax.scatter(grp["frequency"], grp["monetary"], alpha=0.5,
               color=COLORS[seg], label=seg, s=25)
ax.set_title("Frequency vs. monetary value", fontsize=11, fontweight="bold")
ax.set_xlabel("Order frequency")
ax.set_ylabel("Total spend (₹)")
ax.spines[["top","right"]].set_visible(False)
ax.set_facecolor("#F8F9FA")

# Chart 6 – RFM score distribution
ax = axes[5]
rfm_score_seg = rfm.groupby(["RFM_score","Segment"]).size().reset_index(name="count")
for seg in COLORS:
    sub = rfm_score_seg[rfm_score_seg["Segment"] == seg]
    ax.bar(sub["RFM_score"], sub["count"], label=seg, color=COLORS[seg], alpha=0.85)
ax.set_title("RFM score distribution", fontsize=11, fontweight="bold")
ax.set_xlabel("RFM total score (3 = lowest, 15 = highest)")
ax.set_ylabel("Customer count")
ax.spines[["top","right"]].set_visible(False)
ax.set_facecolor("#F8F9FA")

# Chart 7 – Segment KPI table
ax = axes[6]
ax.axis("off")
tbl_data = []
for _, row in segment_summary.sort_values("total_revenue", ascending=False).iterrows():
    action = {
        "Champions":       "Reward with loyalty program, early access to sales",
        "Loyal Customers": "Upsell premium products, send exclusive offers",
        "New Customers":   "Send onboarding email, first-repeat-purchase discount",
        "At-Risk":         "Win-back campaign: 'We miss you' + 20% off coupon",
        "Lost / Inactive": "Reactivation email or remove from active list",
    }[row["Segment"]]
    tbl_data.append([
        row["Segment"],
        f"{row['count']:.0f}",
        f"₹{row['avg_monetary']:.0f}",
        f"{row['revenue_share_%']:.1f}%",
        action,
    ])

col_labels = ["Segment", "Customers", "Avg Spend", "Revenue %", "Recommended Action"]
tbl = ax.table(
    cellText=tbl_data, colLabels=col_labels,
    loc="center", cellLoc="left"
)
tbl.auto_set_font_size(False)
tbl.set_fontsize(9)
tbl.scale(1, 1.8)

for (r, c), cell in tbl.get_celld().items():
    cell.set_edgecolor("#E0E0E0")
    if r == 0:
        cell.set_facecolor("#2C2C2A")
        cell.set_text_props(color="white", fontweight="bold")
    elif r % 2 == 0:
        cell.set_facecolor("#F1F1F1")
    else:
        cell.set_facecolor("white")
    if c == 0 and r > 0:
        seg_name = tbl_data[r-1][0]
        cell.set_facecolor(COLORS.get(seg_name, "white"))
        cell.set_text_props(color="white", fontweight="bold")

ax.set_title("Segment summary and business actions", fontsize=11, fontweight="bold", pad=12)

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig("/mnt/user-data/outputs/rfm_dashboard.png", dpi=150, bbox_inches="tight",
            facecolor=fig.get_facecolor())
plt.close()
print("   ✓ Dashboard saved")


# ─────────────────────────────────────────────
# STEP 6: EXPORT DATA
# ─────────────────────────────────────────────
rfm.to_csv("/mnt/user-data/outputs/rfm_scores.csv", index=False)
print("   ✓ RFM scores exported to rfm_scores.csv")


# ─────────────────────────────────────────────
# STEP 7: BUSINESS INSIGHTS REPORT
# ─────────────────────────────────────────────
total_rev = rfm["monetary"].sum()
champs    = rfm[rfm["Segment"] == "Champions"]
at_risk   = rfm[rfm["Segment"] == "At-Risk"]

print("\n" + "=" * 60)
print("  BUSINESS INSIGHTS REPORT")
print("=" * 60)

print(f"""
EXECUTIVE SUMMARY
─────────────────
Total customers analysed : {len(rfm):,}
Total revenue (period)   : ₹{total_rev:,.0f}
Analysis date            : {ANALYSIS_DATE.date()}

KEY FINDINGS
────────────
1. CHAMPIONS ({len(champs)} customers — {len(champs)/len(rfm)*100:.1f}% of base)
   → Generate ₹{champs['monetary'].sum():,.0f} ({champs['monetary'].sum()/total_rev*100:.1f}% of total revenue)
   → Average spend: ₹{champs['monetary'].mean():,.0f} per customer
   → Action: Enroll in a loyalty program. They are your brand ambassadors.
     Offer early access to new collections or exclusive member pricing.

2. AT-RISK CUSTOMERS ({len(at_risk)} customers)
   → These were once good customers but haven't bought recently.
   → Avg days since last order: {at_risk['recency'].mean():.0f} days
   → Revenue at risk: ₹{at_risk['monetary'].sum():,.0f}
   → Action: Launch a win-back campaign within 7 days.
     Subject line: "We miss you! Here's 20% off just for you."
     If they don't respond in 30 days → move to Lost bucket.

3. NEW CUSTOMERS ({rfm[rfm["Segment"]=="New Customers"].shape[0]} customers)
   → Bought recently but only once or twice.
   → Critical window: get them to order a second time within 30 days.
   → Action: Send a "Complete your look" or "You might also like" email
     within 48 hours of first delivery. Second purchase dramatically
     increases lifetime retention.

REVENUE CONCENTRATION RISK
───────────────────────────
Top 20% of customers generate {rfm.nlargest(int(len(rfm)*0.2), 'monetary')['monetary'].sum()/total_rev*100:.1f}% of revenue.
This is {'high' if rfm.nlargest(int(len(rfm)*0.2), 'monetary')['monetary'].sum()/total_rev > 0.6 else 'manageable'} concentration —
focus on growing the Loyal and New segments to reduce dependency.

RECOMMENDED PRIORITY ACTIONS (next 30 days)
─────────────────────────────────────────────
  Priority 1 → Win-back At-Risk customers (highest ROI campaign)
  Priority 2 → Second-purchase nudge for New Customers
  Priority 3 → Loyalty reward for Champions (protect your revenue base)
  Priority 4 → Reactivation email for Lost/Inactive (low cost, some recovery)
""")

print("=" * 60)
print("  PROJECT COMPLETE — files saved to outputs folder")
print("=" * 60)
