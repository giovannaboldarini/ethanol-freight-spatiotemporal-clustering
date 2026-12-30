# File S1 | Computational analysis and reproducibility materials

**Sustainability | sustainability-4709183**

Unsupervised Learning for Spatiotemporal Pattern Discovery in Brazilian Ethanol Road-Freight Prices and Implications for Sustainable Logistics

## Publication package

This is the computational supplement accompanying the accepted article (manuscript sustainability-4709183). Tables, source code, the notebook, and aggregate numerical outputs are preserved; the software inventory identifies the recorded historical environments. The literature-review documentation is distributed separately as File S2. There is no independent File S3. The broader repository also preserves the original workflow notebooks.

## Reproduction options

Extract the folder and work from its root. The private matrix is absent. No credentials, individual labels or private quotation records are distributed.

1. With Python 3 alone, run `python code/check_public.py` to check totals, consistency across aggregate files and the principal numerical comparisons. These checks do not refit any models.
2. In a fresh Python 3.12 environment, run `python -m pip install -r requirements.txt`. Run `python code/analysis.py --out public_results` to recompute the means in Table 4 and the Spearman statistics in Section 4.2 using the included scenario archive. Run `python code/figure5.py` to redraw Figure 5 from the supplied group-level series.
3. With authorized access to the study matrix, run `python code/analysis.py --csv "/path/to/nominal.csv" --out private_run` in an approved environment. This recreates 23 aggregate files. Do not distribute data, sensitive logs or individual assignments. The optional notebook runs the public checks and includes a disabled local-input option.
4. For the alternative release use a separate environment and `requirements_comparison.txt`. To rerun the alignment subset, add `--alignment-only` to the private command. For the two controlled cross-checks, exchange just the scikit-learn version across those environments. Keep the input, preprocessing, random seed and fits fixed. The comparison table records all four combinations. Thread limits of one were used.

## Inputs and completion

The restricted UTF-8 CSV has a Data column with day-first dates and 872 directed municipal route columns in their original order. Nominal BRL/m³ values use decimal points. Empty cells denote unavailable quotations. The study window comprises 700 rows from January 2021 to July 2026 with 10,481 quotations. The script validates the shape and count. It adjusts each quotation with the monthly IPCA index (IBGE SIDRA, table 1737, variable 2266) before taking period means. The last quarter contains July alone.

The main quarterly analysis requires at least 12 observed quarters. The fence uses quartiles of observed route medians with a multiplier of 1.5. Eligibility is assessed before interpolation. In the main fit, the 43 eligible routes are donors and the flagged route is then removed. Interior linear filling uses limit=2, including the first two positions of longer gaps. Distance-weighted KNN uses five neighbors and nan-euclidean distance across periods. A donor must have the target value after interpolation. Every retained route has 23 positions. Table 4 instead builds the donor pool after removing flagged routes. Its complete-series alternative follows interpolation and requires at least six rows. These distinctions are implemented explicitly.

## Manuscript and data guide

All tabular outputs are comma-delimited UTF-8 CSVs. Empty fields indicate unavailable or inapplicable statistics. Store the size strings in 04_geometry as text. Price group rank increases from 1 to 3. Absolute prices use July 2026 BRL/m³. Percentages range from 0 to 100. ARI is the adjusted Rand index. A common-route comparison uses the intersection of route identities before computing agreement.

| Section | Files under tables/ | Interpretation |
| --- | --- | --- |
| 3.1–3.5 | 00_environment, 00_IPCA | Local reference environment and monthly deflators. |
| 4.1 | 01_selection, 02_Mann_Whitney | Coverage and quote counts. The price comparison uses 42 versus 790 routes. There are 829 low-coverage candidates, 39 with no price. SD and CV require at least two prices. The single outlier is outside the tests. |
| 4.1 and Table 5 | 03_information, 03_information_by_quarter | Observed, linear and KNN cells before and after the price fence, then by quarter after filtering. |
| 4.4 and 5.2 | 04_geometry, 04_k2_k3, 04_zero_radius_audit, 04_zero_radius_transition | Own-distance and common-DTW scores, exact pair agreement, version checks and transition counts. The scalar medians use either completed or observed quarterly prices as named. |
| Table 8 | 05_density_valid_grid, 05_density_selected, 06_density_comparison, 06_noise_by_price | Grid, chosen fits and agreement among reruns. Label −1 denotes noise. In the reruns both models classed all four upper routes as noise. |
| 4.4 and Figure 5 | 07_profiles, 07_figure5 | For each route compute the sample SD and 100 × SD/mean. Across routes, observed profiles report median SD and median CV. Completed profiles also give mean SD, changes and slopes. Calendar means are distinct from barycenters. The last panel divides n_observed by n_routes. |
| 4.1, 4.4 and 5.5 | 08_sensitivity, 09_stability | Coverage thresholds, alignment radii, completion order, endpoint changes, 20 seeds and one-at-a-time deletions. The Jaccard ratio compares the most expensive group in each fit on common routes. |
| Tables 4 and 5 | 10_table4_from_archive, 10_Spearman_from_archive | Means and rank correlations from the cross-scale archives. Table 4 uses a simple mean of archived values rounded to four decimal places, with 0.44045 displayed as 0.4405. |
| 4.1, 4.2 and 4.6 | 11_C1_scales, 11_C1_table4, 11_monthly_pooled | Direct municipal computations at four resolutions. Monthly C1 group IDs 0, 1 and 2 follow Figures 3–4. The pooled population SD includes differences between routes. |

## Interpretation and scope of checks

The tables directory contains the tslearn 0.11.0 run. The versions directory contains selected 0.10.0 outputs, the four-way alignment comparison and the separate Colab environment. Each release gave 30/8/4 routes, Silhouette 0.6625, and exact completed-median agreement under unrestricted DTW. At zero radius both distance matrices equaled Euclidean distances. The maximum absolute center residual in units of the global standard deviation was 1.028586 in 0.10.0 and about 2.22 × 10⁻¹⁶ in 0.11.0. The latter matched global Euclidean K-Means with 20 starts. The main Euclidean baseline standardizes each period separately. The constrained results depend on the tslearn release. The checks do not establish the internal cause of this behavior.

The density grid uses scikit-learn. DBSCAN uses the 0.55 distance quantile with five samples and a radius rounded to 1.835242. HDBSCAN uses minimum cluster size three, minimum samples five and excess-of-mass selection. Comparisons use fixed parameters and alternative reruns (unrounded DBSCAN radius and the hdbscan package with minimum size four and default minimum samples). No historical individual label vector was available. Zero discrepancies among reruns do not certify the historical labels. No density-specific dispersion estimates are supplied.

Endpoint checks separate truncating a completed matrix, recompleting with the original donor set and retained routes, and rebuilding eligibility and completion. Seed fits use five starts. Single-quarter and single-route omissions use three starts on the completed matrix. Agreement within that matrix cannot establish stability to sample or endpoint changes.

The aggregate archive is an input to the cross-scale summaries. The regional C2 and C3 estimates, integrated variable comparisons and spatial maps rely on the study's archived analysis. This package does not refit those regional or spatial models. For context, the spatial specification uses origin or destination medians of time-averaged route prices, EPSG:5880, row-standardized four-nearest-neighbor weights, 999 permutations and an unadjusted local threshold of 0.05. No alternative spatial-weights robustness result is claimed. The Data Availability Statement identifies the broader analysis repository.

## Software inventory

See versions/software_inventory.csv for recorded versions of the archived Colab analysis, additional Colab run, and local reproducibility checks; versions not recorded historically are not inferred from current releases. The two requirements files identify the local reproduction environments, not the original full workflow environment.
