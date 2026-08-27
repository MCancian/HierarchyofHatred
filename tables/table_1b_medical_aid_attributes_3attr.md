# Table 1b: Attribute Effects on Medical Aid Willingness (3-Attribute Model)
## Ordered Logistic Regression (Proportional Odds Model)

**Model specification:**
- Outcome: Willingness to provide lifesaving medical aid (4=Very Likely, 1=Not at All Likely)
- Predictors: 3 binary target attributes (EthnicOutgroup, Betrayal, Combatant)
- Note: ISISAllied dropped due to collinearity with Betrayal ∪ Combatant
- Standard errors: Clustered by enumerator team (5 teams)
- Sample size: N = 2,292

| Attribute | Description | Coefficient | SE | Z | P-value |
|-----------|-------------|-------------|-----|---|---------|
| EthnicOutgroup | Sunni Arab vs. Kurdish (Ethnic) | -2.930*** | 0.183 | -15.98 | 0.0000 |
| Betrayal | Iraqi collaborator with ISIS | -0.861*** | 0.089 | -9.64 | 0.0000 |
| Combatant | Active fighter vs. civilian | -0.967*** | 0.129 | -7.47 | 0.0000 |

**Notes:** *** p<0.005, † p<0.05