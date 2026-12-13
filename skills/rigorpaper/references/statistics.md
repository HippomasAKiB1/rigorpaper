# Statistics that hold up in review

Pick the unit of analysis first: the thing that varies independently (seed-run, configuration, class, image). Most
errors come from treating dependent units as independent.

## Default toolkit
- **Seeds:** ≥5 per configuration. Report mean ± SD (or 95% CI) over seeds; never the best seed.
- **Method vs baseline across many configurations:** sign test (or Wilcoxon signed-rank) over configuration means;
  report wins/total and the median difference.
- **Per-class effects:** paired Wilcoxon over classes; say that classes share images (not independent across runs).
- **Two cells with different variances:** Welch t-test / Welch CI for simple effects; pooled-variance ANOVA/OLS only if
  variances are similar (check the SDs).
- **Intervals on one test set:** image-level paired bootstrap (≥1000 resamples, percentile CI); say which seed or that
  seeds were pooled.
- **Multiplicity:** Holm within each pre-registered family; say which family. Exploratory results: state "uncorrected"
  or correct them too.
- **Calibration of decision thresholds / small validation sets:** use cross-fitting (K folds) for any parameter chosen
  on validation data; report sensitivity to the fold assignment (≥10 fold seeds).

## Reporting rules
- Effect size with interval before p-value. Give n.
- "No significant difference" is not "equal"; give the interval.
- Separate pre-registered and exploratory results in the text and tables.
- When the size of a gain is comparable to the effect of a random choice (fold assignment, seed), say so.
- Report negative and null results with the same care as positive ones.
