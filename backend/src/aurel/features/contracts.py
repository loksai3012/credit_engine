APPLICATION_ONLY_FEATURES = (
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "FLAG_OWN_CAR",
    "FLAG_OWN_REALTY",
    "CNT_CHILDREN",
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "AMT_GOODS_PRICE",
    "NAME_INCOME_TYPE",
    "NAME_EDUCATION_TYPE",
    "NAME_FAMILY_STATUS",
    "NAME_HOUSING_TYPE",
    "REGION_POPULATION_RELATIVE",
    "DAYS_BIRTH",
    "DAYS_EMPLOYED",
    "DAYS_REGISTRATION",
    "DAYS_ID_PUBLISH",
    "OWN_CAR_AGE",
    "EXT_SOURCE_1",
    "EXT_SOURCE_2",
    "EXT_SOURCE_3",
    "days_employed_sentinel",
    "credit_to_income",
    "annuity_to_income",
)

CATEGORICAL_FEATURES = (
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "FLAG_OWN_CAR",
    "FLAG_OWN_REALTY",
    "NAME_INCOME_TYPE",
    "NAME_EDUCATION_TYPE",
    "NAME_FAMILY_STATUS",
    "NAME_HOUSING_TYPE",
)

HISTORY_FEATURES = (
    "bureau_credit_count",
    "bureau_active_count",
    "bureau_debt_sum",
    "bureau_overdue_sum",
    "bureau_days_credit_recent",
    "bureau_days_credit_oldest",
    "bureau_delinquency_observation_rate",
    "previous_application_count",
    "previous_approval_rate",
    "previous_credit_mean",
    "installment_late_rate",
    "installment_delay_days_mean",
    "pos_contract_count",
    "pos_dpd_mean",
    "card_contract_count",
    "card_utilization_mean",
)

FULL_HISTORY_FEATURES = APPLICATION_ONLY_FEATURES + HISTORY_FEATURES


def prepare_application(frame):
    frame = frame.copy()
    frame["days_employed_sentinel"] = (frame["DAYS_EMPLOYED"] == 365243).astype("int8")
    frame.loc[frame["DAYS_EMPLOYED"] == 365243, "DAYS_EMPLOYED"] = float("nan")
    income = frame["AMT_INCOME_TOTAL"].where(frame["AMT_INCOME_TOTAL"] > 0)
    frame["credit_to_income"] = frame["AMT_CREDIT"] / income
    frame["annuity_to_income"] = frame["AMT_ANNUITY"] / income
    return frame
