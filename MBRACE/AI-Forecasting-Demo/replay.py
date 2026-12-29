"""Recompute poster scores from the archived forecasts with Python 3."""
import csv
from math import sqrt, isclose
from pathlib import Path

def read(name):
    with Path(__file__).with_name(name).open(newline="") as f:
        return list(csv.DictReader(f))

if __name__ == "__main__":
    rows = read("fixed_water_predictions.csv")
    scores = read("fixed_water_scores.csv")
    for method in ("none", "DO_T_15m"):
        errors = [float(row[method]) - float(row["y"]) for row in rows]
        n = len(errors)
        mae = sum(map(abs, errors)) / n
        rmse = sqrt(sum(e * e for e in errors) / n)
        ref = next(r for r in scores if r["cohort"] == "all" and r["method"] == method)
        if n != int(ref["n"]) or not all(isclose(v, float(ref[k])) for k, v in [("MAE", mae), ("RMSE", rmse)]):
            raise ValueError(f"Archived scores differ for {method}")
        print(f"{method}: n={n}, MAE={mae:.3f}, RMSE={rmse:.3f}")
