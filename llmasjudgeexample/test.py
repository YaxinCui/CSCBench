import os
import json

# ==========================================
# 1. 编写数据转换脚本 (convert_data.py)
# ==========================================
convert_script = """
import json
import sys

def convert_to_opencompass(input_file, output_file):
    new_data = []
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip(): continue
            item = json.loads(line)
            
            # 提取Context和Question组合成完整的Prompt
            context = item.get('input', '')
            
            # 构建OpenCompass的主观评测格式
            # 这里的字段名需要配合OpenCompass的SubjectiveDataset配置
            new_item = {
                "question": context,  # 你的原始input已经包含了Context+Question
                "capability": "Supply Chain Management",
                "reference": item.get('reference', ''),
                "judge_prompt": json.dumps(item.get('criteria', {}), ensure_ascii=False) # 将评分标准作为judge的参考
            }
            new_data.append(new_item)

    # OpenCompass通常接受json列表或jsonl
    with open(output_file, 'w', encoding='utf-8') as f:
        for entry in new_data:
            f.write(json.dumps(entry, ensure_ascii=False) + '\\n')
    
    print(f"Data converted successfully! Saved to {output_file}")
    print(f"Total samples: {len(new_data)}")

if __name__ == "__main__":
    # 假设你的原始文件名为 'dataset.jsonl'
    input_path = 'dataset.jsonl' 
    output_path = 'custom_subjective_data.jsonl'
    
    if len(sys.argv) > 1:
        input_path = sys.argv[1]
    
    convert_to_opencompass(input_path, output_path)
"""

# ==========================================
# 2. 编写OpenCompass配置文件 (eval_qwen3_config.py)
# ==========================================
# 注意：假设当前环境是2025年，Qwen3路径为 Qwen/Qwen3-7B-Instruct
config_content = """
from mmengine.config import read_base
from opencompass.models import HuggingFaceCausalLM
from opencompass.partitioners import NaivePartitioner
from opencompass.runners import LocalRunner
from opencompass.tasks import OpenICLInferTask, OpenICLEvalTask
from opencompass.datasets import SubjectiveDataset

# ------------- 1. 模型配置 (Student: Qwen3-7B) -------------
models = [
    dict(
        type=HuggingFaceCausalLM,
        abbr='qwen3-7b-instruct',
        path='Qwen/Qwen3-7B-Instruct',  # 这里的路径需根据实际HuggingFace路径修改
        tokenizer_path='Qwen/Qwen3-7B-Instruct',
        model_kwargs=dict(
            device_map='auto',
            trust_remote_code=True,
            torch_dtype='torch.bfloat16'
        ),
        tokenizer_kwargs=dict(
            padding_side='left',
            truncation_side='left',
            trust_remote_code=True,
        ),
        max_out_len=2048,
        max_seq_len=8192,
        batch_size=4,
        run_cfg=dict(num_gpus=1, num_procs=1),
    )
]

# ------------- 2. 数据集配置 (Custom Subjective) -------------
datasets = [
    dict(
        type=SubjectiveDataset,
        abbr='L6M3_SupplyChain',
        path='./custom_subjective_data.jsonl', # 指向转换后的数据
        name='custom_dataset',
        reader_cfg=dict(
            input_columns=['question'],
            output_column='judge_response',
        ),
        infer_cfg=dict(
            prompt_template=dict(
                type='PromptTemplate',
                template=dict(
                    round=[
                        dict(role='HUMAN', prompt='{question}'),
                    ],
                ),
            ),
        ),
        eval_cfg=dict(
            evaluator=dict(
                type='LlmJudgeEvaluator', # 使用LLM作为裁判
                # 使用 Qwen3-Max 或 GPT-4 作为裁判
                judge_model=dict(
                    type=HuggingFaceCausalLM,
                    abbr='judge-qwen3-72b',
                    path='Qwen/Qwen3-72B-Instruct', # 裁判模型
                    model_kwargs=dict(device_map='auto', trust_remote_code=True),
                    tokenizer_kwargs=dict(padding_side='left', truncation_side='left'),
                    max_out_len=1024,
                ),
                prompt_template=dict(
                    type='PromptTemplate',
                    template=dict(
                        round=[
                            dict(role='HUMAN', prompt='Please evaluate the answer based on the following reference and criteria:\\nReference: {reference}\\nCriteria: {judge_prompt}\\n\\nStudent Answer: {prediction}\\n\\nScore 1-5 and explain why.')
                        ]
                    )
                )
            ),
        ),
    )
]

# ------------- 3. 运行配置 -------------
work_dir = './outputs/qwen3_eval'
infer = dict(
    partitioner=dict(type=NaivePartitioner),
    runner=dict(
        type=LocalRunner,
        max_num_workers=2,
        task=dict(type=OpenICLInferTask),
    ),
)
eval = dict(
    partitioner=dict(type=NaivePartitioner),
    runner=dict(
        type=LocalRunner,
        max_num_workers=2,
        task=dict(type=OpenICLEvalTask),
    ),
)
"""

# 将文件写入磁盘
with open('convert_data.py', 'w', encoding='utf-8') as f:
    f.write(convert_script)

with open('eval_qwen3_config.py', 'w', encoding='utf-8') as f:
    f.write(config_content)

print("生成成功！请按以下步骤操作：")
print("1. 确保你的原始数据名为 'dataset.jsonl' (或修改脚本中的路径)")
print("2. 运行: python convert_data.py")
print("3. 安装OpenCompass: pip install opencompass")
print("4. 启动评测: opencompass eval_qwen3_config.py")