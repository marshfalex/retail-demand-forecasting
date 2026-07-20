# Evaluation Report

XGBoost improves next-day demand forecast WAPE by 34.7% over a seasonal-naive (lag_7) baseline on a 3-month holdout.

Holdout period: 2017-10-01 to 2017-12-31.

## Model Comparison

| Model | RMSE | MAE | WAPE | MAPE (floor-guarded) |
| --- | --- | --- | --- | --- |
| Seasonal-naive (lag_7) | 12.0507 | 9.0763 | 0.1660 | 19.9170 |
| Seasonal-naive (lag_364) | 10.9028 | 8.3537 | 0.1528 | 17.6916 |
| XGBoost | 7.6913 | 5.9298 | 0.1085 | 12.8761 |

MAPE is floor-guarded at 1.0 to avoid divide-by-near-zero distortion on low-volume series; treat it as directional, not exact.

## Error Analysis

### Residuals

Distribution of XGBoost residuals (actual - predicted) on the holdout.

![Residuals](figures/residuals.png)

### Error by Segment

XGBoost WAPE broken out by store, sorted worst to best.

![Error by Segment](figures/error_by_segment.png)

### Worst-Performing Series

The (store, item) series with the highest XGBoost WAPE on the holdout.

![Worst-Performing Series](figures/worst_series.png)

### Feature Importance

Gain-based XGBoost feature importance.

![Feature Importance](figures/feature_importance.png)
