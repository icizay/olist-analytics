"""Tests for the rule engine, query parser and catalog, on a small in-memory database."""
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import analyze  # noqa: E402
import catalog  # noqa: E402
import dq  # noqa: E402


@pytest.fixture
def con():
    c = sqlite3.connect(":memory:")
    c.executescript((ROOT / "sql" / "schema.sql").read_text())
    c.executemany("INSERT INTO customers VALUES (?,?,?,?,?)", [
        ("c1", "u1", "01037", "sao paulo", "SP"),
        ("c2", "u1", "1037", "sao paulo", "SP"),   # leading zero lost
        ("c3", "u2", "20000", "rio", "RJ"),
    ])
    c.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?)", [
        ("o1", "c1", "delivered", "2017-01-05 10:00:00", "2017-01-05 11:00:00", "2017-01-06 09:00:00",
         "2017-01-10 12:00:00", "2017-01-15 00:00:00"),
        ("o2", "c2", "delivered", "2017-02-05 10:00:00", "2017-02-05 11:00:00", "2017-02-06 09:00:00",
         None, "2017-02-15 00:00:00"),              # delivered but no delivery date
        ("o3", "cX", "canceled", "2017-03-05 10:00:00", None, None, None, "2017-03-15 00:00:00"),  # orphan
    ])
    c.executemany("INSERT INTO order_payments VALUES (?,?,?,?,?)", [
        ("o1", 1, "credit_card", 2, 110.0),
        ("o2", 1, "not_defined", 1, 50.0),
    ])
    c.executemany("INSERT INTO order_items VALUES (?,?,?,?,?,?,?)", [
        ("o1", 1, "p1", "s1", "2017-01-07 00:00:00", 100.0, 10.0),
        ("o2", 1, "p1", "s1", "2017-02-07 00:00:00", 40.0, 5.0),   # paid 50, owes 45
    ])
    c.execute("INSERT INTO products (product_id, product_category_name) VALUES ('p1', 'perfumaria')")
    c.execute("INSERT INTO sellers VALUES ('s1', '13023', 'campinas', 'SP')")
    c.execute("INSERT INTO geolocation VALUES ('01037', -23.5, -46.6, 'sao paulo', 'SP')")
    c.execute("INSERT INTO geolocation VALUES ('20000', -22.9, -43.2, 'rio', 'RJ')")
    return c


def results_by_id(con):
    return {r.id: r for r in dq.run(con, dq.load_rules(ROOT / "dq_rules.yaml"))}


def test_rules_file_is_valid():
    rules = dq.load_rules(ROOT / "dq_rules.yaml")
    assert len(rules) >= 25
    assert {r["dimension"] for r in rules} >= {"completeness", "uniqueness", "validity",
                                              "referential_integrity", "consistency"}


def test_rules_catch_seeded_defects(con):
    r = results_by_id(con)
    assert r["C01"].failing == 1          # o2 delivered without date
    assert r["R01"].failing == 1          # o3 has unknown customer
    assert r["V02"].failing == 1          # not_defined payment type
    assert r["K01"].failing == 1          # o2 payment does not reconcile
    assert r["V06"].failing == 1          # 4-digit ZIP
    assert r["R06"].failing == 1 and r["R07"].failing == 0   # padding fixes the join
    assert r["R04"].failing == 1          # o3 has no payment


def test_status_depends_on_severity():
    high = dq.Result("X", "t", "validity", "high", "", 10, 1)
    low = dq.Result("Y", "t", "validity", "low", "", 10, 1)
    ok = dq.Result("Z", "t", "validity", "high", "", 10, 0)
    assert (high.status, low.status, ok.status) == ("FAIL", "WARN", "PASS")
    assert dq.Result("E", "t", "validity", "low", "", 0, 0).pass_rate == 1.0


def test_all_analysis_queries_run(con):
    names = analyze.parse_queries((ROOT / "sql" / "analysis.sql").read_text())
    assert {"monthly_kpis", "cohort_retention", "delivery_vs_review"} <= set(names)
    for _desc, sql in names.values():
        con.execute(sql).fetchall()


def test_catalog_profiles_keys_and_sensitivity(con):
    cat = {t["table"]: t for t in catalog.profile(con)}
    cols = {c["column"]: c for c in cat["orders"]["columns"]}
    assert cols["order_id"]["primary_key"]
    assert cols["customer_id"]["references"] == "customers.customer_id"
    assert cols["customer_id"]["sensitivity"].startswith("Confidential")
    assert cols["order_delivered_customer_date"]["null_pct"] == pytest.approx(66.67, abs=0.01)
