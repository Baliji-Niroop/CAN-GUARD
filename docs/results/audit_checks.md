# Audit checks (auto-generated, SIMULATED DATA)

## A. Determinism (same seed -> identical frames)

| run | build 1 | build 2 | manifest | status |
|---|---|---|---|---|
| full_test_00000 | 62a8c1339ce91b9a | 62a8c1339ce91b9a | 62a8c1339ce91b9a | OK |
| full_train_00090 | d2142cf183bb68a4 | d2142cf183bb68a4 | d2142cf183bb68a4 | OK |
| full_train_00540 | bb820b44acfd9903 | bb820b44acfd9903 | bb820b44acfd9903 | OK |
| full_train_00990 | 2086eb0ccaf98e2a | 2086eb0ccaf98e2a | 2086eb0ccaf98e2a | OK |

## A. Absolute paths in code

none found

## A/B. Seed stability (validation vs test, frozen pipeline)

| split   |   recall_all |   fa_per_h_normal |   attack_vs_fault_macro_f1 |
|:--------|-------------:|------------------:|---------------------------:|
| val     |        0.879 |             0.000 |                      0.782 |
| test    |        0.853 |             0.291 |                      0.771 |

## B. Shortcut-learning check (attack parameters shifted outside training ranges)

| variant                         |   n_attack_scenarios |   recall_attack |   classified_attack_of_all |   attack_vs_fault_macro_f1 |
|:--------------------------------|---------------------:|----------------:|---------------------------:|---------------------------:|
| original test attacks           |              105.000 |           0.943 |                      0.800 |                      0.636 |
| shifted parameter distributions |              105.000 |           0.962 |                      0.800 |                      0.659 |

