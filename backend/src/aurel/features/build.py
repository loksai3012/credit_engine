from __future__ import annotations

import csv
import json
from pathlib import Path

import duckdb

from aurel.data.catalog import RAW
from aurel.data.preflight import check_storage
from aurel.data.settings import configure_duckdb
from aurel.features.contracts import (
    APPLICATION_ONLY_FEATURES,
    FULL_HISTORY_FEATURES,
    HISTORY_FEATURES,
)

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "data" / "processed"
DICT = ROOT / "reports" / "features" / "feature_dictionary.csv"


def qpath(name: str) -> str:
    return str(RAW / name).replace("'", "''")


def base_application() -> str:
    return f"read_csv_auto('{qpath('application_train.csv')}', sample_size=10000)"


def history_query() -> str:
    return f"""
    WITH app AS (
      SELECT * FROM {base_application()}
    ),
    bureau_roll AS (
      SELECT SK_ID_CURR,
        count(*) AS bureau_credit_count,
        count(*) FILTER (WHERE CREDIT_ACTIVE = 'Active') AS bureau_active_count,
        sum(TRY_CAST(AMT_CREDIT_SUM_DEBT AS DOUBLE)) AS bureau_debt_sum,
        sum(TRY_CAST(AMT_CREDIT_SUM_OVERDUE AS DOUBLE)) AS bureau_overdue_sum,
        max(TRY_CAST(DAYS_CREDIT AS DOUBLE)) AS bureau_days_credit_recent,
        min(TRY_CAST(DAYS_CREDIT AS DOUBLE)) AS bureau_days_credit_oldest
      FROM read_csv_auto('{qpath('bureau.csv')}', sample_size=10000)
      WHERE TRY_CAST(DAYS_CREDIT AS DOUBLE) <= 0
      GROUP BY SK_ID_CURR
    ),
    bureau_delinquency AS (
      SELECT b.SK_ID_CURR,
        avg(CASE WHEN bb.STATUS IN ('1','2','3','4','5') THEN 1.0 ELSE 0.0 END)
          AS bureau_delinquency_observation_rate
      FROM read_csv_auto('{qpath('bureau.csv')}', sample_size=10000) b
      JOIN read_csv_auto('{qpath('bureau_balance.csv')}', sample_size=10000) bb
        ON b.SK_ID_BUREAU = bb.SK_ID_BUREAU
      WHERE TRY_CAST(b.DAYS_CREDIT AS DOUBLE) <= 0
      GROUP BY b.SK_ID_CURR
    ),
    previous_roll AS (
      SELECT SK_ID_CURR,
        count(*) AS previous_application_count,
        avg(CASE WHEN NAME_CONTRACT_STATUS = 'Approved' THEN 1.0 ELSE 0.0 END)
          AS previous_approval_rate,
        avg(TRY_CAST(AMT_CREDIT AS DOUBLE)) AS previous_credit_mean
      FROM read_csv_auto('{qpath('previous_application.csv')}', sample_size=10000)
      WHERE TRY_CAST(DAYS_DECISION AS DOUBLE) <= 0
      GROUP BY SK_ID_CURR
    ),
    installment_roll AS (
      SELECT SK_ID_CURR,
        avg(CASE WHEN TRY_CAST(DAYS_ENTRY_PAYMENT AS DOUBLE) >
          TRY_CAST(DAYS_INSTALMENT AS DOUBLE) THEN 1.0 ELSE 0.0 END) AS installment_late_rate,
        avg(greatest(TRY_CAST(DAYS_ENTRY_PAYMENT AS DOUBLE) -
          TRY_CAST(DAYS_INSTALMENT AS DOUBLE), 0.0)) AS installment_delay_days_mean
      FROM read_csv_auto('{qpath('installments_payments.csv')}', sample_size=10000)
      WHERE TRY_CAST(DAYS_INSTALMENT AS DOUBLE) <= 0
        AND (DAYS_ENTRY_PAYMENT IS NULL OR TRY_CAST(DAYS_ENTRY_PAYMENT AS DOUBLE) <= 0)
      GROUP BY SK_ID_CURR
    ),
    pos_roll AS (
      SELECT SK_ID_CURR, count(DISTINCT SK_ID_PREV) AS pos_contract_count,
        avg(TRY_CAST(SK_DPD AS DOUBLE)) AS pos_dpd_mean
      FROM read_csv_auto('{qpath('POS_CASH_balance.csv')}', sample_size=10000)
      WHERE TRY_CAST(MONTHS_BALANCE AS DOUBLE) <= 0
      GROUP BY SK_ID_CURR
    ),
    card_roll AS (
      SELECT SK_ID_CURR, count(DISTINCT SK_ID_PREV) AS card_contract_count,
        avg(TRY_CAST(AMT_BALANCE AS DOUBLE) /
          nullif(TRY_CAST(AMT_CREDIT_LIMIT_ACTUAL AS DOUBLE), 0.0)) AS card_utilization_mean
      FROM read_csv_auto('{qpath('credit_card_balance.csv')}', sample_size=10000)
      WHERE TRY_CAST(MONTHS_BALANCE AS DOUBLE) <= 0
      GROUP BY SK_ID_CURR
    ),
    assembled AS (
      SELECT app.*,
        br.bureau_credit_count, br.bureau_active_count, br.bureau_debt_sum,
        br.bureau_overdue_sum, br.bureau_days_credit_recent, br.bureau_days_credit_oldest,
        bd.bureau_delinquency_observation_rate,
        pr.previous_application_count, pr.previous_approval_rate, pr.previous_credit_mean,
        ir.installment_late_rate, ir.installment_delay_days_mean,
        pos.pos_contract_count, pos.pos_dpd_mean,
        cr.card_contract_count, cr.card_utilization_mean
      FROM app
      LEFT JOIN bureau_roll br USING (SK_ID_CURR)
      LEFT JOIN bureau_delinquency bd USING (SK_ID_CURR)
      LEFT JOIN previous_roll pr USING (SK_ID_CURR)
      LEFT JOIN installment_roll ir USING (SK_ID_CURR)
      LEFT JOIN pos_roll pos USING (SK_ID_CURR)
      LEFT JOIN card_roll cr USING (SK_ID_CURR)
    )
    SELECT * REPLACE (
        CASE WHEN DAYS_EMPLOYED = 365243 THEN NULL ELSE DAYS_EMPLOYED END AS DAYS_EMPLOYED
      ),
      CASE WHEN DAYS_EMPLOYED = 365243 THEN 1 ELSE 0 END AS days_employed_sentinel,
      AMT_CREDIT / nullif(AMT_INCOME_TOTAL, 0) AS credit_to_income,
      AMT_ANNUITY / nullif(AMT_INCOME_TOTAL, 0) AS annuity_to_income
    FROM assembled
    """


def write_dictionary() -> None:
    definitions = {
        "bureau_credit_count": ("bureau.csv", "SK_ID_CURR, DAYS_CREDIT", "COUNT(*) where DAYS_CREDIT <= 0 per applicant", "count", "Eligible bureau records", "No record means no linked bureau data."),
        "bureau_active_count": ("bureau.csv", "SK_ID_CURR, CREDIT_ACTIVE, DAYS_CREDIT", "COUNT(*) where CREDIT_ACTIVE='Active' and DAYS_CREDIT <= 0", "count", "Eligible active bureau records", "No record means no linked bureau data."),
        "bureau_debt_sum": ("bureau.csv", "AMT_CREDIT_SUM_DEBT, DAYS_CREDIT", "SUM(AMT_CREDIT_SUM_DEBT) where DAYS_CREDIT <= 0", "currency units", "Reported outstanding bureau debt", "No records or all-missing debt can both yield null."),
        "bureau_overdue_sum": ("bureau.csv", "AMT_CREDIT_SUM_OVERDUE, DAYS_CREDIT", "SUM(AMT_CREDIT_SUM_OVERDUE) where DAYS_CREDIT <= 0", "currency units", "Reported overdue bureau balance", "No records or all-missing overdue data can yield null."),
        "bureau_days_credit_recent": ("bureau.csv", "DAYS_CREDIT", "MAX(DAYS_CREDIT) where DAYS_CREDIT <= 0 per applicant", "days relative to application", "Most recent eligible bureau record", "No eligible record yields null."),
        "bureau_days_credit_oldest": ("bureau.csv", "DAYS_CREDIT", "MIN(DAYS_CREDIT) where DAYS_CREDIT <= 0 per applicant", "days relative to application", "Oldest eligible bureau record", "No eligible record yields null."),
        "bureau_delinquency_observation_rate": ("bureau.csv, bureau_balance.csv", "DAYS_CREDIT, SK_ID_BUREAU, STATUS", "Mean(STATUS in {'1','2','3','4','5'}) over linked eligible monthly bureau-balance observations", "observation proportion", "Fraction of observed bureau-balance months in statuses 1–5", "Null when no linked monthly observations exist."),
        "previous_application_count": ("previous_application.csv", "SK_ID_CURR, DAYS_DECISION", "COUNT(*) where DAYS_DECISION <= 0 per applicant", "count", "Prior applications", "No prior application yields null."),
        "previous_approval_rate": ("previous_application.csv", "NAME_CONTRACT_STATUS, DAYS_DECISION", "Mean(NAME_CONTRACT_STATUS='Approved') where DAYS_DECISION <= 0", "proportion", "Fraction of prior applications approved", "No prior application yields null."),
        "previous_credit_mean": ("previous_application.csv", "AMT_CREDIT, DAYS_DECISION", "Mean(AMT_CREDIT) where DAYS_DECISION <= 0", "currency units", "Mean previous application credit amount", "No valid prior credit amount yields null."),
        "installment_late_rate": ("installments_payments.csv", "DAYS_INSTALMENT, DAYS_ENTRY_PAYMENT", "Mean(DAYS_ENTRY_PAYMENT > DAYS_INSTALMENT) for scheduled and payment days <= 0", "proportion", "Fraction of eligible instalment records paid late", "No eligible installment records yields null."),
        "installment_delay_days_mean": ("installments_payments.csv", "DAYS_INSTALMENT, DAYS_ENTRY_PAYMENT", "Mean(max(DAYS_ENTRY_PAYMENT-DAYS_INSTALMENT, 0)) for eligible records", "days", "Mean nonnegative days late across eligible records", "No eligible installment records yields null."),
        "pos_contract_count": ("POS_CASH_balance.csv", "SK_ID_PREV, MONTHS_BALANCE", "COUNT(DISTINCT SK_ID_PREV) where MONTHS_BALANCE <= 0 per applicant", "distinct contracts", "Distinct POS/Cash contracts, not monthly rows", "No linked snapshots yields null."),
        "pos_dpd_mean": ("POS_CASH_balance.csv", "SK_DPD, MONTHS_BALANCE", "Mean(SK_DPD) over monthly snapshots where MONTHS_BALANCE <= 0", "days", "Mean POS snapshot days past due", "No linked snapshots yields null."),
        "card_contract_count": ("credit_card_balance.csv", "SK_ID_PREV, MONTHS_BALANCE", "COUNT(DISTINCT SK_ID_PREV) where MONTHS_BALANCE <= 0 per applicant", "distinct contracts", "Distinct credit-card contracts, not monthly rows", "No linked snapshots yields null."),
        "card_utilization_mean": ("credit_card_balance.csv", "AMT_BALANCE, AMT_CREDIT_LIMIT_ACTUAL, MONTHS_BALANCE", "Mean(AMT_BALANCE / AMT_CREDIT_LIMIT_ACTUAL) where MONTHS_BALANCE <= 0 and limit != 0", "ratio", "Mean observed monthly card utilization", "Null when no valid nonzero-limit snapshot exists."),
        "days_employed_sentinel": ("application_train.csv", "DAYS_EMPLOYED", "1 when DAYS_EMPLOYED=365243; else 0", "binary", "Marks source employment sentinel", "Always observed after transformation."),
        "credit_to_income": ("application_train.csv", "AMT_CREDIT, AMT_INCOME_TOTAL", "AMT_CREDIT / AMT_INCOME_TOTAL when income != 0", "ratio", "Requested credit relative to reported income", "Null when income is missing or zero."),
        "annuity_to_income": ("application_train.csv", "AMT_ANNUITY, AMT_INCOME_TOTAL", "AMT_ANNUITY / AMT_INCOME_TOTAL when income != 0", "ratio", "Annuity relative to reported income", "Null when annuity/income unavailable or income zero."),
    }
    DICT.parent.mkdir(parents=True, exist_ok=True)
    with DICT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "feature_name", "source_table", "source_columns", "formula",
            "aggregation_method", "observation_window", "unit",
            "business_interpretation", "missingness_interpretation",
            "point_in_time_availability", "model_a_membership", "model_b_membership",
        ])
        for name in APPLICATION_ONLY_FEATURES:
            if name in definitions:
                table, columns, formula, unit, interpretation, missingness = definitions[name]
            else:
                table, columns, formula, unit = (
                    "application_train.csv", name, f"Use application field {name} as supplied",
                    "source field unit",
                )
                interpretation = f"Application-time source field: {name}."
                missingness = "Missing source values remain missing for training-time imputation."
            writer.writerow([
                name, table, columns, formula, "raw field / deterministic transform",
                "application decision-time fields", unit, interpretation, missingness,
                "available in application record subject to source collection", "yes", "yes",
            ])
        for name in HISTORY_FEATURES:
            table, columns, formula, unit, interpretation, missingness = definitions[name]
            writer.writerow([
                name, table, columns, formula, "applicant-level grouped aggregate",
                "historical records at or before application (relative day/month <= 0)",
                unit, interpretation, missingness, "source date filter applied; verify per row", "yes", "no",
            ])


def main() -> None:
    check_storage()
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    configure_duckdb(con)
    try:
        app_select = ", ".join(
            f'"{name}"' for name in APPLICATION_ONLY_FEATURES
            if name not in {"days_employed_sentinel", "credit_to_income", "annuity_to_income", "DAYS_EMPLOYED"}
        )
        con.execute(
            f"""COPY (
              SELECT {app_select},
                CASE WHEN DAYS_EMPLOYED = 365243 THEN NULL ELSE DAYS_EMPLOYED END AS DAYS_EMPLOYED,
                TARGET,
                CASE WHEN DAYS_EMPLOYED = 365243 THEN 1 ELSE 0 END AS days_employed_sentinel,
                AMT_CREDIT / nullif(AMT_INCOME_TOTAL, 0) AS credit_to_income,
                AMT_ANNUITY / nullif(AMT_INCOME_TOTAL, 0) AS annuity_to_income,
                SK_ID_CURR
              FROM {base_application()}
            ) TO '{(OUT / 'application_only_features.parquet')}' (FORMAT PARQUET)"""
        )
        con.execute(f"COPY ({history_query()}) TO '{(OUT / 'full_history_features.parquet')}' (FORMAT PARQUET)")
        for filename in ("application_only_features.parquet", "full_history_features.parquet"):
            count, unique_count = con.execute(
                f"SELECT count(*), count(DISTINCT SK_ID_CURR) FROM read_parquet('{OUT / filename}')"
            ).fetchone()
            if count != unique_count:
                raise ValueError(f"{filename} contains duplicate applicant rows.")
        write_dictionary()
        metadata = {
            "application_only_features": list(APPLICATION_ONLY_FEATURES),
            "full_history_features": list(FULL_HISTORY_FEATURES),
            "target": "TARGET event; observation horizon is not verified",
        }
        (OUT / "feature_schema.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        print(f"Feature datasets written to {OUT}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
