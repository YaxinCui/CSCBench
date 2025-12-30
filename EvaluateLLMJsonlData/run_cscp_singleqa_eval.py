import subprocess
import sys
from pathlib import Path


def _extract_flag_value(argv: list[str], name: str) -> tuple[str | None, list[str]]:
    """
    从 argv 中提取形如：
      --name value
      --name=value
    的参数值，并返回 (value, cleaned_argv)。
    若未提供则 value=None。
    """
    cleaned: list[str] = []
    i = 0
    value: str | None = None
    while i < len(argv):
        a = argv[i]
        if a == name:
            if i + 1 >= len(argv):
                raise SystemExit(f"{name} 缺少参数值")
            value = argv[i + 1]
            i += 2
            continue
        if a.startswith(name + "="):
            value = a.split("=", 1)[1]
            i += 1
            continue
        cleaned.append(a)
        i += 1
    return value, cleaned


def _has_input_arg(argv: list[str]) -> bool:
    for a in argv:
        if a == "--input" or a.startswith("--input="):
            return True
    return False


def main() -> int:
    here = Path(__file__).resolve().parent
    default_input = here / "X轴-职业资格考试" / "CSCP" / "cscp_ceval.jsonl"
    default_runner = here / "run_single_jsonl_eval.py"

    argv = sys.argv[1:]
    runner, argv = _extract_flag_value(argv, "--runner")
    runner_path = Path(runner).expanduser().resolve() if runner else default_runner

    # -h/--help 直接透传（run_single_jsonl_eval.py 的 help 不需要 --input）
    if "-h" in argv or "--help" in argv:
        cmd = [sys.executable, str(runner_path), *argv]
        return subprocess.run(cmd).returncode

    # 默认注入 CSCP 的输入文件（但允许用户显式 --input 覆盖）
    if not _has_input_arg(argv):
        argv = ["--input", str(default_input), *argv]

    cmd = [sys.executable, str(runner_path), *argv]
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())




