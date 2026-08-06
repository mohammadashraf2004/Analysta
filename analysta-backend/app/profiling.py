"""
Auto-profiling: for each column, infer a type (numeric / categorical / date),
compute missing %, uniqueness, and either numeric stats or top categories.
Also finds the strongest pairwise correlation among numeric columns.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

MAX_NUMERIC_VALS_STORED = 5000  # cap so JSONB rows stay a sane size on huge files


def _profile_column(df: pd.DataFrame, col: str) -> dict:
    series = df[col]
    total = len(series)
    non_null = series.dropna()
    non_null = non_null[non_null.astype(str).str.strip() != ""]
    missing = total - len(non_null)
    missing_pct = round(missing / total * 1000) / 10 if total else 0.0

    col_type = "categorical"
    numeric_vals: list[float] | None = None
    stats = None
    top_categories = None

    if pd.api.types.is_numeric_dtype(series):
        col_type = "numeric"
        numeric_series = pd.to_numeric(non_null, errors="coerce").dropna()
    else:
        coerced = pd.to_numeric(non_null, errors="coerce")
        numeric_ratio = coerced.notna().mean() if len(non_null) else 0
        if numeric_ratio > 0.9:
            col_type = "numeric"
            numeric_series = coerced.dropna()
        else:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    date_coerced = pd.to_datetime(non_null, errors="coerce")
                date_ratio = date_coerced.notna().mean() if len(non_null) else 0
            except Exception:
                date_ratio = 0
            if date_ratio > 0.7:
                col_type = "date"
            numeric_series = None

    unique = int(non_null.astype(str).nunique())

    if col_type == "numeric" and numeric_series is not None and len(numeric_series):
        stats = {
            "min": float(numeric_series.min()),
            "max": float(numeric_series.max()),
            "mean": round(float(numeric_series.mean()), 2),
            "median": float(numeric_series.median()),
            "stdev": round(float(numeric_series.std(ddof=0) or 0.0), 2),
        }
        numeric_vals = numeric_series.tolist()[:MAX_NUMERIC_VALS_STORED]
    elif col_type in ("categorical", "date"):
        counts = non_null.astype(str).value_counts().head(8)
        top_categories = [{"name": str(k), "count": int(v)} for k, v in counts.items()]

    return {
        "name": col,
        "type": col_type,
        "missing": int(missing),
        "missing_pct": missing_pct,
        "unique": unique,
        "stats": stats,
        "top_categories": top_categories,
        "numeric_vals": numeric_vals,
    }


def profile_dataset(df: pd.DataFrame) -> dict:
    columns = [_profile_column(df, c) for c in df.columns]

    numeric_cols = [c for c in columns if c["type"] == "numeric" and c["numeric_vals"] and len(c["numeric_vals"]) > 1]
    best_pair = None
    for i in range(len(numeric_cols)):
        for j in range(i + 1, len(numeric_cols)):
            a, b = numeric_cols[i], numeric_cols[j]
            n = min(len(a["numeric_vals"]), len(b["numeric_vals"]))
            if n < 2:
                continue
            with np.errstate(all="ignore"):
                corr_matrix = np.corrcoef(a["numeric_vals"][:n], b["numeric_vals"][:n])
            corr = float(corr_matrix[0, 1]) if corr_matrix.size == 4 else float("nan")
            if not np.isnan(corr) and (best_pair is None or abs(corr) > abs(best_pair["corr"])):
                best_pair = {"a": a["name"], "b": b["name"], "corr": round(corr, 2)}

    scatter_sample = None
    if best_pair:
        a_col = next(c for c in columns if c["name"] == best_pair["a"])
        b_col = next(c for c in columns if c["name"] == best_pair["b"])
        n = min(len(a_col["numeric_vals"]), len(b_col["numeric_vals"]), 120)
        scatter_sample = [{"x": a_col["numeric_vals"][i], "y": b_col["numeric_vals"][i]} for i in range(n)]

    return {
        "columns": columns,
        "best_pair": best_pair,
        "scatter_sample": scatter_sample,
        "row_count": len(df),
    }


def load_dataframe(path: str) -> pd.DataFrame:
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    return pd.read_csv(path)


def build_summary_for_ai(profile: dict) -> str:
    lines = [f"Rows: {profile['row_count']}, Columns: {len(profile['columns'])}"]
    for c in profile["columns"]:
        if c["type"] == "numeric" and c["stats"]:
            s = c["stats"]
            lines.append(
                f"- {c['name']} (numeric): min {s['min']}, max {s['max']}, mean {s['mean']}, "
                f"median {s['median']}, stdev {s['stdev']}, missing {c['missing_pct']}%"
            )
        elif c["top_categories"]:
            top = ", ".join(f"{t['name']} ({t['count']})" for t in c["top_categories"][:5])
            lines.append(f"- {c['name']} ({c['type']}): {c['unique']} unique values, top: {top}, missing {c['missing_pct']}%")
        else:
            lines.append(f"- {c['name']}: missing {c['missing_pct']}%")
    if profile.get("best_pair"):
        bp = profile["best_pair"]
        lines.append(f"Strongest numeric correlation: {bp['a']} vs {bp['b']} = {bp['corr']}")
    return "\n".join(lines)
