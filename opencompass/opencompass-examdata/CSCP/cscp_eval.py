import asyncio
import json
import os
import re
import time
from tqdm.asyncio import tqdm
from openai import AsyncOpenAI
from transformers import AutoModelForCausalLM, AutoTokenizer
from tenacity import retry, stop_after_attempt, wait_exponential

# ================= 配置区域 =================
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")  # 建议用环境变量，避免把 key 写进代码/仓库
INPUT_FILE = "cscp_data.jsonl"                # 你的 C-Eval 格式数据文件
OUTPUT_FILE = "eval_results_ceval.jsonl"    # 结果输出
MAX_CONCURRENT_REQUESTS = 3                 # 并发数

# ================= 模型配置区域 =================
# 注意：MAX_CONCURRENT_REQUESTS 建议设为 3-5，否则 OpenRouter 容易 429
MODELS_TO_TEST = [
    # 1. 本地对照组 (端侧小模型)
    {
        "name": "local-qwen3-0.6b", 
        "type": "local", 
        "path": "Qwen/Qwen3-0.6B-Instruct" 
    }, 
    
    # 2. OpenAI 旗舰 (基准线)
    {
        "name": "openai/gpt-4o-2024-11-20",  # 使用稳定版 ID，确保跑通
        "type": "api", 
        "provider": "openrouter"
    },

    # 2.1 OpenAI GPT-5 (OpenRouter)
    # 如果你在 OpenRouter 侧看到的 ID 不同（比如带版本后缀），把这里的 name 改成控制台对应的 model id 即可
    {
        "name": "openai/gpt-5",
        "type": "api",
        "provider": "openrouter"
    },

    # 2.2 Google Gemini (OpenRouter)
    {
        "name": "google/gemini-2.5-pro",
        "type": "api",
        "provider": "openrouter"
    },

    # 3. Anthropic (逻辑推理最强)
    {
        "name": "anthropic/claude-3.5-sonnet", 
        "type": "api", 
        "provider": "openrouter"
    },

    # 4. DeepSeek (国产最强/中文理解最佳 - 强烈推荐)
    {
        "name": "deepseek/deepseek-chat", 
        "type": "api", 
        "provider": "openrouter"
    },

    # 5. Llama 3.1 (开源模型代表)
    {
        "name": "meta-llama/llama-3.1-70b-instruct", 
        "type": "api", 
        "provider": "openrouter"
    }
]
# ===========================================
class ModelEvaluator:
    def __init__(self):
        if not OPENROUTER_API_KEY:
            raise RuntimeError(
                "未检测到 OPENROUTER_API_KEY 环境变量。请先执行：\n"
                "  export OPENROUTER_API_KEY='sk-or-v1-...'\n"
                "再运行评测脚本。"
            )
        self.aclient = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY,
        )
        self.semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
        self.local_model = None
        self.local_tokenizer = None

    def load_local_model(self, model_path):
        if self.local_model is None:
            print(f"🚀 [Local] 正在加载模型: {model_path} ...")
            self.local_tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
            self.local_model = AutoModelForCausalLM.from_pretrained(
                model_path, device_map="auto", trust_remote_code=True, torch_dtype="auto"
            )

    def format_ceval_prompt(self, item):
        """
        ⚡️ 核心修复：适配 C-Eval / 司南 格式
        读取扁平的 A, B, C, D 字段并拼装
        """
        question = item.get("question", "")
        
        # 提取选项
        options_text = ""
        for choice in ["A", "B", "C", "D"]:
            if choice in item:
                options_text += f"{choice}. {item[choice]}\n"
        
        # 构造 Prompt：Few-shot 风格或直接 Instruction
        prompt = (
            f"Question:\n{question}\n\n"
            f"Options:\n{options_text}\n"
            "Answer the question by selecting the correct option letter (A, B, C, or D).\n"
            "Format your answer strictly as: 'Answer: X'\n"
            "Answer:"
        )
        return prompt

    def extract_answer(self, response_text):
        """清洗答案，提取 A-D"""
        if not response_text: return "ERR"
        
        # 1. 优先匹配 "Answer: A" 这种标准格式
        match = re.search(r"Answer:\s*([A-D])", response_text, re.IGNORECASE)
        if match:
            return match.group(1).upper()
            
        # 2. 如果没有，匹配行首或行尾的单独字母
        # 很多模型会直接输出 "B" 或者 "B. $12.17"
        clean_text = response_text.strip()
        if len(clean_text) == 1 and clean_text.upper() in "ABCD":
            return clean_text.upper()
            
        # 3. 兜底：找最后一个出现的选项字母
        matches = re.findall(r"([A-D])", clean_text)
        if matches:
            return matches[-1]
            
        return "UNKNOWN"

    @retry(wait=wait_exponential(multiplier=1, min=2, max=30), stop=stop_after_attempt(3))
    async def call_api_model(self, model_name, prompt):
        async with self.semaphore:
            response = await self.aclient.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0, # 单选题必须 0 温
                max_tokens=10 
            )
            return response.choices[0].message.content

    def call_local_model(self, prompt):
        messages = [{"role": "user", "content": prompt}]
        text = self.local_tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.local_tokenizer([text], return_tensors="pt").to(self.local_model.device)
        outputs = self.local_model.generate(
            inputs.input_ids, 
            max_new_tokens=10, # 单选题不需要长生成
            temperature=0.01 
        )
        response = self.local_tokenizer.batch_decode(outputs[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0]
        return response

    async def evaluate_single_item(self, item, model_config):
        prompt = self.format_ceval_prompt(item)
        # 司南/C-Eval 的标准答案在 'answer' 字段，通常是 "B"
        ground_truth = item.get("answer", "").strip().upper()
        
        result = {
            "id": item.get("id"),
            "model": model_config["name"],
            "ground_truth": ground_truth,
            "prediction": "",
            "is_correct": False
        }

        try:
            if model_config["type"] == "api":
                raw_response = await self.call_api_model(model_config["name"], prompt)
            else:
                self.load_local_model(model_config["path"])
                loop = asyncio.get_running_loop()
                raw_response = await loop.run_in_executor(None, self.call_local_model, prompt)
            
            prediction = self.extract_answer(raw_response)
            result["prediction"] = prediction
            result["is_correct"] = (prediction == ground_truth)
            # 为了调试，可以把 raw_response 也存下来，但为了文件小先注释掉
            # result["raw"] = raw_response 
            
        except Exception as e:
            result["error"] = str(e)
        
        return result

def calculate_metrics(output_file):
    print("\n" + "="*50)
    print("📊 C-Eval 格式评测结果")
    print("="*50)
    
    stats = {}
    with open(output_file, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip(): continue
            data = json.loads(line)
            model = data["model"]
            if model not in stats: stats[model] = {"total": 0, "correct": 0}
            
            stats[model]["total"] += 1
            if data["is_correct"]:
                stats[model]["correct"] += 1
    
    for model, s in stats.items():
        acc = (s["correct"] / s["total"] * 100) if s["total"] > 0 else 0
        print(f"🎯 模型: {model:<25} | 准确率: {acc:6.2f}%  ({s['correct']}/{s['total']})")
    print("="*50)

async def main():
    # 1. 鲁棒读取
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 找不到 {INPUT_FILE}"); return
    
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    try:
        if content.startswith("["): dataset = json.loads(content)
        else: dataset = [json.loads(line) for line in content.split('\n') if line.strip()]
    except Exception as e:
        print(f"❌ 数据格式错误: {e}"); return

    # 2. 检查字段完整性
    first_item = dataset[0]
    if "A" not in first_item or "answer" not in first_item:
        print("⚠️ 严重警告：数据中找不到 'A' 或 'answer' 字段。请确认是 C-Eval 格式！")
        # 此时不要 return，继续跑可能会报错，但让用户看到结果

    evaluator = ModelEvaluator()
    if os.path.exists(OUTPUT_FILE): os.remove(OUTPUT_FILE)

    for model_config in MODELS_TO_TEST:
        print(f"\n🧠 Testing: {model_config['name']}")
        tasks = [evaluator.evaluate_single_item(item, model_config) for item in dataset]
        
        with open(OUTPUT_FILE, 'a', encoding='utf-8') as f_out:
            for future in tqdm(asyncio.as_completed(tasks), total=len(tasks)):
                res = await future
                f_out.write(json.dumps(res, ensure_ascii=False) + "\n")
                f_out.flush()

    calculate_metrics(OUTPUT_FILE)

if __name__ == "__main__":
    asyncio.run(main())