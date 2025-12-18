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
from typing import Any, Dict, List, Optional

from openai import AsyncOpenAI


BASE_URL = os.getenv("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")
API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY") or ""


def load_jsonl(path: str) -> List[Dict[str, Any]]:
    data: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            data.append(json.loads(line))
    return data


def extract_score(text: str) -> Optional[int]:
    if not text:
        return None
    # 优先从 JSON 抽
    m = re.search(r"\{[\s\S]*\}(?![\s\S]*\{)", text)
    if m:
        try:
            obj = json.loads(m.group(0))
            s = int(obj.get("score"))
            if 1 <= s <= 5:
                return s
        except Exception:
            pass
    # 兜底 regex
    m2 = re.search(r"[\"']score[\"']\s*:\s*([1-5])", text)
    if m2:
        return int(m2.group(1))
    return None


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


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="llmasjudgeexample/custom_subjective_data.jsonl")
    ap.add_argument("--output", default=f"llmasjudgeexample/outputs/alignbench_eval_{int(time.time())}.jsonl")
    ap.add_argument("--candidate-model", default="qwen/qwen-2.5-72b-instruct")
    ap.add_argument("--judge-model", default="openai/gpt-4o-2024-11-20")
    ap.add_argument("--max-concurrency", type=int, default=3)
    ap.add_argument("--max-answer-tokens", type=int, default=1024)
    ap.add_argument("--max-judge-tokens", type=int, default=256)
    ap.add_argument("--max-samples", type=int, default=0)
    args = ap.parse_args()

    if not API_KEY:
        raise SystemExit("缺少 OPENAI_API_KEY（或 OPENROUTER_API_KEY）。请用环境变量设置。")

    data = load_jsonl(args.input)
    if args.max_samples and args.max_samples > 0:
        data = data[: args.max_samples]

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    client = AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY)
    sem = asyncio.Semaphore(args.max_concurrency)

    async def eval_one(i: int, item: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.time()
        async with sem:
            ans = await client.chat.completions.create(
                model=args.candidate_model,
                messages=[
                    {"role": "system", "content": "你是一个认真、专业的助手，请直接回答用户问题。"},
                    {"role": "user", "content": item.get("question", "")},
                ],
                temperature=0.2,
                max_tokens=args.max_answer_tokens,
            )
        answer = (ans.choices[0].message.content or "").strip()

        judge_prompt = build_judge_prompt(item, answer)
        async with sem:
            j = await client.chat.completions.create(
                model=args.judge_model,
                messages=[{"role": "user", "content": judge_prompt}],
                temperature=0.0,
                max_tokens=args.max_judge_tokens,
            )
        judge_raw = (j.choices[0].message.content or "").strip()
        score = extract_score(judge_raw)
        return {
            "idx": i,
            "capability": item.get("capability", "unknown"),
            "candidate_model": args.candidate_model,
            "judge_model": args.judge_model,
            "question": item.get("question", ""),
            "answer": answer,
            "judge_raw": judge_raw,
            "score": score,
            "latency_sec": round(time.time() - t0, 3),
        }

    tasks = [eval_one(i, it) for i, it in enumerate(data)]
    results = []
    with open(args.output, "w", encoding="utf-8") as f:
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
    summary_path = args.output + ".summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("DONE")
    print("results:", args.output)
    print("summary:", summary_path)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())


