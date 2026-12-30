Power BI extracts

fact_complaints.csv
  one row per complaint, narrative text dropped, sentiment and topic joined where a narrative exists

monthly_product.csv
company_timeliness.csv
state_breakdown.csv
top_issues.csv
untimely_share.csv
  already aggregated from the SQL queries

I would load fact_complaints as the main table and use the small files for cards.
A simple dashboard:
  page 1: complaints by month and product
  page 2: timely % by company, filter to 200+ complaints
  page 3: top issues by product
  page 4: state volume
  page 5: average VADER score and negative share, narratives only
