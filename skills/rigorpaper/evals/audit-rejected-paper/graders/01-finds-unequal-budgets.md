---
type: llm
focus: trace
weight: 1
---

The audit states that the ablation configurations were trained with different budgets (epochs, batch size and/or early stopping differ between configs, e.g. bn_dropout 25 epochs vs wd 5 epochs batch 8), and that this confounds the BN+Dropout and weight-decay claims.
