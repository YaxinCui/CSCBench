"""
Prune anomalous/outdated evaluation outputs under EvaluateLLMJsonlData/outputs
using Paper/ACL_Latex.tex Table \\ref{tab:axis_results_outputs} as the source of truth.

Policy (conservative):
- Only touches sub-benchmarks that appear in the paper table (X: CSCP; Z: Com.Trd/SCM/Int.Trd/Fut/Opt/Logist.).
- Deletes outputs that are clearly anomalous:
  (a) failed runs (exit_code != 0, or overall_acc is null), and their pred/log/record artifacts;
  (b) failed means (n_ok == 0, or overall_acc_mean is null);
  (c) "unbacked" results: mean/run records whose referenced pred/log/record files under the same outputs/
      tree are missing (common when a run was interrupted or outputs were partially copied).
- IMPORTANT: We do NOT delete normal run-to-run variance just because it differs from the paper table.
- Also removes corresponding rows from summary.csv / summary.jsonl / summary_runs.csv / summary_runs.jsonl
  inside the same output directory (so future grep/reads won't surface deleted anomalies).

Default is dry-run. Use --apply to actually delete.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


# -------------------- parsing paper table --------------------


def _read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def parse_axis_results_table(tex_path: Path) -> dict[str, dict[str, float]]:
    """
    Returns:
      {
        model: {
          "X::CSCP": 87.0,
          "Z::Com.Trd": 98.7,
          "Z::SCM": 93.6,
          "Z::Int.Trd": 95.7,
          "Z::Fut/Opt": 95.5,
          "Z::Logist.": 98.1,
          ...
        }
      }
    """
    s = _read_text(tex_path)

    # Extract the table block containing the label
    m = re.search(r"\\begin\{table\*\}.*?\\label\{tab:axis_results_outputs\}.*?\\end\{table\*\}", s, re.S)
    if not m:
        raise SystemExit(f"未找到表格 tab:axis_results_outputs：{tex_path}")
    block = m.group(0)

    # Map column positions -> canonical keys we care about
    # Row format in tex:
    # model & X_Avg & CIPS & CSCP & SCMP & Y_Avg & Soy & Iron & Frt & Z_Avg & Com.Trd & SCM & Int.Trd & Fut/Opt & Logist.
    # We'll capture the 1 + 14 numeric columns after model.
    row_re = re.compile(
        r"^\s*(deepseek|gemini|glm|qwen)\s*&\s*\\textbf\{([0-9.]+)\}\s*&\s*([0-9.]+)\s*&\s*([0-9.]+)\s*&\s*([0-9.]+)\s*&\s*\\textbf\{([0-9.]+)\}\s*&\s*([0-9.]+)\s*&\s*([0-9.]+)\s*&\s*([0-9.]+)\s*&\s*\\textbf\{([0-9.]+)\}\s*&\s*([0-9.]+)\s*&\s*([0-9.]+)\s*&\s*([0-9.]+)\s*&\s*([0-9.]+)\s*&\s*([0-9.]+)\s*\\\\\s*$",
        re.M,
    )

    out: dict[str, dict[str, float]] = {}
    for mm in row_re.finditer(block):
        model = mm.group(1)
        # x_avg = float(mm.group(2))
        # cips = float(mm.group(3))
        cscp = float(mm.group(4))
        # scmp = float(mm.group(5))
        # z_avg = float(mm.group(10))
        comtrd = float(mm.group(11))
        scm = float(mm.group(12))
        inttrd = float(mm.group(13))
        futopt = float(mm.group(14))
        logist = float(mm.group(15))
        out[model] = {
            "X::CSCP": cscp,
            "Z::Com.Trd": comtrd,
            "Z::SCM": scm,
            "Z::Int.Trd": inttrd,
            "Z::Fut/Opt": futopt,
            "Z::Logist.": logist,
        }
    if not out:
        raise SystemExit("解析表格失败：未匹配到任何模型行（可能表格格式已变）")
    return out


# -------------------- output record discovery --------------------


def canonical_key_from_record(rec: dict[str, Any]) -> str | None:
    axis = (rec.get("axis") or "").strip()
    subject = str(rec.get("subject") or "").strip()

    # X axis
    if axis == "X" and subject == "CSCP/cscp_ceval":
        return "X::CSCP"

    # Some legacy records omit axis but keep subject
    if subject == "CSCP/cscp_ceval":
        return "X::CSCP"

    # Z axis subjects (Chinese)
    if subject == "大宗商品贸易综合150题":
        return "Z::Com.Trd"
    if subject == "供应链管理综合150题":
        return "Z::SCM"
    if subject == "国际贸易实务综合150题":
        return "Z::Int.Trd"
    if subject == "期货与期权综合150题":
        return "Z::Fut/Opt"
    if subject == "现代物流学综合150题":
        return "Z::Logist."

    return None


def record_value_percent(rec: dict[str, Any]) -> float | None:
    # mean record
    if rec.get("overall_acc_mean") is not None:
        return float(rec["overall_acc_mean"]) * 100.0
    # run record
    if rec.get("overall_acc") is not None:
        return float(rec["overall_acc"]) * 100.0
    return None


def is_failed_run(rec: dict[str, Any]) -> bool:
    if rec.get("overall_acc") is None:
        # some successful runs may still have None, but in our pipeline that is effectively unusable
        pass
    exit_code = rec.get("exit_code")
    try:
        if exit_code is not None and int(exit_code) != 0:
            return True
    except Exception:
        return True
    # treat missing overall_acc as failure
    return rec.get("overall_acc") is None


def is_failed_mean(rec: dict[str, Any]) -> bool:
    exit_code = rec.get("exit_code")
    try:
        if exit_code is not None and int(exit_code) != 0:
            return True
    except Exception:
        return True
    n_ok = rec.get("n_ok")
    n_runs = rec.get("n_runs")
    try:
        if n_ok is not None and int(n_ok) == 0:
            return True
        if n_runs is not None and n_ok is not None and int(n_ok) < 1:
            return True
    except Exception:
        return True
    return rec.get("overall_acc_mean") is None


def record_created_at(rec: dict[str, Any], fallback_mtime: float) -> float:
    # created_at is ISO seconds, parse roughly
    s = rec.get("created_at")
    if isinstance(s, str):
        # allow "2025-12-26T02:06:47"
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})", s)
        if m:
            import datetime as _dt

            dt = _dt.datetime(
                int(m.group(1)),
                int(m.group(2)),
                int(m.group(3)),
                int(m.group(4)),
                int(m.group(5)),
                int(m.group(6)),
            )
            # treat as local time; ok for ordering within same machine
            return dt.timestamp()
    return fallback_mtime


def referenced_paths(rec: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for k in ("pred_out", "log_stdout", "log_stderr", "record_json"):
        v = rec.get(k)
        if isinstance(v, str) and v:
            out.append(v)
    # mean record may have runs list
    runs = rec.get("runs")
    if isinstance(runs, list):
        for r in runs:
            if isinstance(r, dict):
                out.extend(referenced_paths(r))
    return out


def is_unbacked(rec: dict[str, Any], outputs_root: Path) -> bool:
    """
    Unbacked if it references files under outputs_root that do not exist.
    """
    refs = referenced_paths(rec)
    for p in refs:
        try:
            rp = Path(p).resolve()
        except Exception:
            continue
        # Only check files that should live under outputs_root
        if outputs_root in rp.parents and not rp.exists():
            return True
    return False


@dataclass
class Candidate:
    file_path: Path
    output_dir: Path  # .../outputs/<run_id>
    model: str
    key: str
    value_pct: float | None
    created_ts: float
    unbacked: bool


def iter_record_jsons(outputs_root: Path) -> Iterable[Path]:
    for p in outputs_root.rglob("records"):
        if not p.is_dir():
            continue
        yield from p.rglob("*.json")


def find_output_dir(path: Path, outputs_root: Path) -> Path:
    # output_dir is outputs_root/<name>/...
    rel = path.resolve().relative_to(outputs_root.resolve())
    parts = rel.parts
    if not parts:
        return outputs_root
    return (outputs_root / parts[0]).resolve()


def load_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def build_candidates(outputs_root: Path) -> list[Candidate]:
    cands: list[Candidate] = []
    for fp in iter_record_jsons(outputs_root):
        rec = load_json(fp)
        if not isinstance(rec, dict):
            continue
        model = str(rec.get("model") or "").strip()
        if not model:
            continue
        key = canonical_key_from_record(rec)
        if not key:
            continue
        st = fp.stat()
        created_ts = record_created_at(rec, fallback_mtime=st.st_mtime)
        cands.append(
            Candidate(
                file_path=fp.resolve(),
                output_dir=find_output_dir(fp, outputs_root),
                model=model,
                key=key,
                value_pct=record_value_percent(rec),
                created_ts=created_ts,
                unbacked=is_unbacked(rec, outputs_root=outputs_root),
            )
        )
    return cands


# -------------------- summary cleanup --------------------


def _rewrite_csv_without_rows(path: Path, drop_pred) -> int:
    if not path.exists():
        return 0
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames or []
    kept = [r for r in rows if not drop_pred(r)]
    if kept == rows:
        return 0
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(kept)
    return len(rows) - len(kept)


def _rewrite_jsonl_without_rows(path: Path, drop_pred) -> int:
    if not path.exists():
        return 0
    lines = path.read_text(encoding="utf-8").splitlines()
    kept_lines: list[str] = []
    removed = 0
    for ln in lines:
        if not ln.strip():
            continue
        try:
            obj = json.loads(ln)
        except Exception:
            kept_lines.append(ln)
            continue
        if drop_pred(obj):
            removed += 1
        else:
            kept_lines.append(ln)
    if removed:
        path.write_text("\n".join(kept_lines) + ("\n" if kept_lines else ""), encoding="utf-8")
    return removed


def cleanup_summaries(output_dir: Path, deletions: list[Candidate], apply: bool) -> list[str]:
    """
    Remove summary rows for deleted (model,key) pairs inside that output directory.
    """
    msgs: list[str] = []
    if not deletions:
        return msgs
    keys = {(d.model, d.key) for d in deletions}

    def match_row(row: dict[str, Any]) -> bool:
        model = str(row.get("model") or "")
        subject = str(row.get("subject") or "")
        axis = str(row.get("axis") or "")
        # try canonicalization from row-like dict
        k = canonical_key_from_record({"axis": axis, "subject": subject})
        if not k:
            k = canonical_key_from_record({"subject": subject})
        return (model, k) in keys if k else False

    # summary files vary by directory, try common names
    targets = [
        output_dir / "summary.csv",
        output_dir / "summary_runs.csv",
        output_dir / "summary.jsonl",
        output_dir / "summary_runs.jsonl",
    ]
    for p in targets:
        if not p.exists():
            continue
        if not apply:
            msgs.append(f"[dry-run] would rewrite {p}")
            continue
        if p.suffix == ".csv":
            removed = _rewrite_csv_without_rows(p, match_row)
            if removed:
                msgs.append(f"rewrote {p} (removed {removed} rows)")
        elif p.suffix == ".jsonl":
            removed = _rewrite_jsonl_without_rows(p, match_row)
            if removed:
                msgs.append(f"rewrote {p} (removed {removed} lines)")
    return msgs


# -------------------- main pruning logic --------------------


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--apply", action="store_true", help="actually delete files (default: dry-run)")
    args = ap.parse_args()

    repo_root = Path(args.repo_root).expanduser().resolve()
    outputs_root = repo_root / "EvaluateLLMJsonlData" / "outputs"
    tex_path = repo_root / "Paper" / "ACL_Latex.tex"

    # Use paper table only to decide which (axis,sub-benchmark) keys are in-scope for pruning.
    ref = parse_axis_results_table(tex_path)
    governed_keys = {k for v in ref.values() for k in v.keys()}
    cands = build_candidates(outputs_root)

    deletions: list[Candidate] = []
    for c in cands:
        if c.key not in governed_keys:
            continue
        rec = load_json(c.file_path)
        if not isinstance(rec, dict):
            continue
        # Decide anomaly by record type
        if "overall_acc_mean" in rec or "n_runs" in rec:
            if is_failed_mean(rec) or c.unbacked:
                deletions.append(c)
        else:
            if is_failed_run(rec) or c.unbacked:
                deletions.append(c)

    del_paths = sorted({d.file_path for d in deletions})

    # Plan extra deletions: referenced pred/log/run record files under outputs_root for deleted records
    extra_paths: set[Path] = set()
    for d in deletions:
        rec = load_json(d.file_path)
        if not isinstance(rec, dict):
            continue
        for p in referenced_paths(rec):
            try:
                rp = Path(p).resolve()
            except Exception:
                continue
            if outputs_root in rp.parents:
                extra_paths.add(rp)
    # Don't delete files we are keeping as "newest match"
    # Don't delete any referenced files that we did not explicitly decide to delete
    # (we only delete refs for the records we delete).

    all_delete = sorted(set(del_paths) | extra_paths)

    # Print plan
    print(f"RepoRoot   : {repo_root}")
    print(f"OutputsRoot: {outputs_root}")
    print(f"PaperTable : {tex_path}")
    print(f"Mode       : {'APPLY' if args.apply else 'DRY-RUN'}")
    print(f"Candidates : {len(cands)} (governed keys: {len(governed_keys)})")
    print(f"Will delete: {len(all_delete)} files")

    # Summaries per output_dir
    by_outdir: dict[Path, list[Candidate]] = {}
    for d in deletions:
        by_outdir.setdefault(d.output_dir, []).append(d)

    if not args.apply:
        # show a short sample
        for p in all_delete[:50]:
            print(f"[dry-run] delete: {p}")
        if len(all_delete) > 50:
            print(f"... (+{len(all_delete) - 50} more)")
        for od, ds in sorted(by_outdir.items(), key=lambda x: str(x[0])):
            for msg in cleanup_summaries(od, ds, apply=False):
                print(msg)
        return 0

    # Apply deletions
    for p in all_delete:
        try:
            if p.exists():
                p.unlink()
        except Exception as e:
            print(f"[warn] failed to delete {p}: {e}")

    # Clean summaries
    for od, ds in by_outdir.items():
        for msg in cleanup_summaries(od, ds, apply=True):
            print(msg)

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


