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
from subprocess import TimeoutExpired


# 只补跑这三个目标：
# - X轴 CSCP/cscp_ceval: glm + deepseek
# - Z轴 大宗商品贸易综合150题 (Com.Trd): glm
DEFAULT_TASKS = [
    ("CSCP/cscp_ceval", "X", "glm"),
    ("CSCP/cscp_ceval", "X", "deepseek"),
    ("大宗商品贸易综合150题", "Z", "glm"),
]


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


def _pick_api_key(keys: list[str], idx: int) -> str | None:
    if not keys:
        return None
    return keys[idx % len(keys)]


def _redact_cmd(cmd: list[str]) -> list[str]:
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


def _safe_relpath(base_dir: Path, file_path: Path) -> str:
    try:
        rel = file_path.resolve().relative_to(base_dir.resolve())
        return str(rel).replace(os.sep, "__")
    except Exception:
        return file_path.name


def run_one(
    ceval_py: Path,
    input_jsonl: Path,
    model: str,
    prompt_lang: str,
    pred_out: Path | None = None,
    api_key: str | None = None,
    ceval_concurrency: int = 1,
    timeout_s: int | None = None,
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
        # 按你的要求：max_tokens 仍保持很大，保证完整输出能力（但会更耗额度）
        "--max-tokens",
        "8192",
        "--retry",
        "5",
    ]
    if ceval_concurrency and int(ceval_concurrency) != 1:
        cmd += ["--concurrency", str(int(ceval_concurrency))]
    if api_key:
        cmd += ["--api-key", api_key]
    if pred_out is not None:
        cmd += ["--pred-out", str(pred_out)]

    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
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
            "timed_out": False,
        }
    except TimeoutExpired as e:
        elapsed = time.time() - t0
        # TimeoutExpired may contain partial stdout/stderr (already decoded when text=True).
        stdout = (e.stdout or "") if isinstance(e.stdout, str) else ""
        stderr = (e.stderr or "") if isinstance(e.stderr, str) else ""
        stderr = (stderr + "\n\n" if stderr else "") + f"[timeout] ceval.py exceeded timeout_s={timeout_s}s"
        return {
            "cmd": cmd,
            "exit_code": 124,
            "elapsed_s": elapsed,
            "stdout": stdout,
            "stderr": stderr,
            "overall_acc": None,
            "overall_total": None,
            "timed_out": True,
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


def resolve_targets(repo_root: Path) -> dict[tuple[str, str], Path]:
    """
    返回 {(axis, subject): jsonl_path}
    axis: 'X' or 'Z'
    """
    x_cscp = (repo_root / "EvaluateLLMJsonlData" / "X轴-职业资格考试" / "CSCP" / "cscp_ceval.jsonl").resolve()
    z_com = (repo_root / "EvaluateLLMJsonlData" / "Z轴-基础学科能力测试" / "大宗商品贸易综合150题.jsonl").resolve()

    missing = []
    if not x_cscp.exists():
        missing.append(str(x_cscp))
    if not z_com.exists():
        missing.append(str(z_com))
    if missing:
        raise SystemExit(f"目标 jsonl 缺失：{missing}")

    return {
        ("X", "CSCP/cscp_ceval"): x_cscp,
        ("Z", "大宗商品贸易综合150题"): z_com,
    }


def parse_args():
    here = Path(__file__).resolve().parent
    repo_root = here.parent
    default_ceval = here / "ceval.py"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    default_out_dir = here / "outputs" / f"rerun_cscp_comtrd_eval_{ts}"

    p = argparse.ArgumentParser(
        description="补跑：CSCP(cscp_ceval) 的 glm+deepseek，以及 Com.Trd(大宗商品贸易综合150题) 的 glm（n_runs=2）"
    )
    p.add_argument("--repo-root", default=str(repo_root), help="仓库根目录（默认自动推断）")
    p.add_argument("--ceval", default=str(default_ceval), help="ceval.py 路径")
    p.add_argument("--prompt-lang", choices=["auto", "zh", "en"], default="auto", help="Prompt 语言（透传给 ceval.py）")
    p.add_argument("--out-dir", default=str(default_out_dir), help="输出目录（保存日志与汇总）")
    p.add_argument("--n-runs", type=int, default=2, help="每个 (任务,模型) 重复评测次数（默认 2）")
    p.add_argument("--parallel", type=int, default=1, help="并行子进程数（默认 1，建议串行以降低 402 风险）")
    p.add_argument(
        "--ceval-concurrency",
        type=int,
        default=1,
        help="透传给 ceval.py 的 --concurrency（单个 jsonl 内并发请求数）。默认 1。",
    )
    p.add_argument(
        "--timeout-s",
        type=int,
        default=7200,
        help="单个 ceval.py 子进程超时秒数（默认 7200s）。超时会标记该 run 失败并继续后续任务。",
    )
    p.add_argument(
        "--resume",
        action="store_true",
        default=True,
        help="断点续跑：若对应 record.json 已存在则跳过该 run（默认开启）。",
    )
    p.add_argument(
        "--no-resume",
        dest="resume",
        action="store_false",
        help="关闭断点续跑：即使 record.json 已存在也重新跑。",
    )
    p.add_argument(
        "--api-keys",
        default="",
        help="可选：逗号分隔多个 OpenRouter API Key。若提供，会在每次 run 间轮询使用不同 key。",
    )
    p.add_argument(
        "--api-key-file",
        default=str(here / "api_key_pool.txt"),
        help="可选：API Key 池文件路径（每行一个 key，# 开头为注释）。会与 --api-keys 合并使用。",
    )
    p.add_argument("--dry-run", action="store_true", help="只打印将要执行的任务，不真正跑")
    return p.parse_args()


def main():
    args = parse_args()
    repo_root = Path(args.repo_root).expanduser().resolve()
    ceval_py = Path(args.ceval).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()
    prompt_lang = args.prompt_lang
    n_runs = int(args.n_runs)
    parallel = int(args.parallel)
    ceval_concurrency = int(args.ceval_concurrency)
    timeout_s = None if int(args.timeout_s) <= 0 else int(args.timeout_s)

    if n_runs <= 0:
        raise SystemExit("--n-runs 必须为正整数")
    if parallel <= 0:
        raise SystemExit("--parallel 必须为正整数")
    if ceval_concurrency <= 0:
        raise SystemExit("--ceval-concurrency 必须为正整数")

    api_keys = _load_api_keys_file(args.api_key_file) + _parse_api_keys(args.api_keys)
    if (args.api_key_file or args.api_keys) and not api_keys:
        raise SystemExit("--api-keys/--api-key-file 未解析到任何 key")

    targets = resolve_targets(repo_root=repo_root)
    tasks_spec = list(DEFAULT_TASKS)

    # 任务展开（可断点续跑：跳过已存在的 record.json）
    expanded = []
    global_task_idx = 0
    for subject, axis, model in tasks_spec:
        fp = targets[(axis, subject)]
        base_dir = fp.parent
        base = _safe_relpath(base_dir, fp)
        for run_idx in range(n_runs):
            api_key = _pick_api_key(api_keys, idx=global_task_idx)
            global_task_idx += 1
            record_json = (out_dir / "records" / model / f"{axis}__{base}.run{run_idx}.record.json")
            if args.resume and record_json.exists():
                # 已跑过的 run 直接跳过（避免重复耗时/额度）
                continue
            expanded.append((axis, subject, fp, base, model, run_idx, api_key))

    print(f"RepoRoot : {repo_root}")
    print(f"ceval.py  : {ceval_py}")
    print(f"OutDir    : {out_dir}")
    print(f"Prompt    : {prompt_lang}")
    print(f"Runs      : {n_runs}")
    print(f"MaxTokens : 8192")
    print(f"APIKeys   : {len(api_keys)} (轮询使用，已脱敏)")
    print(f"Parallel  : {parallel}  ceval.concurrency: {ceval_concurrency}")
    print(f"Timeout   : {timeout_s}s (per ceval.py subprocess)")
    print(f"Resume    : {args.resume}")
    print("Tasks:")
    for axis, subject, fp, _, model, _, _ in expanded[: min(len(expanded), 12)]:
        print(f"  - {axis}:{subject} | model={model} | file={fp}")
    if len(expanded) > 12:
        print(f"  ... (+{len(expanded) - 12} runs)")

    if args.dry_run:
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = out_dir / "logs"
    records_dir = out_dir / "records"
    preds_dir = out_dir / "preds"
    for d in (logs_dir, records_dir, preds_dir):
        d.mkdir(parents=True, exist_ok=True)
    for model in sorted({m for _, _, _, _, m, _, _ in expanded}):
        (logs_dir / model).mkdir(parents=True, exist_ok=True)
        (records_dir / model).mkdir(parents=True, exist_ok=True)
        (preds_dir / model).mkdir(parents=True, exist_ok=True)

    summary_csv = out_dir / "summary.csv"
    summary_jsonl = out_dir / "summary.jsonl"
    summary_runs_csv = out_dir / "summary_runs.csv"
    summary_runs_jsonl = out_dir / "summary_runs.jsonl"

    runs_by_key: dict[tuple[str, str], list[dict]] = {}

    with (
        open(summary_csv, "w", newline="", encoding="utf-8") as fcsv_mean,
        open(summary_jsonl, "w", encoding="utf-8") as fjsonl_mean,
        open(summary_runs_csv, "w", newline="", encoding="utf-8") as fcsv_runs,
        open(summary_runs_jsonl, "w", encoding="utf-8") as fjsonl_runs,
    ):
        w_mean = csv.DictWriter(
            fcsv_mean,
            fieldnames=[
                "axis",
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
                "axis",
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

        def _work(task):
            axis, subject, fp, base, model, run_idx, api_key = task
            pred_out = preds_dir / model / f"{axis}__{base}.run{run_idx}.pred.jsonl"
            print(f"[run] axis={axis} subject={subject} model={model} run={run_idx} file={fp}", flush=True)
            r = run_one(
                ceval_py=ceval_py,
                input_jsonl=fp,
                model=model,
                prompt_lang=prompt_lang,
                pred_out=pred_out,
                api_key=api_key,
                ceval_concurrency=ceval_concurrency,
                timeout_s=timeout_s,
            )
            log_stdout = (logs_dir / model) / f"{axis}__{base}.run{run_idx}.stdout.txt"
            log_stderr = (logs_dir / model) / f"{axis}__{base}.run{run_idx}.stderr.txt"
            log_stdout.write_text(r["stdout"], encoding="utf-8")
            log_stderr.write_text(r["stderr"], encoding="utf-8")

            record_json = (records_dir / model) / f"{axis}__{base}.run{run_idx}.record.json"
            row_run = {
                "axis": axis,
                "subject": subject,
                "file": str(fp),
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
                "timed_out": bool(r.get("timed_out", False)),
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            record_json.write_text(json.dumps(record_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(
                f"[done] axis={axis} subject={subject} model={model} run={run_idx} "
                f"exit={row_run['exit_code']} acc={row_run['overall_acc']} elapsed_s={row_run['elapsed_s']}",
                flush=True,
            )
            return row_run

        with ThreadPoolExecutor(max_workers=parallel) as ex:
            futs = [ex.submit(_work, t) for t in expanded]
            for fut in as_completed(futs):
                row_run = fut.result()
                w_runs.writerow(row_run)
                fjsonl_runs.write(json.dumps(row_run, ensure_ascii=False) + "\n")
                k = (row_run["axis"] + "::" + row_run["subject"], row_run["model"])
                runs_by_key.setdefault(k, []).append(row_run)

        # 汇总均值（每个 axis+subject+model 一行）
        for axis, subject, fp, base, model, _, _ in sorted(set(expanded), key=lambda x: (x[0], x[1], x[4])):
            run_rows = sorted(runs_by_key.get((axis + "::" + subject, model), []), key=lambda x: x["run_idx"])
            acc_list = [float(r["overall_acc"]) for r in run_rows if r["overall_acc"] is not None]
            elapsed_list = [float(r["elapsed_s"]) for r in run_rows]
            ok = sum(1 for r in run_rows if int(r["exit_code"]) == 0)
            overall_total = None
            for r in run_rows:
                if r["overall_total"] is not None:
                    overall_total = r["overall_total"]
                    break

            record_json_mean = (records_dir / model) / f"{axis}__{base}.record.mean.json"
            overall_acc_mean = _mean(acc_list)
            overall_acc_stdev = _stdev(acc_list)
            elapsed_mean = _mean(elapsed_list)
            elapsed_stdev = _stdev(elapsed_list)
            exit_code_mean = 0 if ok == n_runs else 1

            log_stdout0 = str((logs_dir / model) / f"{axis}__{base}.run0.stdout.txt")
            log_stderr0 = str((logs_dir / model) / f"{axis}__{base}.run0.stderr.txt")

            row_mean = {
                "axis": axis,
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
            record_json_mean.write_text(json.dumps(record_payload_mean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            w_mean.writerow(row_mean)
            fjsonl_mean.write(json.dumps(row_mean, ensure_ascii=False) + "\n")

    print(f"完成：{summary_runs_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


