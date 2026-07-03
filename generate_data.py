# =============================================================================
# generate_data.py  —  Synthetic e-commerce dataset generator
#
# Generates a realistic dataset with lognormal spend distribution
# (real transaction amounts cluster low with a long upper tail),
# and an exponential date distribution (most orders are recent).
# =============================================================================

import pandas as pd
import numpy as np


def generate_ecommerce_data(
    num_customers: int = 200,
    num_orders:    int = 1200,
    seed:          int = 42,
    start_date:    str = "2023-01-01",
    end_date:      str = "2024-01-01",
) -> pd.DataFrame:
    """
    Generate a synthetic e-commerce orders dataset.

    Returns a DataFrame with columns:
        CustomerID, OrderID, OrderDate, Amount, Category, City
    """
    np.random.seed(seed)

    start = pd.Timestamp(start_date)
    end   = pd.Timestamp(end_date)
    span  = (end - start).days

    # --- Customers ---
    customer_ids = [f"C{str(i).zfill(4)}" for i in range(1, num_customers + 1)]
    customers    = np.random.choice(customer_ids, size=num_orders)

    # --- Dates: exponential so recent orders are more common ---
    raw_days = np.random.exponential(scale=span * 0.4, size=num_orders)
    raw_days = np.clip(raw_days, 0, span - 1).astype(int)
    # Flip so "small raw" = "recent"
    order_dates = [end - pd.Timedelta(days=int(d)) for d in raw_days]

    # --- Order IDs ---
    order_ids = [f"ORD{str(i).zfill(5)}" for i in range(1, num_orders + 1)]

    # --- Amounts: lognormal for realistic spend distribution ---
    amounts = np.round(np.random.lognormal(mean=5.0, sigma=0.8, size=num_orders), 2)
    amounts = np.clip(amounts, 10.0, 2000.0)

    # --- Optional enrichment columns ---
    categories = ["Electronics", "Fashion", "Home & Kitchen",
                  "Beauty", "Books", "Sports", "Grocery", "Toys"]
    cities     = ["New York", "Los Angeles", "Chicago", "Houston",
                  "Phoenix", "Philadelphia", "San Antonio", "San Diego"]

    df = pd.DataFrame({
        "CustomerID": customers,
        "OrderID":    order_ids,
        "OrderDate":  order_dates,
        "Amount":     amounts,
        "Category":   np.random.choice(categories, size=num_orders),
        "City":       np.random.choice(cities,      size=num_orders),
    })

    df = df.sort_values(["CustomerID", "OrderDate"]).reset_index(drop=True)
    return df


if __name__ == "__main__":
    df = generate_ecommerce_data()
    df.to_csv("ecommerce_data.csv", index=False)
    print(f"[✓] Generated {len(df)} rows for {df['CustomerID'].nunique()} customers")
    print(df.head())
