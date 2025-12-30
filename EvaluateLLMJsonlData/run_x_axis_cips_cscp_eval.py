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
from concurrent.futures import ThreadPoolExecutor, as_completed


# 默认不再评测 gpt5（如需评测可通过 --models 手动指定）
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


def validate_jsonl_linewise(path: Path) -> tuple[bool, str | None]:
    """
    预校验：确保文件是“每行一个 JSON object”（ceval.py 的读取方式）。
    返回：(ok, err_msg)
    """
    try:
        with path.open("r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                s = line.strip()
                if not s:
                    continue
                json.loads(s)
        return True, None
    except Exception as e:
        return False, f"{path}:{line_no}: {e}"


def find_x_axis_jsonl(
    x_axis_root: Path,
    *,
    targets: set[str],
    exclude_name_substr: str | None,
) -> list[Path]:
    """
    扫描 X轴-职业资格考试/{CIPS,CSCP} 下所有 .jsonl。
    - targets: 例如 {"CIPS","CSCP"}
    - exclude_name_substr: 例如 "alignbench"（大小写不敏感）
    """
    out: list[Path] = []
    for t in sorted(targets):
        d = x_axis_root / t
        if not d.exists():
            continue
        for p in sorted(d.rglob("*.jsonl")):
            if not p.is_file():
                continue
            if exclude_name_substr:
                if exclude_name_substr.lower() in p.name.lower():
                    continue
            out.append(p)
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


def subject_from_filename(input_jsonl: Path, *, x_axis_root: Path) -> str:
    """
    主题名：使用相对路径（去掉 .jsonl 后缀），避免不同目录下同名文件冲突。
    """
    rel = input_jsonl.relative_to(x_axis_root)
    return str(rel.with_suffix("")).replace(os.sep, "/")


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
    # 参考 run_z_axis_eval.py：给足输出 token，避免 provider 对最小/最大限制导致异常
    model_max_tokens = {
        "gemini": "8192",
        "qwen": "8192",
        "gpt5": "8192",
        "glm": "8192",
        "deepseek": "8192",
    }
    if model in model_max_tokens:
        cmd += ["--max-tokens", model_max_tokens[model]]
    cmd += ["--retry", "5"]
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
    default_x_axis_root = here / "X轴-职业资格考试"
    default_ceval = here / "ceval.py"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    default_out_dir = here / "outputs" / f"x_axis_eval_{ts}"

    p = argparse.ArgumentParser(
        description="批量评测 X轴-职业资格考试 下 CIPS/CSCP 的 JSONL（默认排除文件名包含 alignbench 的 jsonl，调用 ceval.py）"
    )
    p.add_argument("--x-axis-root", default=str(default_x_axis_root), help="X轴-职业资格考试 根目录")
    p.add_argument("--ceval", default=str(default_ceval), help="ceval.py 路径")
    p.add_argument("--targets", default="CIPS,CSCP", help="要评测的子目录，逗号分隔（默认 CIPS,CSCP）")
    p.add_argument(
        "--exclude-name-substr",
        default="alignbench",
        help="排除文件名包含该子串的 jsonl（大小写不敏感）。设为空串则不排除。",
    )
    p.add_argument("--models", default=",".join(DEFAULT_MODELS), help="逗号分隔模型预设名（默认 qwen,gemini,glm,deepseek）")
    p.add_argument("--prompt-lang", choices=["auto", "zh", "en"], default="auto", help="Prompt 语言（透传给 ceval.py）")
    p.add_argument("--out-dir", default=str(default_out_dir), help="输出目录（保存日志与汇总）")
    p.add_argument("--max-files", type=int, default=0, help="最多处理多少个文件（0=不限制）")
    p.add_argument("--n-runs", type=int, default=5, help="每个 (文件,模型) 重复评测次数（默认 5，取均值）")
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
        default=str(here / "api_key_pool.txt"),
        help="可选：API Key 池文件路径（每行一个 key，# 开头为注释）。会与 --api-keys 合并使用。默认使用 api_key_pool.txt",
    )
    p.add_argument("--precheck-jsonl", action="store_true", default=True, help="评测前先校验 JSONL 是否能逐行解析（默认开启）")
    p.add_argument("--skip-bad-jsonl", action="store_true", default=False, help="遇到坏 JSONL 不退出、而是跳过该文件")
    p.add_argument("--dry-run", action="store_true", help="只打印将要执行的任务，不真正跑")
    return p.parse_args()


def main():
    args = parse_args()
    x_axis_root = Path(args.x_axis_root).expanduser().resolve()
    ceval_py = Path(args.ceval).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()
    models = [m.strip() for m in args.models.split(",") if m.strip()]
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

    targets = {t.strip() for t in str(args.targets).split(",") if t.strip()}
    if not targets:
        raise SystemExit("--targets 不能为空")
    exclude_name_substr = str(args.exclude_name_substr or "").strip()
    if exclude_name_substr == "":
        exclude_name_substr = None

    api_keys = _load_api_keys_file(args.api_key_file) + _parse_api_keys(args.api_keys)
    if (args.api_key_file or args.api_keys) and not api_keys:
        raise SystemExit("--api-keys/--api-key-file 未解析到任何 key")

    files = find_x_axis_jsonl(x_axis_root, targets=targets, exclude_name_substr=exclude_name_substr)
    if args.max_files and args.max_files > 0:
        files = files[: args.max_files]

    # 预校验：避免 ceval.py 因 JSONL 格式问题直接失败
    if args.precheck_jsonl:
        bad = []
        good = []
        for fp in files:
            ok, err = validate_jsonl_linewise(fp)
            if ok:
                good.append(fp)
            else:
                bad.append(err or str(fp))
        if bad:
            print("\n" + "!" * 80)
            print(f"发现 {len(bad)} 个 JSONL 文件无法逐行解析（ceval.py 会直接失败）。")
            for msg in bad[:50]:
                print(" - " + msg)
            if len(bad) > 50:
                print(f" - ...(仅显示前50条，共 {len(bad)} 条)")
            print("修复建议：运行")
            print(f"  {sys.executable} {Path(__file__).resolve().parent / 'tools' / 'normalize_jsonl.py'} --root {x_axis_root}")
            print("!" * 80 + "\n")
            if not args.skip_bad_jsonl:
                raise SystemExit(2)
            files = good

    print(f"X轴-职业资格考试 Root: {x_axis_root}")
    print(f"Targets: {sorted(targets)}")
    print(f"Exclude: {exclude_name_substr!r}")
    print(f"ceval.py : {ceval_py}")
    print(f"Models  : {models}")
    print(f"Files   : {len(files)}")
    print(f"OutDir  : {out_dir}")
    print(f"Runs    : {n_runs} (per file+model)")
    print(f"Prompt  : {prompt_lang}")
    print(f"APIKeys : {len(api_keys)} (轮询使用，已脱敏)")
    print(f"Parallel: {parallel}  ceval.concurrency: {ceval_concurrency}")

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
    preds_dir = out_dir / "preds"
    preds_dir.mkdir(parents=True, exist_ok=True)

    summary_csv = out_dir / "summary.csv"
    summary_jsonl = out_dir / "summary.jsonl"
    summary_runs_csv = out_dir / "summary_runs.csv"
    summary_runs_jsonl = out_dir / "summary_runs.jsonl"
    summary_by_subject_csv = out_dir / "summary_by_subject.csv"
    summary_by_model_csv = out_dir / "summary_by_model.csv"

    agg_subject_model = {}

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

        tasks = []
        global_task_idx = 0
        for fp in files:
            subject = subject_from_filename(fp, x_axis_root=x_axis_root)
            safe_rel = str(fp.relative_to(x_axis_root)).replace(os.sep, "__")
            base = f"{safe_rel}"
            for model in models:
                for run_idx in range(n_runs):
                    api_key = _pick_api_key(api_keys, idx=global_task_idx)
                    global_task_idx += 1
                    tasks.append((fp, subject, base, model, run_idx, api_key))

        for model in models:
            (logs_dir / model).mkdir(parents=True, exist_ok=True)
            (records_dir / model).mkdir(parents=True, exist_ok=True)
            (preds_dir / model).mkdir(parents=True, exist_ok=True)

        runs_by_key: dict[tuple[str, str], list[dict]] = {}

        def _work(task):
            fp, subject, base, model, run_idx, api_key = task
            pred_out = preds_dir / model / f"{base}.run{run_idx}.pred.jsonl"
            r = run_one(
                ceval_py=ceval_py,
                input_jsonl=fp,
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
                k = (row_run["subject"], row_run["model"])
                runs_by_key.setdefault(k, []).append(row_run)

        for fp in files:
            subject = subject_from_filename(fp, x_axis_root=x_axis_root)
            for model in models:
                run_rows = sorted(runs_by_key.get((subject, model), []), key=lambda x: x["run_idx"])
                acc_list = [float(r["overall_acc"]) for r in run_rows if r["overall_acc"] is not None]
                elapsed_list = [float(r["elapsed_s"]) for r in run_rows]
                ok = sum(1 for r in run_rows if r["exit_code"] == 0)
                overall_total = None
                for r in run_rows:
                    if r["overall_total"] is not None:
                        overall_total = r["overall_total"]
                        break

                safe_rel = str(fp.relative_to(x_axis_root)).replace(os.sep, "__")
                base = f"{safe_rel}"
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



import csv
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed


# 默认不再评测 gpt5（如需评测可通过 --models 手动指定）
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


def validate_jsonl_linewise(path: Path) -> tuple[bool, str | None]:
    """
    预校验：确保文件是“每行一个 JSON object”（ceval.py 的读取方式）。
    返回：(ok, err_msg)
    """
    try:
        with path.open("r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                s = line.strip()
                if not s:
                    continue
                json.loads(s)
        return True, None
    except Exception as e:
        return False, f"{path}:{line_no}: {e}"


def find_x_axis_jsonl(
    x_axis_root: Path,
    *,
    targets: set[str],
    exclude_name_substr: str | None,
) -> list[Path]:
    """
    扫描 X轴-职业资格考试/{CIPS,CSCP} 下所有 .jsonl。
    - targets: 例如 {"CIPS","CSCP"}
    - exclude_name_substr: 例如 "alignbench"（大小写不敏感）
    """
    out: list[Path] = []
    for t in sorted(targets):
        d = x_axis_root / t
        if not d.exists():
            continue
        for p in sorted(d.rglob("*.jsonl")):
            if not p.is_file():
                continue
            if exclude_name_substr:
                if exclude_name_substr.lower() in p.name.lower():
                    continue
            out.append(p)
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


def subject_from_filename(input_jsonl: Path, *, x_axis_root: Path) -> str:
    """
    主题名：使用相对路径（去掉 .jsonl 后缀），避免不同目录下同名文件冲突。
    """
    rel = input_jsonl.relative_to(x_axis_root)
    return str(rel.with_suffix("")).replace(os.sep, "/")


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
    # 参考 run_z_axis_eval.py：给足输出 token，避免 provider 对最小/最大限制导致异常
    model_max_tokens = {
        "gemini": "8192",
        "qwen": "8192",
        "gpt5": "8192",
        "glm": "8192",
        "deepseek": "8192",
    }
    if model in model_max_tokens:
        cmd += ["--max-tokens", model_max_tokens[model]]
    cmd += ["--retry", "5"]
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
    default_x_axis_root = here / "X轴-职业资格考试"
    default_ceval = here / "ceval.py"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    default_out_dir = here / "outputs" / f"x_axis_eval_{ts}"

    p = argparse.ArgumentParser(
        description="批量评测 X轴-职业资格考试 下 CIPS/CSCP 的 JSONL（默认排除文件名包含 alignbench 的 jsonl，调用 ceval.py）"
    )
    p.add_argument("--x-axis-root", default=str(default_x_axis_root), help="X轴-职业资格考试 根目录")
    p.add_argument("--ceval", default=str(default_ceval), help="ceval.py 路径")
    p.add_argument("--targets", default="CIPS,CSCP", help="要评测的子目录，逗号分隔（默认 CIPS,CSCP）")
    p.add_argument(
        "--exclude-name-substr",
        default="alignbench",
        help="排除文件名包含该子串的 jsonl（大小写不敏感）。设为空串则不排除。",
    )
    p.add_argument("--models", default=",".join(DEFAULT_MODELS), help="逗号分隔模型预设名（默认 qwen,gemini,glm,deepseek）")
    p.add_argument("--prompt-lang", choices=["auto", "zh", "en"], default="auto", help="Prompt 语言（透传给 ceval.py）")
    p.add_argument("--out-dir", default=str(default_out_dir), help="输出目录（保存日志与汇总）")
    p.add_argument("--max-files", type=int, default=0, help="最多处理多少个文件（0=不限制）")
    p.add_argument("--n-runs", type=int, default=5, help="每个 (文件,模型) 重复评测次数（默认 5，取均值）")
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
        default=str(here / "api_key_pool.txt"),
        help="可选：API Key 池文件路径（每行一个 key，# 开头为注释）。会与 --api-keys 合并使用。默认使用 api_key_pool.txt",
    )
    p.add_argument("--precheck-jsonl", action="store_true", default=True, help="评测前先校验 JSONL 是否能逐行解析（默认开启）")
    p.add_argument("--skip-bad-jsonl", action="store_true", default=False, help="遇到坏 JSONL 不退出、而是跳过该文件")
    p.add_argument("--dry-run", action="store_true", help="只打印将要执行的任务，不真正跑")
    return p.parse_args()


def main():
    args = parse_args()
    x_axis_root = Path(args.x_axis_root).expanduser().resolve()
    ceval_py = Path(args.ceval).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()
    models = [m.strip() for m in args.models.split(",") if m.strip()]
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

    targets = {t.strip() for t in str(args.targets).split(",") if t.strip()}
    if not targets:
        raise SystemExit("--targets 不能为空")
    exclude_name_substr = str(args.exclude_name_substr or "").strip()
    if exclude_name_substr == "":
        exclude_name_substr = None

    api_keys = _load_api_keys_file(args.api_key_file) + _parse_api_keys(args.api_keys)
    if (args.api_key_file or args.api_keys) and not api_keys:
        raise SystemExit("--api-keys/--api-key-file 未解析到任何 key")

    files = find_x_axis_jsonl(x_axis_root, targets=targets, exclude_name_substr=exclude_name_substr)
    if args.max_files and args.max_files > 0:
        files = files[: args.max_files]

    # 预校验：避免 ceval.py 因 JSONL 格式问题直接失败
    if args.precheck_jsonl:
        bad = []
        good = []
        for fp in files:
            ok, err = validate_jsonl_linewise(fp)
            if ok:
                good.append(fp)
            else:
                bad.append(err or str(fp))
        if bad:
            print("\n" + "!" * 80)
            print(f"发现 {len(bad)} 个 JSONL 文件无法逐行解析（ceval.py 会直接失败）。")
            for msg in bad[:50]:
                print(" - " + msg)
            if len(bad) > 50:
                print(f" - ...(仅显示前50条，共 {len(bad)} 条)")
            print("修复建议：运行")
            print(f"  {sys.executable} {Path(__file__).resolve().parent / 'tools' / 'normalize_jsonl.py'} --root {x_axis_root}")
            print("!" * 80 + "\n")
            if not args.skip_bad_jsonl:
                raise SystemExit(2)
            files = good

    print(f"X轴-职业资格考试 Root: {x_axis_root}")
    print(f"Targets: {sorted(targets)}")
    print(f"Exclude: {exclude_name_substr!r}")
    print(f"ceval.py : {ceval_py}")
    print(f"Models  : {models}")
    print(f"Files   : {len(files)}")
    print(f"OutDir  : {out_dir}")
    print(f"Runs    : {n_runs} (per file+model)")
    print(f"Prompt  : {prompt_lang}")
    print(f"APIKeys : {len(api_keys)} (轮询使用，已脱敏)")
    print(f"Parallel: {parallel}  ceval.concurrency: {ceval_concurrency}")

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
    preds_dir = out_dir / "preds"
    preds_dir.mkdir(parents=True, exist_ok=True)

    summary_csv = out_dir / "summary.csv"
    summary_jsonl = out_dir / "summary.jsonl"
    summary_runs_csv = out_dir / "summary_runs.csv"
    summary_runs_jsonl = out_dir / "summary_runs.jsonl"
    summary_by_subject_csv = out_dir / "summary_by_subject.csv"
    summary_by_model_csv = out_dir / "summary_by_model.csv"

    agg_subject_model = {}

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

        tasks = []
        global_task_idx = 0
        for fp in files:
            subject = subject_from_filename(fp, x_axis_root=x_axis_root)
            safe_rel = str(fp.relative_to(x_axis_root)).replace(os.sep, "__")
            base = f"{safe_rel}"
            for model in models:
                for run_idx in range(n_runs):
                    api_key = _pick_api_key(api_keys, idx=global_task_idx)
                    global_task_idx += 1
                    tasks.append((fp, subject, base, model, run_idx, api_key))

        for model in models:
            (logs_dir / model).mkdir(parents=True, exist_ok=True)
            (records_dir / model).mkdir(parents=True, exist_ok=True)
            (preds_dir / model).mkdir(parents=True, exist_ok=True)

        runs_by_key: dict[tuple[str, str], list[dict]] = {}

        def _work(task):
            fp, subject, base, model, run_idx, api_key = task
            pred_out = preds_dir / model / f"{base}.run{run_idx}.pred.jsonl"
            r = run_one(
                ceval_py=ceval_py,
                input_jsonl=fp,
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
                k = (row_run["subject"], row_run["model"])
                runs_by_key.setdefault(k, []).append(row_run)

        for fp in files:
            subject = subject_from_filename(fp, x_axis_root=x_axis_root)
            for model in models:
                run_rows = sorted(runs_by_key.get((subject, model), []), key=lambda x: x["run_idx"])
                acc_list = [float(r["overall_acc"]) for r in run_rows if r["overall_acc"] is not None]
                elapsed_list = [float(r["elapsed_s"]) for r in run_rows]
                ok = sum(1 for r in run_rows if r["exit_code"] == 0)
                overall_total = None
                for r in run_rows:
                    if r["overall_total"] is not None:
                        overall_total = r["overall_total"]
                        break

                safe_rel = str(fp.relative_to(x_axis_root)).replace(os.sep, "__")
                base = f"{safe_rel}"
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




