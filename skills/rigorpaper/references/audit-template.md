# AUDIT.md template (phase 0)

Use for a rejected or abandoned study. The aim is to find out what is actually wrong, not to summarise the reviews.

## 0. Recomputed facts
Recompute from the old code/notebooks/logs, with file references:
- training budget per configuration (epochs, steps, batch, early stopping, schedule) — unequal budgets are the most
  common hidden confound in ablations;
- number of seeds per configuration;
- split: official or ad hoc, fixed or regenerated per run, overlap/leakage between train/val/test;
- compute numbers (params, FLOPs/MACs: check the counter and the input size);
- whether baselines were run on the same split or copied from other papers.

## 1. What the reviewers said
Table: venue, reviewer, point (≤10 words, paraphrased), our check (confirmed / partly / wrong), evidence.
Keep the review files themselves in `private/` (venue reviews are usually confidential).

## 2. Defects nobody named
Ranked by how much they change the conclusions.

## 3. What is salvageable
Code, data pipeline, ideas, figures — and what must be redone.

## 4. Implications for the new study
Each defect → the design rule in the pre-registration that prevents it.
