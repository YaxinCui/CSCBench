import argparse
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ParseError(Exception):
    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {self.message}"


def _iter_json_objects_from_text(text: str):
    """
    从任意文本中抽取顶层 JSON object（{...}）片段，用于把“多行 pretty-printed JSON”修复成 JSONL。

    解析策略：
    - 扫描字符流，跟踪字符串/转义状态
    - 只在不处于字符串内时统计花括号深度
    - 发现一个顶层 { ... } 片段就 yield 该片段字符串
    """
    in_str = False
    esc = False
    depth = 0
    start = None

    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
                continue
            if ch == "\\":
                esc = True
                continue
            if ch == '"':
                in_str = False
            continue

        # not in string
        if ch == '"':
            in_str = True
            continue
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
            continue
        if ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start is not None:
                    frag = text[start : i + 1]
                    yield frag
                    start = None
            continue


def _clean_json_fragment(frag: str) -> str:
    """
    容错清洗：
    - 移除常见的 cite 标记（出现在字符串外会导致 JSON 非法）
    - 将字符串内的裸换行/回车转义为 \\n / \\r（JSON 标准要求）
    """
    # 先粗暴移除（若在字符串内也只是内容变化，不影响结构）
    frag = frag.replace("[cite_start]", "").replace("[cite_end]", "")

    out = []
    in_str = False
    esc = False
    for ch in frag:
        if in_str:
            if esc:
                out.append(ch)
                esc = False
                continue
            if ch == "\\":
                out.append(ch)
                esc = True
                continue
            if ch == '"':
                out.append(ch)
                in_str = False
                continue
            # JSON 字符串内不允许裸换行/回车
            if ch == "\n":
                out.append("\\n")
                continue
            if ch == "\r":
                out.append("\\r")
                continue
            out.append(ch)
            continue

        # not in string
        if ch == '"':
            out.append(ch)
            in_str = True
            continue
        out.append(ch)
    return "".join(out)


def normalize_jsonl_file(path: Path) -> tuple[int, str]:
    """
    规范化单个文件为 JSONL（每行一个 JSON object）。
    返回：(写入对象数, mode)
      - mode=linewise：原文件已是合法 JSONL（逐行解析成功），仅做压缩重写
      - mode=extracted：从多行文本中抽取对象并重写
    """
    raw = path.read_text(encoding="utf-8")

    # 1) 优先尝试逐行 JSONL
    objs = []
    ok_linewise = True
    for line_no, line in enumerate(raw.splitlines(), start=1):
        s = line.strip()
        if not s:
            continue
        try:
            objs.append(json.loads(s))
        except Exception:
            ok_linewise = False
            break

    mode = "linewise"
    if not ok_linewise:
        mode = "extracted"
        objs = []
        try:
            for frag in _iter_json_objects_from_text(raw):
                try:
                    objs.append(json.loads(frag))
                except Exception:
                    cleaned = _clean_json_fragment(frag)
                    objs.append(json.loads(cleaned))
        except Exception as e:
            raise ParseError(str(path), f"抽取/解析 JSON object 失败：{e}") from e

    if not objs:
        raise ParseError(str(path), "未解析到任何 JSON object（文件可能为空或格式不是 object/jsonl）")

    # 重写：每行一个 object
    out_lines = [json.dumps(o, ensure_ascii=False, separators=(",", ":")) for o in objs]
    path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return len(objs), mode


def iter_jsonl_linewise(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            s = line.strip()
            if not s:
                continue
            try:
                yield line_no, json.loads(s)
            except Exception as e:
                raise ParseError(str(path), f"JSONL 逐行校验失败：line {line_no}: {e}") from e


def parse_args():
    p = argparse.ArgumentParser(description="批量规范化 JSONL：确保每行一个合法 JSON object（适配 ceval.py 逐行读取）")
    p.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parents[1] / "Y轴-品种"),
        help="要处理的根目录（递归处理所有 *.jsonl）",
    )
    p.add_argument("--dry-run", action="store_true", help="只报告，不改文件")
    p.add_argument("--include-level5", action="store_true", help="默认也会处理 L5；该开关仅用于显式说明，不影响逻辑")
    p.add_argument("--verbose", action="store_true", help="输出更多细节")
    return p.parse_args()


def main():
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    files = sorted(root.rglob("*.jsonl"))
    if not files:
        raise SystemExit(f"未找到任何 .jsonl：{root}")

    changed = 0
    ok = 0
    bad = 0
    for fp in files:
        try:
            raw = fp.read_text(encoding="utf-8")
            # 是否已是逐行可解析
            linewise_ok = True
            for line in raw.splitlines():
                s = line.strip()
                if not s:
                    continue
                try:
                    json.loads(s)
                except Exception:
                    linewise_ok = False
                    break

            if args.dry_run:
                if args.verbose:
                    print(f"[DRY] {fp}  linewise_ok={linewise_ok}")
                ok += 1
                continue

            n, mode = normalize_jsonl_file(fp)
            if (mode != "linewise") or (not linewise_ok):
                changed += 1
            ok += 1
            if args.verbose:
                print(f"[OK] {fp}  objects={n}  mode={mode}")
        except Exception as e:
            bad += 1
            print(f"[BAD] {fp}: {e}")

    print(f"完成：root={root} files={len(files)} ok={ok} changed={changed} bad={bad}")
    return 0 if bad == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())



from dataclasses import dataclass
from pathlib import Path


@dataclass
class ParseError(Exception):
    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {self.message}"


def _iter_json_objects_from_text(text: str):
    """
    从任意文本中抽取顶层 JSON object（{...}）片段，用于把“多行 pretty-printed JSON”修复成 JSONL。

    解析策略：
    - 扫描字符流，跟踪字符串/转义状态
    - 只在不处于字符串内时统计花括号深度
    - 发现一个顶层 { ... } 片段就 yield 该片段字符串
    """
    in_str = False
    esc = False
    depth = 0
    start = None

    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
                continue
            if ch == "\\":
                esc = True
                continue
            if ch == '"':
                in_str = False
            continue

        # not in string
        if ch == '"':
            in_str = True
            continue
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
            continue
        if ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start is not None:
                    frag = text[start : i + 1]
                    yield frag
                    start = None
            continue


def _clean_json_fragment(frag: str) -> str:
    """
    容错清洗：
    - 移除常见的 cite 标记（出现在字符串外会导致 JSON 非法）
    - 将字符串内的裸换行/回车转义为 \\n / \\r（JSON 标准要求）
    """
    # 先粗暴移除（若在字符串内也只是内容变化，不影响结构）
    frag = frag.replace("[cite_start]", "").replace("[cite_end]", "")

    out = []
    in_str = False
    esc = False
    for ch in frag:
        if in_str:
            if esc:
                out.append(ch)
                esc = False
                continue
            if ch == "\\":
                out.append(ch)
                esc = True
                continue
            if ch == '"':
                out.append(ch)
                in_str = False
                continue
            # JSON 字符串内不允许裸换行/回车
            if ch == "\n":
                out.append("\\n")
                continue
            if ch == "\r":
                out.append("\\r")
                continue
            out.append(ch)
            continue

        # not in string
        if ch == '"':
            out.append(ch)
            in_str = True
            continue
        out.append(ch)
    return "".join(out)


def normalize_jsonl_file(path: Path) -> tuple[int, str]:
    """
    规范化单个文件为 JSONL（每行一个 JSON object）。
    返回：(写入对象数, mode)
      - mode=linewise：原文件已是合法 JSONL（逐行解析成功），仅做压缩重写
      - mode=extracted：从多行文本中抽取对象并重写
    """
    raw = path.read_text(encoding="utf-8")

    # 1) 优先尝试逐行 JSONL
    objs = []
    ok_linewise = True
    for line_no, line in enumerate(raw.splitlines(), start=1):
        s = line.strip()
        if not s:
            continue
        try:
            objs.append(json.loads(s))
        except Exception:
            ok_linewise = False
            break

    mode = "linewise"
    if not ok_linewise:
        mode = "extracted"
        objs = []
        try:
            for frag in _iter_json_objects_from_text(raw):
                try:
                    objs.append(json.loads(frag))
                except Exception:
                    cleaned = _clean_json_fragment(frag)
                    objs.append(json.loads(cleaned))
        except Exception as e:
            raise ParseError(str(path), f"抽取/解析 JSON object 失败：{e}") from e

    if not objs:
        raise ParseError(str(path), "未解析到任何 JSON object（文件可能为空或格式不是 object/jsonl）")

    # 重写：每行一个 object
    out_lines = [json.dumps(o, ensure_ascii=False, separators=(",", ":")) for o in objs]
    path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return len(objs), mode


def iter_jsonl_linewise(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            s = line.strip()
            if not s:
                continue
            try:
                yield line_no, json.loads(s)
            except Exception as e:
                raise ParseError(str(path), f"JSONL 逐行校验失败：line {line_no}: {e}") from e


def parse_args():
    p = argparse.ArgumentParser(description="批量规范化 JSONL：确保每行一个合法 JSON object（适配 ceval.py 逐行读取）")
    p.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parents[1] / "Y轴-品种"),
        help="要处理的根目录（递归处理所有 *.jsonl）",
    )
    p.add_argument("--dry-run", action="store_true", help="只报告，不改文件")
    p.add_argument("--include-level5", action="store_true", help="默认也会处理 L5；该开关仅用于显式说明，不影响逻辑")
    p.add_argument("--verbose", action="store_true", help="输出更多细节")
    return p.parse_args()


def main():
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    files = sorted(root.rglob("*.jsonl"))
    if not files:
        raise SystemExit(f"未找到任何 .jsonl：{root}")

    changed = 0
    ok = 0
    bad = 0
    for fp in files:
        try:
            raw = fp.read_text(encoding="utf-8")
            # 是否已是逐行可解析
            linewise_ok = True
            for line in raw.splitlines():
                s = line.strip()
                if not s:
                    continue
                try:
                    json.loads(s)
                except Exception:
                    linewise_ok = False
                    break

            if args.dry_run:
                if args.verbose:
                    print(f"[DRY] {fp}  linewise_ok={linewise_ok}")
                ok += 1
                continue

            n, mode = normalize_jsonl_file(fp)
            if (mode != "linewise") or (not linewise_ok):
                changed += 1
            ok += 1
            if args.verbose:
                print(f"[OK] {fp}  objects={n}  mode={mode}")
        except Exception as e:
            bad += 1
            print(f"[BAD] {fp}: {e}")

    print(f"完成：root={root} files={len(files)} ok={ok} changed={changed} bad={bad}")
    return 0 if bad == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())


