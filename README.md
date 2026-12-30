# Customer complaints analytics

I'm Umer Farooq, a data analyst in New Delhi. I work with SQL, Python, Excel, and Power BI, and I'm applying to fintech and insurance analyst roles. This project is practice for complaint work: volume, response time, repeat issues, and what people write when they complain.

The data is US consumer finance complaints, not Indian insurance complaints. I still think the questions transfer. A marketplace like Policybazaar also cares about which product is driving tickets, whether the company answered on time, and whether the free text matches the issue the customer picked.

## Data

Source: CFPB Consumer Complaint Database.

- Live API: https://www.consumerfinance.gov/data-research/consumer-complaints/
- Narrative archive: https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/

License: US government work, public domain. The live API metadata also says CC0.

One thing I had to deal with: in August 2026 CFPB stopped publishing new complaint narratives in the live database. The API still returns the structured fields, but not the text. Narratives that were already published are in the FOIA reading room. I used those monthly exports.

Sample in this repo:

- March to June 2026
- credit card, checking or savings, money transfer / virtual currency, prepaid card
- 77,332 complaints
- 33,517 with a narrative (33,512 after dropping very short cleaned text)

I left July 2026 out because narrative volume drops right before the August cutoff. Credit reporting is also out. It dominates the full database and would drown the product mix I care about here.

`Consumer disputed?` is no longer in the export. The dispute option itself ended in 2017. For a dispute-style cut I used the company's optional public response, and almost nobody picks "Company disputes the facts...".

The fetch script is `src/fetch_complaints.py`. The gzipped sample is already committed, so you can skip the download and start from cleaning.

## Layout

```
data/           sample, cleaned file, Power BI extracts
sql/            schema and queries
src/            fetch, clean, sqlite, nlp, exports
notebooks/      EDA and NLP, already executed
images/         charts
outputs/        SQL results and model metrics
```

## How to run

```
pip install -r requirements.txt
make all
```

or `bash run.sh`.

`make fetch` pulls the FOIA zips again. After that, `make clean db sql nlp powerbi notebooks` rebuilds the rest.

SQLite file is `data/complaints.db`. It is not committed. The load script recreates it.

## What I did

Python / pandas: renamed fields, parsed dates, flagged timely / monetary relief / narrative, dropped duplicate complaint ids (there weren't any).

SQL: 10 queries in `sql/queries.sql`.

1. monthly trend by product
2. month over month change with LAG
3. company timely rate, 200+ complaints
4. top issues per product with RANK
5. untimely share by product
6. state breakdown
7. close codes by product
8. days from receipt to sent-to-company
9. running total by month
10. company public dispute rate, plus older American / servicemember share

NLP, narratives only:

- text cleaning, including CFPB XX redaction tokens
- TF-IDF + logistic regression for product and for issue
- VADER sentiment
- NMF, 8 topics

No paid API keys.

## Model results

Holdout is 20%, stratified, random seed 42.

Product model: accuracy 0.817, macro F1 0.728. Credit card is the easy class (F1 about 0.90). Prepaid is weak (F1 about 0.47) because there are only 1,937 prepaid complaints in the sample.

Issue model: accuracy 0.492, macro F1 0.434. I kept issues with at least 150 narratives and sent the rest to Other. I would not use this model to auto-route tickets. Purchase disputes are clearer than "Managing an account", which covers a lot of different stories.

Sentiment, VADER compound:

- money transfer: -0.422 average, 72.7% negative
- checking / savings: -0.378, 70.8% negative
- prepaid: -0.294, 66.2% negative
- credit card: -0.081, 52.7% negative

A positive VADER label does not mean a happy customer. They still filed a complaint. VADER was built for short social text, and these narratives are longer.

Topics landed on a mix of product themes (card payments, unauthorized transactions, merchant disputes) and company names (Wells Fargo, Chase, Cash App, PayPal). People often name the firm in the first sentence.

## A few numbers from the sample

- Checking: "Managing an account" is 17,810 of 30,364 complaints (58.7%).
- Credit card: purchase problems on the statement are 11,005 of 31,926 (34.5%). Monetary relief is 16.0% of credit card closes.
- Money transfer: fraud or scam is 4,219 of 13,105 (32.2%). Monetary relief is only 8.8%.
- Timely response is 98.5% overall, but prepaid is 92.6% timely (7.4% untimely). Checking is 99.2% timely.
- Among companies with at least 200 complaints, Current (FinCo Services Inc) is the outlier at 74.3% timely. Synchrony is next at 91.9%. The big banks in this cut are above 99%.
- CFPB sent 88.8% of these complaints to the company the same day. Prepaid takes longer on average (4.7 days vs 1.4 for checking).
- California has 11,424 complaints, then Florida, Texas, New York. I did not adjust for population.

## Power BI

The CSVs are in `data/powerbi/`. `fact_complaints.csv` is one row per complaint, without the narrative text. Sentiment and topic are joined where a narrative exists.

If I built the dashboard I would keep it simple:

- complaints by month and product
- timely % by company, with a 200 complaint floor
- top issues by product
- state volume
- sentiment by product, narratives only

I would not put a US state map in an India hiring packet without saying what it is.

## Caveats

Narratives are optional and unverified. They are one side of the complaint.

This is a four-month US sample. It is not a full year, and it is not India.

Company names in the public file are the CFPB names, not always the brand a customer would type.

The product model learns from the consumer's own product pick. That is a reasonable NLP task, but it is not an independent audit of the form.

## Notes for my resume

- Built a complaint analytics project on 77k CFPB records (Mar-Jun 2026) covering credit card, bank account, money transfer, and prepaid products.
- Wrote SQL in SQLite for monthly trends, company timely rates, issue ranks, and state splits, and exported Power BI-ready tables.
- Trained a TF-IDF logistic regression model on 33k complaint narratives: product accuracy 0.82 / macro F1 0.73, issue accuracy 0.49 / macro F1 0.43, plus VADER sentiment and NMF topics.
