from mmengine.config import read_base

# 1. 导入基础配置和数据集配置
with read_base():
    # 借用 ceval 的评测逻辑和 post-processor (答案提取器)
    from .datasets.ceval.ceval_gen import ceval_datasets  
    
    # 导入模型定义的基础模板 (确保你已经安装了 Qwen/HuggingFace 后端)
    from .models.default import models

# 2. ⚡️ 定义数据集 (关键修改点)
# 我们基于 ceval_datasets 的结构，并修改路径和名称。
my_cscp_dataset = [
    # C-Eval 格式的数据在 OpenCompass 中被归类为 ICLDataset 或 CEvalDataset
    dict(
        abbr='my_cscp_data',
        type='OpenICLDataset',  # 简单起见，使用 OpenICLDataset 兼容大多数格式
        path='./data/my_cscp/', # 📌 指向你数据存放的路径
        name='dataset',         # 📌 你的文件主名（如果叫 dataset.jsonl，这里就是 dataset）
        reader_cfg=dict(
            input_columns=['question', 'A', 'B', 'C', 'D'],
            output_column='answer',
            # C-Eval 格式使用 'reader_cfg' 来指定读取哪些列
        ),
        infer_cfg=dict(
            ice_template=dict(
                type='C-Eval-Gen', # 🎯 使用 C-Eval 官方 Zero-shot/Few-shot 模板
            ),
            # post_process 定义了如何从模型输出中提取答案 (A/B/C/D)，我们使用 ceval 的标准后处理
            prompt_template=dict(type='PromptTemplate'),
            retriever=dict(type='FixKRetriever'),
            # 通常不需要修改这些默认的 infer_cfg
        ),
        eval_cfg=dict(
            evaluator=dict(type='AccuracyEvaluator'),
            pred_postprocessor=dict(type='ceval_postprocess'), # 🎯 官方清洗逻辑
        )
    )
]

OPENROUTER_API_KEY = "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"  # 替换你的key

# 3. ⚡️ 定义模型 (包含本地和 API 模型)
from mmengine.config import read_base

# 1. 导入基础配置和数据集配置
with read_base():
    # 借用 ceval 的评测逻辑和 post-processor (答案提取器)
    from .datasets.ceval.ceval_gen import ceval_datasets  
    
    # 导入模型定义的基础模板 (确保你已经安装了 Qwen/HuggingFace 后端)
    from .models.default import models

# 2. ⚡️ 定义数据集 (关键修改点)
# 我们基于 ceval_datasets 的结构，并修改路径和名称。
my_cscp_dataset = [
    # C-Eval 格式的数据在 OpenCompass 中被归类为 ICLDataset 或 CEvalDataset
    dict(
        abbr='my_cscp_data',
        type='OpenICLDataset',  # 简单起见，使用 OpenICLDataset 兼容大多数格式
        path='./data/my_cscp/', # 📌 指向你数据存放的路径
        name='dataset',         # 📌 你的文件主名（如果叫 dataset.jsonl，这里就是 dataset）
        reader_cfg=dict(
            input_columns=['question', 'A', 'B', 'C', 'D'],
            output_column='answer',
            # C-Eval 格式使用 'reader_cfg' 来指定读取哪些列
        ),
        infer_cfg=dict(
            ice_template=dict(
                type='C-Eval-Gen', # 🎯 使用 C-Eval 官方 Zero-shot/Few-shot 模板
            ),
            # post_process 定义了如何从模型输出中提取答案 (A/B/C/D)，我们使用 ceval 的标准后处理
            prompt_template=dict(type='PromptTemplate'),
            retriever=dict(type='FixKRetriever'),
            # 通常不需要修改这些默认的 infer_cfg
        ),
        eval_cfg=dict(
            evaluator=dict(type='AccuracyEvaluator'),
            pred_postprocessor=dict(type='ceval_postprocess'), # 🎯 官方清洗逻辑
        )
    )
]

# 3. ⚡️ 定义模型 (包含本地和 API 模型)
models = [
    # --- 本地模型：Qwen3-0.6B ---
    dict(
        type='HuggingFaceCausalLM',  # HF 模型类型
        abbr='qwen3-0.6b',
        path='Qwen/Qwen3-0.6B-Instruct', # 📌 你的模型路径/HF ID
        tokenizer_path='Qwen/Qwen3-0.6B-Instruct',
        max_seq_len=2048,
        batch_size=8,
        run_cfg=dict(num_gpus=1, num_procs=1), # 分布式运行配置
    ),
    
    # --- API 模型：OpenRouter / GPT-4o ---
    dict(
        type='OpenAIChat',  # OpenCompass 将 OpenRouter 视为特殊的 OpenAI 接口
        abbr='gpt-4o_or',
        key=OPENROUTER_API_KEY,
        model='openai/gpt-4o', # OpenRouter 的模型 ID
        base_url='https://openrouter.ai/api/v1', # 📌 必须配置 Base URL
        # ⚠️ 注意：为了 OpenRouter 生效，你可能还需要设置环境变量 OPENAI_BASE_URL
    ),
    
    # --- API 模型：DeepSeek Chat (强烈推荐的国产模型) ---
    dict(
        type='OpenAIChat',
        abbr='deepseek_chat_or',
        key=OPENROUTER_API_KEY,
        model='deepseek/deepseek-chat', 
        base_url='https://openrouter.ai/api/v1',
    ),
]

# 4. ⚡️ 定义评测任务 (将模型与数据集关联)
datasets = my_cscp_dataset