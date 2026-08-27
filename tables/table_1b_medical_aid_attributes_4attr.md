# Table 1b: Attribute Effects on Medical Aid Willingness
## Ordered Logistic Regression (Proportional Odds Model)

**Model specification:**
- Outcome: Willingness to provide lifesaving medical aid (4=Very Likely, 1=Not at All Likely)
- Predictors: Binary target attributes (no control variables)
- Standard errors: Clustered by enumerator team (5 teams)
- Sample size: N = 2,292
- Significance threshold: p < 0.005 (strict)

**Interpretation:**
- Negative coefficients = LOWER willingness to provide aid
- Positive coefficients = HIGHER willingness to provide aid
- Reference category: Peshmerga (all attributes = 0)

| Attribute | Description | Coefficient | SE | Z | P-value | 99.5% CI |
|-----------|-------------|-------------|-----|---|---------|---------|
| Combatant | Active fighter vs. civilian | -0.6420*** | 0.0991 | -6.477 | 0.0000 | [-0.920, -0.364] |
| Betrayal | Iraqi collaborator with ISIS | -0.5359*** | 0.1243 | -4.312 | 0.0000 | [-0.885, -0.187] |
| ISISAllied | Associated with ISIS/Daesh | -0.9826† | 0.3607 | -2.724 | 0.0065 | [-1.995, 0.030] |
| EthnicOutgroup | Sunni Arab vs. Kurdish | -2.4390*** | 0.1971 | -12.373 | 0.0000 | [-2.992, -1.886] |

**Threshold parameters:**
| Threshold | Estimate | SE |
|-----------|----------|-----|
| 1|2 (Very Likely / Somewhat) | -5.2762 | 0.1994 |
| 2|3 (Somewhat / Unlikely) | -0.4523 | 0.1495 |
| 3|4 (Unlikely / Not at All) | -0.2394 | 0.1312 |

**Model fit:**
- Log-Likelihood: -2180.29
- AIC: 4374.57
- BIC: 4414.73

**Notes:**
- Significance: *** p<0.005 (strict threshold), † p<0.05 (suggestive)
- Following Benjamin et al. (2018), we use p<0.005 as the threshold for claiming significance
- Confidence intervals are 99.5% CIs corresponding to the p<0.005 threshold (z=2.807)
- This model decomposes categorical conditions into additive binary attributes
- All coefficients represent effects relative to Peshmerga (all attributes = 0)