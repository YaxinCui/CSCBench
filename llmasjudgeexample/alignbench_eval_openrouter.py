#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AlignBench 风格主观评测（OpenRouter/OpenAI 兼容接口）

输入：jsonl，每行至少包含：
- question: str
- capability: str
- reference: str
- judge_prompt: str（rubric，通常是一个 JSON 字符串）

评测流程：
1) candidate_model 生成回答
2) judge_model 根据 reference + judge_prompt 打 1~5 分（输出 JSON）
3) 产出逐条结果 jsonl + 汇总 summary json

安全说明：
- **不会**把 key 写进代码
- key 从环境变量读取：OPENAI_API_KEY（或 OPENROUTER_API_KEY）
- base_url 从环境变量读取：OPENAI_BASE_URL（默认 https://openrouter.ai/api/v1）
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from openai import AsyncOpenAI


BASE_URL = os.getenv("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")
API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY") or ""

# OpenRouter 推荐：带上站点与应用名（可选，但有助于统计/风控）
OPENROUTER_SITE_URL = os.getenv("OPENROUTER_SITE_URL", "")
OPENROUTER_APP_NAME = os.getenv("OPENROUTER_APP_NAME", "CSCBench-AlignBench-Eval")


def _resolve_path(p: str) -> str:
    """让脚本无论从仓库根目录还是 llmasjudgeexample/ 子目录运行都能找到数据文件。"""
    if os.path.exists(p):
        return p
    # 尝试相对脚本目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    p2 = os.path.join(script_dir, os.path.basename(p))
    if os.path.exists(p2):
        return p2
    # 尝试相对仓库根目录（当前文件在 llmasjudgeexample/ 下）
    repo_root = os.path.dirname(script_dir)
    p3 = os.path.join(repo_root, p)
    if os.path.exists(p3):
        return p3
    return p  # 交给上层报错


def load_jsonl(path: str) -> List[Dict[str, Any]]:
    data: List[Dict[str, Any]] = []
    path = _resolve_path(path)
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            data.append(json.loads(line))
    return data


def _parse_json_maybe(x: Any) -> Any:
    """尽量把 judge_prompt 解析成 dict；失败则原样返回。"""
    if isinstance(x, dict):
        return x
    if not isinstance(x, str):
        return x
    s = x.strip()
    if not s:
        return x
    try:
        return json.loads(s)
    except Exception:
        return x


def _extract_last_json_obj(text: str) -> Optional[dict]:
    """从任意文本里提取最后一个 {...} JSON 对象。"""
    if not text:
        return None
    m = re.search(r"\{[\s\S]*\}(?![\s\S]*\{)", text)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def extract_score_and_reason(
    text: str,
    score_min: int = 0,
    score_max: int = 5,
) -> Tuple[Optional[float], Optional[int], Optional[str]]:
    """返回 (score, band, reason)。

    - score: 0~marks_available（可为 float，便于 mean 聚合）
    - band: rubric 分档（通常是 1/3/5）
    """
    if not text:
        return None, None, None

    obj = _extract_last_json_obj(text)
    if obj:
        reason = obj.get("reason")
        reason = reason if isinstance(reason, str) else None

        score = obj.get("score")
        band = obj.get("band")

        # score 优先（允许 int/float/str）
        try:
            if score is not None and score != "":
                score_f = float(score)
                if score_min <= score_f <= score_max:
                    band_i = None
                    try:
                        if band is not None and band != "":
                            band_i = int(band)
                    except Exception:
                        band_i = None
                    return score_f, band_i, reason
        except Exception:
            pass

        # 没有 score 就尝试 band
        try:
            if band is not None and band != "":
                band_i = int(band)
                return None, band_i, reason
        except Exception:
            pass

    # regex 兜底：score / band
    m2 = re.search(r"[\"']score[\"']\s*:\s*([0-9]+(\.[0-9]+)?)", text)
    if m2:
        try:
            score_f = float(m2.group(1))
            if score_min <= score_f <= score_max:
                return score_f, None, None
        except Exception:
            pass
    m3 = re.search(r"[\"']band[\"']\s*:\s*([0-9]+)", text)
    if m3:
        try:
            return None, int(m3.group(1)), None
        except Exception:
            pass

    return None, None, None


def build_judge_prompt(item: Dict[str, Any], answer: str) -> str:
    # judge_prompt 通常是一个 JSON 字符串，里面可能有：
    # - command_word
    # - marks_available（总分）
    # - rubric（分档描述）
    judge_spec = _parse_json_maybe(item.get("judge_prompt", ""))
    marks_available = 5
    rubric = None
    command_word = None
    if isinstance(judge_spec, dict):
        command_word = judge_spec.get("command_word")
        marks_available = int(judge_spec.get("marks_available", 5) or 5)
        rubric = judge_spec.get("rubric")

    def _truncate(s: str, max_chars: int, label: str) -> str:
        if max_chars <= 0:
            return s
        if len(s) <= max_chars:
            return s
        head = max(0, max_chars - 200)
        return (
            s[:head]
            + f"\n\n[...已截断 {label}，原始长度 {len(s)} chars，仅保留前 {head} chars...]\n"
        )

    # rubric 的 key（例如 1/3/5）用于 band，便于 judge 先选档位再给分
    rubric_text = ""
    if isinstance(rubric, dict) and rubric:
        # 保持 key 顺序（若 key 可转 int，则按 int 排序）
        def _k(x):
            try:
                return int(x)
            except Exception:
                return 10**9
        items = sorted(rubric.items(), key=lambda kv: _k(kv[0]))
        rubric_text = "\n".join([f"- {k}: {v}" for k, v in items])
    else:
        rubric_text = str(item.get("judge_prompt", ""))

    cw_line = f"命令词/题型：{command_word}\n" if command_word else ""

    # 为了适配不同模型的上下文长度，这里做一个“字符级”保护性截断（不依赖 tokenizer）。
    # 上限由 TRUNC_LIMITS 在 main() 中通过 CLI 覆盖。
    question = _truncate(str(item.get("question", "")), TRUNC_LIMITS["question_chars"], "题目")
    reference = _truncate(str(item.get("reference", "")), TRUNC_LIMITS["reference_chars"], "参考答案")
    rubric_text = _truncate(str(rubric_text), TRUNC_LIMITS["rubric_chars"], "rubric")
    answer = _truncate(str(answer), TRUNC_LIMITS["answer_in_judge_chars"], "模型回答")

    return (
        "你是一个严格、公正的评分员。\n"
        "你将收到：题目、参考答案/评分要点、评分标准(rubric)以及“模型回答”。\n"
        "请根据 rubric 对“模型回答”打分，并给出简要理由。\n\n"
        "### 题目\n"
        f"{question}\n\n"
        "### 参考答案/评分要点（reference）\n"
        f"{reference}\n\n"
        "### 评分标准（rubric）\n"
        f"{cw_line}"
        f"总分：{marks_available}\n"
        f"{rubric_text}\n\n"
        "### 模型回答（Response）\n"
        f"{answer}\n\n"
        "### 输出要求\n"
        "- 只输出一个 JSON（不要输出多余文本、不要用 Markdown 代码块）\n"
        f"- score 必须是 0~{marks_available} 的数字（允许小数，但建议整数）\n"
        "- band（可选）如果 rubric 有档位，请输出你选择的档位（例如 1/3/5）\n\n"
        "输出格式：\n"
        f"{{\"score\": 20, \"band\": 5, \"reason\": \"...\"}}\n"
    )


def _split_models(s: str) -> List[str]:
    """支持逗号分隔的多 judge 模型，用于 fallback。"""
    if not s:
        return []
    parts = [p.strip() for p in s.split(",")]
    return [p for p in parts if p]


def _is_region_block_error(e: Exception) -> bool:
    msg = str(e)
    return (
        "unsupported_country_region_territory" in msg
        or "Country, region, or territory not supported" in msg
    )


# ======== 大模型上下文/输出默认参数（可通过 CLI 覆盖）========
# 说明：
# - max_*_tokens 控制输出长度（API 的 max_tokens，属于“生成长度”，不是上下文窗口）
# - max_*_chars 控制输入 prompt 组成部分的字符上限（粗略限制上下文体量，避免超长导致 400）
#
# 你提到的大模型（Qwen3 / Gemini 2.5 Pro 等）上下文可到 100w、有效 10w。
# 这里把“输入截断上限”调到更接近 10w 级别，默认尽量不截断。
# 注意：不同 provider/路由可能仍有更小上限；如遇 400/413，请用环境变量或 CLI 下调。
DEFAULT_MAX_ANSWER_TOKENS = int(os.getenv("OC_MAX_ANSWER_TOKENS", "8192"))
DEFAULT_MAX_JUDGE_TOKENS = int(os.getenv("OC_MAX_JUDGE_TOKENS", "2048"))
DEFAULT_MAX_QUESTION_CHARS = int(os.getenv("OC_MAX_QUESTION_CHARS", "200000"))
DEFAULT_MAX_REFERENCE_CHARS = int(os.getenv("OC_MAX_REFERENCE_CHARS", "300000"))
DEFAULT_MAX_RUBRIC_CHARS = int(os.getenv("OC_MAX_RUBRIC_CHARS", "120000"))
DEFAULT_MAX_ANSWER_IN_JUDGE_CHARS = int(os.getenv("OC_MAX_ANSWER_IN_JUDGE_CHARS", "200000"))

# 运行时可变的截断配置（通过 CLI 覆盖；避免在函数内使用 global 声明）
TRUNC_LIMITS = {
    "question_chars": DEFAULT_MAX_QUESTION_CHARS,
    "reference_chars": DEFAULT_MAX_REFERENCE_CHARS,
    "rubric_chars": DEFAULT_MAX_RUBRIC_CHARS,
    "answer_in_judge_chars": DEFAULT_MAX_ANSWER_IN_JUDGE_CHARS,
}


async def main():
    ap = argparse.ArgumentParser()
    # 默认文件名只写 basename，避免从子目录运行时拼错路径
    ap.add_argument("--input", default="custom_subjective_data.jsonl")
    ap.add_argument("--output", default=f"outputs/alignbench_eval_{int(time.time())}.jsonl")
    ap.add_argument("--candidate-model", default="qwen/qwen-2.5-72b-instruct")
    # 支持逗号分隔多个 judge 模型（自动 fallback）
    # 默认把 OpenAI 放到后面，避免部分地区被 OpenAI provider 拦截导致整个评测中断
    ap.add_argument(
        "--judge-model",
        default="google/gemini-2.5-pro,z-ai/glm-4.6",
        help="逗号分隔的 judge 模型列表。默认顺序从更可能可用的 provider 到 OpenAI。",
    )
    ap.add_argument(
        "--judge-mode",
        choices=["fallback", "all"],
        default="fallback",
        help="fallback=按顺序尝试直到有一个 judge 成功；all=每个 judge 都评一次并保留所有输出。",
    )
    ap.add_argument(
        "--score-agg",
        choices=["first_ok", "mean"],
        default="first_ok",
        help="当 judge-mode=all 时如何得到最终 score：first_ok=取列表里第一个成功的分数；mean=对所有成功 judge 的分数取平均。",
    )
    ap.add_argument("--max-concurrency", type=int, default=3)
    # 生成与裁判输出的默认 token 上限：更贴近大模型评测场景，减少截断导致的“无分数”
    ap.add_argument("--max-answer-tokens", type=int, default=DEFAULT_MAX_ANSWER_TOKENS)
    ap.add_argument("--max-judge-tokens", type=int, default=DEFAULT_MAX_JUDGE_TOKENS)
    # 输入 prompt 的字符级保护上限（不依赖 tokenizer，可粗略控制上下文体量）
    ap.add_argument("--max-question-chars", type=int, default=DEFAULT_MAX_QUESTION_CHARS)
    ap.add_argument("--max-reference-chars", type=int, default=DEFAULT_MAX_REFERENCE_CHARS)
    ap.add_argument("--max-rubric-chars", type=int, default=DEFAULT_MAX_RUBRIC_CHARS)
    ap.add_argument("--max-answer-in-judge-chars", type=int, default=DEFAULT_MAX_ANSWER_IN_JUDGE_CHARS)
    ap.add_argument("--max-samples", type=int, default=0)
    ap.add_argument(
        "--keep-judge-prompt",
        action="store_true",
        help="把构造后的 judge prompt 写进输出，便于调试（会增大结果文件）。",
    )
    ap.add_argument(
        "--judge-repair",
        action="store_true",
        default=True,
        help="当 judge 输出无法解析/为空时，自动发起一次修复追问以拿到合法 JSON（默认开启）。",
    )
    ap.add_argument(
        "--no-judge-repair",
        action="store_false",
        dest="judge_repair",
        help="关闭 judge repair。",
    )
    args = ap.parse_args()
    # 将 CLI 覆盖写回截断配置，供 build_judge_prompt() 使用
    TRUNC_LIMITS["question_chars"] = args.max_question_chars
    TRUNC_LIMITS["reference_chars"] = args.max_reference_chars
    TRUNC_LIMITS["rubric_chars"] = args.max_rubric_chars
    TRUNC_LIMITS["answer_in_judge_chars"] = args.max_answer_in_judge_chars

    if not API_KEY:
        raise SystemExit(
            "缺少 OPENAI_API_KEY（或 OPENROUTER_API_KEY）。请先设置环境变量，例如：\n"
            "  export OPENAI_BASE_URL='https://openrouter.ai/api/v1'\n"
            "  export OPENAI_API_KEY='你的sk-or-v1-...'\n"
        )

    data = load_jsonl(args.input)
    if args.max_samples and args.max_samples > 0:
        data = data[: args.max_samples]

    os.makedirs(os.path.dirname(_resolve_path(args.output)) or ".", exist_ok=True)

    default_headers = {}
    if OPENROUTER_SITE_URL:
        default_headers["HTTP-Referer"] = OPENROUTER_SITE_URL
    if OPENROUTER_APP_NAME:
        default_headers["X-Title"] = OPENROUTER_APP_NAME

    client = AsyncOpenAI(
        base_url=BASE_URL,
        api_key=API_KEY,
        default_headers=default_headers or None,
    )
    sem = asyncio.Semaphore(args.max_concurrency)
    judge_models = _split_models(args.judge_model)
    if not judge_models:
        raise SystemExit("judge 模型列表为空，请用 --judge-model 指定（支持逗号分隔）")

    async def _with_retry(coro_fn, retries: int = 3, base_sleep: float = 1.0):
        last_err = None
        for i in range(retries):
            try:
                return await coro_fn()
            except Exception as e:
                last_err = e
                await asyncio.sleep(min(20.0, base_sleep * (2**i)))
        raise last_err  # type: ignore[misc]

    async def eval_one(i: int, item: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.time()
        async with sem:
            ans = await _with_retry(
                lambda: client.chat.completions.create(
                    model=args.candidate_model,
                    messages=[
                        {"role": "system", "content": "你是一个认真、专业的助手，请直接回答用户问题。"},
                        {"role": "user", "content": item.get("question", "")},
                    ],
                    temperature=0.2,
                    max_tokens=args.max_answer_tokens,
                )
            )
        answer = (ans.choices[0].message.content or "").strip()

        judge_prompt = build_judge_prompt(item, answer)
        judge_attempts: List[Dict[str, Any]] = []
        judge_spec = _parse_json_maybe(item.get("judge_prompt", ""))
        marks_available = 5
        rubric_keys: List[int] = []
        if isinstance(judge_spec, dict):
            try:
                marks_available = int(judge_spec.get("marks_available", 5) or 5)
            except Exception:
                marks_available = 5
            rubric = judge_spec.get("rubric")
            if isinstance(rubric, dict):
                for k in rubric.keys():
                    try:
                        rubric_keys.append(int(k))
                    except Exception:
                        pass
        band_max = max(rubric_keys) if rubric_keys else 5

        async def _judge_with_model(jm: str) -> Dict[str, Any]:
            jt0 = time.time()
            try:
                async with sem:
                    j = await _with_retry(
                        lambda: client.chat.completions.create(
                            model=jm,
                            messages=[{"role": "user", "content": judge_prompt}],
                            temperature=0.0,
                            max_tokens=args.max_judge_tokens,
                        )
                    )
                raw = (j.choices[0].message.content or "").strip()
                s, band, reason = extract_score_and_reason(
                    raw,
                    score_min=0,
                    score_max=marks_available,
                )

                # 如果只给了 band，则线性映射到总分（保证通用性）
                if s is None and band is not None and band_max > 0:
                    s = round((band / band_max) * marks_available, 4)

                # repair：输出为空/被截断/解析失败时，追问一次只输出 JSON
                if args.judge_repair and (raw.strip() == "" or (s is None and band is None)):
                    repair_prompt = (
                        "你刚才的输出无法被解析成 JSON 评分结果。\n"
                        "请严格只输出一个 JSON（不要 Markdown 代码块、不要多余文字）：\n"
                        f"{{\"score\": 0~{marks_available} 的数字, \"band\": 可选(若 rubric 有档位则输出档位), \"reason\": \"...\"}}\n\n"
                        "请基于以下 rubric 与回答重新给分：\n\n"
                        f"{judge_prompt}\n\n"
                        "你刚才的原始输出如下（供你参考）：\n"
                        f"{raw[:800]}\n"
                    )
                    async with sem:
                        j2 = await _with_retry(
                            lambda: client.chat.completions.create(
                                model=jm,
                                messages=[{"role": "user", "content": repair_prompt}],
                                temperature=0.0,
                                max_tokens=args.max_judge_tokens,
                            )
                        )
                    raw2 = (j2.choices[0].message.content or "").strip()
                    s2, band2, reason2 = extract_score_and_reason(
                        raw2,
                        score_min=0,
                        score_max=marks_available,
                    )
                    if s2 is None and band2 is not None and band_max > 0:
                        s2 = round((band2 / band_max) * marks_available, 4)
                    if s2 is not None or band2 is not None:
                        raw = raw2
                        s, band, reason = s2, band2, reason2

                return {
                    "model": jm,
                    "ok": s is not None,
                    "score": s,
                    "band": band,
                    "reason": reason,
                    "judge_raw": raw,
                    "latency_sec": round(time.time() - jt0, 3),
                }
            except Exception as e:
                return {
                    "model": jm,
                    "ok": False,
                    "error": str(e),
                    "is_region_blocked": _is_region_block_error(e),
                    "latency_sec": round(time.time() - jt0, 3),
                }

        # judge-mode=all：每个 judge 都评一次（即使失败也记录）
        if args.judge_mode == "all":
            for jm in judge_models:
                judge_attempts.append(await _judge_with_model(jm))
        else:
            # fallback：按顺序尝试直到成功，但仍记录每次尝试
            last_err: Optional[Exception] = None
            for jm in judge_models:
                attempt = await _judge_with_model(jm)
                judge_attempts.append(attempt)
                if attempt.get("ok"):
                    break
                if attempt.get("error"):
                    last_err = Exception(attempt["error"])
            # 如果全失败，抛出最后错误，保持原有“直接报错”的行为
            if not any(a.get("ok") for a in judge_attempts):
                raise last_err or RuntimeError("all judge models failed")

        ok_scores = [a["score"] for a in judge_attempts if a.get("ok") and isinstance(a.get("score"), (int, float))]
        used_judge_model = next((a["model"] for a in judge_attempts if a.get("ok")), None)
        used_judge_raw = next((a.get("judge_raw") for a in judge_attempts if a.get("ok")), "")
        used_reason = next((a.get("reason") for a in judge_attempts if a.get("ok")), None)

        if args.judge_mode == "all" and args.score_agg == "mean":
            score = (sum(ok_scores) / len(ok_scores)) if ok_scores else None
        else:
            score = ok_scores[0] if ok_scores else None

        return {
            "idx": i,
            "capability": item.get("capability", "unknown"),
            "candidate_model": args.candidate_model,
            "judge_model": used_judge_model,
            "marks_available": marks_available,
            "question": item.get("question", ""),
            "answer": answer,
            "judge_raw": used_judge_raw,
            "judge_reason": used_reason,
            "judge_attempts": judge_attempts,
            "score": score,
            "score_norm": (score / marks_available) if isinstance(score, (int, float)) and marks_available else None,
            "latency_sec": round(time.time() - t0, 3),
            **({"judge_prompt_built": judge_prompt} if args.keep_judge_prompt else {}),
        }

    tasks = [eval_one(i, it) for i, it in enumerate(data)]
    results = []
    output_path = _resolve_path(args.output)
    with open(output_path, "w", encoding="utf-8") as f:
        for fut in asyncio.as_completed(tasks):
            r = await fut
            results.append(r)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()

    # 汇总
    scored = [r["score"] for r in results if isinstance(r.get("score"), (int, float))]
    scored_norm = [r["score_norm"] for r in results if isinstance(r.get("score_norm"), (int, float))]
    by_cap: Dict[str, List[int]] = {}
    by_cap_norm: Dict[str, List[float]] = {}
    for r in results:
        s = r.get("score")
        if isinstance(s, (int, float)):
            by_cap.setdefault(r.get("capability", "unknown"), []).append(float(s))
        sn = r.get("score_norm")
        if isinstance(sn, (int, float)):
            by_cap_norm.setdefault(r.get("capability", "unknown"), []).append(float(sn))
    summary = {
        "n_total": len(results),
        "n_scored": len(scored),
        "avg_score": (sum(scored) / len(scored) if scored else None),
        "avg_score_norm": (sum(scored_norm) / len(scored_norm) if scored_norm else None),
        "avg_by_capability": {k: sum(v) / len(v) for k, v in by_cap.items()},
        "avg_by_capability_norm": {k: sum(v) / len(v) for k, v in by_cap_norm.items()},
    }
    summary_path = output_path + ".summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("DONE")
    print("results:", output_path)
    print("summary:", summary_path)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())


