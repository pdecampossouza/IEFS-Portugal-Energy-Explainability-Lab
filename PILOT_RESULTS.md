# Lisbon — teacher's worked example (executed)

The single-seed reference run used the published IEFS 0.3.0a1 package. 661 eligible bootstrap rows (199 high); 334 validation rows (103 high); 333 final test rows (114 high). Threshold 104.01 MWh per six hours. Validation starts 2023-04-17 00:00 UTC; test starts 2023-07-09 12:00 UTC. No input values were clipped. Both fuzzy configurations were selected solely from validation. 12 candidate fits, no failures.

| Model / cap | Climate + calendar validation BA | Climate + calendar + energy validation BA |
|---|---:|---:|
| IEFNN / 3 | 51.64% | 49.84% |
| IEFNN / 5 | 67.17% | 52.32% |
| IEFNN / 10 | 51.35% | 77.32% |
| ENFS-Uni0 / 3 | 66.18% | 49.89% |
| ENFS-Uni0 / 5 | 91.36% | 52.78% |
| ENFS-Uni0 / 10 | 94.06% | 91.90% |

ENFS-Uni0 with cap 10 was selected for both feature sets with tolerance 2 pp. In the climate/calendar setting 5 rules were just outside the tolerance: 2.70 pp below the best. This is a useful motivation for discussion, not a reason to retune the tolerance using test results.

| Final test | Accuracy | Balanced accuracy | Macro-F1 |
|---|---:|---:|---:|
| Majority | 65.77% | 50.00% | 0.3967 |
| Persistence (energy) | 65.17% | 61.32% | 0.6132 |
| Same block yesterday (energy) | 83.78% | 81.99% | 0.8199 |
| Online logistic, climate/calendar | 93.09% | 92.02% | 0.9228 |
| Online logistic, climate/calendar/energy | 93.99% | 92.07% | 0.9315 |
| Calendar lookup (no weather) | 98.20% | 98.63% | 0.9802 |
| ENFS-Uni0, climate/calendar | 98.20% | 98.63% | 0.9802 |
| ENFS-Uni0, climate/calendar/energy | 98.20% | 98.63% | 0.9802 |

**Most important conclusion:** both selected fuzzy systems and the simple calendar lookup made exactly the same 333 test predictions (213 TN, 6 FP, 0 FN, 114 TP). Thus the fuzzy models did not demonstrate incremental held-out predictive value over calendar alone. The calendar benchmark's validation BA was 87.59%, lower than both selected fuzzy candidates. This is a single split and one seed, not proof of climate irrelevance. It is an important caution about regular load schedules and potentially profiled consumption data. In this case adding lags yielded no gain in the holdout and increased effective rule terms. A simple calendar predictor may be the most parsimonious choice for prediction in this particular period; fuzzy rules remain a valuable object of analysis in the XAI assignment.

| Interpretability (final snapshot; same trailing 120 eligible timestamps) | Climate/calendar | Climate/calendar/energy |
|---|---:|---:|
| Actual rules | 10 | 10 |
| Mean effective terms (impact >= 0.2; display only) | 6 | 8 |
| Native empirical coverage at epsilon 0.1 | 1.000 | 1.000 |
| Geometric empirical coverage | 1.000 | 1.000 |
| Geometric distinguishability | 0.637 | 0.377 |
| Activation distinguishability | 0.609 | 0.559 |
| Consistency (IEFS operational) | 0.803 | 0.737 |

Do not infer that adding two input dimensions *causes* the geometric metric reduction; geometric spaces differ. Look at individual rules and common reference points, as well as native activation metrics. ENFS-Uni0 uses shared feature-impact estimates, not separately learned local weights for every rule. At the final climate/calendar snapshot, weekend impact was 1.000, target UTC hour 0.766, radiation 0.599, humidity 0.346, CDH22 0.341 and HDH18 0.341. These parameters align with the observed schedule-dominated result, not a causal ranking.

## Example learned rule, not an invented explanation

Final climate/calendar rule R0000 (AND; preferred class 1) has centers: HDH18 35.32 deg C h (High), CDH22 0 (Low), humidity 86.88% (High), radiation 0 (Low), target block starts around 06:00 UTC, weekday (weekend center 0). Class coefficients -0.52739 / +0.52739. All six antecedents exceed 0.2. The centers describe a learned premise; wide Gaussian spreads mean it is not a crisp conjunction. The rule preference is not the complete model prediction. Inspect native activation, support and additive contributions before attributing a decision to it.

Fidelity: eight checkpoints per feature set, 20 comparisons per checkpoint, 320 total decision/score/decomposition checks passed (maximum absolute score discrepancy 1.22e-15). The two final snapshots and local pre-update explanations are in `results/`. This pilot does not establish human-comprehensibility or causal validity.
