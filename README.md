# Automated Sales & Operations Analytics Pipeline

An end-to-end automated data analytics pipeline built with **Python**, **SQL (SQLite)**, and **GitHub Actions**. This project eliminates manual spreadsheet cleanup by automatically ingesting raw operational exports, enforcing data quality rules, calculating business KPIs via SQL views, and generating a multi-sheet executive Excel report.

## Business Problem & Solution
Operations and commercial teams often lose hours manually cleaning daily CSV exports—fixing inconsistent date formats, removing duplicate order entries, and calculating supplier delays in spreadsheets. 

This pipeline automates the entire reporting lifecycle:
1. **Automated Ingestion & Cleaning (`src/ingest_and_clean.py`):** Deduplicates transactional records, standardizes mixed date formats (`DD/MM/YYYY` and `YYYY-MM-DD`) into ISO format, normalizes text casing/whitespace, imputes missing discount values, and runs automated data quality assertions.
2. **Star-Schema Modeling & SQL KPI Views (`sql/01_kpi_views.sql`):** Structures cleaned data into `dim_products`, `dim_suppliers`, and `fact_orders`, then builds four analytical SQL views:
   - `vw_order_financials`: Line-item gross revenue, net revenue, COGS, gross profit, and delivery SLA compliance.
   - `vw_monthly_revenue_kpis`: Monthly revenue, gross margin %, and Month-over-Month (MoM) growth using `LAG()` window functions.
   - `vw_supplier_scorecard`: Supplier On-Time Delivery (OTD) %, average lead time vs. contracted SLA, and delayed order counts.
   - `vw_product_pareto`: 80/20 product revenue contribution using cumulative `SUM() OVER (...)` window functions.
3. **Orchestration & Stakeholder Reporting (`src/run_pipeline.py`):** Executes the full pipeline in one command and exports all KPI views into a formatted multi-tab workbook (`reports/executive_kpi_report.xlsx`).
4. **Scheduled Automation (`.github/workflows/daily_pipeline.yml`):** Runs automatically every weekday at 07:00 SAST via GitHub Actions.

## Project Structure
```text
automated-sales-ops-analytics/
├── .github/workflows/
│   └── daily_pipeline.yml       # Scheduled weekday CI/CD automation
├── data/
│   ├── raw/                     # Raw operational CSV exports
│   └── analytics.db             # Cleaned SQLite database & KPI views
├── reports/
│   └── executive_kpi_report.xlsx # Auto-generated multi-sheet Excel report
├── sql/
│   └── 01_kpi_views.sql         # Analytical SQL views (CTEs, Window Functions)
├── src/
│   ├── generate_mock_data.py    # Reproducible raw data generator
│   ├── ingest_and_clean.py      # Python cleaning, validation & SQLite loader
│   └── run_pipeline.py          # Master pipeline orchestrator & Excel exporter
├── requirements.txt
└── README.md