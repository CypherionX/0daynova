"""Small, dependency-free descriptive models with expanding-window validation.

Models describe public aggregate series; they are not causal technology forecasts.
"""
import math
import statistics

MODEL_VERSION = "1.0.0"
SCENARIOS = {"conservative": 0.6, "baseline": 1.0, "accelerated": 1.4}


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def clip(value, bounds):
    lo, hi = bounds
    if lo is not None:
        value = max(lo, value)
    if hi is not None:
        value = min(hi, value)
    return value


def ols(xs, ys):
    if len(xs) < 3 or len(set(xs)) < 3:
        raise ValueError("At least three distinct periods required")
    xm, ym = statistics.mean(xs), statistics.mean(ys)
    sxx = sum((x - xm) ** 2 for x in xs)
    slope = sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / sxx
    intercept = ym - slope * xm
    residuals = [y - (intercept + slope * x) for x, y in zip(xs, ys)]
    return {"intercept": intercept, "slope": slope, "x_mean": xm, "sxx": sxx, "residuals": residuals}


def fit(points, kind, bounds):
    x0 = points[0]["year"]
    xs = [p["year"] - x0 for p in points]
    ys = [p["value"] for p in points]
    if kind == "persistence":
        return {"kind": kind, "last": ys[-1], "x0": x0}
    if kind == "linear":
        transformed = ys
    elif kind == "exponential":
        if min(ys) <= 0:
            raise ValueError("Exponential fit requires strictly positive observations")
        transformed = [math.log(y) for y in ys]
    elif kind in ("logistic", "gompertz"):
        ceiling = bounds[1]
        if not ceiling or bounds[0] != 0 or any(y <= 0 or y >= ceiling for y in ys):
            raise ValueError("Saturating models require a declared positive ceiling and values strictly within bounds")
        transformed = [math.log(y / (ceiling - y)) if kind == "logistic" else math.log(-math.log(y / ceiling)) for y in ys]
    else:
        raise ValueError("Unknown model")
    result = ols(xs, transformed)
    result.update(kind=kind, x0=x0, ceiling=bounds[1], n=len(points))
    return result


def predict(model, year, bounds):
    kind = model["kind"]
    if kind == "persistence":
        return model["last"]
    z = model["intercept"] + model["slope"] * (year - model["x0"])
    z = max(-700, min(700, z)) if kind != "linear" else z
    if kind == "exponential":
        value = math.exp(z)
    elif kind == "logistic":
        value = model["ceiling"] / (1 + math.exp(-z))
    elif kind == "gompertz":
        value = model["ceiling"] * math.exp(-math.exp(min(700, z)))
    else:
        value = z
    if not finite(value):
        raise ValueError("Non-finite projection")
    return clip(value, bounds)


def growth(points):
    if len(points) < 2:
        return {"change_percent": None, "cagr_percent": None, "doubling_years": None}
    first, last = points[0], points[-1]
    years = last["year"] - first["year"]
    if first["value"] <= 0 or last["value"] <= 0 or years <= 0:
        return {"change_percent": None, "cagr_percent": None, "doubling_years": None}
    rate = (math.log(last["value"]) - math.log(first["value"])) / years
    return {"change_percent": (last["value"] / first["value"] - 1) * 100,
            "cagr_percent": math.expm1(rate) * 100,
            "doubling_years": math.log(2) / rate if rate > 1e-12 else None}


def change_point(points):
    if len(points) < 12:
        return None
    xs = [p["year"] - points[0]["year"] for p in points]
    ys = [p["value"] for p in points]
    scale = max(max(abs(y) for y in ys), 1e-30)
    ys = [y / scale for y in ys]
    whole = sum(r * r for r in ols(xs, ys)["residuals"])
    if whole < 1e-12:
        return None
    best = None
    for k in range(4, len(points) - 3):
        split = sum(r * r for r in ols(xs[:k], ys[:k])["residuals"]) + sum(r * r for r in ols(xs[k:], ys[k:])["residuals"])
        improvement = 1 - split / whole
        if improvement > 0.5 and (best is None or improvement > best["improvement"]):
            best = {"year": points[k]["year"], "improvement": improvement,
                    "label": "Heuristic split-fit candidate; not a significance test or evidence of causation"}
    return best


def prediction_interval(model, points, year, bounds):
    if model["kind"] != "linear" or len(points) < 12:
        return None
    residuals = model["residuals"]
    denominator = sum(r * r for r in residuals)
    rho = sum(a * b for a, b in zip(residuals[1:], residuals[:-1])) / denominator if denominator > 0 else 0
    if abs(rho) > 0.4:
        return None
    # Two-sided 95% Student-t critical values, df 1..30, conservative grouping beyond 30.
    critical = [0, 12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
                2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
                2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042]
    df = len(points) - 2
    t = critical[df] if df <= 30 else 2.042 if df < 60 else 2.0
    variance = denominator / df
    x = year - model["x0"]
    spread = t * math.sqrt(variance * (1 + 1 / len(points) + (x - model["x_mean"]) ** 2 / model["sxx"]))
    center = predict(model, year, bounds)
    return {"lower": clip(center - spread, bounds), "upper": clip(center + spread, bounds), "level": 0.95,
            "type": "Conditional pointwise prediction interval (not simultaneous)",
            "assumptions": "Linear mean, independent approximately normal constant-variance residuals; physical bounds truncate intervals and alter nominal coverage. No model-selection or structural-break uncertainty included."}


def analyze(points, bounds, horizons=(2030, 2035, 2050)):
    points = sorted(points, key=lambda p: p["year"])
    summary = growth(points)
    rolling = [{"year": points[i]["year"], "value": statistics.mean(p["value"] for p in points[max(0, i - 2):i + 1])} for i in range(len(points))]
    result = {"growth": summary, "rolling_average": rolling, "model_version": MODEL_VERSION,
              "forecast": None, "change_point": change_point(points)}
    # Use a declared recent window, never fit on future validation points.
    training = points[-20:]
    if len(training) < 8 or training[-1]["year"] - training[0]["year"] < 7:
        result["withheld_reason"] = "At least 8 observations spanning 7 years are required. Sparse series are not extrapolated."
        return result
    candidates, rejected = [], []
    start = max(4, len(training) - 8)
    for kind in ("persistence", "linear", "exponential", "logistic", "gompertz"):
        try:
            errors, horizon_years = [], []
            for split in range(start, len(training)):
                model = fit(training[:split], kind, bounds)
                errors.append(abs(predict(model, training[split]["year"], bounds) - training[split]["value"]))
                horizon_years.append(training[split]["year"] - training[split - 1]["year"])
            candidates.append({"name": kind, "mae": statistics.mean(errors), "holdouts": len(errors),
                               "validation_horizon_years": max(horizon_years), "errors": errors})
        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            rejected.append({"name": kind, "reason": str(exc)})
    if not candidates:
        result["withheld_reason"] = "No eligible model passed validation."
        return result
    best = min(candidates, key=lambda m: m["mae"])
    fitted = fit(training, best["name"], bounds)
    last = training[-1]
    maximum_year = last["year"] + 2 * (last["year"] - training[0]["year"])
    projections = []
    for year in range(last["year"] + 1, min(max(horizons), maximum_year) + 1):
        baseline = predict(fitted, year, bounds)
        interval = prediction_interval(fitted, training, year, bounds)
        projections.append({"year": year, "value": baseline, "interval": interval,
                            "scenarios": {name: clip(last["value"] + (baseline - last["value"]) * factor, bounds) for name, factor in SCENARIOS.items()}})
    result["forecast"] = {"selected": best["name"], "sample_size": len(training), "training_start": training[0]["year"], "training_end": last["year"],
                          "candidates": candidates, "rejected": rejected, "points": projections,
                          "targets": {str(y): next((p for p in projections if p["year"] == y), None) for y in horizons},
                          "max_projection_year": maximum_year,
                          "assumptions": ["Model selected by mean absolute error over expanding-window holdouts in original units.",
                                          "Recent window capped at 20 observations; no interpolation of missing years.",
                                          "Long-horizon projections extend beyond the validation horizon; not causal predictions.",
                                          "Conservative/baseline/accelerated multiply projected change by 0.6/1/1.4; subjective scenarios, not confidence bounds.",
                                          "Energy, capital, chips, regulation, physical limits, saturation, engineering bottlenecks and disruptions are unmeasured constraints; scenario adjustments express user assumptions, not fitted causal effects.",
                                          "No projection beyond twice the observed training span; declared physical bounds always applied."]}
    return result


def composite(metrics, groups, base_year=2015, weights=None):
    """Balanced available panel, base=100, geometric means within and across groups."""
    weights = weights or {g: 1 for g in groups if g != "Societal risk"}
    eligible = [m for m in metrics if m.get("group") in weights and m.get("group") != "Societal risk" and
                any(p["year"] == base_year and p["value"] > 0 for p in m["observations"])]
    missing = [g for g in groups if g != "Societal risk" and not any(m["group"] == g for m in eligible)]
    by_metric = {m["id"]: {p["year"]: p["value"] for p in m["observations"] if p["value"] > 0} for m in eligible}
    years = sorted(set.intersection(*(set(v) for v in by_metric.values()))) if by_metric else []
    rows = []
    for year in years:
        if year < base_year:
            continue
        contributions = [{"metric": m["id"], "group": m["group"], "index": 100 * by_metric[m["id"]][year] / by_metric[m["id"]][base_year]} for m in eligible]
        subindices = {}
        for group in weights:
            values = [c["index"] for c in contributions if c["group"] == group]
            if values:
                subindices[group] = math.exp(statistics.mean(math.log(v) for v in values))
        weight_sum = sum(max(0, weights[g]) for g in subindices)
        score = math.exp(sum(max(0, weights[g]) * math.log(v) for g, v in subindices.items()) / weight_sum) if weight_sum > 0 else None
        rows.append({"year": year, "value": score, "subindices": subindices, "contributions": contributions})
    return {"label": "Experimental available-panel progress index", "base_year": base_year, "rows": rows,
            "groups_available": sorted({m["group"] for m in eligible}), "groups_missing": missing, "weights": weights,
            "method": "Each positive metric equals 100 at the fixed base year. Geometric mean within each group, then weighted geometric mean across observed groups. Only common calendar years in a balanced panel are used. Missing groups are excluded and weights renormalized. Risk excluded. Proxies and selection effects prevent a universal progress interpretation."}
