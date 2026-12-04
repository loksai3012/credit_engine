from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from aurel.data.catalog import FILES, MANIFEST, RAW, verify_manifest
from aurel.data.settings import configure_duckdb

ROOT = Path(__file__).resolve().parents[4]
REPORT = ROOT / "reports" / "data_quality" / "DATA_QUALITY_REPORT.md"


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    verify_manifest(manifest)
    con = duckdb.connect()
    configure_duckdb(con)
    results: list[tuple[str, str]] = []
    missingness: dict[str, dict[str, dict[str, float | int]]] = {}
    schemas: dict[str, dict[str, str]] = {}
    try:
        for name, needed in FILES.items():
            path = str(RAW / name).replace("'", "''")
            description = con.execute(
                f"DESCRIBE SELECT * FROM read_csv_auto('{path}', sample_size=10000)"
            ).fetchall()
            columns = [row[0] for row in description]
            column_types = {row[0]: row[1] for row in description}
            schemas[name] = column_types
            expected_columns = manifest["files"][name]["columns"]
            absent = set(needed) - set(columns)
            results.append((f"{name}: required columns", "PASS" if not absent else f"FAIL {sorted(absent)}"))
            results.append((
                f"{name}: column schema matches manifest",
                "PASS" if columns == expected_columns else "FAIL",
            ))
            quoted = [f'"{column.replace(chr(34), chr(34) * 2)}"' for column in columns]
            missing_expr = ", ".join(
                f"sum(CASE WHEN {column} IS NULL OR CAST({column} AS VARCHAR) = '' THEN 1 ELSE 0 END)"
                for column in quoted
            )
            row = con.execute(
                f"SELECT count(*), {missing_expr} FROM read_csv_auto('{path}', sample_size=10000)"
            ).fetchone()
            actual_rows = int(row[0])
            results.append((
                f"{name}: row count matches manifest",
                "PASS" if actual_rows == manifest["files"][name]["row_count"] else
                f"FAIL expected {manifest['files'][name]['row_count']}, got {actual_rows}",
            ))
            missingness[name] = {
                column: {
                    "missing_count": int(row[index + 1] or 0),
                    "missing_percent": (int(row[index + 1] or 0) / actual_rows * 100) if actual_rows else 0.0,
                    "duckdb_type": column_types[column],
                }
                for index, column in enumerate(columns)
            }

        apps = """(
          SELECT SK_ID_CURR FROM read_csv_auto(?)
          UNION
          SELECT SK_ID_CURR FROM read_csv_auto(?)
        )"""
        checks = [
            ("application_train applicant IDs unique",
             """SELECT count(*) FROM (
                  SELECT SK_ID_CURR FROM read_csv_auto(?) GROUP BY SK_ID_CURR HAVING count(*) > 1
                )""", [str(RAW / "application_train.csv")]),
            ("application_test applicant IDs unique",
             """SELECT count(*) FROM (
                  SELECT SK_ID_CURR FROM read_csv_auto(?) GROUP BY SK_ID_CURR HAVING count(*) > 1
                )""", [str(RAW / "application_test.csv")]),
            ("bureau contract IDs unique",
             """SELECT count(*) FROM (
                  SELECT SK_ID_BUREAU FROM read_csv_auto(?) GROUP BY SK_ID_BUREAU HAVING count(*) > 1
                )""", [str(RAW / "bureau.csv")]),
            ("bureau balance composite key unique",
             """SELECT count(*) FROM (
                  SELECT SK_ID_BUREAU, MONTHS_BALANCE FROM read_csv_auto(?)
                  GROUP BY SK_ID_BUREAU, MONTHS_BALANCE HAVING count(*) > 1
                )""", [str(RAW / "bureau_balance.csv")]),
            ("previous application IDs unique",
             """SELECT count(*) FROM (
                  SELECT SK_ID_PREV FROM read_csv_auto(?) GROUP BY SK_ID_PREV HAVING count(*) > 1
                )""", [str(RAW / "previous_application.csv")]),
            ("POS applicant/contract/month key unique",
             """SELECT count(*) FROM (
                  SELECT SK_ID_PREV, MONTHS_BALANCE FROM read_csv_auto(?)
                  GROUP BY SK_ID_PREV, MONTHS_BALANCE HAVING count(*) > 1
                )""", [str(RAW / "POS_CASH_balance.csv")]),
            ("credit-card applicant/contract/month key unique",
             """SELECT count(*) FROM (
                  SELECT SK_ID_PREV, MONTHS_BALANCE FROM read_csv_auto(?)
                  GROUP BY SK_ID_PREV, MONTHS_BALANCE HAVING count(*) > 1
                )""", [str(RAW / "credit_card_balance.csv")]),
            ("training target is binary",
             """SELECT count(*) FROM read_csv_auto(?)
                WHERE TARGET IS NULL OR TARGET NOT IN (0, 1)""", [str(RAW / "application_train.csv")]),
            ("training and competition-test applicant IDs disjoint",
             """SELECT count(*) FROM (
                  SELECT SK_ID_CURR FROM read_csv_auto(?)
                  INTERSECT SELECT SK_ID_CURR FROM read_csv_auto(?)
                )""", [str(RAW / "application_train.csv"), str(RAW / "application_test.csv")]),
            ("bureau applicants link to an application",
             f"""SELECT count(*) FROM read_csv_auto(?) b
                 ANTI JOIN {apps} a USING (SK_ID_CURR)""",
             [str(RAW / "bureau.csv"), str(RAW / "application_train.csv"), str(RAW / "application_test.csv")]),
            ("previous applicants link to an application",
             f"""SELECT count(*) FROM read_csv_auto(?) h
                 ANTI JOIN {apps} a USING (SK_ID_CURR)""",
             [str(RAW / "previous_application.csv"), str(RAW / "application_train.csv"), str(RAW / "application_test.csv")]),
            ("POS applicants link to an application",
             f"""SELECT count(*) FROM read_csv_auto(?) h
                 ANTI JOIN {apps} a USING (SK_ID_CURR)""",
             [str(RAW / "POS_CASH_balance.csv"), str(RAW / "application_train.csv"), str(RAW / "application_test.csv")]),
            ("installment applicants link to an application",
             f"""SELECT count(*) FROM read_csv_auto(?) h
                 ANTI JOIN {apps} a USING (SK_ID_CURR)""",
             [str(RAW / "installments_payments.csv"), str(RAW / "application_train.csv"), str(RAW / "application_test.csv")]),
            ("credit-card applicants link to an application",
             f"""SELECT count(*) FROM read_csv_auto(?) h
                 ANTI JOIN {apps} a USING (SK_ID_CURR)""",
             [str(RAW / "credit_card_balance.csv"), str(RAW / "application_train.csv"), str(RAW / "application_test.csv")]),
            ("bureau-balance contract IDs link to bureau",
             """SELECT count(*) FROM read_csv_auto(?) bb
                ANTI JOIN read_csv_auto(?) b USING (SK_ID_BUREAU)""",
             [str(RAW / "bureau_balance.csv"), str(RAW / "bureau.csv")]),
            ("application amounts are nonnegative",
             """SELECT count(*) FROM read_csv_auto(?)
                WHERE AMT_CREDIT < 0 OR AMT_INCOME_TOTAL < 0 OR AMT_ANNUITY < 0""",
             [str(RAW / "application_train.csv")]),
        ]
        for label, query, params in checks:
            violations = int(con.execute(query, params).fetchone()[0])
            results.append((label, "PASS" if violations == 0 else f"FAIL ({violations} offending rows)"))
        report_lines = [
            "# Data quality report",
            "",
            f"Generated: {datetime.now(UTC).isoformat()}",
            "",
            "Source: local Home Credit competition files. This is an offline source-data",
            "validation report; it does not establish target horizon or regulatory PD.",
            "",
            "| Check | Result |",
            "|---|---|",
        ]
        report_lines.extend(f"| {name} | {status} |" for name, status in results)
        report_lines.extend([
            "",
            "## Missingness",
            "",
            "Complete per-column counts, percentages, and inferred DuckDB types are stored in",
            "`data_quality_details.json`; this report does not imply missing values are errors.",
            "",
            "## Manifest",
            "",
            f"`{MANIFEST.relative_to(ROOT)}`",
        ])
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
        (REPORT.parent / "data_quality_details.json").write_text(
            json.dumps({"missingness": missingness, "schemas": schemas}, indent=2) + "\n",
            encoding="utf-8",
        )
        failures = [name for name, status in results if status.startswith("FAIL")]
        print(f"Validation report: {REPORT}")
        if failures:
            print("Critical validation failures: " + "; ".join(failures), file=sys.stderr)
            return 1
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    raise SystemExit(main())
