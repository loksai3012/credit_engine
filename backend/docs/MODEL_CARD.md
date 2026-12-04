# AUREL model card (implementation status)

## Purpose and intended use

Educational analysis and demonstration of application-only versus
full-history modeling and assumption-based expected loss. Not an automated
lending decision, regulatory capital estimate, or real-world approval tool.

## Target

Home Credit competition `TARGET` is used as a payment-difficulty event label.
Its observation horizon is not established by the available source
specification. It is not described as verified 12-month PD.

## Data and features

Model B is defined by `APPLICATION_ONLY_FEATURES`, matching fields in the
application form plus deterministic application-derived ratios and sentinel
indicator. Model A adds applicant-level historical aggregates. Point-in-time
availability and source definitions should be reviewed in the generated feature
dictionary.

## Method and evaluation

The implemented candidate is Logistic Regression with fold-independent
preprocessing, applicant-level train/calibration/policy/test partitions, a
separate sigmoid calibration model, and a policy threshold selected on the
policy-validation partition. The exact locked test metrics are written only by
an executed real-data training run. Synthetic demo artifacts are not empirical
Home Credit models and have no reportable performance.

## Limitations and fairness

Data may contain historical, social, and demographic proxies. No completed
fairness audit or regulatory compliance claim is made. Calibration and
performance may vary across groups and over time. Do not use for individual
credit decisions.

## Financial assumptions

Default illustrative LGD is 45%, configurable through `AUREL_LGD`.
Application `AMT_CREDIT` is used as an exposure proxy. Expected loss is a
simplified single-period event-probability × LGD × EAD calculation, not IFRS 9
or CECL.
