import os
import random
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# Set a random seed so our generated numbers are reproducible every time
np.random.seed(42)
random.seed(42)

# Ensure the raw data folder exists
RAW_DIR = os.path.join("data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)


def generate_products():
    """Creates a clean master product catalog with cost and retail pricing."""
    products = [
        {"product_id": "PRD-101", "product_name": "Industrial Safety Helmet", "category": "PPE & Safety", "unit_cost": 180.00, "unit_price": 320.00, "reorder_level": 50},
        {"product_id": "PRD-102", "product_name": "Heavy-Duty Steel Boots", "category": "PPE & Safety", "unit_cost": 550.00, "unit_price": 950.00, "reorder_level": 30},
        {"product_id": "PRD-103", "product_name": "High-Visibility Reflective Vest", "category": "PPE & Safety", "unit_cost": 65.00, "unit_price": 140.00, "reorder_level": 100},
        {"product_id": "PRD-104", "product_name": "Hydraulic Valve Assembly", "category": "Maintenance", "unit_cost": 1200.00, "unit_price": 2100.00, "reorder_level": 15},
        {"product_id": "PRD-105", "product_name": "3-Phase Industrial Motor", "category": "Maintenance", "unit_cost": 4500.00, "unit_price": 7200.00, "reorder_level": 8},
        {"product_id": "PRD-106", "product_name": "Copper Wiring Roll (100m)", "category": "Electrical", "unit_cost": 850.00, "unit_price": 1450.00, "reorder_level": 25},
        {"product_id": "PRD-107", "product_name": "Circuit Breaker Panel 60A", "category": "Electrical", "unit_cost": 620.00, "unit_price": 1100.00, "reorder_level": 20},
        {"product_id": "PRD-108", "product_name": "Digital Multimeter Pro", "category": "Diagnostics", "unit_cost": 410.00, "unit_price": 780.00, "reorder_level": 25},
    ]
    df_products = pd.DataFrame(products)
    df_products.to_csv(os.path.join(RAW_DIR, "products.csv"), index=False)
    print(f"Saved {len(df_products)} products to data/raw/products.csv")
    return df_products


def generate_suppliers():
    """Creates supplier reference data with contracted SLA lead times (in days)."""
    suppliers = [
        {"supplier_id": "SUP-01", "supplier_name": "Apex Industrial Supply", "region": "Gauteng", "sla_days": 3},
        {"supplier_id": "SUP-02", "supplier_name": "KZN Heavy Equipment", "region": "KwaZulu-Natal", "sla_days": 5},
        {"supplier_id": "SUP-03", "supplier_name": "Cape Electro & Parts", "region": "Western Cape", "sla_days": 6},
        {"supplier_id": "SUP-04", "supplier_name": "Vaal Logistics & Hardware", "region": "Gauteng", "sla_days": 4},
    ]
    df_suppliers = pd.DataFrame(suppliers)
    df_suppliers.to_csv(os.path.join(RAW_DIR, "suppliers.csv"), index=False)
    print(f"Saved {len(df_suppliers)} suppliers to data/raw/suppliers.csv")
    return df_suppliers


def generate_messy_orders(df_products, df_suppliers, num_rows=1500):
    """Generates transactional orders with realistic data quality flaws."""
    regions = ["Gauteng", "  gauteng ", "Western Cape", "KwaZulu-Natal", "WESTERN CAPE", "Free State"]
    statuses = ["Delivered", "Delivered", "Delivered", "In Transit", "Cancelled"]
    start_date = datetime(2026, 1, 1)

    records = []
    for i in range(1, num_rows + 1):
        order_id = f"ORD-{10000 + i}"
        product = df_products.sample(1).iloc[0]
        supplier = df_suppliers.sample(1).iloc[0]

        # Random order date between Jan 2026 and Nov 2026
        order_dt = start_date + timedelta(days=random.randint(0, 330))

        # Intentionally mix two different date string formats
        if random.random() < 0.25:
            order_date_str = order_dt.strftime("%d/%m/%Y")  # DD/MM/YYYY format
        else:
            order_date_str = order_dt.strftime("%Y-%m-%d")  # ISO YYYY-MM-DD format

        status = random.choice(statuses)

        # Calculate delivery date only if delivered; simulate occasional late deliveries
        if status == "Delivered":
            actual_lead = int(supplier["sla_days"]) + random.choice([-1, 0, 0, 1, 2, 4])
            actual_lead = max(1, actual_lead)
            delivery_dt = order_dt + timedelta(days=actual_lead)
            delivery_date_str = delivery_dt.strftime("%Y-%m-%d")
        else:
            delivery_date_str = None  # Missing delivery date for In Transit / Cancelled

        quantity = random.randint(1, 40)
        # 10% chance of missing discount value (NaN)
        discount_pct = np.nan if random.random() < 0.10 else random.choice([0.0, 0.05, 0.10, 0.15])

        records.append({
            "order_id": order_id,
            "order_date": order_date_str,
            "delivery_date": delivery_date_str,
            "product_id": product["product_id"],
            "supplier_id": supplier["supplier_id"],
            "customer_region": random.choice(regions),
            "quantity": quantity,
            "discount_pct": discount_pct,
            "order_status": status,
        })

    df_orders = pd.DataFrame(records)

    # Inject 35 duplicate rows to test our deduplication logic later
    duplicates = df_orders.sample(35, random_state=42)
    df_orders = pd.concat([df_orders, duplicates], ignore_index=True)

    df_orders.to_csv(os.path.join(RAW_DIR, "orders.csv"), index=False)
    print(f"Saved {len(df_orders)} messy order rows (including 35 duplicates) to data/raw/orders.csv")


if __name__ == "__main__":
    print("--- Starting Raw Data Generation ---")
    products_df = generate_products()
    suppliers_df = generate_suppliers()
    generate_messy_orders(products_df, suppliers_df)
    print("--- Raw Data Generation Complete ---")