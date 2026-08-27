                           Logit Regression Results                           
==============================================================================
Dep. Variable:           like_to_kill   No. Observations:                 1764
Model:                          Logit   Df Residuals:                     1749
Method:                           MLE   Df Model:                           14
Date:                Thu, 27 Aug 2026   Pseudo R-squ.:                 0.05698
Time:                        01:10:40   Log-Likelihood:                -1130.5
converged:                       True   LL-Null:                       -1198.8
Covariance Type:              cluster   LLR p-value:                 3.331e-22
===============================================================================================
                                  coef    std err          z      P>|z|      [0.025      0.975]
-----------------------------------------------------------------------------------------------
const                           1.6221      0.321      5.055      0.000       0.993       2.251
age                            -0.0351      0.004     -8.506      0.000      -0.043      -0.027
education_level                -0.0213      0.016     -1.294      0.196      -0.054       0.011
material_disadvantage_index     0.0208      0.039      0.531      0.596      -0.056       0.098
network_recruitment_index      -0.0003      0.031     -0.010      0.992      -0.062       0.061
joined_alone_or_group           0.3598      0.050      7.259      0.000       0.263       0.457
party_member_flag               0.2586      0.145      1.787      0.074      -0.025       0.542
rank_code                      -0.2356      0.138     -1.702      0.089      -0.507       0.036
service_resid                  -0.0152      0.006     -2.410      0.016      -0.028      -0.003
coalition_trained_flag         -0.2735      0.055     -5.005      0.000      -0.381      -0.166
victim_benefits                -0.1783      0.080     -2.222      0.026      -0.336      -0.021
early_contact                   0.1258      0.093      1.346      0.178      -0.057       0.309
isis_evil_ideology_index        0.4260      0.142      3.003      0.003       0.148       0.704
outgroup_fixedness              0.1945      0.145      1.342      0.180      -0.090       0.479
IngroupIdentification          -0.1930      0.136     -1.417      0.156      -0.460       0.074
===============================================================================================