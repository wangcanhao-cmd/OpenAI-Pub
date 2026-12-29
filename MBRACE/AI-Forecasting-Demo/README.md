# MBRACE: next-15-minute rapid signal-drop forecast, December 2–7, 2026

Run `python replay.py` with Python 3 to verify the poster scores from the saved predictions. This uses only the standard library.

| Inputs | Forecasts | MAE | RMSE |
|---|---:|---:|---:|
| Signal history | 934 | 1.017 | 1.837 |
| Signal history plus dissolved oxygen and temperature | 934 | 0.998 | 1.806 |

In `fixed_water_predictions.csv`, `y` is the observed rate, `none` is the signal-only forecast and `DO_T_15m` adds earlier water measurements. The third prediction column is a timing sensitivity check.

## Training and evaluation

The original scripts are included for inspection. Retraining requires the separate project inputs in `source/`: December_bins.csv, December_water.csv, December_events.csv and rolling_predictions.csv. These field datasets are excluded from this public demo. With those files and NumPy, pandas and scikit-learn installed, run the following from this directory.

```sh
(cd core && python experiment.py)
python fixed_water.py
python clock_sensitivity.py
```

## Study design

Use only data from December 2–7 UTC in the pre-maintenance deployment. December 2 has no example with both two previous eligible windows and the required earlier sonde reading. The December 7 records end shortly after UTC midnight and correspond to December 6 in Mississippi. There are no usable later December 7 local records in this archive.

The source is the archived NSA2027 analysis package, not an analogy to a different deployment. The fixed sonde clock is UTC−5. The ESP32 estimates use the gateway transfer-header timestamp and relative device uptime, so alignment is approximate. The same six channels that passed earlier strict quality control are used. The rapid-drop detector remains at 150 ADC counts across adjacent ten-sample medians with a five-second exclusion after each counted event. This is a sensor-signal endpoint, not verified oyster closure.

Each common example has a target bin and its two immediately prior bins with at least 12 minutes of valid data per bin. The history uses a third and fourth bin where present, without jumping across missing bins. History may cross midnight if continuous. Forecast targets are normalized to signal drops per 15 minutes of valid data. The same rows are used for dry and wet models; all seven sonde variables must be recorded at least 15 minutes before the target. Separate time-zero runs are diagnostic, not selected for reported models. Water and appropriate environmental variables are single shared site measurements across channels, not six independent measurements. Hourly upload and sonde retrieval mean these are offline forecasts.

The expanded search varies the signal feature set, tree/regression method, and water feature recipe. Inputs include recent movement, count trends, time since the latest known drop, coverage, prior activity from other channels, and clock-time sin/cos. Water recipes use dissolved oxygen, temperature, salinity, conductivity, pH, turbidity, and chlorophyll-a fluorescence as subsets or together. Lags reach 120 minutes; change is measured over 15 and 60 minutes. No direct irradiance, tidal height, flow velocity, feed availability or verified shell behavior is supplied; no such measurement is imputed. The two-stage comparison models whether there is a drop first and how many there are given activity, rather than excluding active windows.

Model/feature choices use earlier validation days only. For Dec 5, Dec 4 is the selection fold; for Dec 6, Dec 4 and 5; for Dec 7, Dec 4–6. Each day's reported prediction is from a model trained on eligible observations before that day. These are rolling prospective-style retrospective scores, not independent-deployment evidence. The 7 early December 7 forecasts are not enough to support an independent daily conclusion. Block resampling keeps all available channels in three-hour groups to account for shared timing. Reported ranges are descriptive and do not include new sites or model refits.

## Fixed timing hypothesis
The fixed comparison appends only dissolved oxygen and temperature from the sonde reading 15 minutes before forecast issue to the signal-side model selected using earlier days. It does not select a water recipe from the test-fold outcomes. The same-timestamp sensitivity appends the issue-time reading in addition to the 15-minute reading, and is only an offline sensitivity. Both contrasts are on 934 rows at 167 times. The fixed 15-minute recipe changed MAE from 1.016745 to 0.997851 and RMSE from 1.836944 to 1.806319. The 17-block descriptive MAE difference range is −0.0320 to −0.0057. The corresponding RMSE range reaches slightly above zero. This suggests incremental forecasting value in this deployment, not a measured 15-minute physiological delay. The broad selection of water recipes did not consistently improve scores. Water variables are correlated (DO–temperature r = −0.847 in complete sonde records); no independent causal effects can be inferred.

Run `python fixed_water.py` and `python clock_sensitivity.py` after the core run to reproduce the fixed timing contrast and its paired block check. Three-hour resampling is conditional on fitted predictions.
