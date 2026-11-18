# Analysis

Analyses that use the finished tables. Notebooks here **read** `../table_*/output/` and never change them.

| Notebook | Tests | Tables |
|---|---|---|
| `01_permit_signal_tests.ipynb` | 1. permit intensity in Loudoun, Prince William, Fairfax · 2. naive forecast benchmark · 3. event study around the first permit (Q1–Q3) · 4. hyperscale vs colocation (Q6) · 5. recent vs earlier hosts (Q8) | A, B, C |

Figures are saved to `figures/` (`t1_…` to `t5_…`, one prefix per test).

## Run

From this folder, with Python 3:

```
pip install pandas numpy matplotlib jupyter
jupyter nbconvert --to notebook --execute --inplace 01_permit_signal_tests.ipynb
```

or open the notebook in VS Code and click **Run All**. A full run takes about 3 minutes (bootstrap intervals). Results are reproducible: the random seed is fixed in the settings cell.

## Settings

The first code cell holds the team decisions the results depend on. Change them there, not in the code below:

| Setting | Current value | Why |
|---|---|---|
| `CONSTRUCTION_LAST_YEAR` | 2024 | Construction is withheld for about 27% of locality-periods from 2025 |
| `DROP_MANASSAS_CITY_23` | True | Its construction value is withheld in 88% of periods |
| `ALEXANDRIA_IN_NOVA` | True | Table B currently puts Alexandria in "Rest of Virginia" |

## Definitions used throughout

- **Growth**: year-over-year % change in QCEW private employment.
- **Excess growth**: a locality's growth minus the median growth of never-host localities in the same period and metro group.
- **Host**: a locality with a Table A site first permitted by 2025-12-31, using the true first dates in `site_first_dates.csv`.
- Annual (2005–2025) and quarterly (2019–2025) data are analysed separately, never mixed.

All results are descriptive associations, not causal effects. The notebook's last section summarizes the findings and how confident each one is.
