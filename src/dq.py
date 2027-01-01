"""Run the YAML data-quality rules against the database and write a scorecard."""
from __future__ import annotations

import argparse
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


@dataclass
class Result:
    id: str
    table: str
    dimension: str
    severity: str
    description: str
    population: int
    failing: int

    @property
    def pass_rate(self) -> float:
        return 1.0 if self.population == 0 else 1 - self.failing / self.population

    @property
    def status(self) -> str:
        if self.failing == 0:
            return "PASS"
        return "FAIL" if self.severity in ("critical", "high") else "WARN"


def load_rules(path: Path) -> list[dict]:
    rules = yaml.safe_load(path.read_text())["rules"]
    ids = [r["id"] for r in rules]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate rule ids")
    for r in rules:
        if r["severity"] not in SEVERITY_ORDER:
            raise ValueError(f"{r['id']}: unknown severity {r['severity']}")
    return rules


def run(con: sqlite3.Connection, rules: list[dict]) -> list[Result]:
    out = []
    for r in rules:
        pop = con.execute(r["population"]).fetchone()[0]
        fail = con.execute(r["failing"]).fetchone()[0]
        out.append(Result(r["id"], r["table"], r["dimension"], r["severity"], r["description"], pop, fail))
    return out


def scorecard_md(results: list[Result]) -> str:
    lines = ["# Data-quality scorecard", ""]
    n_fail = sum(r.status == "FAIL" for r in results)
    n_warn = sum(r.status == "WARN" for r in results)
    lines.append(f"{len(results)} rules: {len(results) - n_fail - n_warn} pass, {n_warn} warn, {n_fail} fail.")
    lines.append("")
    dims: dict[str, list[Result]] = {}
    for r in results:
        dims.setdefault(r.dimension, []).append(r)
    lines += ["## By dimension", "", "| Dimension | Rules | Mean pass rate |", "|---|---:|---:|"]
    for d, rs in dims.items():
        lines.append(f"| {d} | {len(rs)} | {sum(x.pass_rate for x in rs) / len(rs):.2%} |")
    lines += ["", "## Rules", "", "| ID | Status | Severity | Table | Rule | Failing / population | Pass rate |",
              "|---|---|---|---|---|---:|---:|"]
    for r in sorted(results, key=lambda x: (x.status == "PASS", SEVERITY_ORDER[x.severity], x.id)):
        lines.append(f"| {r.id} | {r.status} | {r.severity} | {r.table} | {r.description} | "
                     f"{r.failing:,} / {r.population:,} | {r.pass_rate:.2%} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", type=Path, default=ROOT / "olist.db")
    ap.add_argument("--rules", type=Path, default=ROOT / "dq_rules.yaml")
    ap.add_argument("--out", type=Path, default=ROOT / "reports" / "dq_scorecard.md")
    args = ap.parse_args()
    con = sqlite3.connect(args.db)
    results = run(con, load_rules(args.rules))
    args.out.write_text(scorecard_md(results))
    for r in results:
        print(f"{r.id} {r.status:4s} {r.failing:>8,d} / {r.population:>9,d}  {r.description}")


if __name__ == "__main__":
    main()
