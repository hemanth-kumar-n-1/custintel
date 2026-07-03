# =============================================================================
# insights.py
# Step 11: Print a clear business insights summary based on the RFM segments.
#
# This file reads rfm_segments.csv and answers key business questions:
#   - Which segment is largest?
#   - Which generates the most revenue?
#   - Which needs urgent attention?
#   - What marketing action fits each segment?
# =============================================================================

import pandas as pd


# Define the recommended marketing action for every segment.
# Stored as a dictionary so it's easy to extend later.
MARKETING_ACTIONS = {
    "Champions": (
        "🏆  CHAMPIONS — Reward them!\n"
        "   → Invite to a VIP loyalty program with exclusive perks.\n"
        "   → Give early access to new products or sales.\n"
        "   → Ask for product reviews and referrals — they love your brand."
    ),
    "Loyal Customers": (
        "⭐  LOYAL CUSTOMERS — Deepen the relationship.\n"
        "   → Enrol them in a loyalty points / cashback scheme.\n"
        "   → Launch a referral program with mutual rewards.\n"
        "   → Send personalised 'thank you' emails highlighting their journey."
    ),
    "Potential Loyalists": (
        "🌱  POTENTIAL LOYALISTS — Nurture them.\n"
        "   → Send targeted personalised offers based on past purchases.\n"
        "   → Use gentle nudge emails: 'You might also like…'\n"
        "   → Offer a small discount on their next purchase to drive return."
    ),
    "At Risk": (
        "⚠️   AT RISK — Act now before you lose them.\n"
        "   → Launch a win-back email campaign: 'We miss you!'\n"
        "   → Offer a time-limited discount code (e.g. 15% off this week).\n"
        "   → Survey them to understand why they stopped buying."
    ),
    "Lost Customers": (
        "💔  LOST CUSTOMERS — Last chance or let go.\n"
        "   → Send one final reactivation email with a strong incentive.\n"
        "   → If no response, suppress from marketing lists to save budget.\n"
        "   → Analyse why they left to improve retention for others."
    ),
}


def load_rfm(filepath: str = "rfm_segments.csv") -> pd.DataFrame:
    """Load the RFM segments CSV file."""
    rfm = pd.read_csv(filepath)
    print(f"[✓] Loaded '{filepath}' — {len(rfm)} customers.\n")
    return rfm


def print_insights(rfm: pd.DataFrame) -> None:
    """
    Print a structured business insights report.

    We calculate key metrics from the data and pair them with
    actionable marketing recommendations for each segment.

    Parameters:
        rfm : the full RFM DataFrame with a Segment column
    """

    print("=" * 65)
    print("  STEP 11 — BUSINESS INSIGHTS REPORT")
    print("=" * 65)

    # ----------------------------------------------------------------
    # Q1: Which segment has the most customers?
    # ----------------------------------------------------------------
    segment_counts = rfm["Segment"].value_counts()
    largest_segment = segment_counts.idxmax()
    largest_count   = segment_counts.max()
    total_customers = len(rfm)

    print("\n📊  CUSTOMER DISTRIBUTION")
    print("-" * 45)
    for seg, count in segment_counts.items():
        pct = count / total_customers * 100
        bar = "█" * int(pct / 2)   # simple ASCII progress bar
        print(f"  {seg:<22} {count:>4} customers  ({pct:5.1f}%)  {bar}")

    print(f"\n  ➤ Largest segment : {largest_segment} ({largest_count} customers, "
          f"{largest_count / total_customers * 100:.1f}% of total)")

    # ----------------------------------------------------------------
    # Q2: Which segment generates the highest average revenue?
    # ----------------------------------------------------------------
    avg_monetary = rfm.groupby("Segment")["Monetary"].mean().round(2)
    top_revenue_segment = avg_monetary.idxmax()
    top_revenue_value   = avg_monetary.max()

    print("\n\n💰  AVERAGE REVENUE (MONETARY) BY SEGMENT")
    print("-" * 45)
    for seg, val in avg_monetary.sort_values(ascending=False).items():
        print(f"  {seg:<22}  avg spend = ${val:>8,.2f}")

    print(f"\n  ➤ Highest avg revenue : {top_revenue_segment} (${top_revenue_value:,.2f} avg spend)")

    # ----------------------------------------------------------------
    # Q3: Which segment needs immediate attention?
    # ----------------------------------------------------------------
    # "At Risk" customers are the most urgent — they were buyers but
    # are going quiet. They are recoverable if acted on quickly.
    at_risk_count = segment_counts.get("At Risk", 0)
    at_risk_pct   = at_risk_count / total_customers * 100 if total_customers else 0

    print(f"\n\n🚨  URGENT ATTENTION NEEDED")
    print("-" * 45)
    print(f"  'At Risk' has {at_risk_count} customers ({at_risk_pct:.1f}% of total).")
    print(f"  These customers USED to buy but have gone quiet recently.")
    print(f"  Without action, they will move into 'Lost Customers'.")
    print(f"  → Launch a win-back campaign IMMEDIATELY.")

    # ----------------------------------------------------------------
    # Q4: Marketing action recommendations
    # ----------------------------------------------------------------
    print("\n\n🎯  MARKETING ACTION RECOMMENDATIONS")
    print("=" * 65)

    # Print in a logical priority order
    for segment in ["Champions", "Loyal Customers",
                     "Potential Loyalists", "At Risk", "Lost Customers"]:
        if segment in MARKETING_ACTIONS:
            count = segment_counts.get(segment, 0)
            pct   = count / total_customers * 100 if total_customers else 0
            print(f"\n  [{count} customers | {pct:.1f}%]")
            print(f"  {MARKETING_ACTIONS[segment]}")

    # ----------------------------------------------------------------
    # Summary stats table
    # ----------------------------------------------------------------
    print("\n\n📋  FULL SEGMENT SUMMARY TABLE")
    print("=" * 65)
    summary = rfm.groupby("Segment").agg(
        Customers  =("CustomerID", "count"),
        Avg_Recency=("Recency",    "mean"),
        Avg_Freq   =("Frequency",  "mean"),
        Avg_Monetary=("Monetary",  "mean"),
        Avg_RFM_Total=("RFM_Total","mean"),
    ).round(1)

    # Reorder rows in a logical segment order
    order = ["Champions", "Loyal Customers",
             "Potential Loyalists", "At Risk", "Lost Customers"]
    summary = summary.reindex([s for s in order if s in summary.index])

    print(summary.to_string())
    print("\n" + "=" * 65)
    print("  END OF INSIGHTS REPORT")
    print("=" * 65)


# =============================================================================
# Entry point
# =============================================================================

if __name__ == "__main__":
    rfm = load_rfm("rfm_segments.csv")
    print_insights(rfm)
