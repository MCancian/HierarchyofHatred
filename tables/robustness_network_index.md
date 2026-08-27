# Robustness Check: Network Recruitment Index

Comparison of two model specifications testing stability of psychological factor coefficients.

## Specifications

1. **Original**: `tribal_identity` only
2. **New (Primary)**: `network_recruitment_index` + `joined_alone_or_group`

## Psychological Factor Coefficients

| variable                 |   New (network_recruitment_index) |   Original (tribal_identity) |
|:-------------------------|----------------------------------:|-----------------------------:|
| IngroupIdentification    |                           -0.1930 |                      -0.2035 |
| early_contact            |                           +0.1258 |                      +0.1282 |
| isis_evil_ideology_index |                           +0.4260 |                      +0.4323 |
| outgroup_fixedness       |                           +0.1945 |                      +0.2155 |
| victim_benefits          |                           -0.1783 |                      -0.1851 |

## P-values

| variable                 |   New (network_recruitment_index) |   Original (tribal_identity) |
|:-------------------------|----------------------------------:|-----------------------------:|
| IngroupIdentification    |                            0.1564 |                       0.1401 |
| early_contact            |                            0.1783 |                       0.1064 |
| isis_evil_ideology_index |                            0.0027 |                       0.0027 |
| outgroup_fixedness       |                            0.1796 |                       0.2165 |
| victim_benefits          |                            0.0263 |                       0.0450 |

## % Change (Original → New)

| variable                 |    0 |
|:-------------------------|-----:|
| IngroupIdentification    | +5.2 |
| early_contact            | -1.9 |
| isis_evil_ideology_index | -1.5 |
| outgroup_fixedness       | -9.7 |
| victim_benefits          | +3.7 |%

## Stability Assessment

Coefficients within ±20% are considered stable:

- **IngroupIdentification**: ✓ STABLE (+5.2%)
- **early_contact**: ✓ STABLE (-1.9%)
- **isis_evil_ideology_index**: ✓ STABLE (-1.5%)
- **outgroup_fixedness**: ✓ STABLE (-9.7%)
- **victim_benefits**: ✓ STABLE (+3.7%)

## Model Fit

| specification                   |   n_obs |     aic |     bic |
|:--------------------------------|--------:|--------:|--------:|
| Original (tribal_identity)      |    1767 | 2302.65 | 2379.33 |
| New (network_recruitment_index) |    1764 | 2290.91 | 2373.04 |
