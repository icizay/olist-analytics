# Olist e-commerce: SQL analytics and data-quality framework

An end-to-end SQL project on the public [Olist Brazilian e-commerce dataset](https://github.com/olist/work-at-olist-data)
(≈100k orders, 9 tables, 2016–2018). It loads the raw CSVs into a documented relational schema, runs a
**rule-based data-quality framework** (30 rules across 5 quality dimensions), generates a **data catalog** with
profiling statistics and sensitivity classes, and answers business questions with SQL (KPIs, cohort retention,
delivery performance vs. customer satisfaction).

```
make all        # fetch data, load, data-quality checks, catalog, analysis, tests
```

| Step | Command | Output |
|---|---|---|
| Load 9 CSVs into SQLite with keys and indexes | `python3 src/load.py` | `olist.db` |
| Run data-quality rules (`dq_rules.yaml`) | `python3 src/dq.py` | [`reports/dq_scorecard.md`](reports/dq_scorecard.md) |
| Generate the data catalog | `python3 src/catalog.py` | [`reports/catalog.md`](reports/catalog.md), `reports/catalog.json` |
| Run the analysis queries (`sql/analysis.sql`) | `python3 src/analyze.py` | [`reports/analysis.md`](reports/analysis.md) |
| Tests (seeded defects must be caught) | `python3 -m pytest` | |

## 1. Data quality

Rules are declarative: each one in [`dq_rules.yaml`](dq_rules.yaml) states a dimension, a severity and two SQL
queries: the population it applies to, and the rows that fail. The engine turns them into a scorecard with a pass
rate per rule and per dimension. Failing critical/high rules are marked **FAIL**, others **WARN**. Foreign keys are
declared in the schema but not enforced on load, so violations are *measured* instead of silently dropped.

Result on the raw data: **30 rules: 9 pass, 17 warn, 4 fail.**

| Dimension | Rules | Mean pass rate |
|---|---:|---:|
| completeness | 5 | 99.08% |
| uniqueness | 3 | 90.55% |
| validity | 8 | 96.98% |
| referential integrity | 7 | 96.47% |
| consistency | 7 | 99.62% |

Main findings:

- **Leading zeros lost in ZIP codes (root cause found and fixed).** 23,995 customer ZIP prefixes (24%) and 1,027
  seller prefixes are 4 digits, because the source stored them as numbers. As a result 24,265 customers do not join
  to the geolocation reference table. After left-padding to 5 digits (rule R07), unmatched customers fall
  **from 24,265 to 279**.
- **Payments do not reconcile** with items + freight for 312 orders (rule K01, tolerance 1 BRL); 1 order has no
  payment at all (R04) and 3 payments have the undefined type `not_defined` (V02).
- **Lifecycle inconsistencies:** 1,359 orders were handed to the carrier before payment approval (K03), 23 were
  delivered before hand-over (K04), and 6 canceled orders carry a delivery date (K05). 8 delivered orders have no
  delivery date (C01).
- **Duplicates:** 1,603 review rows share a `review_id` (U01) and 26% of geolocation rows are exact duplicates (U03).
- **Reference data gaps:** 610 products have no category (C03), and 2 categories in use have no English translation (C05).

Referential integrity between orders, items, payments, products, sellers and customers otherwise holds (R01–R03, R05).

## 2. Data catalog

[`src/catalog.py`](src/catalog.py) reads the schema (`PRAGMA table_info`, `foreign_key_list`) and profiles every
column: type, primary/foreign keys, null %, distinct count, min/max. It combines this with hand-maintained business
descriptions and a sensitivity class per column (customer identifiers and free-text review comments are
*Confidential*, locations and amounts *Internal*). See [`reports/catalog.md`](reports/catalog.md).

## 3. Analysis (SQL)

All queries are in [`sql/analysis.sql`](sql/analysis.sql); full results in [`reports/analysis.md`](reports/analysis.md).

**Late delivery is the strongest driver of bad reviews.** 6.8% of delivered orders arrived after the estimated date,
and satisfaction collapses with the delay:

| Delivery vs. estimate | Orders | Avg. review | 1–2 star share |
|---|---:|---:|---:|
| 7+ days early | 75,744 | 4.31 | 9.0% |
| 0–6 days early / on time | 13,699 | 4.17 | 10.7% |
| 1–3 days late | 1,852 | 3.29 | 32.2% |
| 4–7 days late | 1,748 | 2.11 | 67.6% |
| 8+ days late | 2,781 | 1.70 | 79.2% |

**Retention is very low.** Only 3.0% of 93,358 customers (identified by `customer_unique_id`, not the per-order
`customer_id`) placed a second delivered order; monthly cohorts retain well under 1% in any later month.

Other queries: monthly revenue / orders / average order value, top categories by revenue (health & beauty,
watches & gifts and bed & bath lead, each 8–9% of revenue) and payment mix (credit cards are 74% of payments and
78% of value, with 3.5 instalments on average).

## Project layout

```
sql/schema.sql       relational schema with PK/FK and indexes
sql/analysis.sql     named analysis queries
dq_rules.yaml        data-quality rules (dimension, severity, population SQL, failing SQL)
src/load.py          CSV → SQLite loader
src/dq.py            rule engine and scorecard
src/catalog.py       schema reader, profiler and catalog generator
src/analyze.py       runs named queries, writes the report
tests/               pytest suite on a small seeded database
```

## Next steps

- Dashboard on top of the KPI queries (Looker Studio / Tableau Public).
- RFM customer segmentation and a price–demand analysis by category.
- Run the rule engine on a schedule and track pass rates over time.

Data: © Olist, released under the MIT License in [olist/work-at-olist-data](https://github.com/olist/work-at-olist-data).
