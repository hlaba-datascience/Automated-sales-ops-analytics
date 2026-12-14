import os
import sqlite3
import logging
import pandas as pd
from ingest_and_clean import run_ingestion

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

DB_PATH = os.path.join("data", "analytics.db")
SQL_VIEW_FILE = os.path.join("sql", "01_kpi_views.sql")
REPORT_DIR = "reports"
EXCEL_OUTPUT = os.path.join(REPORT_DIR, "executive_kpi_report.xlsx")


def execute_sql_views():
    """Reads and executes the SQL KPI view definitions inside SQLite."""
    logging.info(f"Executing SQL views from {SQL_VIEW_FILE}...")
    with open(SQL_VIEW_FILE, "r", encoding="utf-8") as f:
        sql_script = f.read()

    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(sql_script)
    logging.info("All 4 SQL analytical views created/refreshed successfully.")


def export_excel_report():
    """Queries the SQL KPI views and exports them into a multi-sheet Excel report."""
    os.makedirs(REPORT_DIR, exist_ok=True)
    logging.info("Querying SQL views for executive reporting...")

    views_to_export = {
        "Monthly_Revenue_KPIs": "SELECT * FROM vw_monthly_revenue_kpis",
        "Supplier_Scorecard": "SELECT * FROM vw_supplier_scorecard",
        "Product_Pareto_80_20": "SELECT * FROM vw_product_pareto",
        "Order_Level_Details": "SELECT * FROM vw_order_financials LIMIT 500"
    }

    with sqlite3.connect(DB_PATH) as conn:
        with pd.ExcelWriter(EXCEL_OUTPUT, engine="openpyxl") as writer:
            for sheet_name, query in views_to_export.items():
                df = pd.read_sql_query(query, conn)
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                logging.info(f"Exported '{sheet_name}' ({len(df)} rows) to Excel.")

    logging.info(f"Executive Excel report saved to {EXCEL_OUTPUT}")


def print_terminal_summary():
    """Displays key business metrics directly in the terminal after pipeline completion."""
    with sqlite3.connect(DB_PATH) as conn:
        df_suppliers = pd.read_sql_query("SELECT supplier_name, contracted_sla_days, avg_actual_lead_days, on_time_delivery_pct FROM vw_supplier_scorecard", conn)
        df_pareto = pd.read_sql_query("SELECT product_name, category, product_revenue, cumulative_revenue_pct, pareto_tier FROM vw_product_pareto", conn)

    print("\n" + "=" * 75)
    print("EXECUTIVE KPI SNAPSHOT: SUPPLIER ON-TIME DELIVERY (OTD) SCORECARD")
    print("=" * 75)
    print(df_suppliers.to_string(index=False))

    print("\n" + "=" * 75)
    print("EXECUTIVE KPI SNAPSHOT: PRODUCT PARETO ANALYSIS (80/20 RULE)")
    print("=" * 75)
    print(df_pareto.to_string(index=False))
    print("=" * 75 + "\n")


def run_full_pipeline():
    logging.info("=== STARTING AUTOMATED SALES & OPS ANALYTICS PIPELINE ===")
    try:
        # Step 1: Ingest raw CSVs, clean data, run quality checks, load SQLite
        run_ingestion()

        # Step 2: Build/Refresh SQL KPI views
        execute_sql_views()

        # Step 3: Export automated Excel report for stakeholders
        export_excel_report()

        # Step 4: Print executive summary to console
        print_terminal_summary()

        logging.info("=== PIPELINE COMPLETED SUCCESSFULLY ===")
    except Exception as e:
        logging.error(f"Pipeline failed with error: {e}")
        raise


if __name__ == "__main__":
    run_full_pipeline()