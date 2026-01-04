import json
import argparse
import sys
import time
import re
from typing import Optional, TYPE_CHECKING, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
try:
    from tqdm import tqdm  # type: ignore
except Exception:
    # 没装 tqdm 也能跑：退化为普通迭代器
    def tqdm(it, total=None):  # type: ignore
        return it

if TYPE_CHECKING:
    from openai import OpenAI  # pragma: no cover

# --- 配置部分 ---
# 使用例子：
#   python3 ceval.py --input xx.jsonl --model qwen
#   python3 ceval.py --input xx.jsonl --model gemini
#   python3 ceval.py --input xx.jsonl --model-id google/gemini-2.5-pro
# 其中 jsonl 字段包括：id question a/b/c/d 或 A/B/C/D subject answer

API_KEY = "sk-or-v1-REPLACE_ME"  # 替换为你的 OpenRouter API Key（不使用环境变量就直接改这里）
BASE_URL = "https://openrouter.ai/api/v1"

# 这里给出“常用预设名 -> OpenRouter 模型ID”的映射。
# 注意：不同平台/时间点模型ID可能会变；如果不确定，直接用 --model-id 传入你自己的。
MODEL_PRESETS = {
    "qwen": "qwen/qwen-2.5-72b-instruct",
    # 常见写法（如有差异请用 --model-id 覆盖）
    "gemini": "google/gemini-2.5-pro",
    "gpt5": "openai/gpt-5",
    "glm": "z-ai/glm-4.6",
    "deepseek": "deepseek/deepseek-chat",
}

def build_client(base_url: str, api_key: str, request_timeout_s: float) -> Any:
    """
    延迟导入 openai：保证在没装依赖时 `--help` 也能正常输出。
    """
    try:
        from openai import OpenAI  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "未安装 openai 依赖，无法真正发起模型调用。请先安装：pip install openai\n"
            f"原始错误：{e}"
        ) from e
    # 给 SDK 设置默认超时，避免 provider/网络挂起导致整场评测“永远卡住”
    return OpenAI(base_url=base_url, api_key=api_key, timeout=request_timeout_s)


def _coalesce_option(item: dict, upper_key: str) -> Optional[str]:
    """
    兼容选项字段既可能是 A/B/C/D，也可能是 a/b/c/d（不少数据集是小写）。
    """
    if upper_key in item and item[upper_key] is not None:
        return item[upper_key]
    lower_key = upper_key.lower()
    if lower_key in item and item[lower_key] is not None:
        return item[lower_key]
    return None


def _has_cjk(text: str) -> bool:
    # 粗略判断是否包含中日韩统一表意文字（足够用于 prompt 语言自动选择）
    for ch in text:
        code = ord(ch)
        if 0x4E00 <= code <= 0x9FFF:
            return True
    return False


def build_prompt(question_item: dict, prompt_lang: str) -> str:
    """
    构造选择题 prompt。
    prompt_lang:
      - 'zh': 中文提示
      - 'en': 英文提示
      - 'auto': 根据题干/选项是否包含中文自动选择
    """
    # 构造选项文本
    options_text = ""
    for opt in ["A", "B", "C", "D"]:
        val = _coalesce_option(question_item, opt)
        if val is not None:
            options_text += f"{opt}. {val}\n"

    q = str(question_item.get("question", ""))

    if prompt_lang == "auto":
        sample = q + "\n" + options_text
        prompt_lang = "zh" if _has_cjk(sample) else "en"

    if prompt_lang == "en":
        return (
            "Read the question and choose the correct option. "
            "Reply with ONLY the option letter (A, B, C, or D).\n\n"
            f"Question: {q}\n"
            "Options:\n"
            f"{options_text}"
            "Answer:"
        )

    # default zh
    return (
        "请阅读以下问题并选择正确答案。只需回答选项字母（如 A, B, C 或 D）。\n\n"
        f"问题：{q}\n"
        "选项：\n"
        f"{options_text}"
        "答案："
    )


def get_model_answer(
    client: Any,
    model_id: str,
    prompt: str,
    temperature: float,
    max_tokens: int,
    retry: int,
    retry_sleep: float,
):
    """
    构造 Prompt 并调用 OpenRouter 获取模型回答
    """
    last_err = None
    cur_max_tokens = max_tokens
    for attempt in range(retry + 1):
        try:
            response = client.chat.completions.create(
                model=model_id,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,  # 降低随机性以保证客观题准确性
                max_tokens=cur_max_tokens,
            )
            choice0 = response.choices[0]
            # OpenRouter / OpenAI 兼容：content 可能为 None 或空串（例如 content_filter / refusal / provider 异常）
            content = getattr(choice0.message, "content", "")  # type: ignore[attr-defined]
            if content is None:
                content = ""
            content = str(content)

            finish_reason = getattr(choice0, "finish_reason", None)
            refusal = getattr(choice0.message, "refusal", None) if hasattr(choice0, "message") else None
            stripped = content.strip()

            # 空响应处理：
            # - 如果是 content_filter / refusal，通常重试无意义（同一 prompt 会继续被拦截）
            # - 如果是 provider 偶发空 content，则重试通常能恢复
            if stripped == "":
                fr = str(finish_reason or "").lower()
                if refusal or fr in {"content_filter", "safety"}:
                    return "", finish_reason, refusal
                if attempt < retry:
                    time.sleep(retry_sleep)
                    continue
            return stripped, finish_reason, refusal
        except Exception as e:
            last_err = e
            # 一些 provider（例如 Azure）对 max_output_tokens 有最小值要求（常见 >=16）。
            # OpenRouter 会把 max_tokens 透传/映射给对应字段，过小会直接 400。
            # 这里检测报错信息并自动抬高后重试，避免整场评测全 0 分。
            msg = str(e)
            m = re.search(r"Expected a value\s*>=\s*(\d+)", msg)
            if m:
                min_required = int(m.group(1))
                if cur_max_tokens < min_required:
                    cur_max_tokens = min_required
            if attempt < retry:
                time.sleep(retry_sleep)
                continue
            print(f"API 调用失败: {e}")
            return None, None, None


_FULLWIDTH_TRANS = str.maketrans(
    {
        "Ａ": "A",
        "Ｂ": "B",
        "Ｃ": "C",
        "Ｄ": "D",
        "ａ": "a",
        "ｂ": "b",
        "ｃ": "c",
        "ｄ": "d",
    }
)


def extract_choice_letter(model_output: Optional[str]) -> Optional[str]:
    """
    从模型输出中抽取选项字母。
    经验上不同模型可能：
    - 输出全角字母（ＡＢＣＤ）
    - 回显选项列表（包含 A/B/C/D 多次），真正答案在末尾
    - 输出 "答案：C" / "Answer: C" 等
    为避免“总取到第一个 A”造成系统性 0 分，这里优先匹配答案模式，其次取最后一个独立字母。
    """
    if not model_output:
        return None
    s = model_output.translate(_FULLWIDTH_TRANS).strip()

    # 1) 优先匹配明确的“答案”标记
    m = re.search(r"(?i)(?:答案|answer)\s*[:：]?\s*([ABCD])\b", s)
    if m:
        return m.group(1).upper()

    # 2) 纯字母/带少量标点的短回答
    m = re.match(r"(?i)^\s*([ABCD])\s*[\.\)]?\s*$", s)
    if m:
        return m.group(1).upper()

    # 3) 取“最后一个”独立出现的字母（避免回显选项时总拿到 A）
    letters = re.findall(r"(?i)\b([ABCD])\b", s)
    if letters:
        return letters[-1].upper()

    # 4) 兜底：倒序扫描字符（兼容没有单词边界的输出）
    for ch in reversed(s):
        up = ch.upper()
        if up in {"A", "B", "C", "D"}:
            return up
    return None


def normalize_true_answer(true_answer: Any) -> Optional[str]:
    """
    规范化数据集中的标准答案字段：
    - None -> None
    - 'a'/'A'/'答案：A' -> 'A'
    - 全角ＡＢＣＤ -> 'A' 等
    """
    if true_answer is None:
        return None
    s = str(true_answer).strip()
    if not s:
        return None
    # 复用抽取逻辑：把各种格式归一为 A/B/C/D
    return extract_choice_letter(s)


def iter_jsonl(path: str):
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except Exception as e:
                raise ValueError(f"JSONL 解析失败：{path}:{line_no}: {e}") from e


def parse_args():
    p = argparse.ArgumentParser(description="评测 JSONL 选择题（OpenRouter / OpenAI SDK 兼容调用）")
    p.add_argument("--input", required=True, help="输入 JSONL 文件路径")
    p.add_argument("--model", choices=sorted(MODEL_PRESETS.keys()), default="qwen", help="模型预设名")
    p.add_argument("--model-id", default=None, help="直接指定模型ID（优先级高于 --model）")
    p.add_argument("--base-url", default=BASE_URL, help="API Base URL（默认 OpenRouter）")
    p.add_argument("--api-key", default=API_KEY, help="API Key（默认使用代码里写死的 API_KEY）")
    p.add_argument("--temperature", type=float, default=0.1)
    # 一些 provider 对最小输出 token 有要求（例如 >=16），默认给更稳妥的值
    p.add_argument("--max-tokens", type=int, default=32)
    p.add_argument("--retry", type=int, default=2, help="失败重试次数")
    p.add_argument("--retry-sleep", type=float, default=1.5, help="重试间隔秒数")
    p.add_argument(
        "--request-timeout-s",
        type=float,
        default=120.0,
        help="单次请求超时秒数（默认120s）。用于避免 provider/网络挂起导致评测卡住。",
    )
    p.add_argument(
        "--concurrency",
        type=int,
        default=1,
        help="并发请求数（默认1=串行）。提高可显著加速，但可能触发限流/排队，建议从 4~10 逐步调。",
    )
    p.add_argument(
        "--prompt-lang",
        choices=["auto", "zh", "en"],
        default="auto",
        help="Prompt 语言：auto=按题干/选项自动判断，zh=中文，en=英文",
    )
    p.add_argument(
        "--empty-policy",
        choices=["ignore", "count_wrong"],
        default="ignore",
        help="空响应处理：ignore=不计入分母（默认，跑5次取均值时也等价于忽略空结果）；count_wrong=按错误计入分母",
    )
    p.add_argument("--pred-out", default=None, help="可选：逐题预测输出 JSONL（便于排查 0 分原因）")
    return p.parse_args()


def evaluate(args):
    results = defaultdict(lambda: {"correct": 0, "total": 0})
    empties = defaultdict(int)  # 每个 subject 的空响应计数
    
    model_id = args.model_id or MODEL_PRESETS[args.model]

    # 先扫一遍计数，方便 tqdm 显示总数（不占太多资源）
    total = 0
    for _ in iter_jsonl(args.input):
        total += 1

    print(f"开始评测：input={args.input} model_id={model_id} 共 {total} 条题目...")

    if args.concurrency < 1:
        raise ValueError("--concurrency 必须为正整数")

    pred_f = open(args.pred_out, "w", encoding="utf-8") if args.pred_out else None
    try:
        # 读入全部题目，便于并发执行并在 pred_out 中保持稳定顺序
        items = list(iter_jsonl(args.input))

        def _eval_one(idx: int, item: dict):
            subject = item.get("subject", "unknown")
            true_answer = normalize_true_answer(item.get("answer"))
            prompt = build_prompt(question_item=item, prompt_lang=args.prompt_lang)
            # 每个 worker 单独建 client，避免线程安全/连接池问题
            client = build_client(args.base_url, args.api_key, args.request_timeout_s)
            model_output, finish_reason, refusal = get_model_answer(
                client=client,
                model_id=model_id,
                prompt=prompt,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                retry=args.retry,
                retry_sleep=args.retry_sleep,
            )
            predicted_answer = extract_choice_letter(model_output)
            is_empty_output = (model_output is not None) and (str(model_output).strip() == "")

            if is_empty_output:
                if args.empty_policy == "ignore":
                    is_scored = False
                    is_correct = None
                else:
                    is_scored = True
                    is_correct = False
            else:
                is_scored = True
                is_correct = predicted_answer == true_answer

            rec = {
                "meta": {
                    "input_file": args.input,
                    "model_preset": args.model,
                    "model_id": model_id,
                    "base_url": args.base_url,
                    "temperature": args.temperature,
                    "max_tokens": args.max_tokens,
                    "prompt_lang": args.prompt_lang,
                    "empty_policy": args.empty_policy,
                    "concurrency": args.concurrency,
                },
                "input": {
                    "id": item.get("id"),
                    "subject": subject,
                    "question": item.get("question"),
                    "A": item.get("A") if "A" in item else item.get("a"),
                    "B": item.get("B") if "B" in item else item.get("b"),
                    "C": item.get("C") if "C" in item else item.get("c"),
                    "D": item.get("D") if "D" in item else item.get("d"),
                    "answer": item.get("answer"),
                },
                "prompt": prompt,
                "id": item.get("id"),
                "subject": subject,
                "true_answer": true_answer,
                "predicted_answer": predicted_answer,
                "is_correct": is_correct,
                "model_output": model_output,
                "finish_reason": finish_reason,
                "refusal": refusal,
                "is_empty_output": is_empty_output,
                "is_scored": is_scored,
            }
            return idx, subject, is_scored, is_correct, is_empty_output, rec

        out_records: list[Optional[dict]] = [None] * len(items)
        if args.concurrency == 1:
            for idx, item in tqdm(list(enumerate(items)), total=len(items)):
                i, subject, is_scored, is_correct, is_empty_output, rec = _eval_one(idx, item)
                out_records[i] = rec
                if is_empty_output:
                    empties[subject] += 1
                if is_scored:
                    results[subject]["total"] += 1
                    if is_correct is True:
                        results[subject]["correct"] += 1
        else:
            with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
                futs = [ex.submit(_eval_one, idx, item) for idx, item in enumerate(items)]
                for fut in tqdm(as_completed(futs), total=len(futs)):
                    i, subject, is_scored, is_correct, is_empty_output, rec = fut.result()
                    out_records[i] = rec
                    if is_empty_output:
                        empties[subject] += 1
                    if is_scored:
                        results[subject]["total"] += 1
                        if is_correct is True:
                            results[subject]["correct"] += 1

        if pred_f:
            for rec in out_records:
                # rec 不应为 None；为稳妥起见做一下保护
                if rec is None:
                    continue
                pred_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    finally:
        if pred_f:
            pred_f.close()

    # --- 输出统计报告 ---
    print("\n" + "="*40)
    print(f"{'Subject (主题)':<20} | {'Accuracy (准确率)':<10} | {'Total (总数)':<5}")
    print("-" * 40)
    
    grand_total = 0
    grand_correct = 0
    
    for subj, stats in results.items():
        acc = stats["correct"] / stats["total"] if stats["total"] > 0 else 0
        print(f"{subj:<20} | {acc:>10.2%} | {stats['total']:<5}")
        grand_total += stats["total"]
        grand_correct += stats["correct"]

    # 如果 empty_policy=ignore 且整轮全部为空响应，会导致 grand_total==0。
    # 这种情况不应该输出 0.00%（会污染“跑5次取平均”），这里输出 N/A，使上层 runner 解析不到 overall_acc 从而自动忽略。
    overall_acc = (grand_correct / grand_total) if grand_total > 0 else None
    overall_empty = sum(empties.values())
    print("-" * 40)
    if overall_acc is None:
        print(f"{'Overall (总计)':<20} | {'N/A':>10} | {grand_total:<5}")
    else:
        print(f"{'Overall (总计)':<20} | {overall_acc:>10.2%} | {grand_total:<5}")
    print("="*40)
    attempted = total  # 输入题目总数（包含空响应/被忽略的样例）
    if attempted > 0:
        print(f"Empty outputs（空响应）: {overall_empty}/{attempted} = {overall_empty/attempted:.2%}  (empty_policy={args.empty_policy})")

if __name__ == "__main__":
    args = parse_args()
    try:
        evaluate(args)
    except KeyboardInterrupt:
        print("\n用户中断。")
        sys.exit(130)
