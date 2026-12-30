PYTHON ?= python3

.PHONY: all fetch clean db sql nlp powerbi notebooks

all: fetch clean db sql nlp powerbi notebooks

fetch:
	$(PYTHON) src/fetch_complaints.py

clean:
	$(PYTHON) src/clean_sample.py

db:
	$(PYTHON) src/load_sqlite.py

sql:
	$(PYTHON) src/run_queries.py

nlp:
	$(PYTHON) src/text_models.py

powerbi:
	$(PYTHON) src/powerbi_extracts.py

notebooks:
	$(PYTHON) -m jupyter nbconvert --execute --to notebook --inplace notebooks/01_eda.ipynb
	$(PYTHON) -m jupyter nbconvert --execute --to notebook --inplace notebooks/02_nlp.ipynb
