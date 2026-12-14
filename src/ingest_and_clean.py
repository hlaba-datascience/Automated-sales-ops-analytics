import os
import sqlite3
import logging
import pandas as pd

# Configure professional logging (timestamps + severity level)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

RAW_DIR = os.path.join("data", "raw")
DB_PATH = os.path.join("data", "analytics.db")


def load_raw_csvs():
    """Reads raw CSV files from data/raw/ into Pandas DataFrames."""
    logging.info("Reading raw CSV files...")
    df_products = pd.read_csv(os.path.join(RAW_DIR, "products.csv"))
    df_suppliers = pd.read_csv(os.path.join(RAW_DIR, "suppliers.csv"))
    df_orders = pd.read_csv(os.path.join(RAW_DIR, "orders.csv"))
    logging.info(f"Loaded {len(df_orders)} raw order rows, {len(df_products)} products, {len(df_suppliers)} suppliers.")
    return df_products, df_suppliers, df_orders


def clean_orders(df_orders):
    """Cleans, standardizes, and validates the raw orders DataFrame."""
    initial_count = len(df_orders)

    # 1. Remove duplicate order_ids (keep the first occurrence)
    df_orders = df_orders.drop_duplicates(subset=["order_id"], keep="first").copy()
    duplicates_removed = initial_count - len(df_orders)
    logging.info(f"Removed {duplicates_removed} duplicate order rows. Remaining: {len(df_orders)}.")

    # 2. Standardize mixed date formats (YYYY-MM-DD and DD/MM/YYYY) into ISO YYYY-MM-DD
    df_orders["order_date"] = pd.to_datetime(df_orders["order_date"], format="mixed", dayfirst=True).dt.strftime("%Y-%m-%d")
    df_orders["delivery_date"] = pd.to_datetime(df_orders["delivery_date"], errors="coerce").dt.strftime("%Y-%m-%d")

    # 3. Clean whitespace and standardize capitalization on text columns
    df_orders["customer_region"] = df_orders["customer_region"].str.strip().str.title()
    df_orders["order_status"] = df_orders["order_status"].str.strip().str.title()

    # 4. Handle missing values: blank discount means 0% discount
    df_orders["discount_pct"] = df_orders["discount_pct"].fillna(0.0)

    # 5. Automated Data Quality Checks (fail fast if data is corrupt)
    assert df_orders["order_id"].is_unique, "Data Quality Error: Duplicate order_ids still exist!"
    assert (df_orders["quantity"] > 0).all(), "Data Quality Error: Non-positive order quantity detected!"
    assert df_orders["order_date"].notna().all(), "Data Quality Error: Missing order_date detected!"
    logging.info("All data quality assertions passed successfully.")

    return df_orders


def load_to_sqlite(df_products, df_suppliers, df_orders):
    """Writes cleaned DataFrames into SQLite tables."""
    logging.info(f"Connecting to SQLite database at {DB_PATH}...")
    with sqlite3.connect(DB_PATH) as conn:
        df_products.to_sql("dim_products", conn, if_exists="replace", index=False)
        df_suppliers.to_sql("dim_suppliers", conn, if_exists="replace", index=False)
        df_orders.to_sql("fact_orders", conn, if_exists="replace", index=False)
    logging.info("Successfully loaded dim_products, dim_suppliers, and fact_orders into SQLite.")


def run_ingestion():
    df_products, df_suppliers, df_orders = load_raw_csvs()
    df_orders_clean = clean_orders(df_orders)
    load_to_sqlite(df_products, df_suppliers, df_orders_clean)


if __name__ == "__main__":
    run_ingestion()