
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
                            dict(role='HUMAN', prompt='Please evaluate the answer based on the following reference and criteria:\nReference: {reference}\nCriteria: {judge_prompt}\n\nStudent Answer: {prediction}\n\nScore 1-5 and explain why.')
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
