import argparse
import csv
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path


# 默认不再评测 gpt5（如需评测可通过 --models 手动指定）
DEFAULT_MODELS = ["qwen", "gemini", "glm", "deepseek"]


def find_singleqa_jsonl(cips_root: Path) -> list[Path]:
    files = sorted(cips_root.rglob("*SingleQA*.jsonl"))
    return [p for p in files if p.is_file()]


def parse_overall(stdout: str):
    """
    解析 ceval.py 的总体行，例如：
    Overall (总计)         |     12.34% | 100
    """
    m = re.search(r"Overall\s*\(总计\)\s*\|\s*([0-9]+(?:\.[0-9]+)?)%\s*\|\s*([0-9]+)", stdout)
    if not m:
        return None, None
    acc_percent = float(m.group(1))
    total = int(m.group(2))
    return acc_percent / 100.0, total


def subject_from_filename(input_jsonl: Path) -> str:
    """
    你们的约定：按主题划分，文件名就是主题。
    这里使用不带扩展名的文件名作为 subject。
    """
    return input_jsonl.stem


def run_one(ceval_py: Path, input_jsonl: Path, model: str, prompt_lang: str):
    cmd = [
        sys.executable,
        str(ceval_py),
        "--input",
        str(input_jsonl),
        "--model",
        model,
        "--prompt-lang",
        prompt_lang,
    ]
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True)
    elapsed = time.time() - t0
    stdout = p.stdout or ""
    stderr = p.stderr or ""
    overall_acc, overall_total = parse_overall(stdout)
    return {
        "cmd": cmd,
        "exit_code": p.returncode,
        "elapsed_s": elapsed,
        "stdout": stdout,
        "stderr": stderr,
        "overall_acc": overall_acc,
        "overall_total": overall_total,
    }


def _mean(xs: list[float]) -> float | None:
    if not xs:
        return None
    return sum(xs) / len(xs)


def _stdev(xs: list[float]) -> float | None:
    if len(xs) < 2:
        return None
    m = sum(xs) / len(xs)
    var = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return var**0.5


def parse_args():
    here = Path(__file__).resolve().parent
    default_cips_root = here / "X轴-职业资格考试" / "CIPS"
    default_ceval = here / "ceval.py"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    default_out_dir = here / "outputs" / f"cips_singleqa_eval_{ts}"

    p = argparse.ArgumentParser(description="批量评测 CIPS 下所有 *SingleQA*.jsonl（调用 ceval.py）")
    p.add_argument("--cips-root", default=str(default_cips_root), help="CIPS 根目录（递归搜索 *SingleQA*.jsonl）")
    p.add_argument("--ceval", default=str(default_ceval), help="ceval.py 路径")
    p.add_argument("--models", default=",".join(DEFAULT_MODELS), help="逗号分隔模型预设名（默认 qwen,gemini,glm,deepseek）")
    p.add_argument("--prompt-lang", choices=["auto", "zh", "en"], default="auto", help="Prompt 语言（透传给 ceval.py）")
    p.add_argument("--out-dir", default=str(default_out_dir), help="输出目录（保存日志与汇总）")
    p.add_argument("--max-files", type=int, default=0, help="最多处理多少个文件（0=不限制）")
    p.add_argument("--n-runs", type=int, default=5, help="每个 (文件,模型) 重复评测次数（默认 5，取均值）")
    p.add_argument("--dry-run", action="store_true", help="只打印将要执行的任务，不真正跑")
    return p.parse_args()


def main():
    args = parse_args()
    cips_root = Path(args.cips_root).expanduser().resolve()
    ceval_py = Path(args.ceval).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    prompt_lang = args.prompt_lang
    n_runs = int(args.n_runs)
    if n_runs <= 0:
        raise SystemExit("--n-runs 必须为正整数")

    files = find_singleqa_jsonl(cips_root)
    if args.max_files and args.max_files > 0:
        files = files[: args.max_files]

    print(f"CIPS Root: {cips_root}")
    print(f"ceval.py : {ceval_py}")
    print(f"Models  : {models}")
    print(f"Files   : {len(files)}")
    print(f"OutDir  : {out_dir}")
    print(f"Runs    : {n_runs} (per file+model)")
    print(f"Prompt  : {prompt_lang}")

    if args.dry_run:
        for f in files:
            for m in models:
                print(f"[DRY] {m} x{n_runs} -> {f}")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = out_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    records_dir = out_dir / "records"
    records_dir.mkdir(parents=True, exist_ok=True)

    # 均值汇总（每个文件+模型一行）
    summary_csv = out_dir / "summary.csv"
    summary_jsonl = out_dir / "summary.jsonl"
    # 逐次汇总（每次 run 一行）
    summary_runs_csv = out_dir / "summary_runs.csv"
    summary_runs_jsonl = out_dir / "summary_runs.jsonl"
    summary_by_subject_csv = out_dir / "summary_by_subject.csv"
    summary_by_model_csv = out_dir / "summary_by_model.csv"

    # 用于汇总统计
    # key: (subject, model) -> stats
    agg_subject_model = {}

    with (
        open(summary_csv, "w", newline="", encoding="utf-8") as fcsv_mean,
        open(summary_jsonl, "w", encoding="utf-8") as fjsonl_mean,
        open(summary_runs_csv, "w", newline="", encoding="utf-8") as fcsv_runs,
        open(summary_runs_jsonl, "w", encoding="utf-8") as fjsonl_runs,
    ):
        # 均值表
        w_mean = csv.DictWriter(
            fcsv_mean,
            fieldnames=[
                "subject",
                "file",
                "model",
                "prompt_lang",
                "n_runs",
                "n_ok",
                "exit_code",
                "elapsed_s_mean",
                "elapsed_s_stdev",
                "overall_acc_mean",
                "overall_acc_stdev",
                "overall_total",
                "log_stdout",
                "log_stderr",
                "record_json",
            ],
        )
        w_mean.writeheader()

        # 逐次表
        w_runs = csv.DictWriter(
            fcsv_runs,
            fieldnames=[
                "subject",
                "file",
                "model",
                "prompt_lang",
                "run_idx",
                "exit_code",
                "elapsed_s",
                "overall_acc",
                "overall_total",
                "log_stdout",
                "log_stderr",
                "record_json",
            ],
        )
        w_runs.writeheader()

        for fp in files:
            for model in models:
                safe_rel = str(fp.relative_to(cips_root)).replace(os.sep, "__")
                base = f"{safe_rel}"
                subject = subject_from_filename(fp)

                out_model_dir = logs_dir / model
                out_model_dir.mkdir(parents=True, exist_ok=True)
                record_model_dir = records_dir / model
                record_model_dir.mkdir(parents=True, exist_ok=True)

                run_rows = []
                acc_list: list[float] = []
                elapsed_list: list[float] = []
                ok = 0
                overall_total = None

                for run_idx in range(n_runs):
                    r = run_one(ceval_py=ceval_py, input_jsonl=fp, model=model, prompt_lang=prompt_lang)

                    log_stdout = out_model_dir / f"{base}.run{run_idx}.stdout.txt"
                    log_stderr = out_model_dir / f"{base}.run{run_idx}.stderr.txt"
                    log_stdout.write_text(r["stdout"], encoding="utf-8")
                    log_stderr.write_text(r["stderr"], encoding="utf-8")

                    record_json = record_model_dir / f"{base}.run{run_idx}.record.json"
                    row_run = {
                        "subject": subject,
                        "file": str(fp),
                        "model": model,
                        "prompt_lang": prompt_lang,
                        "run_idx": run_idx,
                        "exit_code": r["exit_code"],
                        "elapsed_s": round(r["elapsed_s"], 3),
                        "overall_acc": r["overall_acc"],
                        "overall_total": r["overall_total"],
                        "log_stdout": str(log_stdout),
                        "log_stderr": str(log_stderr),
                        "record_json": str(record_json),
                    }
                    record_payload = {
                        **row_run,
                        "cmd": r["cmd"],
                        "created_at": datetime.now().isoformat(timespec="seconds"),
                    }
                    record_json.write_text(json.dumps(record_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

                    w_runs.writerow(row_run)
                    fjsonl_runs.write(json.dumps(row_run, ensure_ascii=False) + "\n")
                    run_rows.append(row_run)

                    if r["exit_code"] == 0:
                        ok += 1
                    if r["overall_total"] is not None and overall_total is None:
                        overall_total = r["overall_total"]
                    if r["overall_acc"] is not None:
                        acc_list.append(float(r["overall_acc"]))
                    elapsed_list.append(float(r["elapsed_s"]))

                record_json_mean = record_model_dir / f"{base}.record.mean.json"
                overall_acc_mean = _mean(acc_list)
                overall_acc_stdev = _stdev(acc_list)
                elapsed_mean = _mean(elapsed_list)
                elapsed_stdev = _stdev(elapsed_list)
                exit_code_mean = 0 if ok == n_runs else 1

                # 均值行中保留一个日志路径用于“快速打开”，更完整见 mean record 的 runs 列表
                log_stdout0 = str(out_model_dir / f"{base}.run0.stdout.txt")
                log_stderr0 = str(out_model_dir / f"{base}.run0.stderr.txt")

                row_mean = {
                    "subject": subject,
                    "file": str(fp),
                    "model": model,
                    "prompt_lang": prompt_lang,
                    "n_runs": n_runs,
                    "n_ok": ok,
                    "exit_code": exit_code_mean,
                    "elapsed_s_mean": None if elapsed_mean is None else round(float(elapsed_mean), 3),
                    "elapsed_s_stdev": None if elapsed_stdev is None else round(float(elapsed_stdev), 3),
                    "overall_acc_mean": overall_acc_mean,
                    "overall_acc_stdev": overall_acc_stdev,
                    "overall_total": overall_total,
                    "log_stdout": log_stdout0,
                    "log_stderr": log_stderr0,
                    "record_json": str(record_json_mean),
                }

                record_payload_mean = {
                    **row_mean,
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                    "runs": run_rows,
                }
                record_json_mean.write_text(
                    json.dumps(record_payload_mean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )

                w_mean.writerow(row_mean)
                fjsonl_mean.write(json.dumps(row_mean, ensure_ascii=False) + "\n")

                agg_subject_model[(subject, model)] = {
                    "subject": subject,
                    "model": model,
                    "prompt_lang": prompt_lang,
                    "n_runs": n_runs,
                    "n_ok": ok,
                    "exit_code": exit_code_mean,
                    "overall_acc_mean": row_mean["overall_acc_mean"],
                    "overall_total": row_mean["overall_total"],
                    "elapsed_s_mean": row_mean["elapsed_s_mean"],
                }

                print(
                    f"[{model}] {fp.name} runs={n_runs} ok={ok}/{n_runs} "
                    f"acc_mean={row_mean['overall_acc_mean']} total={row_mean['overall_total']} "
                    f"time_mean={row_mean['elapsed_s_mean']}s"
                )

    # 额外输出：按主题/按模型汇总（主题=文件名）
    # 按主题：同一 subject 下不同模型的结果（多行）
    with open(summary_by_subject_csv, "w", newline="", encoding="utf-8") as fsubj:
        wsubj = csv.DictWriter(
            fsubj,
            fieldnames=[
                "subject",
                "model",
                "prompt_lang",
                "n_runs",
                "n_ok",
                "overall_acc_mean",
                "overall_total",
                "exit_code",
                "elapsed_s_mean",
            ],
        )
        wsubj.writeheader()
        for (subject, model), v in sorted(agg_subject_model.items(), key=lambda x: (x[0][0], x[0][1])):
            wsubj.writerow(v)

    # 按模型：做简单均值（仅统计 exit_code=0 且 overall_acc 不为 None 的条目）
    per_model = {}
    for (_, model), v in agg_subject_model.items():
        per_model.setdefault(model, {"model": model, "n_files": 0, "n_ok": 0, "acc_sum": 0.0, "acc_count": 0})
        per_model[model]["n_files"] += 1
        if v["exit_code"] == 0 and v.get("overall_acc_mean") is not None:
            per_model[model]["n_ok"] += 1
            per_model[model]["acc_sum"] += float(v["overall_acc_mean"])
            per_model[model]["acc_count"] += 1

    with open(summary_by_model_csv, "w", newline="", encoding="utf-8") as fmod:
        wmod = csv.DictWriter(
            fmod,
            fieldnames=["model", "n_files", "n_ok", "mean_overall_acc"],
        )
        wmod.writeheader()
        for model, v in sorted(per_model.items(), key=lambda x: x[0]):
            mean_acc = (v["acc_sum"] / v["acc_count"]) if v["acc_count"] else None
            wmod.writerow(
                {
                    "model": model,
                    "n_files": v["n_files"],
                    "n_ok": v["n_ok"],
                    "mean_overall_acc": mean_acc,
                }
            )

    print(f"完成：{summary_csv}")
    print(f"按主题汇总：{summary_by_subject_csv}")
    print(f"按模型汇总：{summary_by_model_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


