-- name: monthly_trend
-- complaints by month and product
SELECT
    month,
    product_short,
    COUNT(*) AS complaints
FROM complaints
GROUP BY month, product_short
ORDER BY month, product_short;


-- name: mom_change
-- month over month change, using LAG
WITH monthly AS (
    SELECT
        month,
        product_short,
        COUNT(*) AS complaints
    FROM complaints
    GROUP BY month, product_short
)
SELECT
    month,
    product_short,
    complaints,
    LAG(complaints) OVER (PARTITION BY product_short ORDER BY month) AS prev_month,
    complaints - LAG(complaints) OVER (PARTITION BY product_short ORDER BY month) AS mom_change,
    ROUND(
        100.0 * (complaints - LAG(complaints) OVER (PARTITION BY product_short ORDER BY month))
        / LAG(complaints) OVER (PARTITION BY product_short ORDER BY month),
        1
    ) AS mom_pct
FROM monthly
ORDER BY product_short, month;


-- name: company_timeliness
-- timely response rate for companies with at least 200 complaints
WITH company_stats AS (
    SELECT
        company,
        COUNT(*) AS complaints,
        SUM(CASE WHEN timely_flag = 1 THEN 1 ELSE 0 END) AS timely_n,
        SUM(CASE WHEN timely_flag = 0 THEN 1 ELSE 0 END) AS untimely_n,
        ROUND(AVG(days_to_company), 2) AS avg_days_to_company
    FROM complaints
    GROUP BY company
)
SELECT
    company,
    complaints,
    timely_n,
    untimely_n,
    ROUND(100.0 * timely_n / complaints, 2) AS timely_pct,
    avg_days_to_company
FROM company_stats
WHERE complaints >= 200
ORDER BY timely_pct ASC, complaints DESC;


-- name: top_issues_rank
-- top issues inside each product
WITH issue_counts AS (
    SELECT
        product_short,
        issue,
        COUNT(*) AS complaints
    FROM complaints
    GROUP BY product_short, issue
),
ranked AS (
    SELECT
        product_short,
        issue,
        complaints,
        RANK() OVER (PARTITION BY product_short ORDER BY complaints DESC) AS issue_rank
    FROM issue_counts
)
SELECT
    product_short,
    issue_rank,
    issue,
    complaints
FROM ranked
WHERE issue_rank <= 5
ORDER BY product_short, issue_rank;


-- name: untimely_share
-- share of untimely responses by product
SELECT
    product_short,
    COUNT(*) AS complaints,
    SUM(CASE WHEN timely_flag = 0 THEN 1 ELSE 0 END) AS untimely_n,
    ROUND(
        100.0 * SUM(CASE WHEN timely_flag = 0 THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS untimely_pct,
    SUM(CASE WHEN company_response = 'In progress' THEN 1 ELSE 0 END) AS still_open
FROM complaints
GROUP BY product_short
ORDER BY untimely_pct DESC;


-- name: state_breakdown
-- volume and untimely share by state, states with at least 300 complaints
SELECT
    state,
    COUNT(*) AS complaints,
    SUM(CASE WHEN timely_flag = 0 THEN 1 ELSE 0 END) AS untimely_n,
    ROUND(
        100.0 * SUM(CASE WHEN timely_flag = 0 THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS untimely_pct,
    SUM(CASE WHEN monetary_relief = 1 THEN 1 ELSE 0 END) AS monetary_relief_n,
    ROUND(
        100.0 * SUM(CASE WHEN has_narrative = 1 THEN 1 ELSE 0 END) / COUNT(*),
        1
    ) AS narrative_pct
FROM complaints
WHERE state != 'Unknown'
GROUP BY state
HAVING COUNT(*) >= 300
ORDER BY complaints DESC;


-- name: relief_by_product
-- how companies closed the complaint
SELECT
    product_short,
    company_response,
    COUNT(*) AS complaints,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY product_short),
        1
    ) AS pct_of_product
FROM complaints
GROUP BY product_short, company_response
ORDER BY product_short, complaints DESC;


-- name: days_to_company
-- how quickly CFPB sent the complaint on
SELECT
    product_short,
    COUNT(*) AS complaints,
    ROUND(AVG(days_to_company), 2) AS avg_days,
    MIN(days_to_company) AS min_days,
    MAX(days_to_company) AS max_days,
    SUM(CASE WHEN days_to_company = 0 THEN 1 ELSE 0 END) AS same_day,
    ROUND(
        100.0 * SUM(CASE WHEN days_to_company = 0 THEN 1 ELSE 0 END) / COUNT(*),
        1
    ) AS same_day_pct,
    SUM(CASE WHEN days_to_company >= 3 THEN 1 ELSE 0 END) AS three_plus_days
FROM complaints
GROUP BY product_short
ORDER BY avg_days DESC;


-- name: running_total
-- cumulative complaints by month
WITH monthly AS (
    SELECT
        month,
        COUNT(*) AS complaints
    FROM complaints
    GROUP BY month
)
SELECT
    month,
    complaints,
    SUM(complaints) OVER (ORDER BY month) AS running_total
FROM monthly
ORDER BY month;


-- name: dispute_and_tags
-- company public dispute rate, plus older american / servicemember share
-- consumer disputed? is no longer in the CFPB export, so this uses the
-- company's optional public response instead
SELECT
    product_short,
    COUNT(*) AS complaints,
    SUM(CASE WHEN company_disputes = 1 THEN 1 ELSE 0 END) AS company_disputes_n,
    ROUND(
        100.0 * SUM(CASE WHEN company_disputes = 1 THEN 1 ELSE 0 END) / COUNT(*),
        3
    ) AS company_disputes_pct,
    ROUND(100.0 * SUM(older_american) / COUNT(*), 1) AS older_american_pct,
    ROUND(100.0 * SUM(servicemember) / COUNT(*), 1) AS servicemember_pct,
    ROUND(100.0 * SUM(has_narrative) / COUNT(*), 1) AS narrative_pct
FROM complaints
GROUP BY product_short
ORDER BY product_short;
