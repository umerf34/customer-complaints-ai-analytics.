# CFPB complaints, March to June 2026

I'm Umer Farooq, a data analyst in New Delhi. I work with SQL, Python, Excel, and Power BI, and I'm applying to fintech and insurance analyst roles. Complaint work is mostly the same few questions: which product is driving tickets, did the company answer on time, which issues keep coming back, and does the free text match the issue the customer picked.

This file is US consumer finance complaints, not Indian insurance complaints. I still think those questions transfer. A marketplace like Policybazaar cares about the same cuts.

## Data

Source: CFPB Consumer Complaint Database.

- Live page: https://www.consumerfinance.gov/data-research/consumer-complaints/
- Narrative archive: https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/

License is US government work, public domain. The live API metadata also says CC0.

One snag: in August 2026 CFPB stopped publishing new complaint narratives in the live database. The API still returns the structured fields. Text that was already published is in the FOIA reading room, so I used those monthly exports.

Sample in this repo:

- March to June 2026
- credit card, checking or savings, money transfer / virtual currency, prepaid card
- 77,332 complaints
- 33,517 with a narrative (33,512 after dropping very short cleaned text)

I left July 2026 out because narrative volume drops right before the August cutoff. Credit reporting is out too. It dominates the full database and would drown the product mix I care about here.

`Consumer disputed?` is no longer in the export. That option ended in 2017. For a dispute-style cut I used the company's optional public response. Almost nobody picks "Company disputes the facts...".

`src/fetch_complaints.py` rebuilds the sample. The gzipped file is already committed, so you can skip the download and start from cleaning.

## How to run

```
pip install -r requirements.txt
make all
```

or `bash run.sh`.

`make fetch` pulls the FOIA zips again. After that, `make clean db sql nlp powerbi notebooks` rebuilds the rest.

SQLite file is `data/complaints.db`. I didn't commit it. The load script recreates it.

Rough layout: `data/` for the sample and Power BI extracts, `sql/` for schema and queries, `src/` for the scripts, `notebooks/` for EDA and NLP (already executed), `images/` for charts, `outputs/` for SQL results and model metrics.

## What I did

Pandas first. Renamed fields, parsed dates, flagged timely / monetary relief / narrative. Checked for duplicate complaint ids. There weren't any.

Then SQLite. Ten queries in `sql/queries.sql`: monthly trend, month-over-month with LAG, company timely rate with a 200 complaint floor, top issues per product with RANK, untimely share, states, close codes, days from receipt to sent-to-company, a running total, and the public dispute / tags cut.

On the narratives I cleaned the CFPB XX redaction tokens, trained TF-IDF + logistic regression for product and for issue, scored VADER sentiment, and fit NMF with 8 topics. No paid API keys.

EDA is `notebooks/01_eda.ipynb`. NLP is `notebooks/02_nlp.ipynb`.

## What I found

Holdout is 20%, stratified, random seed 42.

Product model: accuracy 0.817, macro F1 0.728. Credit card is the easy class (F1 about 0.90). Prepaid is weak (F1 about 0.47). There are only 1,937 prepaid complaints in the sample.

Issue model: accuracy 0.492, macro F1 0.434. I kept issues with at least 150 narratives and sent the rest to Other. I would not use this model to auto-route tickets. Purchase disputes are clearer than "Managing an account", which covers a lot of different stories.

Sentiment, VADER compound:

- money transfer: -0.422 average, 72.7% negative
- checking / savings: -0.378, 70.8% negative
- prepaid: -0.294, 66.2% negative
- credit card: -0.081, 52.7% negative

A positive VADER label does not mean a happy customer. They still filed a complaint. VADER was built for short social text, and these narratives are longer.

Topics landed on a mix of product themes (card payments, unauthorized transactions, merchant disputes) and company names (Wells Fargo, Chase, Cash App, PayPal). People often name the firm in the first sentence.

A few counts from the sample:

- Checking: "Managing an account" is 17,810 of 30,364 complaints (58.7%).
- Credit card: purchase problems on the statement are 11,005 of 31,926 (34.5%). Monetary relief is 16.0% of credit card closes.
- Money transfer: fraud or scam is 4,219 of 13,105 (32.2%). Monetary relief is only 8.8%.
- Timely response is 98.5% overall, but prepaid is 92.6% timely (7.4% untimely). Checking is 99.2% timely.
- Among companies with at least 200 complaints, Current (FinCo Services Inc) is the outlier at 74.3% timely. Synchrony is next at 91.9%. The big banks in this cut are above 99%.
- CFPB sent 88.8% of these complaints to the company the same day. Prepaid takes longer on average (4.7 days vs 1.4 for checking).
- California has 11,424 complaints, then Florida, Texas, New York. I did not adjust for population.

## Power BI

The CSVs are in `data/powerbi/`. `fact_complaints.csv` is one row per complaint, without the narrative text. Sentiment and topic are joined where a narrative exists.

I didn't build the dashboard in this repo. If I did, I'd keep it simple: complaints by month and product, timely % by company with a 200 complaint floor, top issues by product, state volume, and sentiment by product on narratives only.

I would not put a US state map in an India hiring packet without saying what it is.

## Limits, and what I'd do next

Narratives are optional and unverified. They are one side of the complaint.

This is a four-month US sample. Not a full year, and not India.

Company names in the public file are the CFPB names, not always the brand a customer would type.

The product model learns from the consumer's own product pick. That's a reasonable NLP task, but it is not an independent audit of the form.

Next I'd join state population so California isn't just "big state, more complaints", pull a longer window once I know how CFPB is publishing after the narrative cutoff, and actually build the Power BI file. I'd also look at Current's complaint mix before treating 74% timely as a service failure. Prepaid is a small base.
