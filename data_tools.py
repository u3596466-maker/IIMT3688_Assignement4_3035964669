"""Deterministic helpers exposed as CrewAI tools for cleaning and profiling tabular data."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from crewai.tools import tool


@tool
def clean_tabular_dataset(input_path: str, output_path: str) -> str:
    """Load a CSV from input_path, remove duplicate rows, drop rows that are entirely empty, strip surrounding whitespace from string cells and column headers, coerce common date columns to ISO dates when possible, and save the result to output_path. Returns a JSON string with before/after row counts, column names, and notes on transformations."""
    path_in = Path(input_path)
    path_out = Path(output_path)
    if not path_in.is_file():
        return json.dumps({"error": f"Input not found: {input_path}"})

    df = pd.read_csv(path_in)
    rows_before = len(df)
    notes: list[str] = []

    # Normalize column names: strip whitespace, snake_case style
    new_cols = (
        df.columns.str.strip().str.lower().str.replace(r"\s+", "_", regex=True)
    )
    if not new_cols.equals(df.columns):
        notes.append("normalized_column_headers")
    df.columns = new_cols

    # Strip object/string cells
    for col in df.select_dtypes(include=["object"]).columns:
        df[col] = df[col].apply(
            lambda v: v.strip() if isinstance(v, str) else v
        )
        # Treat bare whitespace as missing
        df[col] = df[col].replace(r"^\s*$", pd.NA, regex=True)

    # Empty strings -> NA
    df = df.replace("", pd.NA)

    dups = int(df.duplicated().sum())
    df = df.drop_duplicates()
    if dups:
        notes.append(f"removed_{dups}_duplicate_rows")

    empty_rows = int(df.isna().all(axis=1).sum())
    df = df.dropna(how="all")
    if empty_rows:
        notes.append(f"removed_{empty_rows}_all_empty_rows")

    # Best-effort date standardization on columns that look like dates
    for col in df.columns:
        if "date" in col or col.endswith("_at"):
            try:
                parsed = pd.to_datetime(df[col], errors="coerce", utc=False)
                if parsed.notna().sum() >= max(1, len(df) // 2):
                    df[col] = parsed.dt.strftime("%Y-%m-%d")
                    notes.append(f"formatted_dates:{col}")
            except (ValueError, TypeError):
                pass

    path_out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path_out, index=False)

    rows_after = len(df)
    summary = {
        "rows_before": rows_before,
        "rows_after": rows_after,
        "columns": list(df.columns),
        "output_path": str(path_out.resolve()),
        "transformations": notes,
    }
    return json.dumps(summary, indent=2)


@tool
def summarize_dataset_for_analysis(csv_path: str) -> str:
    """Load a cleaned CSV and return descriptive statistics, per-column non-null counts, missing-value counts, dtypes, and a small preview suitable for analytics and recommendations."""
    path = Path(csv_path)
    if not path.is_file():
        return json.dumps({"error": f"CSV not found: {csv_path}"})

    df = pd.read_csv(csv_path)
    missing = df.isna().sum().to_dict()
    preview = df.head(8).to_csv(index=False)
    desc_num = df.describe(include="number").to_string()
    desc_obj = (
        df.describe(include="object").to_string()
        if df.select_dtypes(include=["object"]).shape[1]
        else "(no object columns)"
    )

    report = {
        "n_rows": len(df),
        "n_columns": len(df.columns),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "missing_per_column": missing,
        "describe_numeric": desc_num,
        "describe_categorical": desc_obj,
        "preview_csv": preview,
    }
    return json.dumps(report, indent=2)
