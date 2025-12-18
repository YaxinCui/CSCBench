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


def extract_score_and_reason(text: str) -> Tuple[Optional[int], Optional[str]]:
    if not text:
        return None, None
    # 优先从 JSON 抽
    m = re.search(r"\{[\s\S]*\}(?![\s\S]*\{)", text)
    if m:
        try:
            obj = json.loads(m.group(0))
            s = int(obj.get("score"))
            if 1 <= s <= 5:
                reason = obj.get("reason")
                return s, reason if isinstance(reason, str) else None
        except Exception:
            pass
    # 兜底 regex
    m2 = re.search(r"[\"']score[\"']\s*:\s*([1-5])", text)
    if m2:
        return int(m2.group(1)), None
    return None, None


def build_judge_prompt(item: Dict[str, Any], answer: str) -> str:
    return (
        "你是一个严格、公正的评分员。\n"
        "你将收到：题目、参考答案/评分要点、评分标准(rubric)以及“模型回答”。\n"
        "请根据 rubric 对“模型回答”打分，并给出简要理由。\n\n"
        "### 题目\n"
        f"{item.get('question','')}\n\n"
        "### 参考答案/评分要点（reference）\n"
        f"{item.get('reference','')}\n\n"
        "### 评分标准（rubric，JSON）\n"
        "```json\n"
        f"{item.get('judge_prompt','')}\n"
        "```\n\n"
        "### 模型回答（Response）\n"
        f"{answer}\n\n"
        "### 输出要求\n"
        "- 只输出一个 JSON（不要输出多余文本、不要用 Markdown 代码块）\n"
        "- score 必须是 1~5 的整数\n\n"
        "输出格式：\n"
        "{\"score\": 4, \"reason\": \"...\"}\n"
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
        default="openai/gpt-5.2-chat,google/gemini-2.5-pro,z-ai/glm-4.6,deepseek/deepseek-chat,openai/gpt-4o-2024-11-20",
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
    ap.add_argument("--max-answer-tokens", type=int, default=1024)
    ap.add_argument("--max-judge-tokens", type=int, default=256)
    ap.add_argument("--max-samples", type=int, default=0)
    ap.add_argument(
        "--keep-judge-prompt",
        action="store_true",
        help="把构造后的 judge prompt 写进输出，便于调试（会增大结果文件）。",
    )
    args = ap.parse_args()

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
                s, r = extract_score_and_reason(raw)
                return {
                    "model": jm,
                    "ok": s is not None,
                    "score": s,
                    "reason": r,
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

        ok_scores = [a["score"] for a in judge_attempts if a.get("ok") and isinstance(a.get("score"), int)]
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
            "question": item.get("question", ""),
            "answer": answer,
            "judge_raw": used_judge_raw,
            "judge_reason": used_reason,
            "judge_attempts": judge_attempts,
            "score": score,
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
    scored = [r["score"] for r in results if isinstance(r.get("score"), int)]
    by_cap: Dict[str, List[int]] = {}
    for r in results:
        s = r.get("score")
        if isinstance(s, int):
            by_cap.setdefault(r.get("capability", "unknown"), []).append(s)
    summary = {
        "n_total": len(results),
        "n_scored": len(scored),
        "avg_score_1to5": (sum(scored) / len(scored) if scored else None),
        "avg_by_capability": {k: sum(v) / len(v) for k, v in by_cap.items()},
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


