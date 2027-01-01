"""Load the raw Olist CSV files into a SQLite database with a declared schema."""
from __future__ import annotations

import argparse
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# table name -> (csv file, {csv column -> db column} renames)
SOURCES = {
    "customers": ("olist_customers_dataset.csv", {}),
    "sellers": ("olist_sellers_dataset.csv", {}),
    "products": (
        "olist_products_dataset.csv",
        {"product_name_lenght": "product_name_length",
         "product_description_lenght": "product_description_length"},
    ),
    "category_translation": ("product_category_name_translation.csv", {}),
    "orders": ("olist_orders_dataset.csv", {}),
    "order_items": ("olist_order_items_dataset.csv", {}),
    "order_payments": ("olist_order_payments_dataset.csv", {}),
    "order_reviews": ("olist_order_reviews_dataset.csv", {}),
    "geolocation": ("olist_geolocation_dataset.csv", {}),
}


def _clean(value: str) -> str | None:
    value = value.strip()
    return value if value != "" else None


def load(data_dir: Path, db_path: Path) -> dict[str, int]:
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript((ROOT / "sql" / "schema.sql").read_text())
    counts: dict[str, int] = {}
    for table, (filename, renames) in SOURCES.items():
        with open(data_dir / filename, newline="", encoding="utf-8-sig") as fh:
            reader = csv.reader(fh)
            header = [renames.get(h, h) for h in next(reader)]
            placeholders = ",".join("?" * len(header))
            sql = f"INSERT INTO {table} ({','.join(header)}) VALUES ({placeholders})"
            rows = ([_clean(v) for v in row] for row in reader)
            con.executemany(sql, rows)
        counts[table] = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    con.commit()
    con.close()
    return counts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", type=Path, default=ROOT / "data")
    ap.add_argument("--db", type=Path, default=ROOT / "olist.db")
    args = ap.parse_args()
    for table, n in load(args.data_dir, args.db).items():
        print(f"{table:22s} {n:>9,d} rows")


if __name__ == "__main__":
    main()
