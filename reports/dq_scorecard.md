# Data-quality scorecard

30 rules: 9 pass, 17 warn, 4 fail.

## By dimension

| Dimension | Rules | Mean pass rate |
|---|---:|---:|
| completeness | 5 | 99.08% |
| uniqueness | 3 | 90.55% |
| validity | 8 | 96.98% |
| referential_integrity | 7 | 96.47% |
| consistency | 7 | 99.62% |

## Rules

| ID | Status | Severity | Table | Rule | Failing / population | Pass rate |
|---|---|---|---|---|---:|---:|
| C01 | FAIL | high | orders | Delivered orders must have a customer delivery date | 8 / 96,478 | 99.99% |
| K01 | FAIL | high | orders | Payments reconcile to items + freight (tolerance 1 BRL) | 312 / 98,665 | 99.68% |
| R04 | FAIL | high | orders | Every order has at least one payment record | 1 / 99,441 | 100.00% |
| V02 | FAIL | high | order_payments | Payment type must be in the allowed list | 3 / 103,886 | 100.00% |
| C02 | WARN | medium | orders | Orders past approval stage must have an approval timestamp | 14 / 98,202 | 99.99% |
| C03 | WARN | medium | products | Products must have a category | 610 / 32,951 | 98.15% |
| K03 | WARN | medium | orders | Hand-over to carrier cannot precede approval | 1,359 / 97,644 | 98.61% |
| K04 | WARN | medium | orders | Customer delivery cannot precede hand-over to carrier | 23 / 96,475 | 99.98% |
| K05 | WARN | medium | orders | Canceled orders should not carry a customer delivery date | 6 / 625 | 99.04% |
| U01 | WARN | medium | order_reviews | review_id should identify a single review row | 1,603 / 99,224 | 98.38% |
| V03 | WARN | medium | order_payments | Instalments must be at least 1 | 2 / 103,886 | 100.00% |
| V04 | WARN | medium | order_payments | Payment value must be positive | 9 / 103,886 | 99.99% |
| C04 | WARN | low | products | Products must have weight and all three dimensions | 2 / 32,951 | 99.99% |
| C05 | WARN | low | category_translation | Every product category used must have an English translation | 2 / 73 | 97.26% |
| R06 | WARN | low | customers | Customer ZIP prefix exists in the geolocation reference table | 24,265 / 99,441 | 75.60% |
| R07 | WARN | low | customers | After remediation (ZIP left-padded to 5 digits): customer ZIP exists in geolocation | 279 / 99,441 | 99.72% |
| U02 | WARN | low | order_reviews | An order should have at most one review | 547 / 98,673 | 99.45% |
| U03 | WARN | low | geolocation | Geolocation rows should not be exact duplicates | 261,831 / 1,000,163 | 73.82% |
| V06 | WARN | low | customers | ZIP prefix must be 5 digits | 23,995 / 99,441 | 75.87% |
| V07 | WARN | low | geolocation | Coordinates must fall inside Brazil's bounding box | 42 / 1,000,163 | 100.00% |
| V08 | WARN | low | products | Product weight must be positive when present | 4 / 32,949 | 99.99% |
| R01 | PASS | critical | orders | Every order references an existing customer | 0 / 99,441 | 100.00% |
| R02 | PASS | critical | order_items | Every order item references an existing order, product and seller | 0 / 112,650 | 100.00% |
| R03 | PASS | critical | order_payments | Every payment references an existing order | 0 / 103,886 | 100.00% |
| K02 | PASS | high | orders | Delivery to customer cannot precede purchase | 0 / 96,476 | 100.00% |
| V01 | PASS | high | order_reviews | Review score must be an integer from 1 to 5 | 0 / 99,224 | 100.00% |
| V05 | PASS | high | order_items | Item price must be positive and freight non-negative | 0 / 112,650 | 100.00% |
| R05 | PASS | medium | orders | Delivered orders have at least one item | 0 / 96,478 | 100.00% |
| K06 | PASS | low | order_reviews | Review answer cannot precede review creation | 0 / 99,224 | 100.00% |
| K07 | PASS | low | customers | Customer state matches the state in the geolocation table for that ZIP | 0 / 75,176 | 100.00% |
