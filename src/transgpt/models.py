"""OpenAI 文本模型规格，供查询和展示。

价格为 Standard 档的美元 / 百万 token。已停用条目保留历史报价。
价格不含长上下文加价、缓存写入及其他处理档。未列出的缓存价格用 None 表示。
这份目录只用于查阅，调用时可以直接传入目录之外的模型 ID。

模型卡 https://developers.openai.com/api/docs/models
官方报价 https://developers.openai.com/api/docs/pricing
停用日程 https://developers.openai.com/api/docs/deprecations
"""

from types import MappingProxyType
from typing import NamedTuple, Optional


MODEL_DATA_AS_OF = "2026-12-06"

CHATGPT_35_TURBO = "gpt-3.5-turbo"
CHATGPT_4 = "gpt-4"
CHATGPT_4_TRUBO = "gpt-4-turbo"
CHATGPT_4o = "gpt-4o"
CHATGPT_4o_20240806 = "gpt-4o-2024-08-06"
CHATGPT_4o_LATEST = "chatgpt-4o-latest"
CHATGPT_4o_MINI = "gpt-4o-mini"
CHATGPT_41 = "gpt-4.1"
CHATGPT_5_NANO = "gpt-5-nano"
CHATGPT_5_MINI = "gpt-5-mini"
CHATGPT_5 = "gpt-5"
CHATGPT_5_LATEST = "gpt-5-chat-latest"
CHATGPT_52 = "gpt-5.2"
CHATGPT_55 = "gpt-5.5"
CHATGPT_56_LUNA = "gpt-5.6-luna"
CHATGPT_56_TERRA = "gpt-5.6-terra"
CHATGPT_56_SOL = "gpt-5.6-sol"
CHATGPT_61_SOL = "gpt-6.1-sol"
CHATGPT_6_LUNA = "gpt-6-luna"


class ModelInfo(NamedTuple):
    context_window: int
    max_output_tokens: int
    input_usd_per_million_tokens: float
    output_usd_per_million_tokens: float
    description: str
    cached_input_usd_per_million_tokens: Optional[float] = None
    shutdown_date: Optional[str] = None


# 每行前四项依次为上下文 token、最大输出 token、输入单价、输出单价。
# GPT-4o 的 2024-08-06 快照是 gpt-4o 官方模型卡当前列出的默认快照。
# GPT-5.5、5.6 系列、6.1 Sol 和 6 Luna 在输入超过 272K token 时适用长上下文费率。
OPENAI_MODELS = MappingProxyType({
    CHATGPT_35_TURBO: ModelInfo(
        16_385, 4_096, 0.50, 1.50, "早期低成本对话模型。",
        shutdown_date="2026-10-23",
    ),
    CHATGPT_4: ModelInfo(
        8_192, 8_192, 30.00, 60.00, "早期 GPT-4 文本模型。",
        shutdown_date="2026-10-23",
    ),
    CHATGPT_4_TRUBO: ModelInfo(
        128_000, 4_096, 10.00, 30.00, "GPT-4 的长上下文版本，输出上限为 4,096 token。",
        shutdown_date="2026-10-23",
    ),
    CHATGPT_4o: ModelInfo(
        128_000, 16_384, 2.50, 10.00, "支持文本和图像输入的通用模型。",
        cached_input_usd_per_million_tokens=1.25, shutdown_date="2027-01-14",
    ),
    CHATGPT_4o_20240806: ModelInfo(
        128_000, 16_384, 2.50, 10.00, "GPT-4o 的固定快照，支持 Structured Outputs。",
        cached_input_usd_per_million_tokens=1.25, shutdown_date="2027-01-14",
    ),
    CHATGPT_4o_LATEST: ModelInfo(
        128_000, 16_384, 5.00, 15.00, "曾指向 ChatGPT 使用的 GPT-4o 快照。",
        shutdown_date="2026-02-17",
    ),
    CHATGPT_4o_MINI: ModelInfo(
        128_000, 16_384, 0.15, 0.60, "4o 系列的低成本小模型，支持 Structured Outputs。",
        cached_input_usd_per_million_tokens=0.075, shutdown_date="2027-01-14",
    ),
    CHATGPT_41: ModelInfo(
        1_047_576, 32_768, 2.00, 8.00, "无需推理步骤的长上下文模型，擅长遵循指令。",
        cached_input_usd_per_million_tokens=0.50, shutdown_date="2027-01-14",
    ),
    CHATGPT_5_NANO: ModelInfo(
        400_000, 128_000, 0.05, 0.40, "初代 GPT-5 的低成本档，面向摘要和分类。",
        cached_input_usd_per_million_tokens=0.005, shutdown_date="2026-12-11",
    ),
    CHATGPT_5_MINI: ModelInfo(
        400_000, 128_000, 0.25, 2.00, "初代 GPT-5 的轻量档，适合清晰任务和高吞吐调用。",
        cached_input_usd_per_million_tokens=0.025, shutdown_date="2026-12-11",
    ),
    CHATGPT_5: ModelInfo(
        400_000, 128_000, 1.25, 10.00, "初代 GPT-5 的通用推理模型，推理强度可调。",
        cached_input_usd_per_million_tokens=0.125, shutdown_date="2026-12-11",
    ),
    CHATGPT_5_LATEST: ModelInfo(
        128_000, 16_384, 1.25, 10.00, "曾指向 ChatGPT 使用的 GPT-5 快照。",
        cached_input_usd_per_million_tokens=0.125, shutdown_date="2026-07-23",
    ),
    CHATGPT_52: ModelInfo(
        400_000, 128_000, 1.75, 14.00, "面向复杂专业任务的旧旗舰，默认关闭推理。",
        cached_input_usd_per_million_tokens=0.175,
    ),
    CHATGPT_55: ModelInfo(
        1_050_000, 128_000, 5.00, 30.00, "面向复杂专业任务和编程，支持百万 token 上下文。",
        cached_input_usd_per_million_tokens=0.50,
    ),
    CHATGPT_56_LUNA: ModelInfo(
        1_050_000, 128_000, 0.20, 1.20, "5.6 系列的低成本档，适合大批量处理。",
        cached_input_usd_per_million_tokens=0.02,
    ),
    CHATGPT_56_TERRA: ModelInfo(
        1_050_000, 128_000, 2.00, 12.00, "5.6 系列的中档，在能力和成本之间取平衡。",
        cached_input_usd_per_million_tokens=0.20,
    ),
    CHATGPT_56_SOL: ModelInfo(
        1_050_000, 128_000, 5.00, 30.00, "5.6 系列旗舰，面向复杂专业任务。",
        cached_input_usd_per_million_tokens=0.50,
    ),
    CHATGPT_61_SOL: ModelInfo(
        1_050_000, 128_000, 2.00, 10.00, "6.1 系列 Sol 档，面向复杂编程和专业任务。",
        cached_input_usd_per_million_tokens=0.10,
    ),
    CHATGPT_6_LUNA: ModelInfo(
        1_050_000, 128_000, 0.10, 0.50, "6 系列高吞吐低成本模型，可关闭推理。",
        cached_input_usd_per_million_tokens=0.01,
    ),
})

__all__ = ["MODEL_DATA_AS_OF", "ModelInfo", "OPENAI_MODELS"] + [
    name for name in globals() if name.startswith("CHATGPT_")
]
