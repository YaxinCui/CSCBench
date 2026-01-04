import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from subprocess import TimeoutExpired
from typing import Any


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


def _load_api_key_file_first(path: str) -> str | None:
    if not path:
        return None
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return None
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        return line
    return None


def _redact_cmd(cmd: list[str]) -> list[str]:
    out = list(cmd)
    for i in range(len(out) - 1):
        if out[i] == "--api-key":
            out[i + 1] = "***REDACTED***"
    return out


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


def run_one(
    python_exe: str,
    ceval_py: Path,
    input_jsonl: Path,
    model: str,
    prompt_lang: str,
    pred_out: Path,
    api_key: str | None,
    ceval_concurrency: int,
    max_tokens: int,
    retry: int,
    timeout_s: int | None,
    request_timeout_s: float,
):
    cmd = [
        python_exe,
        str(ceval_py),
        "--input",
        str(input_jsonl),
        "--model",
        model,
        "--prompt-lang",
        prompt_lang,
        "--max-tokens",
        str(int(max_tokens)),
        "--retry",
        str(int(retry)),
        "--pred-out",
        str(pred_out),
        "--request-timeout-s",
        str(float(request_timeout_s)),
    ]
    if ceval_concurrency and int(ceval_concurrency) != 1:
        cmd += ["--concurrency", str(int(ceval_concurrency))]
    if api_key:
        cmd += ["--api-key", api_key]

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


def parse_args():
    here = Path(__file__).resolve().parent
    repo_root = here.parent
    default_ceval = here / "ceval.py"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    default_out_dir = here / "outputs" / f"rerun_comtrd_gemini_2runs_{ts}"

    p = argparse.ArgumentParser(description="补跑：gemini @ Com.Trd(大宗商品贸易综合150题)，跑2次并生成mean记录")
    p.add_argument("--repo-root", default=str(repo_root), help="仓库根目录（默认自动推断）")
    p.add_argument("--ceval", default=str(default_ceval), help="ceval.py 路径")
    p.add_argument(
        "--python",
        default="",
        help="用于执行 ceval.py 的 Python 解释器路径（默认自动选择 repo_root/.venv/bin/python3，其次为当前 sys.executable）",
    )
    p.add_argument("--out-dir", default=str(default_out_dir), help="输出目录（保存日志与记录）")
    p.add_argument("--prompt-lang", choices=["auto", "zh", "en"], default="auto", help="Prompt 语言（透传给 ceval.py）")
    p.add_argument("--model", default="gemini", help="模型preset/id（默认 gemini）")
    p.add_argument("--n-runs", type=int, default=2, help="重复次数（默认 2）")
    p.add_argument("--ceval-concurrency", type=int, default=1, help="透传给 ceval.py 的 --concurrency（默认 1）")
    p.add_argument("--max-tokens", type=int, default=8192, help="透传给 ceval.py 的 --max-tokens（默认 8192）")
    p.add_argument("--retry", type=int, default=5, help="透传给 ceval.py 的 --retry（默认 5）")
    p.add_argument("--timeout-s", type=int, default=7200, help="单次 ceval.py 子进程超时秒数（默认 7200s）")
    p.add_argument(
        "--request-timeout-s",
        type=float,
        default=120.0,
        help="单次API请求超时秒数（默认120s，透传给 ceval.py --request-timeout-s）",
    )
    p.add_argument("--api-key", default="", help="可选：API key（优先级高于 --api-key-file）")
    p.add_argument(
        "--api-key-file",
        default=str(here / "api_key_pool.txt"),
        help="可选：API key 文件（每行一个key，取第一条非注释）",
    )
    p.add_argument("--resume", action="store_true", default=True, help="断点续跑：存在record则跳过（默认开启）")
    p.add_argument("--no-resume", dest="resume", action="store_false", help="关闭断点续跑：强制全跑")
    p.add_argument("--force", action="store_true", help="覆盖已有文件（等价于 --no-resume 且先删除旧文件）")
    return p.parse_args()


def main():
    args = parse_args()
    repo_root = Path(args.repo_root).expanduser().resolve()
    ceval_py = Path(args.ceval).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()
    python_exe = (args.python or "").strip()
    if not python_exe:
        venv_py = repo_root / ".venv" / "bin" / "python3"
        python_exe = str(venv_py) if venv_py.exists() else sys.executable

    input_jsonl = (repo_root / "EvaluateLLMJsonlData" / "Z轴-基础学科能力测试" / "大宗商品贸易综合150题.jsonl").resolve()
    if not input_jsonl.exists():
        raise SystemExit(f"输入 jsonl 不存在：{input_jsonl}")
    if not ceval_py.exists():
        raise SystemExit(f"ceval.py 不存在：{ceval_py}")

    model = args.model
    n_runs = int(args.n_runs)
    prompt_lang = args.prompt_lang
    ceval_concurrency = int(args.ceval_concurrency)
    max_tokens = int(args.max_tokens)
    retry = int(args.retry)
    timeout_s = None if int(args.timeout_s) <= 0 else int(args.timeout_s)
    request_timeout_s = float(args.request_timeout_s)

    api_key = (args.api_key or "").strip() or _load_api_key_file_first(args.api_key_file)
    if (args.api_key or args.api_key_file) and not api_key:
        print("[warn] 未读取到 api_key，将以无key方式调用（可能失败）", file=sys.stderr)

    out_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = out_dir / "logs" / model
    preds_dir = out_dir / "preds" / model
    records_dir = out_dir / "records" / model
    for d in (logs_dir, preds_dir, records_dir):
        d.mkdir(parents=True, exist_ok=True)

    base = "Z__大宗商品贸易综合150题.jsonl"
    run_rows: list[dict[str, Any]] = []

    if args.force:
        args.resume = False
        for fp in list(preds_dir.glob(f"{base}.run*.pred.jsonl")) + list(logs_dir.glob(f"{base}.run*.stdout.txt")) + list(
            logs_dir.glob(f"{base}.run*.stderr.txt")
        ) + list(records_dir.glob(f"{base}.run*.record.json")):
            try:
                fp.unlink()
            except FileNotFoundError:
                pass
        mean_fp = records_dir / f"{base}.record.mean.json"
        if mean_fp.exists():
            mean_fp.unlink()

    for run_idx in range(n_runs):
        pred_out = preds_dir / f"{base}.run{run_idx}.pred.jsonl"
        log_stdout = logs_dir / f"{base}.run{run_idx}.stdout.txt"
        log_stderr = logs_dir / f"{base}.run{run_idx}.stderr.txt"
        record_json = records_dir / f"{base}.run{run_idx}.record.json"

        if args.resume and record_json.exists():
            payload = json.loads(record_json.read_text(encoding="utf-8"))
            run_rows.append(
                {
                    "axis": "Z",
                    "subject": "大宗商品贸易综合150题",
                    "file": str(input_jsonl),
                    "model": model,
                    "prompt_lang": prompt_lang,
                    "run_idx": int(payload.get("run_idx", run_idx)),
                    "exit_code": int(payload.get("exit_code", 1)),
                    "elapsed_s": float(payload.get("elapsed_s", 0.0)),
                    "overall_acc": payload.get("overall_acc", None),
                    "overall_total": payload.get("overall_total", None),
                    "pred_out": str(pred_out),
                    "log_stdout": str(log_stdout),
                    "log_stderr": str(log_stderr),
                    "record_json": str(record_json),
                }
            )
            print(f"[skip] {model} run{run_idx} record exists: {record_json}")
            continue

        print(f"[run] model={model} subject=Com.Trd run_idx={run_idx} input={input_jsonl}", flush=True)
        r = run_one(
            python_exe=python_exe,
            ceval_py=ceval_py,
            input_jsonl=input_jsonl,
            model=model,
            prompt_lang=prompt_lang,
            pred_out=pred_out,
            api_key=api_key,
            ceval_concurrency=ceval_concurrency,
            max_tokens=max_tokens,
            retry=retry,
            timeout_s=timeout_s,
            request_timeout_s=request_timeout_s,
        )
        log_stdout.write_text(r["stdout"], encoding="utf-8")
        log_stderr.write_text(r["stderr"], encoding="utf-8")

        row_run = {
            "axis": "Z",
            "subject": "大宗商品贸易综合150题",
            "file": str(input_jsonl),
            "model": model,
            "prompt_lang": prompt_lang,
            "run_idx": run_idx,
            "exit_code": r["exit_code"],
            "elapsed_s": round(float(r["elapsed_s"]), 3),
            "overall_acc": r["overall_acc"],
            "overall_total": r["overall_total"],
            "pred_out": str(pred_out),
            "log_stdout": str(log_stdout),
            "log_stderr": str(log_stderr),
            "record_json": str(record_json),
        }
        record_payload = {
            **row_run,
            "timed_out": bool(r.get("timed_out", False)),
            "cmd": _redact_cmd(r["cmd"]),
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        record_json.write_text(json.dumps(record_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        run_rows.append(row_run)
        print(
            f"[done] model={model} run{run_idx} exit={row_run['exit_code']} acc={row_run['overall_acc']} total={row_run['overall_total']} "
            f"elapsed_s={row_run['elapsed_s']}",
            flush=True,
        )

    # write mean record
    ok_rows = [r for r in run_rows if int(r["exit_code"]) == 0 and r["overall_acc"] is not None]
    acc_list = [float(r["overall_acc"]) for r in ok_rows]
    elapsed_list = [float(r["elapsed_s"]) for r in run_rows]
    mean_fp = records_dir / f"{base}.record.mean.json"
    payload_mean = {
        "axis": "Z",
        "subject": "大宗商品贸易综合150题",
        "file": str(input_jsonl),
        "model": model,
        "prompt_lang": prompt_lang,
        "n_runs": n_runs,
        "n_ok": len(ok_rows),
        "exit_code": 0 if len(ok_rows) == n_runs else 1,
        "elapsed_s_mean": _mean(elapsed_list),
        "elapsed_s_stdev": _stdev(elapsed_list),
        "overall_acc_mean": _mean(acc_list),
        "overall_acc_stdev": _stdev(acc_list),
        "overall_total": ok_rows[0]["overall_total"] if ok_rows else None,
        "record_json": str(mean_fp),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "runs": run_rows,
    }
    mean_fp.write_text(json.dumps(payload_mean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[mean] n_ok={payload_mean['n_ok']}/{payload_mean['n_runs']} overall_acc_mean={payload_mean['overall_acc_mean']}")
    print(f"[mean] written: {mean_fp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


