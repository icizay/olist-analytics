PY ?= python3

all: data load dq catalog analysis test

data:
	@test -f data/olist_orders_dataset.csv || (git clone --depth 1 https://github.com/olist/work-at-olist-data.git /tmp/olist-src && mkdir -p data && cp /tmp/olist-src/datasets/*.csv data/)

load:
	$(PY) src/load.py

dq:
	$(PY) src/dq.py

catalog:
	$(PY) src/catalog.py

analysis:
	$(PY) src/analyze.py

test:
	$(PY) -m pytest -q

.PHONY: all data load dq catalog analysis test
