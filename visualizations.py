# =============================================================================
# visualizations.py
# Step 10: Create 4 charts from the RFM segments data.
#
# Charts produced:
#   1. Bar chart  — number of customers per segment
#   2. Box plot   — Recency distribution per segment
#   3. Box plot   — Monetary distribution per segment
#   4. Heatmap    — average R, F, M score by segment
#
# Each chart is saved as a PNG file AND displayed on screen.
# =============================================================================

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

# Apply a clean seaborn theme globally so all charts look consistent
sns.set_theme(style="whitegrid", palette="Set2")


# =============================================================================
# Helper — load the RFM segments CSV
# =============================================================================

def load_rfm(filepath: str = "rfm_segments.csv") -> pd.DataFrame:
    """Load the RFM segments file produced by rfm_analysis.py."""
    rfm = pd.read_csv(filepath)
    print(f"[✓] Loaded '{filepath}' — {len(rfm)} customers.")
    return rfm


# =============================================================================
# Chart 1 — Bar chart: customers per segment
# =============================================================================

def plot_customers_per_segment(rfm: pd.DataFrame,
                                output_file: str = "chart1_customers_per_segment.png") -> None:
    """
    Bar chart showing how many customers are in each segment.

    WHY? This gives a quick overview of your customer base distribution.
    A healthy business has many Champions and Loyal Customers.
    """

    # Count customers in each segment and sort by count (largest first)
    segment_counts = rfm["Segment"].value_counts().reset_index()
    segment_counts.columns = ["Segment", "Count"]

    # Define a consistent color for each segment so all charts match
    segment_order = ["Champions", "Loyal Customers",
                     "Potential Loyalists", "At Risk", "Lost Customers"]

    # Keep only segments that actually exist in the data
    segment_counts["Segment"] = pd.Categorical(
        segment_counts["Segment"], categories=segment_order, ordered=True
    )
    segment_counts = segment_counts.sort_values("Segment")

    fig, ax = plt.subplots(figsize=(10, 6))

    # Draw the bar chart; hue= colors each bar by segment
    sns.barplot(
        data=segment_counts,
        x="Segment",
        y="Count",
        hue="Segment",
        palette="Set2",
        legend=False,
        ax=ax,
        order=segment_order
    )

    # Add the exact count on top of each bar for easy reading
    for bar in ax.patches:
        height = bar.get_height()
        if height > 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2,  # x centre of bar
                height + 0.3,                         # slightly above bar
                f"{int(height)}",
                ha="center", va="bottom", fontsize=11, fontweight="bold"
            )

    ax.set_title("Customers per Segment", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Customer Segment", fontsize=13)
    ax.set_ylabel("Number of Customers", fontsize=13)
    ax.tick_params(axis="x", labelsize=11)

    plt.tight_layout()
    plt.savefig(output_file, dpi=150)
    print(f"[✓] Chart 1 saved to '{output_file}'")
    plt.show()
    plt.close()


# =============================================================================
# Chart 2 — Box plot: Recency distribution per segment
# =============================================================================

def plot_recency_by_segment(rfm: pd.DataFrame,
                             output_file: str = "chart2_recency_by_segment.png") -> None:
    """
    Box plot showing the spread of Recency values within each segment.

    WHY? It confirms that Champions/Loyal bought recently (low days)
    while At Risk/Lost bought a long time ago (high days).
    Lower recency = better.
    """

    segment_order = ["Champions", "Loyal Customers",
                     "Potential Loyalists", "At Risk", "Lost Customers"]

    fig, ax = plt.subplots(figsize=(11, 6))

    sns.boxplot(
        data=rfm,
        x="Segment",
        y="Recency",
        hue="Segment",
        order=segment_order,
        palette="Set2",
        legend=False,
        ax=ax,
        width=0.5,
        flierprops={"marker": "o", "markerfacecolor": "grey", "markersize": 4}
    )

    ax.set_title("Recency Distribution by Segment\n(lower days = more recent = better)",
                 fontsize=15, fontweight="bold", pad=15)
    ax.set_xlabel("Customer Segment", fontsize=13)
    ax.set_ylabel("Recency (days since last purchase)", fontsize=13)
    ax.tick_params(axis="x", labelsize=11)

    plt.tight_layout()
    plt.savefig(output_file, dpi=150)
    print(f"[✓] Chart 2 saved to '{output_file}'")
    plt.show()
    plt.close()


# =============================================================================
# Chart 3 — Box plot: Monetary distribution per segment
# =============================================================================

def plot_monetary_by_segment(rfm: pd.DataFrame,
                               output_file: str = "chart3_monetary_by_segment.png") -> None:
    """
    Box plot showing the spread of total spend within each segment.

    WHY? Champions should have the highest revenue contribution.
    This chart helps justify marketing budget allocation per segment.
    """

    segment_order = ["Champions", "Loyal Customers",
                     "Potential Loyalists", "At Risk", "Lost Customers"]

    fig, ax = plt.subplots(figsize=(11, 6))

    sns.boxplot(
        data=rfm,
        x="Segment",
        y="Monetary",
        hue="Segment",
        order=segment_order,
        palette="Set2",
        legend=False,
        ax=ax,
        width=0.5,
        flierprops={"marker": "o", "markerfacecolor": "grey", "markersize": 4}
    )

    # Format y-axis as dollar amounts
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))

    ax.set_title("Monetary Distribution by Segment\n(higher spend = more valuable)",
                 fontsize=15, fontweight="bold", pad=15)
    ax.set_xlabel("Customer Segment", fontsize=13)
    ax.set_ylabel("Total Spend (USD)", fontsize=13)
    ax.tick_params(axis="x", labelsize=11)

    plt.tight_layout()
    plt.savefig(output_file, dpi=150)
    print(f"[✓] Chart 3 saved to '{output_file}'")
    plt.show()
    plt.close()


# =============================================================================
# Chart 4 — Heatmap: average R, F, M score by segment
# =============================================================================

def plot_rfm_heatmap(rfm: pd.DataFrame,
                     output_file: str = "chart4_rfm_heatmap.png") -> None:
    """
    Heatmap showing the average R_Score, F_Score, M_Score per segment.

    WHY? A heatmap makes it instantly obvious which segments are strong (dark)
    or weak (light) on each dimension — great for presentations.
    """

    segment_order = ["Champions", "Loyal Customers",
                     "Potential Loyalists", "At Risk", "Lost Customers"]

    # Calculate mean scores per segment
    heatmap_data = (
        rfm.groupby("Segment")[["R_Score", "F_Score", "M_Score"]]
        .mean()
        .round(2)
        .reindex(segment_order)          # put rows in a logical order
    )

    # Rename columns for nicer axis labels
    heatmap_data.columns = ["Recency Score", "Frequency Score", "Monetary Score"]

    fig, ax = plt.subplots(figsize=(9, 6))

    sns.heatmap(
        heatmap_data,
        annot=True,           # write the actual number inside each cell
        fmt=".2f",            # 2 decimal places
        cmap="YlOrRd",        # yellow → orange → red colour scale
        linewidths=0.5,       # thin lines between cells for readability
        linecolor="white",
        vmin=1, vmax=5,       # fix color scale to the score range 1–5
        ax=ax,
        annot_kws={"size": 12, "weight": "bold"}
    )

    ax.set_title("Average RFM Scores by Segment\n(1 = worst, 5 = best)",
                 fontsize=15, fontweight="bold", pad=15)
    ax.set_xlabel("RFM Dimension", fontsize=13)
    ax.set_ylabel("Customer Segment", fontsize=13)
    ax.tick_params(axis="x", labelsize=11)
    ax.tick_params(axis="y", labelsize=11, rotation=0)

    plt.tight_layout()
    plt.savefig(output_file, dpi=150)
    print(f"[✓] Chart 4 saved to '{output_file}'")
    plt.show()
    plt.close()


# =============================================================================
# Entry point
# =============================================================================

if __name__ == "__main__":
    print("=" * 55)
    print("  STEP 10 — Generating Visualizations")
    print("=" * 55)

    # Load the pre-computed RFM segments
    rfm = load_rfm("rfm_segments.csv")

    # Chart 1: bar chart
    plot_customers_per_segment(rfm)

    # Chart 2: recency box plot
    plot_recency_by_segment(rfm)

    # Chart 3: monetary box plot
    plot_monetary_by_segment(rfm)

    # Chart 4: score heatmap
    plot_rfm_heatmap(rfm)

    print("\n[All 4 charts created and saved as PNG files.]")
