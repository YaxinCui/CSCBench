#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Delete runs polluted by credit-related OpenRouter failures (Error code: 402).

For each provided output directory, this script:
1) Reads output_dir/summary_runs.csv
2) For each row, scans log_stdout for "Error code: 402"
3) If found, deletes pred/log/record files referenced by the row
4) Rewrites summary_runs.csv excluding those rows

Usage:
  python3 EvaluateLLMJsonlData/cleanup_402_runs.py --outputs \
    EvaluateLLMJsonlData/outputs/z_axis_eval_20251225_173502 \
    EvaluateLLMJsonlData/outputs/x_axis_eval_20251226_144001
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Iterable


def _has_402(log_path: Path) -> bool:
    if not log_path.exists():
        return False
    try:
        with log_path.open("r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f):
                if "Error code: 402" in line:
                    return True
                # 402 usually appears early; cap scan for speed
                if i > 600:
                    break
    except Exception:
        return False
    return False


def _safe_unlink(p: Path) -> bool:
    try:
        if p.exists():
            p.unlink()
            return True
    except Exception:
        return False
    return False


def _clean_one(output_dir: Path) -> None:
    csv_path = output_dir / "summary_runs.csv"
    if not csv_path.exists():
        print(f"[skip] {output_dir} (no summary_runs.csv)")
        return

    rows: list[dict[str, str]] = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        if not fieldnames:
            print(f"[skip] {csv_path} (empty header)")
            return
        for row in reader:
            rows.append(row)

    kept: list[dict[str, str]] = []
    removed: list[dict[str, str]] = []
    removed_files = 0

    for row in rows:
        log_stdout = Path(row["log_stdout"])
        bad = _has_402(log_stdout)
        if not bad:
            kept.append(row)
            continue

        removed.append(row)
        # delete referenced artifacts (best-effort)
        for k in ("pred_out", "log_stdout", "log_stderr", "record_json"):
            if k in row and row[k]:
                removed_files += int(_safe_unlink(Path(row[k])))

    # rewrite csv
    tmp_path = csv_path.with_suffix(".csv.tmp")
    with tmp_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(kept)
    tmp_path.replace(csv_path)

    print(
        f"[ok] {output_dir.name}: rows {len(rows)} -> {len(kept)} "
        f"(removed {len(removed)}; deleted_files={removed_files})"
    )


def main(argv: Iterable[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--outputs",
        nargs="+",
        required=True,
        help="One or more EvaluateLLMJsonlData/outputs/* directories.",
    )
    args = ap.parse_args(list(argv) if argv is not None else None)

    for d in args.outputs:
        _clean_one(Path(d))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())





