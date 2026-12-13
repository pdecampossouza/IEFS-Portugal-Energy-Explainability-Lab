# Explainable AI — 7-week practical project

## Research challenge

**Predict and explain high electricity consumption in one Portuguese postal region.** The teacher presents Lisbon CP4 1000, which no group may select. Each group studies a distinct approved region (identified by municipality/city label and CP4; never claim an entire city when only a postal area is measured). Use the same six-hour resolution, source period, data dictionary and evaluation procedure. Use the same target definition and split fractions, not the same numerical MWh threshold.

## Integrated energy-XAI capstone: mandatory research scope (review v0.2)

Every group uses the instructor-approved IEFS platform and the allocated Portuguese CP4 energy/weather dataset. The common benchmark (Part A) is the foundation of the selected scientific investigation (Part B), not a separate assignment. All X01–X30 topics require a topic-specific result from the **same assigned CP4**: an interpretability, explanation, fidelity, temporal, optimization or responsible-use analysis of the energy model, with the original benchmark retained. An unrelated public dataset or a synthetic-only study cannot fulfill the topic. Synthetic examples and controlled replays may supplement real regional evidence. X09 may use a separate continuous MWh regression extension on the same CP4 with an independently verified affine adapter; X29 may use an approved additional source CP4 while evaluating the assigned target. Keep the approved common classification protocol, chronology, past-only inputs, splits, validation-only choices and historical results unchanged. Report null findings, unavailable metrics and absent events honestly. Neither retrospective energy classification nor a faithful explanation establishes real-time forecasting, causal effects, operational grid safety or demographic fairness. The full topic catalogue and course materials are in the [XAI Research Lab](https://pdecampossouza.github.io/NOVA-IMS-XAI-Research-Lab/) and its [integrated research scope](https://github.com/pdecampossouza/NOVA-IMS-XAI-Research-Lab/blob/main/guides/RESEARCH_SCOPE.md). Future research in interpretability methods and interpretable energy modelling may build on appropriate, voluntary and institutionally authorized contributions, independent of assessment. Official allocations and assessment are released in Moodle.

### Learning goals

1. Understand when a prediction is made and which information is then available.
2. Train and compare two evolving fuzzy classifiers and sensible baselines.
3. Optimize predictive performance on validation while limiting the actual rule base.
4. Quantify and discuss interpretability, including when structural metrics disagree.
5. Extract domain-level linguistic knowledge, verify local explanations and discuss uncertainty, confounding and limitations.

## Suggested schedule

| Week | Activity | Milestone |
|---|---|---|
| 1 | Lisbon live demonstration, region assignment, environment and data inspection | Confirm CP4 and reproducible setup |
| 2 | Target, lag construction, seasonal plots and bootstrap/validation protocol | Data audit and exploratory analysis |
| 3 | Baselines, IEFNN and ENFS-Uni0; 3/5/10-rule caps | Validation table |
| 4 | Optimize the accuracy-simplicity trade-off | Validation-only model selection; justify selected cap |
| 5 | Rule extraction, completeness, distinguishability, consistency, feature impacts | Full and compact rule cards in physical units |
| 6 | Evaluate final chronological period; explain a success and an error | Frozen selection, test metrics and local/temporal explanations |
| 7 | Discuss what is learned, compare with calendar baseline, present findings | Report, code, summary row, presentation |

## Minimum scientific tasks

- Reproduce the baseline run with seed 42. For the final study use at least 3 independently initialized ENFS-Uni0 seeds (e.g. 42, 0, 1) on the same chronological split; aggregate validation results before choosing one configuration, report seed variability, do not select a seed by test performance. IEFNN reconstruction is deterministic for the same inputs/settings. The supplied script runs one seed per invocation; preserve all runs and implement a validation-only seed aggregation if extending the protocol. Do not repeatedly inspect the held-out results to tune choices; use the pilot as a worked example.
- Use both climate/calendar and climate/calendar/lagged-energy feature sets. If comparing selected configurations across feature sets, distinguish differences in inputs from differences in learning configurations; this is not a controlled causal experiment. Optional: calendar-only fuzzy ablation and lag-only control with same architecture/cap; use the supplied calendar lookup as a mandatory sanity check.
- Report predictive results and actual rule complexity. Pick the best fuzzy validation BA minus tolerance 0.02, then the least mean active rules; discuss the effective number of terms. Do not claim that a 0.2 display threshold prunes the real model.
- Interpret three relevant rules, with membership centers/widths, impacts and operators. Translate `preferred class 1` as a rule's class-score preference, not the final ensemble prediction or calibrated probability. Use `rule_relevance.csv`, `rules_physical.csv` and local score decompositions. Analyze agreement/conflicts, coverage and geometric versus functional separation; do not turn undefined values into 0 or 1. Completeness on a recent window is not a guarantee of full input-domain coverage. The literature classification consistency measure uses a stated class-preference proxy, not calibrated confidence vectors.
- Explain at least one correct high-consumption prediction and one mistake (if any), including the contributions of rules and bias. Verify prediction fidelity. Compare the first and final test checkpoints; describe changes without assuming a detected concept drift from any metric movement alone.
- Draw a conclusion about patterns supported by the actual data, including whether the model adds value over the simple calendar model. Examine day/night, weekday/weekend and weather associations. Use appropriate plots or grouped frequencies. Do not claim that impacts are causal or that weather is an independent predictor merely because it appears in a rule. A negative result is scientifically valuable.

## Suggested deliverables

One short scientific report (suggested 6–8 pages), experiment code/configuration, frozen data source and hash, results CSVs and figures, 8-minute presentation. Include one machine-readable regional summary: group, municipality label, CP4, coordinates, period, number of eligible examples, bootstrap threshold, selected model/cap, mean active rules, validation/test BA, macro-F1, calendar baseline BA, empirical native and geometric completeness, geometric and activation distinguishability, consistency, mean effective length, top interpretable patterns and key limitations. Use identical column definitions across all groups.

## Proposed marking criteria (for teacher approval)

| Criterion | Weight |
|---|---:|
| Predictive performance, baselines, validation-only optimization | 25% |
| Rule budget, measured simplicity, justified selection | 20% |
| Quantitative interpretability and faithful local explanations | 20% |
| Domain knowledge discovery, clarity and critical analysis | 25% |
| Reproducibility, data integrity and communication | 10% |

No universal numerical accuracy target. Grade methodology and justified improvement relative to the regional baseline, not a leaderboard across inherently different regions. Strong performance from a simple baseline should lead to critical interpretation, not a penalty or result concealment. Final rubric, group size, assignment and dates are at the teacher's discretion.

## Before distributing to the class

Pedro and the teacher should independently verify the Windows installation, run the Lisbon example, inspect the E-REDES timestamp semantics, test at least two additional CP4s through the downloader, confirm all 30 distinct regions have adequate coverage and positive/negative cases in each split, and freeze source snapshots. Keep teacher example answers separate from assessed group submissions. Student work is coursework, not automatically research data for a publication; obtain any institutional permissions and informed voluntary agreement before subsequent scholarly reuse, independently of grades.
