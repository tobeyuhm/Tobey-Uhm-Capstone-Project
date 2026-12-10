# Locked changed-input result LCI-01

Prediction commit `4adaeade611c205835b259511e49b200f0879746` | run 2026-12-10T19:44:44+00:00 | `python locked_test.py` | AI closed during the run.

Changed input: `base_delay_years` 0 -> 1 (years of delay to FAA certification and first paid eVTOL service in the base case).

| Output | Before | After |
|---|---|---|
| base_value_per_share | 0.1151 | -3.1469 |
| base_external_equity_needed_usd_m | 5141.5099 | 7618.1585 |
| base_first_positive_fcff_year | 2035 | 2038 |
| base_revenue_2030_usd_m | 1156.3280 | 564.0220 |
| probability_weighted_value_today | 0.7250 | 0.6732 |
| joby_forward_expected_annual_return | -0.3562 | -0.3720 |
| runway_months_binding | 15.7350 | 15.7705 |
| issuer_cap_passed | 0.0000 | 0.0000 |
| eligibility_tests_failed | ['E1', 'E2', 'E4'] | ['E1', 'E2', 'E4'] |
| integrated_weights | {'BIL': 0.8, 'ACWI': 0.2} | {'BIL': 0.8, 'ACWI': 0.2} |
| integrated_joby_weight | 0.0000 | 0.0000 |
| integrated_net_return | 0.0676 | 0.0676 |
| integrated_volatility | 0.0221 | 0.0221 |
| satellite_5pct_forward_verdict | PASS - every checkable rule | PASS - every checkable rule |
| initiate_price_threshold | 0.0863 | 0.0000 |
| action | DEFER INVESTMENT PENDING MILESTONES | DEFER INVESTMENT PENDING MILESTONES |
| joby_weight | 0.0000 | 0.0000 |
