-- ============================================================================
-- 1. ENRICHED ORDER FINANCIALS & LOGISTICS VIEW
-- Joins fact_orders with dimensions and computes line-item profit & SLA status
-- ============================================================================
DROP VIEW IF EXISTS vw_order_financials;

CREATE VIEW vw_order_financials AS
SELECT 
    o.order_id,
    o.order_date,
    strftime('%Y-%m', o.order_date) AS order_month,
    o.delivery_date,
    o.customer_region,
    o.order_status,
    p.product_id,
    p.product_name,
    p.category,
    s.supplier_id,
    s.supplier_name,
    s.sla_days AS contracted_sla_days,
    o.quantity,
    p.unit_cost,
    p.unit_price,
    o.discount_pct,
    -- Financial Calculations
    ROUND(o.quantity * p.unit_price, 2) AS gross_revenue,
    ROUND(o.quantity * p.unit_price * (1 - o.discount_pct), 2) AS net_revenue,
    ROUND(o.quantity * p.unit_cost, 2) AS total_cogs,
    ROUND((o.quantity * p.unit_price * (1 - o.discount_pct)) - (o.quantity * p.unit_cost), 2) AS gross_profit,
    -- Logistics Lead Time Calculation (only for delivered orders)
    CASE 
        WHEN o.delivery_date IS NOT NULL 
        THEN CAST(julianday(o.delivery_date) - julianday(o.order_date) AS INTEGER)
        ELSE NULL 
    END AS actual_lead_days,
    CASE 
        WHEN o.delivery_date IS NULL THEN 'Pending/Cancelled'
        WHEN (julianday(o.delivery_date) - julianday(o.order_date)) <= s.sla_days THEN 'On Time'
        ELSE 'Late'
    END AS sla_status
FROM fact_orders o
JOIN dim_products p ON o.product_id = p.product_id
JOIN dim_suppliers s ON o.supplier_id = s.supplier_id;


-- ============================================================================
-- 2. MONTHLY REVENUE & MONTH-OVER-MONTH (MoM) GROWTH KPI
-- Uses CTEs and LAG() window function (excludes Cancelled orders)
-- ============================================================================
DROP VIEW IF EXISTS vw_monthly_revenue_kpis;

CREATE VIEW vw_monthly_revenue_kpis AS
WITH monthly_totals AS (
    SELECT 
        order_month,
        COUNT(DISTINCT order_id) AS total_orders,
        SUM(quantity) AS units_sold,
        ROUND(SUM(net_revenue), 2) AS total_net_revenue,
        ROUND(SUM(gross_profit), 2) AS total_gross_profit,
        ROUND(SUM(gross_profit) / NULLIF(SUM(net_revenue), 0) * 100, 2) AS profit_margin_pct
    FROM vw_order_financials
    WHERE order_status != 'Cancelled'
    GROUP BY order_month
)
SELECT 
    order_month,
    total_orders,
    units_sold,
    total_net_revenue,
    total_gross_profit,
    profit_margin_pct,
    LAG(total_net_revenue) OVER (ORDER BY order_month) AS prev_month_revenue,
    ROUND(
        (total_net_revenue - LAG(total_net_revenue) OVER (ORDER BY order_month)) 
        / NULLIF(LAG(total_net_revenue) OVER (ORDER BY order_month), 0) * 100, 
    2) AS mom_revenue_growth_pct
FROM monthly_totals
ORDER BY order_month;


-- ============================================================================
-- 3. SUPPLIER PERFORMANCE & ON-TIME DELIVERY (OTD) SCORECARD
-- Evaluates procurement SLA compliance across delivered orders
-- ============================================================================
DROP VIEW IF EXISTS vw_supplier_scorecard;

CREATE VIEW vw_supplier_scorecard AS
SELECT 
    supplier_id,
    supplier_name,
    contracted_sla_days,
    COUNT(order_id) AS delivered_orders,
    ROUND(AVG(actual_lead_days), 2) AS avg_actual_lead_days,
    ROUND(AVG(actual_lead_days) - contracted_sla_days, 2) AS avg_sla_variance_days,
    SUM(CASE WHEN sla_status = 'On Time' THEN 1 ELSE 0 END) AS on_time_orders,
    SUM(CASE WHEN sla_status = 'Late' THEN 1 ELSE 0 END) AS late_orders,
    ROUND(
        SUM(CASE WHEN sla_status = 'On Time' THEN 1.0 ELSE 0.0 END) / COUNT(order_id) * 100, 
    2) AS on_time_delivery_pct
FROM vw_order_financials
WHERE order_status = 'Delivered'
GROUP BY supplier_id, supplier_name, contracted_sla_days
ORDER BY on_time_delivery_pct DESC;


-- ============================================================================
-- 4. PRODUCT PARETO ANALYSIS (80/20 REVENUE CONTRIBUTION)
-- Uses running total window functions to identify core revenue drivers
-- ============================================================================
DROP VIEW IF EXISTS vw_product_pareto;

CREATE VIEW vw_product_pareto AS
WITH product_sales AS (
    SELECT 
        product_id,
        product_name,
        category,
        SUM(quantity) AS total_units_sold,
        ROUND(SUM(net_revenue), 2) AS product_revenue,
        ROUND(SUM(gross_profit), 2) AS product_profit
    FROM vw_order_financials
    WHERE order_status != 'Cancelled'
    GROUP BY product_id, product_name, category
),
cumulative_calc AS (
    SELECT 
        *,
        ROUND(product_revenue / SUM(product_revenue) OVER () * 100, 2) AS revenue_share_pct,
        ROUND(
            SUM(product_revenue) OVER (ORDER BY product_revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
            / SUM(product_revenue) OVER () * 100, 
        2) AS cumulative_revenue_pct
    FROM product_sales
)
SELECT 
    *,
    CASE 
        WHEN cumulative_revenue_pct <= 80.0 THEN 'A - Core Revenue Driver (Top 80%)'
        ELSE 'B - Secondary Product'
    END AS pareto_tier
FROM cumulative_calc
ORDER BY product_revenue DESC;