# Local validation and outstanding checks

## Migration to IEFS 0.3.0a2

- Updated the exact package pin and runtime version guard. The two native classifiers are unchanged; the upstream regression repair is not required in this lab. New runs default to `results_run/`; the script refuses output inside the historical `results/` archive.
- Local source-based QA with the reconstructed IEFS 0.3.0a2 release (Linux, Python 3.13, NumPy 2.3.5): all six protocol tests passed. The climate/calendar experiment completed all six candidate fits, selected ENFS-Uni0 with cap 10, reproduced the historical 333 prediction rows exactly, and passed 160 fidelity comparisons. Balanced accuracy was 0.9863013698630136.
- The climate/energy rerun was incomplete because of the execution time limit. No archived output, dataset or historical version record was changed. The actual published wheel was not downloaded in this restricted environment; validate the updated launcher on a clean Windows/PyPI installation.

The executed results described below are the original 0.3.0a1 reference run.

## Executed

- Real source retrieval of the complete selected CP4 energy series and Open-Meteo hourly historical weather; 1336 UTC six-hour blocks derived (1334 valid energy aggregates). Packed transfer checksum validated against the retrieved derived records. The derived CSV SHA-256 is in `data/PROVENANCE.md`.
- Executed all 12 fuzzy validation candidates, selected two configurations without examining their test scores and evaluated the two selected models over 333 held-out blocks each, test-then-learn. All completed, with rule caps respected. No model was edited. Scientific packages: see `results/protocol.json`. The exact published IEFS wheel previously verified against PyPI was used (`8859bd65a32eee1133d598033cd4d2bc0c804c3cbf0ffae99b37137dcbd7ba7c`).
- Independently added and ran the calendar lookup and baseline comparisons using the same split and update protocol. The three prediction vectors are identical in the holdout. Baseline plotting and validation figures were regenerated from the saved numerical results; these minor reporting additions were not followed by another full 12-candidate run.
- Verified all 320 decision, score and additive decomposition comparisons (max absolute native score discrepancy 1.2212453270876722e-15), correct validation selection, output rule counts, no clipping, and metrics recomputed from saved prediction rows. Verified 15 PNG files can be decoded; inspected the trade-off figure.
- Six protocol tests passed: source counts, UTC lags, train-only target, invariance of scaling to future values, missing/duplicate-hour aggregation using a clearly synthetic fixture, calendar baseline confusion matrix. The dataset itself is entirely derived from the retrieved public records.

## Not yet independently validated

- Windows `.bat` launch, fresh PyPI installation on Pedro's computer, live HTTP execution of the reusable `prepare_region.py` downloader. The latter uses the actual queried public endpoints; network access from the local Python environment was restricted. Aggregation logic was tested offline; the bundled Lisbon data do not require a live API call.
- Availability, matching geographic boundaries, temporal coverage, label distribution and licensing of 30 further postal areas. Do not equate CP4 with a municipality. Freeze a common period and teacher-approved data snapshots before the assignment starts.
- Timestamp start/end convention, measurement versus profiling coverage, operational reporting latency and weather availability should be checked before interpreting results as actual live forecasts. This is a retrospective prequential experiment, not an operational service or causal climate study. One seed, one regional series and one chronological split do not establish general model performance or human interpretability.
- The final teaching rubric and release of the kit on GitHub are subject to teacher approval and source terms review. No repository was modified or email sent in this task.
