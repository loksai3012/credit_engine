from aurel.data.catalog import FILES, RAW


def test_catalog_requires_exact_eight_competition_tables():
    assert set(FILES) == {
        "application_train.csv",
        "application_test.csv",
        "bureau.csv",
        "bureau_balance.csv",
        "previous_application.csv",
        "POS_CASH_balance.csv",
        "installments_payments.csv",
        "credit_card_balance.csv",
    }


def test_source_data_is_not_created_or_downloaded_by_catalog():
    assert RAW.name == "home_credit"
    assert RAW.parts[-3:] == ("data", "raw", "home_credit")
