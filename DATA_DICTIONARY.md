# Data dictionary and prediction timing

`data/Lisboa_CP1000_6h.csv` contains six-hour aggregates. `block_start_utc` is the assumed start of the corresponding block in UTC; a block contains six hourly source values. The target is aggregate active energy consumed over that block (MWh), not average instantaneous power (MW), not renewable production, and not whole-city demand. See the provenance note about timestamp semantics and estimated profiles.

| Raw column | Unit | Construction |
|---|---|---|
| block_start_utc | UTC ISO-8601 | Fixed starts 00:00, 06:00, 12:00, 18:00 |
| energy_mwh | MWh / 6 h | sum of six reported hourly consumption (kWh) / 1000, rounded to 0.01 MWh; blank if any hour missing or ambiguous |
| heating_degree_hours_18 | deg C h | sum max(18 - T_h, 0), rounded to 0.5 degree-hour |
| cooling_degree_hours_22 | deg C h | sum max(T_h - 22, 0), rounded to 0.5 degree-hour |
| humidity_pct | % | hourly relative humidity mean, rounded to nearest 1 percentage point |
| radiation_w_m2 | W/m2 | mean hourly shortwave radiation, rounded to nearest 10 W/m2 |

HDH and CDH are degree-hours, not degree-days and not actual energy consumption by heating or cooling appliances. The thresholds 18 and 22 C are didactic assumptions common to all regions. The meteorological values are historical model/reanalysis estimates, not readings from each electricity customer.

| Model column | Available at prediction time | Units |
|---|---|---|
| HDH18_prev | previous completed block t-1 | deg C h |
| CDH22_prev | previous completed block t-1 | deg C h |
| humidity_prev | previous completed block t-1 | % |
| radiation_prev | previous completed block t-1 | W/m2 |
| target_hour_UTC | known start of target block t | h, ordinal 0,6,12,18 |
| Weekend=Yes | known target UTC day | 0 weekday, 1 Saturday/Sunday |
| energy_prev_MWh | previous completed block t-1 | MWh |
| energy_yesterday_MWh | same UTC block 24 hours earlier (t-4) | MWh |
| energy_target_MWh | only revealed after block t | MWh, not an input |
| target | only after block t | 1 if energy >= fixed bootstrap 70th percentile; 0 otherwise |

Time alignment is strictly UTC, not Lisbon civil time: 00/06/12/18 UTC shift relative to local time in summer. The ordinal hour is not a circular encoding; rule centers are descriptive and not exact calendar categories. Weekend refers to UTC day; no holiday calendar in this pilot. Missing blocks remain on the UTC grid until lag construction; rows with incomplete inputs or target are excluded using the same mask for both feature sets. Label and predictor availability immediately after each historical block is an explicit simulation assumption. No future observed weather or target energy is used as input.

## Scaling and labels

Each input is scaled to [0,1] and clipped only if necessary. Physical fixed bounds: degree-hours 0–180; humidity 0–100; radiation 0–1000; hour 0–18; weekend 0–1. Both energy lags use [0, 1.25 x max bootstrap target energy]. All energy-dependent scales and quantile cutpoints come from bootstrap only. `scales.csv` reports clipping per phase. The term labels use descriptive breakpoints: degree-hours 6/24; humidity 40/75; radiation 100/400; hour 6/12; energy bootstrap target terciles. Below first cutpoint Low; above second High; otherwise Medium. Weekend is Absent/Present/Intermediate according to the IEFS categorical display convention. These cutpoints assign names to learned centers, not new fuzzy sets. See original-unit centers and Gaussian widths in `rules_physical.csv` and `rule_physical.png`.
