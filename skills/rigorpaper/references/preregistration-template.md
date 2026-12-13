# PREREGISTRATION.md template

Commit this before the first real run. Afterwards, change it only by appending dated amendments made before the
affected runs, each with its reason. Never edit an earlier section.

## 1. Question and contribution
One paragraph. The contribution in one sentence. Closest prior work and the difference.

## 2. Data
Datasets, version/source/licence, splits (how made, seed, where saved), preprocessing, input size, known caveats.

## 3. Design
- Configurations (factors × levels), baselines (and why these are the strongest relevant ones).
- Fixed training budget per dataset; hyper-parameter selection protocol (same budget for method and baselines; on
  validation only).
- Seeds: list them (≥5).
- Primary metric(s); secondary metrics.

## 4. Hypotheses
For each Hk:
- statement;
- comparison and unit of analysis (run / configuration / class / image);
- test (e.g. sign test over configurations, paired Wilcoxon over classes, bootstrap CI);
- multiplicity correction and family (e.g. Holm over the 7 fractions of H3);
- **decision rule**: "supported if … ; not supported otherwise" — precise enough that a stranger gets the same verdict;
- what would count as a surprising or disconfirming result.

## 5. Analysis plan
Intervals (which bootstrap, how many resamples, resampling unit), effect sizes, sensitivity analyses for random
choices inside the method, exploratory analyses already foreseen (labelled as such).

## 6. Frozen artefacts (committed with this file)
- Split files and their SHA-256 hashes, produced by a deterministic script (run it twice; the hashes must match).
- The analysis script that computes every metric, test and verdict, with a `--selftest` on synthetic data. The
  real results are later produced by this exact script.
- Optional but stronger: register the plan on OSF or AsPredicted for a third-party timestamp, since the authors'
  own commit dates can be questioned.

## 7. Compute plan
Platform, runs × time per run, total, what is cut first if over budget.

## 8. Amendments
- YYYY-MM-DD — change — reason — affected runs not yet started: yes.
