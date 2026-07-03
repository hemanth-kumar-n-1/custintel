# =============================================================================
# rfm_analysis.py
# Steps 2 – 9: Load data, explore it, calculate RFM metrics, score them,
#              segment customers, and save the result.
#
# RFM stands for:
#   R = Recency   → how recently did the customer buy?
#   F = Frequency → how often do they buy?
#   M = Monetary  → how much do they spend in total?
#
# Customers with high R, F, and M scores are your most valuable customers.
# =============================================================================

import pandas as pd
import numpy as np


# =============================================================================
# STEP 2 — Load and explore the data
# =============================================================================

def load_and_explore(filepath: str = "ecommerce_data.csv") -> pd.DataFrame:
    """
    Load the CSV file and print a basic exploration summary.

    Parameters:
        filepath : path to the e-commerce CSV

    Returns:
        A cleaned DataFrame ready for RFM analysis.
    """

    print("=" * 55)
    print("  STEP 2 — Loading and Exploring the Data")
    print("=" * 55)

    # Load the CSV into a DataFrame
    df = pd.read_csv(filepath)

    # ---- First 10 rows -------------------------------------------------------
    print("\n[First 10 rows]")
    print(df.head(10).to_string())

    # ---- Data types ----------------------------------------------------------
    # This tells us whether dates are strings or actual date objects, etc.
    print("\n[Data types]")
    print(df.dtypes)

    # ---- Missing values ------------------------------------------------------
    # isnull().sum() counts how many NaN/None values exist in each column.
    print("\n[Missing values per column]")
    print(df.isnull().sum())

    # ---- Basic statistics ----------------------------------------------------
    # describe() gives count, mean, std, min, max for numeric columns.
    print("\n[Basic statistics — describe()]")
    print(df.describe())

    # ---- Convert OrderDate to a proper datetime type -------------------------
    # read_csv loads dates as plain strings by default.
    # pd.to_datetime() turns them into real date objects so we can do math.
    df["OrderDate"] = pd.to_datetime(df["OrderDate"])

    print(f"\n[✓] Data loaded successfully — {len(df)} rows, {df.shape[1]} columns.")
    return df


# =============================================================================
# STEP 3 — Calculate Recency
# =============================================================================

def calculate_recency(df: pd.DataFrame, analysis_date: pd.Timestamp) -> pd.DataFrame:
    """
    For each customer, find the date of their most recent order.
    Recency = number of days between that date and our analysis_date.

    Lower recency (fewer days) = more recently bought = BETTER.

    Parameters:
        df            : the main orders DataFrame
        analysis_date : the reference "today" date (2024-01-02)

    Returns:
        DataFrame with columns [CustomerID, Recency]
    """

    print("\n" + "=" * 55)
    print("  STEP 3 — Calculating Recency")
    print("=" * 55)

    # groupby CustomerID, then take the MAX (most recent) OrderDate per customer
    recency_df = (
        df.groupby("CustomerID")["OrderDate"]
        .max()                           # latest order date per customer
        .reset_index()
        .rename(columns={"OrderDate": "LastOrderDate"})
    )

    # Recency = how many days ago was the last purchase?
    # (analysis_date - LastOrderDate) gives a Timedelta; .dt.days converts to int
    recency_df["Recency"] = (analysis_date - recency_df["LastOrderDate"]).dt.days

    # Drop the intermediate LastOrderDate column; we only need the day count
    recency_df = recency_df[["CustomerID", "Recency"]]

    print("\n[Recency — first 10 rows]")
    print(recency_df.head(10).to_string())
    print(f"\n  Min recency : {recency_df['Recency'].min()} days")
    print(f"  Max recency : {recency_df['Recency'].max()} days")

    return recency_df


# =============================================================================
# STEP 4 — Calculate Frequency
# =============================================================================

def calculate_frequency(df: pd.DataFrame) -> pd.DataFrame:
    """
    For each customer, count the number of UNIQUE orders they placed.
    Using nunique (not count) in case the same OrderID appears more than once.

    Higher frequency = buys more often = BETTER.

    Parameters:
        df : the main orders DataFrame

    Returns:
        DataFrame with columns [CustomerID, Frequency]
    """

    print("\n" + "=" * 55)
    print("  STEP 4 — Calculating Frequency")
    print("=" * 55)

    frequency_df = (
        df.groupby("CustomerID")["OrderID"]
        .nunique()                        # count distinct OrderIDs per customer
        .reset_index()
        .rename(columns={"OrderID": "Frequency"})
    )

    print("\n[Frequency — first 10 rows]")
    print(frequency_df.head(10).to_string())
    print(f"\n  Min frequency : {frequency_df['Frequency'].min()} orders")
    print(f"  Max frequency : {frequency_df['Frequency'].max()} orders")

    return frequency_df


# =============================================================================
# STEP 5 — Calculate Monetary
# =============================================================================

def calculate_monetary(df: pd.DataFrame) -> pd.DataFrame:
    """
    For each customer, sum the total amount they have spent.

    Higher monetary value = more revenue for us = BETTER.

    Parameters:
        df : the main orders DataFrame

    Returns:
        DataFrame with columns [CustomerID, Monetary]
    """

    print("\n" + "=" * 55)
    print("  STEP 5 — Calculating Monetary")
    print("=" * 55)

    monetary_df = (
        df.groupby("CustomerID")["Amount"]
        .sum()                            # total spend per customer
        .reset_index()
        .rename(columns={"Amount": "Monetary"})
    )

    # Round to 2 decimal places for clean dollar amounts
    monetary_df["Monetary"] = monetary_df["Monetary"].round(2)

    print("\n[Monetary — first 10 rows]")
    print(monetary_df.head(10).to_string())
    print(f"\n  Min monetary : ${monetary_df['Monetary'].min():.2f}")
    print(f"  Max monetary : ${monetary_df['Monetary'].max():.2f}")

    return monetary_df


# =============================================================================
# STEP 6 — Combine into one RFM table
# =============================================================================

def combine_rfm(recency_df: pd.DataFrame,
                frequency_df: pd.DataFrame,
                monetary_df: pd.DataFrame) -> pd.DataFrame:
    """
    Merge the three separate DataFrames into a single RFM table.

    We use an inner merge on CustomerID so every customer in the result
    has all three metrics. (They should all match because we derived them
    from the same source data.)

    Returns:
        Combined DataFrame with columns [CustomerID, Recency, Frequency, Monetary]
    """

    print("\n" + "=" * 55)
    print("  STEP 6 — Combining R, F, M into one table")
    print("=" * 55)

    # Merge Recency + Frequency first, then add Monetary
    rfm = recency_df.merge(frequency_df, on="CustomerID")
    rfm = rfm.merge(monetary_df, on="CustomerID")

    print(f"\n[RFM table — {len(rfm)} customers, first 10 rows]")
    print(rfm.head(10).to_string())

    return rfm


# =============================================================================
# STEP 7 — Score each metric on a scale of 1 to 5
# =============================================================================

def score_rfm(rfm: pd.DataFrame) -> pd.DataFrame:
    """
    Divide each RFM metric into 5 equal-sized buckets (quintiles)
    and assign a score 1–5.

    Scoring direction:
        Recency  → LOWER days is BETTER  → score 5 = fewest days (most recent)
        Frequency → HIGHER count is BETTER → score 5 = most orders
        Monetary  → HIGHER spend is BETTER  → score 5 = highest spend

    We use pd.qcut which splits data into equal-frequency bins
    (each bin has roughly the same number of customers).

    Parameters:
        rfm : combined RFM DataFrame

    Returns:
        rfm with new columns R_Score, F_Score, M_Score added
    """

    print("\n" + "=" * 55)
    print("  STEP 7 — Scoring R, F, M (1 = worst, 5 = best)")
    print("=" * 55)

    # ------------------------------------------------------------------
    # Recency: label 5 → 1 because LOW recency days = GOOD
    # qcut with labels=[5,4,3,2,1] puts the lowest bin (most recent) at 5
    # ------------------------------------------------------------------
    rfm["R_Score"] = pd.qcut(
        rfm["Recency"],
        q=5,
        labels=[5, 4, 3, 2, 1],   # reversed: smallest days → label 5
        duplicates="drop"          # handle ties gracefully
    ).astype(int)

    # ------------------------------------------------------------------
    # Frequency: label 1 → 5 because HIGH frequency = GOOD
    # qcut with labels=[1,2,3,4,5] puts the lowest bin at 1
    # ------------------------------------------------------------------
    rfm["F_Score"] = pd.qcut(
        rfm["Frequency"].rank(method="first"),   # rank handles ties
        q=5,
        labels=[1, 2, 3, 4, 5]
    ).astype(int)

    # ------------------------------------------------------------------
    # Monetary: same direction as Frequency — HIGH spend = GOOD
    # ------------------------------------------------------------------
    rfm["M_Score"] = pd.qcut(
        rfm["Monetary"].rank(method="first"),
        q=5,
        labels=[1, 2, 3, 4, 5]
    ).astype(int)

    print("\n[RFM with scores — first 10 rows]")
    print(rfm[["CustomerID", "Recency", "R_Score",
               "Frequency", "F_Score",
               "Monetary", "M_Score"]].head(10).to_string())

    return rfm


# =============================================================================
# STEP 8 — Combine into one RFM_Score string and RFM_Total
# =============================================================================

def create_rfm_score(rfm: pd.DataFrame) -> pd.DataFrame:
    """
    Create two new columns:
        RFM_Score : string concatenation e.g. "534" meaning R=5, F=3, M=4
        RFM_Total : numeric sum of R + F + M scores (range 3 to 15)

    The string score lets us look up specific customer archetypes.
    The numeric total lets us easily assign segment tiers with comparisons.

    Parameters:
        rfm : DataFrame already containing R_Score, F_Score, M_Score

    Returns:
        rfm with RFM_Score and RFM_Total columns added
    """

    print("\n" + "=" * 55)
    print("  STEP 8 — Creating RFM_Score string and RFM_Total")
    print("=" * 55)

    # Convert each score to string and concatenate them
    rfm["RFM_Score"] = (
        rfm["R_Score"].astype(str)
        + rfm["F_Score"].astype(str)
        + rfm["M_Score"].astype(str)
    )

    # Numeric total for easy segment boundary comparisons
    rfm["RFM_Total"] = rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]

    print("\n[RFM_Score and RFM_Total — first 10 rows]")
    print(rfm[["CustomerID", "R_Score", "F_Score", "M_Score",
               "RFM_Score", "RFM_Total"]].head(10).to_string())

    print(f"\n  RFM_Total range: {rfm['RFM_Total'].min()} – {rfm['RFM_Total'].max()}")

    return rfm


# =============================================================================
# STEP 9 — Assign customer segments
# =============================================================================

def assign_segments(rfm: pd.DataFrame) -> pd.DataFrame:
    """
    Map each customer to a named business segment based on their RFM_Total.

    Segment boundaries:
        Champions         : RFM_Total >= 13   (your best customers)
        Loyal Customers   : RFM_Total 10–12   (buy often, spend well)
        Potential Loyalists: RFM_Total 7–9    (promising, not yet loyal)
        At Risk           : RFM_Total 4–6     (used to buy, going quiet)
        Lost Customers    : RFM_Total <= 3    (haven't bought in a long time)

    Parameters:
        rfm : DataFrame with RFM_Total column

    Returns:
        rfm with a new Segment column added
    """

    print("\n" + "=" * 55)
    print("  STEP 9 — Assigning Customer Segments")
    print("=" * 55)

    # Define a helper function that maps a single RFM_Total value to a label
    def label_segment(total: int) -> str:
        if total >= 13:
            return "Champions"
        elif total >= 10:
            return "Loyal Customers"
        elif total >= 7:
            return "Potential Loyalists"
        elif total >= 4:
            return "At Risk"
        else:
            return "Lost Customers"

    # Apply the function to every row in the RFM_Total column
    rfm["Segment"] = rfm["RFM_Total"].apply(label_segment)

    # Show how many customers fall into each segment
    print("\n[Customer count per segment]")
    segment_counts = rfm["Segment"].value_counts()
    print(segment_counts.to_string())

    print(f"\n[✓] Segmentation complete — {rfm['Segment'].nunique()} segments found.")

    return rfm


# =============================================================================
# STEP 12 — Save final results
# =============================================================================

def save_rfm_segments(rfm: pd.DataFrame, filepath: str = "rfm_segments.csv") -> None:
    """
    Export the final RFM DataFrame (with all scores and segments) to CSV.

    Parameters:
        rfm      : the complete RFM DataFrame
        filepath : where to save the file
    """
    rfm.to_csv(filepath, index=False)
    print(f"\n[✓] Final RFM segments saved to '{filepath}'")
    print(f"    Rows    : {len(rfm)}")
    print(f"    Columns : {list(rfm.columns)}")


# =============================================================================
# Entry point
# =============================================================================

if __name__ == "__main__":
    # ---- Reference date: one day after the last possible order ----
    ANALYSIS_DATE = pd.Timestamp("2024-01-02")

    # Step 2: Load and explore
    df = load_and_explore("ecommerce_data.csv")

    # Step 3: Recency
    recency_df = calculate_recency(df, ANALYSIS_DATE)

    # Step 4: Frequency
    frequency_df = calculate_frequency(df)

    # Step 5: Monetary
    monetary_df = calculate_monetary(df)

    # Step 6: Combine
    rfm = combine_rfm(recency_df, frequency_df, monetary_df)

    # Step 7: Score
    rfm = score_rfm(rfm)

    # Step 8: RFM string and total
    rfm = create_rfm_score(rfm)

    # Step 9: Segments
    rfm = assign_segments(rfm)

    # Step 12: Save
    save_rfm_segments(rfm, "rfm_segments.csv")

    print("\n[All done!] Run visualizations.py and insights.py next.")
