# Regression Results

Models are estimated on the available matched sample. Coefficients are associational and should not be interpreted as causal effects.

## Model A: OLS predicting log layoff size

- Observations: 12
- R-squared: 0.915
- AIC: 17.49

| term               |   coefficient |   std_error |   p_value |   conf_low |   conf_high |
|:-------------------|--------------:|------------:|----------:|-----------:|------------:|
| profit_margin      |       -0.023  |      2.312  |    0.9921 |    -4.5543 |      4.5084 |
| revenue_growth_yoy |        0.9433 |      2.2609 |    0.6765 |    -3.488  |      5.3746 |
| operating_margin   |        0.3129 |      3.1538 |    0.921  |    -5.8685 |      6.4943 |
| debt_to_assets     |       -1.2193 |      1.9567 |    0.5332 |    -5.0544 |      2.6157 |
| cash_to_assets     |       -1.1838 |      2.3136 |    0.6089 |    -5.7183 |      3.3508 |
| log_revenue        |        0.4621 |      0.2303 |    0.0448 |     0.0107 |      0.9135 |

## Model B: logistic regression predicting company-year layoffs

- Observations: 28
- AIC: 43.08

| term               |   coefficient |   std_error |   p_value |   conf_low |   conf_high |
|:-------------------|--------------:|------------:|----------:|-----------:|------------:|
| profit_margin      |       -1.2309 |      3.0512 |    0.6867 |    -7.2111 |      4.7494 |
| revenue_growth_yoy |       -1.6089 |      4.6615 |    0.73   |   -10.7453 |      7.5275 |
| debt_to_assets     |       -4.2103 |      3.3695 |    0.2115 |   -10.8145 |      2.3939 |
| cash_to_assets     |       -1.1771 |      4.6565 |    0.8004 |   -10.3037 |      7.9494 |
| log_revenue        |        0.0032 |      0.5213 |    0.9951 |    -1.0186 |      1.025  |
