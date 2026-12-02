# IEFS — Portugal Energy Explainability Lab

**Teacher's reference pilot | Lisboa, CP4 1000 | 7-week Explainable AI course**

Can we predict high electricity consumption in the next six hours with a compact, understandable evolving fuzzy model? This kit uses real regional E-REDES energy data and historical Open-Meteo weather. It is an initial teaching example, not a validated operational electricity forecasting service. Lisbon is reserved for the teacher's demonstration and must not be assigned to student groups.

## Run the reference experiment

1. Extract the whole ZIP. On Windows, install standard Python 3.12 (64 bit) if needed and double-click `RUN_LISBOA.bat`. No admin rights needed. The script creates `.venv`, installs the published IEFS package and dependencies from PyPI, and runs the experiment. Internet is required for installation, not for the bundled historical dataset. Check `logs/` if it fails.
2. Open `results_run/`: it will contain newly generated results, separate from the teacher's archived `results/`.
3. Read `PROJECT_GUIDE.md` and `DATA_DICTIONARY.md` before changing the experiment.

Manual commands (Windows PowerShell; on macOS/Linux replace `.venv/Scripts/python.exe` with `.venv/bin/python`):

```powershell
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe run_experiment.py --out results_run
```

The library is downloaded from [PyPI](https://pypi.org/project/interpretable-evolving-fuzzy-systems/0.3.0a2/), not copied into this kit. Version 0.3.0a2 is now pinned. The two native classifiers (IEFNN and ENFS-Uni0) are unchanged; this lab does not require the optional upstream regressors or their compatibility API. Exact versions of the historical teacher run (IEFS 0.3.0a1) remain recorded in `results/protocol.json`. New runs record their own environment in `results_run/protocol.json`; use a different output directory to keep multiple runs. The Windows batch script and live data downloader still require independent validation. See `VALIDATION.md` for the migration verification.

## One protocol for all groups

- Dataset: 6-hour UTC blocks, with an explicit grid even when observations are missing. Lisbon CP4 1000 is a **postal area**, not the entire municipality. See data provenance.
- At the start of block t, predict whether energy in block t is high (1) or normal (0). The threshold is the bootstrap 70th percentile. We assume completed-block labels and covariates are available immediately after the block; historical reanalysis and energy publication delays make this a retrospective streaming experiment, not a live operational forecast.
- Features: weather of block t-1 (HDH18, CDH22, humidity, radiation), known calendar of t, optionally energy t-1 and t-4. No weather or consumption from the target block enters the features.
- Chronological bootstrap/validation/test: first 50% / next 25% / final 25% of the original UTC grid. Build lags *before* excluding missing rows. Define thresholds and scaling from bootstrap only; no shuffled split.
- Candidates: IEFNN and ENFS-Uni0 (revised research reconstructions), caps 3, 5, 10. Run 12 candidate configurations: 2 learners x 3 caps x 2 feature sets. Use seed 42 for this reference. Before any test comparison, select separately for each feature set a fuzzy configuration within 0.02 absolute validation balanced accuracy of the best fuzzy candidate, preferring fewer **actual mean active rules**, then fewer effective terms, then higher BA. Test only the selected configurations, continuing from their validation-updated state. Predict before revealing each label and updating. Do not select again using test scores.
- Baselines: majority, online hour/weekend lookup, online logistic regression, plus persistence and same-block-yesterday for energy features. Compare against them; no claim that fuzzy models necessarily win.
- Assess accuracy, balanced accuracy (mean recall across classes), macro-F1, confusion matrix, actual rules, effective terms, empirical coverage, geometry/activation distinguishability, consistency, local explanations and temporal interpretability. See IEFS docs for precise metric contracts.

## Use the same code for a different region (teacher approval required)

Confirm the E-REDES code has sufficient data for the exact shared period, verify the postal area and a representative weather coordinate, then:

```powershell
.venv/Scripts/python.exe prepare_region.py --postal-code YOUR_CP4 --lat YOUR_LAT --lon YOUR_LON --out data/REGION_6h.csv
.venv/Scripts/python.exe run_experiment.py --data data/REGION_6h.csv --region "YOUR_REGION CP4 YOUR_CP4" --out results_region
```

`prepare_region.py` requests the public E-REDES filtered export and Open-Meteo history, checks data coverage, retains missing blocks and saves an audit JSON. Replace placeholders with teacher-approved values; do not assume municipal and postal boundaries match. The network endpoint schema was verified through retrieval of the Lisbon data, but the Python HTTP downloader was not run live in the restricted execution environment. Its aggregation function is tested offline. Before launch, the teacher must freeze 30 **distinct** approved CP4 data snapshots and inspect coverage, location, temporal alignment, label distribution and licensing. A city not sufficiently represented by the source should be replaced. Do not assign Lisbon. Do not give each student a different random period. No population data or complex multi-source demographic integration is required.

## Files

- `data/Lisboa_CP1000_6h.csv`: frozen derived public-data pilot, including the two invalid blocks as blank energy values.
- `prepare_region.py`: reusable data acquisition and aggregation.
- `run_experiment.py`: single modelling and interpretation pipeline.
- `RUN_LISBOA.bat`, `requirements.txt`: installation/launch.
- `results/`: actual teacher experiment, no synthetic measurements.
- `PROJECT_GUIDE.md`, `DATA_DICTIONARY.md`, `data/PROVENANCE.md`, `PILOT_RESULTS.md`, `VALIDATION.md`: teaching and reproducibility notes.

## Scientific integrity

IEFS: [PyPI](https://pypi.org/project/interpretable-evolving-fuzzy-systems/), [source](https://github.com/pdecampossouza/IEFS), [documentation](https://pdecampossouza.github.io/IEFS/), [DOI of the archived v0.3.0a1 release](https://doi.org/10.5281/zenodo.24733716). Cite IEFS and the original algorithms and criteria as appropriate. The native learners are research reconstructions; this kit does not reproduce the original papers' exact experimental results. Model feature impact and rule activation are not causal effects. Calendar patterns, autocorrelation, temperature correlation, and the estimation/profiling of published energy series can explain high predictive scores. The project is for teaching and research. Verify source attribution and redistribution terms before uploading the kit to GitHub.
