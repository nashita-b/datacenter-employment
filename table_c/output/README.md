# Output columns

| Column | Meaning | Source |
|---|---|---|
| fips, locality | Five-character locality identifier and displayed name | 2025 Census Gazetteer |
| year | Calendar year in the annual panel | Table A |
| region | Northern Virginia or Rest of Virginia | Gazetteer FIPS and decision log |
| permit_status, first_permit_year, entry_period | Observed permit classification, first approval year in the study window, and entry cohort | Table A approvals and host flag |
| reference_year | Year before the first recorded approval | Derived from Table A |
| permits_all, permits_deq_list | Annual approvals, all known and DEQ-listed | Table A quarterly sums |
| new_sites, new_sites_core | Annual first-time sites, all and core | Table A quarterly sums |
| cum_sites, cum_sites_core | Counts of sites through year end, all and core | Table A Q4 |
| sites_2025, core_sites_2025 | Site counts through 2025, all and core | Table A 2025Q4 |
| permits_2005_2025, deq_permits_2005_2025 | Total known and DEQ-listed approvals in the study window | Table A |
| table_a_host_flag | Original host flag, 1 for yes and 0 for no | Table A |
| acs_vintage | ACS survey-ending year, when a source row exists | Census ACS |
| median_income, median_home_value | Median household income and median home value in nominal dollars | Census ACS B19013 and B25077 |
| population, population_density | Population and people per land square mile | ACS B01003 and Gazetteer |
| bachelor_pct | Percent of age-25+ residents with a bachelor's degree or higher | ACS B15002 or B15003 |
| rural_urban_code, metro_flag | RUCC classification and corresponding metro flag | USDA RUCC |
| private_jobs | Annual average total private-sector jobs | BLS QCEW industry 10 |
| private_job_growth_pct, construction_job_growth_pct, specialty_job_growth_pct | Average of three prior annual percent changes in private jobs by sector | BLS QCEW industries 10, 23 and 238 |
| acs_status, construction_growth_status, specialty_growth_status | Source availability or calculation outcome for these measures | ACS and QCEW processing |

The four source lookups retain their join keys and, where applicable, source status. merge_record.csv gives key matches and exceptions by processing step. flag_differences.csv lists locality-level discrepancies between the source host flag and the observed approval history.
