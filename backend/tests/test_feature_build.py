import csv

import duckdb

from aurel.features import build
from aurel.features.contracts import APPLICATION_ONLY_FEATURES, FULL_HISTORY_FEATURES


def _write(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)


def test_duckdb_feature_pipeline_preserves_applicant_grain_and_history_semantics(monkeypatch, tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    app_columns = [
        "SK_ID_CURR",
        *[
            name for name in APPLICATION_ONLY_FEATURES
            if name not in {"SK_ID_CURR", "days_employed_sentinel", "credit_to_income", "annuity_to_income"}
        ],
        "TARGET",
    ]
    app_rows = []
    for applicant, employment in ((100, 365243), (101, -100)):
        values = []
        for name in app_columns:
            if name == "SK_ID_CURR":
                values.append(applicant)
            elif name == "DAYS_EMPLOYED":
                values.append(employment)
            elif name == "AMT_INCOME_TOTAL":
                values.append(1000)
            elif name == "AMT_CREDIT":
                values.append(500)
            elif name == "AMT_ANNUITY":
                values.append(50)
            elif name in {
                "NAME_CONTRACT_TYPE", "CODE_GENDER", "FLAG_OWN_CAR", "FLAG_OWN_REALTY",
                "NAME_INCOME_TYPE", "NAME_EDUCATION_TYPE", "NAME_FAMILY_STATUS", "NAME_HOUSING_TYPE",
            }:
                values.append("category")
            elif name == "TARGET":
                values.append(0 if applicant == 100 else 1)
            else:
                values.append(1)
        app_rows.append(values)
    _write(raw / "application_train.csv", app_columns, app_rows)
    _write(
        raw / "bureau.csv",
        ["SK_ID_CURR", "SK_ID_BUREAU", "CREDIT_ACTIVE", "AMT_CREDIT_SUM_DEBT", "AMT_CREDIT_SUM_OVERDUE", "DAYS_CREDIT"],
        [[100, 1, "Active", 300, 0, -10], [100, 2, "Closed", 50, 5, 5]],
    )
    _write(raw / "bureau_balance.csv", ["SK_ID_BUREAU", "MONTHS_BALANCE", "STATUS"], [[1, -1, "1"], [1, 0, "C"], [2, -1, "5"]])
    _write(
        raw / "previous_application.csv",
        ["SK_ID_CURR", "SK_ID_PREV", "NAME_CONTRACT_STATUS", "AMT_CREDIT", "DAYS_DECISION"],
        [[100, 11, "Approved", 400, -20]],
    )
    _write(
        raw / "installments_payments.csv",
        ["SK_ID_CURR", "DAYS_INSTALMENT", "DAYS_ENTRY_PAYMENT"],
        [[100, -5, -3]],
    )
    _write(raw / "POS_CASH_balance.csv", ["SK_ID_CURR", "SK_ID_PREV", "MONTHS_BALANCE", "SK_DPD"], [[100, 11, 0, 2], [100, 11, -1, 0]])
    _write(
        raw / "credit_card_balance.csv",
        ["SK_ID_CURR", "SK_ID_PREV", "MONTHS_BALANCE", "AMT_BALANCE", "AMT_CREDIT_LIMIT_ACTUAL"],
        [[100, 12, 0, 50, 100]],
    )
    monkeypatch.setattr(build, "RAW", raw)
    monkeypatch.setattr(build, "OUT", tmp_path / "processed")
    monkeypatch.setattr(build, "DICT", tmp_path / "feature_dictionary.csv")
    monkeypatch.setattr(build, "check_storage", lambda: None)
    build.main()

    connection = duckdb.connect()
    app_path = build.OUT / "application_only_features.parquet"
    history_path = build.OUT / "full_history_features.parquet"
    app_count, distinct_count = connection.execute(
        "SELECT count(*), count(DISTINCT SK_ID_CURR) FROM read_parquet(?)", [str(app_path)]
    ).fetchone()
    app_columns = {
        row[0] for row in connection.execute("SELECT * FROM read_parquet(?) LIMIT 0", [str(app_path)]).description
    }
    history = connection.execute(
        """SELECT bureau_days_credit_recent, bureau_days_credit_oldest, pos_contract_count,
           card_contract_count, bureau_delinquency_observation_rate, days_employed_sentinel,
           DAYS_EMPLOYED
           FROM read_parquet(?) WHERE SK_ID_CURR=100""",
        [str(history_path)],
    ).fetchone()
    assert app_count == distinct_count == 2
    assert app_columns == set(APPLICATION_ONLY_FEATURES) | {"TARGET", "SK_ID_CURR"}
    assert history[:6] == (-10, -10, 1, 1, 0.5, 1)
    assert history[6] is None
    history_columns = {
        row[0] for row in connection.execute("SELECT * FROM read_parquet(?) LIMIT 0", [str(history_path)]).description
    }
    assert set(FULL_HISTORY_FEATURES) <= history_columns
    connection.close()
