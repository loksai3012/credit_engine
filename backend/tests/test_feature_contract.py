from aurel.features.contracts import (
    APPLICATION_ONLY_FEATURES,
    FULL_HISTORY_FEATURES,
    HISTORY_FEATURES,
    prepare_application,
)


def test_application_contract_excludes_historical_features():
    assert not set(APPLICATION_ONLY_FEATURES) & set(HISTORY_FEATURES)
    assert set(APPLICATION_ONLY_FEATURES) <= set(FULL_HISTORY_FEATURES)


def test_employment_sentinel_is_unknown_and_indicated():
    import pandas as pd

    frame = pd.DataFrame(
        {"DAYS_EMPLOYED": [365243, -1000], "AMT_INCOME_TOTAL": [100, 100],
         "AMT_CREDIT": [200, 200], "AMT_ANNUITY": [10, 10]}
    )
    transformed = prepare_application(frame)
    assert transformed.loc[0, "days_employed_sentinel"] == 1
    assert pd.isna(transformed.loc[0, "DAYS_EMPLOYED"])
    assert transformed.loc[1, "days_employed_sentinel"] == 0


def test_application_ratio_handles_zero_income_without_infinity():
    import pandas as pd

    frame = pd.DataFrame(
        {"DAYS_EMPLOYED": [0], "AMT_INCOME_TOTAL": [0], "AMT_CREDIT": [200], "AMT_ANNUITY": [10]}
    )
    transformed = prepare_application(frame)
    assert pd.isna(transformed.loc[0, "credit_to_income"])
    assert pd.isna(transformed.loc[0, "annuity_to_income"])
