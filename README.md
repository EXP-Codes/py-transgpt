# py-transgpt

> python 长文本/多平台翻译器（目前支持 baidu、tencent、chatgpt）

------

## 简介

封装了 baidu、tencent、chatgpt 翻译平台的接口的差异性，只需要简单几步配置即可使用。

同时支持长文本翻译：原生的平台接口有字数限制，但是 [transgpt](https://github.com/EXP-Codes/py-transgpt) 会自动切割长文本为多段再调用接口翻译、翻译结果自动拼接为长文本。


## 运行环境

![](https://img.shields.io/badge/Python-3.8%2B-brightgreen.svg)


## 安装说明

执行脚本：

```
python -m pip install --upgrade pip
python -m pip install py-transgpt
```

## 使用说明

### 百度翻译

> 使用前需要先到 [百度翻译开放平台](https://fanyi-api.baidu.com/manage/developer) 生成 API Key

```python
# 使用方法 1
from transgpt.translate import trans, BAIDU
result = trans(
    ${CONTENT}, 
    from_lang='jp', 
    to_lang='zh', 
    platform=BAIDU, 
    api_id=${BD_APP_ID}, 
    api_key=${BD_APP_KEY}
)

# 使用方法 2
from transgpt.trans_baidu import BaiduTranslation
client = BaiduTranslation(api_id=${BD_APP_ID}, api_key=${BD_APP_KEY})
result = client.translate(${CONTENT}, from_lang='jp', to_lang='zh')
```

更多使用方法详见单元测试：

- [使用方法 1](https://github.com/EXP-Codes/py-transgpt/blob/ae843092be17c53cfd40686129fa9e2976418042/test/test.py#L70)
- [使用方法 2](https://github.com/EXP-Codes/py-transgpt/blob/ae843092be17c53cfd40686129fa9e2976418042/test/test.py#L84)

![](./imgs/baidu.jpg)


### 腾讯翻译

> 使用前需要先到 [腾讯云机器翻译](https://console.cloud.tencent.com/cam/capi) 生成 API Key

```python
# 使用方法 1
from transgpt.translate import trans, TENCENT
result = trans(
    ${CONTENT}, 
    from_lang='ja', 
    to_lang='zh', 
    platform=TENCENT, 
    api_id=${TX_SECRET_ID}, 
    api_key=${TX_SECRET_KEY}
)

# 使用方法 2
from transgpt.trans_tencent import TencentTranslation
client = TencentTranslation(api_id=${BD_APP_ID}, api_key=${BD_APP_KEY})
result = client.translate(${CONTENT}, from_lang='ja', to_lang='zh')
```

更多使用方法详见单元测试：

- [使用方法 1](https://github.com/EXP-Codes/py-transgpt/blob/ae843092be17c53cfd40686129fa9e2976418042/test/test.py#L109)
- [使用方法 2](https://github.com/EXP-Codes/py-transgpt/blob/ae843092be17c53cfd40686129fa9e2976418042/test/test.py#L127)

![](./imgs/tencent.jpg)


### ChatGPT AI 翻译

> 使用前需要先到 [OpenAI](https://platform.openai.com/account/api-keys) 生成 API Key

直接传入 API 提供的模型 ID。参数 `openai_model` 优先，其次读取环境变量
`PY_TRANSGPT_MODEL`，最后使用默认值 `gpt-6-luna`。模型需支持 Chat Completions。
使用兼容服务时，可设置 OpenAI SDK 的 `OPENAI_BASE_URL`。
已有模型的定位、上下文、最大输出、价格与停用日期可查阅
[`transgpt.models`](src/transgpt/models.py) 中的 `OPENAI_MODELS`。

```python
import os

from transgpt.translate import CHATGPT, trans

result = trans(
    "エミリアは振り向いた。",
    platform=CHATGPT,
    api_id="",
    api_key=os.environ["OPENAI_API_KEY"],
    from_lang="日文",
    to_lang="中文",
    args={"openai_model": "gpt-6-luna"},
)
```

#### JSON 结构化输出

传入 `json_schema` 即可启用 OpenAI Structured Outputs 的严格模式。结果仍是
字符串，使用 `json.loads()` 读取字段。以下示例使用专用接口。

```python
import json
import os

from transgpt.trans_chatgpt import ChatgptTranslation

schema = {
    "type": "object",
    "properties": {"translation": {"type": "string"}},
    "required": ["translation"],
    "additionalProperties": False,
}

client = ChatgptTranslation(
    os.environ["OPENAI_API_KEY"],
    openai_model="gpt-6-luna",
    json_schema=schema,
)
result = client.translate("エミリアは振り向いた。", from_lang="日文", to_lang="中文")
translated_text = json.loads(result)["translation"]
```

通用接口可传 `args={"json_schema": schema}`。也可以传原生 `response_format`。
对于仅支持 JSON Mode 的服务，用 `response_format={"type": "json_object"}`，
并在 `role` 中指定需要的字段。JSON Mode 约束 JSON 语法，严格模式同时校验字段和类型。

JSON 模式每次调用发送完整输入，返回一个对象，`cut_len` 仅用于普通文本翻译。
长文需要时可由调用方按场景拆开，请求后再合并所需字段。指定 `savepath` 时，
校验通过才替换目标文件。模型拒绝、截断、空响应或 JSON 校验失败会抛出
`TranslationResponseError`，API 请求错误按 SDK 异常传播。

需要控制生成长度时，可以在 `args` 传入 `max_completion_tokens`。支持推理强度
设置的模型还可接收 `reasoning_effort`，例如 GPT-6 Luna 的 `"none"`。

[OpenAI Structured Outputs 文档](https://developers.openai.com/api/docs/guides/structured-outputs)


![](./imgs/chatgpt.jpg)

