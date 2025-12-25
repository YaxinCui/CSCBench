import argparse
import csv
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Optional, List


# 默认与 run_cips_singleqa_eval.py 保持一致（不默认评测 gpt5，如需评测可通过 --models 手动指定）
DEFAULT_MODELS = ["qwen", "gemini", "glm", "deepseek"]

def _parse_api_keys(s: str) -> list[str]:
    if not s:
        return []
    return [x.strip() for x in s.split(",") if x.strip()]

def _load_api_keys_file(path: str) -> list[str]:
    if not path:
        return []
    p = Path(path).expanduser().resolve()
    if not p.exists():
        raise SystemExit(f"--api-key-file 不存在：{p}")
    keys: list[str] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        keys.append(line)
    return keys


def _redact_cmd(cmd: list[str]) -> list[str]:
    """
    避免把 api_key 写进 records/summary（命令行里传参会泄露）。
    """
    out = list(cmd)
    for i in range(len(out) - 1):
        if out[i] == "--api-key":
            out[i + 1] = "***REDACTED***"
    return out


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
    # 约定：主题=文件名（不含扩展名）
    return input_jsonl.stem


def run_one(
    ceval_py: Path,
    input_jsonl: Path,
    model: str,
    prompt_lang: str,
    pred_out: Path | None = None,
    api_key: str | None = None,
    ceval_concurrency: int = 1,
):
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
    if ceval_concurrency and int(ceval_concurrency) != 1:
        cmd += ["--concurrency", str(int(ceval_concurrency))]
    # 大模型输入窗口达到百万级，输出 token 限制也应设置足够大
    # 虽然选择题只需 A/B/C/D，但大模型可能生成思考过程或解释
    # 参考：DeepSeek-V3 最大输出 8K，其他主流模型通常支持 4K-8K 输出
    model_max_tokens = {
        "gemini": "8192",      # Gemini 2.5 Pro（输入窗口200万，输出设置8K）
        "qwen": "8192",        # Qwen 2.5 72B（输入窗口大，输出设置8K）
        "gpt5": "8192",        # GPT-5（输入窗口大，输出设置8K）
        "glm": "8192",         # GLM-4.6（输入窗口大，输出设置8K）
        "deepseek": "8192",    # DeepSeek Chat（输入窗口64K+，输出设置8K）
    }
    if model in model_max_tokens:
        cmd += ["--max-tokens", model_max_tokens[model]]
    if api_key:
        cmd += ["--api-key", api_key]
    if pred_out is not None:
        cmd += ["--pred-out", str(pred_out)]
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


def _mean(xs: List[float]) -> Optional[float]:
    if not xs:
        return None
    return sum(xs) / len(xs)


def _stdev(xs: List[float]) -> Optional[float]:
    if len(xs) < 2:
        return None
    m = sum(xs) / len(xs)
    var = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return var**0.5


def parse_args():
    here = Path(__file__).resolve().parent
    default_ceval = here / "ceval.py"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    p = argparse.ArgumentParser(description="单个 JSONL 文件多模型重复评测（调用 ceval.py），并保存每次运行的记录文件")
    p.add_argument("--input", required=True, help="输入 JSONL 文件路径")
    p.add_argument("--ceval", default=str(default_ceval), help="ceval.py 路径")
    p.add_argument("--models", default=",".join(DEFAULT_MODELS), help="逗号分隔模型预设名")
    p.add_argument("--prompt-lang", choices=["auto", "zh", "en"], default="auto", help="Prompt 语言（透传给 ceval.py）")
    p.add_argument("--n-runs", type=int, default=5, help="每个模型重复评测次数（默认 5，取均值）")
    p.add_argument("--parallel", type=int, default=1, help="并行子进程数（同时跑多少个 run）。默认1=串行。")
    p.add_argument(
        "--ceval-concurrency",
        type=int,
        default=1,
        help="透传给 ceval.py 的 --concurrency（单个 jsonl 内并发请求数）。默认1，建议先只开 --parallel。",
    )
    p.add_argument(
        "--api-keys",
        default="",
        help="可选：逗号分隔多个 OpenRouter API Key。若提供，会在每次 run 间轮询使用不同 key（加速且降低单 key 限流）。",
    )
    p.add_argument(
        "--api-key-file",
        default="",
        help="可选：API Key 池文件路径（每行一个 key，# 开头为注释）。会与 --api-keys 合并使用。",
    )
    p.add_argument(
        "--out-dir",
        default="",
        help="输出目录（默认自动生成到 EvaluateLLMJsonlData/outputs/ 下面）",
    )
    p.add_argument("--dry-run", action="store_true", help="只打印将要执行的任务，不真正跑")
    return p.parse_args()


def main():
    args = parse_args()
    input_jsonl = Path(args.input).expanduser().resolve()
    ceval_py = Path(args.ceval).expanduser().resolve()
    models = [m.strip() for m in str(args.models).split(",") if m.strip()]
    prompt_lang = args.prompt_lang
    n_runs = int(args.n_runs)
    if n_runs <= 0:
        raise SystemExit("--n-runs 必须为正整数")
    parallel = int(args.parallel)
    if parallel <= 0:
        raise SystemExit("--parallel 必须为正整数")
    ceval_concurrency = int(args.ceval_concurrency)
    if ceval_concurrency <= 0:
        raise SystemExit("--ceval-concurrency 必须为正整数")
    api_keys = _load_api_keys_file(args.api_key_file) + _parse_api_keys(args.api_keys)
    if (args.api_key_file or args.api_keys) and not api_keys:
        raise SystemExit("--api-keys/--api-key-file 未解析到任何 key")

    subject = subject_from_filename(input_jsonl)
    here = Path(__file__).resolve().parent
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else (here / "outputs" / f"{subject}_eval_{ts}")

    print(f"Input   : {input_jsonl}")
    print(f"Subject : {subject}")
    print(f"ceval.py : {ceval_py}")
    print(f"Models  : {models}")
    print(f"Runs    : {n_runs} (per model)")
    print(f"Prompt  : {prompt_lang}")
    print(f"APIKeys : {len(api_keys)} (轮询使用，已脱敏)")
    print(f"Parallel: {parallel}  ceval.concurrency: {ceval_concurrency}")
    print(f"OutDir  : {out_dir}")

    if args.dry_run:
        for m in models:
            print(f"[DRY] {m} x{n_runs} -> {input_jsonl}")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = out_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    records_dir = out_dir / "records"
    records_dir.mkdir(parents=True, exist_ok=True)
    preds_dir = out_dir / "preds"
    preds_dir.mkdir(parents=True, exist_ok=True)

    summary_csv = out_dir / "summary.csv"
    summary_jsonl = out_dir / "summary.jsonl"
    summary_runs_csv = out_dir / "summary_runs.csv"
    summary_runs_jsonl = out_dir / "summary_runs.jsonl"
    summary_by_model_csv = out_dir / "summary_by_model.csv"

    base = input_jsonl.name  # 单文件：用文件名即可

    per_model_agg = {}

    with (
        open(summary_csv, "w", newline="", encoding="utf-8") as fcsv_mean,
        open(summary_jsonl, "w", encoding="utf-8") as fjsonl_mean,
        open(summary_runs_csv, "w", newline="", encoding="utf-8") as fcsv_runs,
        open(summary_runs_jsonl, "w", encoding="utf-8") as fjsonl_runs,
    ):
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
                "pred_out",
                "log_stdout",
                "log_stderr",
                "record_json",
            ],
        )
        w_runs.writeheader()

        global_task_idx = 0
        # 并行调度：每个 (model, run_idx) 是一个独立任务
        for model in models:
            (logs_dir / model).mkdir(parents=True, exist_ok=True)
            (records_dir / model).mkdir(parents=True, exist_ok=True)
            (preds_dir / model).mkdir(parents=True, exist_ok=True)

        tasks = []
        global_task_idx = 0
        for model in models:
            for run_idx in range(n_runs):
                api_key = api_keys[global_task_idx % len(api_keys)] if api_keys else None
                global_task_idx += 1
                tasks.append((model, run_idx, api_key))

        runs_by_model: dict[str, list[dict]] = {m: [] for m in models}

        def _work(task):
            model, run_idx, api_key = task
            pred_out = preds_dir / model / f"{base}.run{run_idx}.pred.jsonl"
            r = run_one(
                ceval_py=ceval_py,
                input_jsonl=input_jsonl,
                model=model,
                prompt_lang=prompt_lang,
                pred_out=pred_out,
                api_key=api_key,
                ceval_concurrency=ceval_concurrency,
            )
            out_model_dir = logs_dir / model
            log_stdout = out_model_dir / f"{base}.run{run_idx}.stdout.txt"
            log_stderr = out_model_dir / f"{base}.run{run_idx}.stderr.txt"
            log_stdout.write_text(r["stdout"], encoding="utf-8")
            log_stderr.write_text(r["stderr"], encoding="utf-8")

            record_model_dir = records_dir / model
            record_json = record_model_dir / f"{base}.run{run_idx}.record.json"
            row_run = {
                "subject": subject,
                "file": str(input_jsonl),
                "model": model,
                "prompt_lang": prompt_lang,
                "run_idx": run_idx,
                "exit_code": r["exit_code"],
                "elapsed_s": round(r["elapsed_s"], 3),
                "overall_acc": r["overall_acc"],
                "overall_total": r["overall_total"],
                "pred_out": str(pred_out),
                "log_stdout": str(log_stdout),
                "log_stderr": str(log_stderr),
                "record_json": str(record_json),
            }
            record_payload = {
                **row_run,
                "cmd": _redact_cmd(r["cmd"]),
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            record_json.write_text(json.dumps(record_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return row_run

        with ThreadPoolExecutor(max_workers=parallel) as ex:
            futs = [ex.submit(_work, t) for t in tasks]
            for fut in as_completed(futs):
                row_run = fut.result()
                w_runs.writerow(row_run)
                fjsonl_runs.write(json.dumps(row_run, ensure_ascii=False) + "\n")
                runs_by_model[row_run["model"]].append(row_run)

        # 汇总均值（每个 model 一行）
        for model in models:
            run_rows = sorted(runs_by_model.get(model, []), key=lambda x: x["run_idx"])
            acc_list = [float(r["overall_acc"]) for r in run_rows if r["overall_acc"] is not None]
            elapsed_list = [float(r["elapsed_s"]) for r in run_rows]
            ok = sum(1 for r in run_rows if r["exit_code"] == 0)
            overall_total = None
            for r in run_rows:
                if r["overall_total"] is not None:
                    overall_total = r["overall_total"]
                    break

            record_model_dir = records_dir / model
            record_json_mean = record_model_dir / f"{base}.record.mean.json"
            overall_acc_mean = _mean(acc_list)
            overall_acc_stdev = _stdev(acc_list)
            elapsed_mean = _mean(elapsed_list)
            elapsed_stdev = _stdev(elapsed_list)
            exit_code_mean = 0 if ok == n_runs else 1

            log_stdout0 = str((logs_dir / model) / f"{base}.run0.stdout.txt")
            log_stderr0 = str((logs_dir / model) / f"{base}.run0.stderr.txt")

            row_mean = {
                "subject": subject,
                "file": str(input_jsonl),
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
            record_json_mean.write_text(json.dumps(record_payload_mean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

            w_mean.writerow(row_mean)
            fjsonl_mean.write(json.dumps(row_mean, ensure_ascii=False) + "\n")

            per_model_agg[model] = row_mean

    # 单文件也给一个按模型汇总（其实就是复制 mean 结果，方便后处理）
    with open(summary_by_model_csv, "w", newline="", encoding="utf-8") as fmod:
        wmod = csv.DictWriter(
            fmod,
            fieldnames=[
                "model",
                "prompt_lang",
                "n_runs",
                "n_ok",
                "overall_acc_mean",
                "overall_acc_stdev",
                "overall_total",
                "exit_code",
            ],
        )
        wmod.writeheader()
        for model, v in sorted(per_model_agg.items(), key=lambda x: x[0]):
            wmod.writerow(
                {
                    "model": model,
                    "prompt_lang": v["prompt_lang"],
                    "n_runs": v["n_runs"],
                    "n_ok": v["n_ok"],
                    "overall_acc_mean": v["overall_acc_mean"],
                    "overall_acc_stdev": v["overall_acc_stdev"],
                    "overall_total": v["overall_total"],
                    "exit_code": v["exit_code"],
                }
            )

    print(f"完成：{summary_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


