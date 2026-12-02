diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -3,6 +3,114 @@
 **Teacher's reference pilot | Lisboa, CP4 1000 | 7-week Explainable AI course**
 
 Can we predict high electricity consumption in the next six hours with a compact, understandable evolving fuzzy model? This kit uses real regional E-REDES energy data and historical Open-Meteo weather. It is an initial teaching example, not a validated operational electricity forecasting service. Lisbon is reserved for the teacher's demonstration and must not be assigned to student groups.
+
+[Run the experiment](#run-the-reference-experiment) · [Experimental results](#lisbon-worked-example--from-prediction-to-explanation) · [Shared protocol](#one-protocol-for-all-groups) · [Student project guide](PROJECT_GUIDE.md) · [IEFS documentation](https://pdecampossouza.github.io/IEFS/)
+
+## Lisbon worked example — from prediction to explanation
+
+**The goal is not only to predict correctly, but to understand what the model has learned, how its rules support a decision, and how its knowledge changes over time.** The following figures are genuine outputs from the archived teacher's experiment in [`results/`](results/). They use the original published IEFS **0.3.0a1** release, one chronological split and seed 42. A new execution writes its own results and version metadata separately; it does not replace this historical evidence.
+
+| Observations | Experimental protocol | Selected fuzzy models | Fidelity checks |
+| :---: | :---: | :---: | :---: |
+| 1,336 six-hour blocks; 1,328 eligible | 661 bootstrap / 334 validation / 333 test | 12 candidates; ENFS-Uni0 selected for both feature sets | 320/320 passed |
+
+### 1. Predict electricity demand in a changing stream
+
+![Observed energy consumption, bootstrap threshold and predicted high-demand classes during the first two test weeks](results/test_first_two_weeks.png)
+
+*Observed energy and binary predictions during the first two held-out weeks. The threshold (104.01 MWh per six hours) was determined from the bootstrap period alone. Predictions precede learning from the corresponding labels.*
+
+![Held-out balanced accuracy for fuzzy models and conventional baselines](results/baseline_comparison.png)
+
+Both selected ENFS-Uni0 configurations achieved **98.63% balanced accuracy**, 98.20% accuracy and 0.9802 macro-F1 over the 333 test blocks. However, the simple calendar lookup made exactly the same predictions (213 TN, 6 FP, 0 FN, 114 TP). This is a central teaching result: **a more expressive model is not automatically a better predictor**. The strong calendar benchmark must remain in every regional comparison. These results do not establish that weather is irrelevant or that fuzzy modelling outperforms calendar-based prediction.
+
+Source: [test metrics](results/test_selected.csv), [baseline metrics](results/baseline_metrics.csv), [protocol](results/protocol.json) and [full pilot interpretation](PILOT_RESULTS.md).
+
+### 2. Simplicity versus predictive quality
+
+![Validation balanced accuracy against the observed mean number of rules for twelve candidate configurations](results/validation_tradeoff.png)
+
+For each feature set, compare IEFNN and ENFS-Uni0 under rule budgets of 3, 5 and 10. The selected model is the simplest eligible fuzzy configuration within **2 percentage points** of the best validation balanced accuracy, using actual mean active rules, then effective antecedent terms, then validation performance as tie-breakers. In this pilot ENFS-Uni0 with a cap of 10 was selected for both feature sets. With climate and calendar features alone, the five-rule candidate achieved 91.36% validation balanced accuracy versus 94.06% for the best candidate; it narrowly missed the predefined tolerance. Test scores are never used to choose the rule budget.
+
+Source: [validation candidates](results/validation_candidates.csv) and [selected configurations](results/selected_configurations.csv).
+
+### 3. Discover linguistic knowledge in the learned rules
+
+<table>
+<tr><th>Normalized membership functions</th><th>The same rule in physical units</th></tr>
+<tr><td width="50%"><a href="results/climate_calendar/rule_memberships.png"><img src="results/climate_calendar/rule_memberships.png" alt="Learned Gaussian antecedents for the most relevant rule in normalized coordinates" width="420"></a></td><td width="50%"><a href="results/climate_calendar/rule_physical.png"><img src="results/climate_calendar/rule_physical.png" alt="The same learned rule with antecedent centers and spreads in original feature units" width="420"></a></td></tr>
+</table>
+
+The final climate/calendar snapshot contains ten rules. The visualized rule, **R0004**, has the largest relative absolute score contribution on the final reference window (approximately 50.35%). Its learned AND premise can be read as:
+
+```text
+IF previous heating degree-hours are Low
+AND previous cooling degree-hours are Medium
+AND previous humidity is Medium
+AND previous solar radiation is Medium
+AND target UTC hour is Medium
+AND Weekend=Yes is Absent
+THEN preferred class = High demand (class 1)
+```
+
+This is a readable rendering of the actual learned fuzzy rule, not a hand-written rule. The target-hour membership is centered at 12:00 UTC, the weekend membership at 0 (weekday), and the class-0/class-1 consequent coefficients are approximately -2.3772/+2.3772. The Gaussian spreads are broad: the linguistic labels do not imply crisp thresholds. A rule's preferred class is not the complete model prediction. The students must inspect native activation, learned impact and score contributions before interpreting any single rule as a decision.
+
+The learned impact parameters also suggest a schedule-related pattern: weekend (1.000), target hour (0.766) and radiation (0.599) have higher final impact than the other three climate variables (about 0.341–0.346). ENFS-Uni0 uses shared impact parameters across rules. These values are **model parameters, not causal effects** or independent feature-attribution estimates.
+
+Source: [full rules](results/climate_calendar/rules_full.txt), [compact rules](results/climate_calendar/rules_compact.txt), [physical parameters](results/climate_calendar/rules_physical.csv), [rule relevance](results/climate_calendar/rule_relevance.csv) and [feature impacts](results/climate_calendar/feature_impact.csv). Compact rendering hides low-impact terms only in the description, not in the model.
+
+### 4. Distinguishability, coverage and consistency
+
+<table>
+<tr><th>Climate + calendar</th><th>Climate + calendar + energy lags</th></tr>
+<tr><td width="50%"><a href="results/climate_calendar/activation_similarity.png"><img src="results/climate_calendar/activation_similarity.png" alt="Ten-rule native activation similarity matrix for climate and calendar" width="440"></a></td><td width="50%"><a href="results/climate_energy/activation_similarity.png"><img src="results/climate_energy/activation_similarity.png" alt="Ten-rule native activation similarity matrix after adding energy lags" width="440"></a></td></tr>
+</table>
+
+These heatmaps compare native rule activation patterns on the final common set of 120 eligible timestamps. High off-diagonal similarity indicates rules that tend to activate together; it is a prompt to investigate redundancy, not proof that rules can safely be merged. Rules with similar activation can have different consequents.
+
+| Final-snapshot metric | Climate + calendar | Climate + calendar + energy lags |
+| --- | ---: | ---: |
+| Test balanced accuracy | 98.63% | 98.63% |
+| Actual rules | 10 | 10 |
+| Mean effective antecedent terms (impact >= 0.2) | 6 | 8 |
+| Native empirical coverage (epsilon = 0.1) | 1.000 | 1.000 |
+| Geometric empirical coverage (epsilon = 0.1) | 1.000 | 1.000 |
+| Geometric distinguishability | 0.637 | 0.377 |
+| Activation distinguishability | 0.609 | 0.559 |
+| Operational consistency | 0.803 | 0.737 |
+
+Here the additional energy lags produced no predictive improvement, longer rule descriptions and lower observed distinguishability and consistency. That makes the climate/calendar configuration a useful example of an interpretable alternative. The geometric spaces have different dimensionalities, so the geometric comparison is descriptive, not evidence that the extra variables caused a loss of interpretability. Coverage of the observed window is not a guarantee of full-domain completeness or reliable extrapolation. Investigate activation overlap and conflicting consequents separately rather than collapsing all criteria into a single ranking.
+
+Source: [climate/calendar similarity](results/climate_calendar/activation_similarity.csv), [climate/energy similarity](results/climate_energy/activation_similarity.csv), [geometric similarity](results/climate_calendar/geometry_similarity.csv), [pairwise conflicts](results/climate_calendar/conflict.csv) and [metric summary](results/test_selected.csv).
+
+### 5. Explain both successful predictions and mistakes
+
+<table>
+<tr><th>Correct high-demand prediction</th><th>False positive</th></tr>
+<tr><td width="50%"><a href="results/climate_calendar/local_correct_high.png"><img src="results/climate_calendar/local_correct_high.png" alt="Additive class-1 score contributions for a correct high-demand prediction" width="440"></a></td><td width="50%"><a href="results/climate_calendar/local_misclassified.png"><img src="results/climate_calendar/local_misclassified.png" alt="Additive class-1 score contributions for a false-positive prediction" width="440"></a></td></tr>
+<tr><td>10 July 2023, 06:00 UTC<br>Observed: 115.36 MWh<br>Actual: High | Predicted: High</td><td>3 August 2023, 06:00 UTC<br>Observed: 98.96 MWh<br>Actual: Normal | Predicted: High</td></tr>
+</table>
+
+The class-1 score is reconstructed from the actual rule contributions plus the model bias, using the snapshot **before learning from that observation**. In the correct example R0004 contributes +1.6612; in the false positive it contributes +1.7316. In both cases its contribution dominates the positive terms. Both observations are weekday blocks beginning at 06:00 UTC, but only one exceeds the demand threshold. This illustrates how the same learned rule can support a correct prediction and an error. Reconstructed scores (0.8641 and 0.8817 here) are not calibrated probabilities. Faithfulness to the model is distinct from correctness of its prediction.
+
+Source: [correct example (JSON)](results/climate_calendar/local_correct_high.json) and [error example (JSON)](results/climate_calendar/local_misclassified.json). The energy-lag configuration has its own [correct](results/climate_energy/local_correct_high.png) and [incorrect](results/climate_energy/local_misclassified.png) explanations; compare their rule contributions rather than assuming equivalent predictions have identical explanations.
+
+### 6. Monitor knowledge as the model evolves
+
+<table>
+<tr><th>Climate + calendar</th><th>Climate + calendar + energy lags</th></tr>
+<tr><td width="50%"><a href="results/climate_calendar/temporal_interpretability.png"><img src="results/climate_calendar/temporal_interpretability.png" alt="Temporal rule counts, empirical coverage and distinguishability for climate and calendar" width="440"></a></td><td width="50%"><a href="results/climate_energy/temporal_interpretability.png"><img src="results/climate_energy/temporal_interpretability.png" alt="Temporal rule counts, empirical coverage and distinguishability with energy lags" width="440"></a></td></tr>
+</table>
+
+Each panel tracks rule count, empirical coverage and geometric/activation distinguishability over eight checkpoints. Both models kept ten rules during the test stream, but stable rule counts do not mean learning stopped: premise, impact and consequent changes are recorded separately. Native coverage was 1.0 at all eight checkpoints in both runs. The climate/calendar model's geometric coverage varied from 0.933 to 1.0. Interpret changes alongside the input window, rule identities and prediction errors rather than treating a metric curve as an automatic concept-drift detector.
+
+The archived run passed 320 native decision/score/decomposition comparisons (maximum absolute score discrepancy approximately 1.22e-15). This is evidence of explanation fidelity to the tested model snapshots, not a human-comprehensibility study.
+
+Source: [temporal metrics without lags](results/climate_calendar/temporal_metrics.csv), [temporal metrics with lags](results/climate_energy/temporal_metrics.csv), [fidelity without lags](results/climate_calendar/fidelity.csv), [fidelity with lags](results/climate_energy/fidelity.csv).
+
+### What should students discover in their own region?
+
+Use the common protocol to examine whether a smaller rule base retains validation performance, which learned premises are plausible, where rules overlap or disagree, how explanations differ between correct and incorrect decisions, and how the knowledge changes over time. Compare both feature sets against simple baselines. **A defensible finding of no predictive advantage is just as valuable as an improvement.** Use the [project guide](PROJECT_GUIDE.md) for the full assignment; this single-region pilot is a worked example, not a performance target or a causal analysis.
 
 ## Run the reference experiment
 
