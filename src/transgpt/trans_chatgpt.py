#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import httpx
from jsonschema.validators import validator_for
from openai import OpenAI

from ._trans_base import BaseTranslation
from .models import *  # 保留旧的模型常量导入路径。

HTTP_PROXY = "HTTP_PROXY"
HTTPS_PROXY = "HTTPS_PROXY"

ARG_ROLE = "role"
ARG_OPENAI_MODEL = "openai_model"
ARG_PROXY_IP = "proxy_ip"
ARG_PROXY_PORT = "proxy_port"
ARG_RSP_FORMAT = "response_format"
ARG_JSON_SCHEMA = "json_schema"
ARG_MAX_COMPLETION_TOKENS = "max_completion_tokens"
ARG_REASONING_EFFORT = "reasoning_effort"


class TranslationResponseError(RuntimeError):
    """模型未返回可使用的完整译文。"""


def _reject_json_constant(value):
    raise ValueError("Invalid JSON constant: " + value)


class ChatgptTranslation(BaseTranslation):
    def __init__(
        self, openai_key, openai_model=None, proxy_ip="127.0.0.1", proxy_port=0,
        cut_len=500, response_format=None, *, json_schema=None,
    ):
        super().__init__("", openai_key, cut_len)
        self.model = openai_model or os.getenv("PY_TRANSGPT_MODEL") or CHATGPT_6_LUNA

        if json_schema is not None:
            if response_format is not None:
                raise ValueError("请只传入 json_schema 或 response_format 其中之一。")
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": "translation_result",
                    "strict": True,
                    "schema": json_schema,
                },
            }
        self.response_format = response_format

        proxy = f"http://{proxy_ip}:{proxy_port}" if proxy_port > 0 else None
        http_client = httpx.Client(proxy=proxy) if proxy else None
        self.ai_cli = OpenAI(api_key=openai_key, http_client=http_client)

    def translate(self, content, from_lang="", to_lang="", savepath="", oncesave=False, args={}):
        format_type = (self.response_format or {}).get("type")
        if format_type not in ("json_object", "json_schema"):
            return super().translate(content, from_lang, to_lang, savepath, oncesave, args)

        # 一个输入对应一个 JSON 对象，保留完整原文。
        validator = None
        if format_type == "json_schema":
            schema_format = self.response_format["json_schema"]
            if schema_format.get("strict") is True:
                schema = schema_format["schema"]
                validator_class = validator_for(schema)
                validator_class.check_schema(schema)
                validator = validator_class(schema)

        result = self._translate(content, from_lang, to_lang, args)
        try:
            parsed = json.loads(result, parse_constant=_reject_json_constant)
        except ValueError as error:
            raise TranslationResponseError("模型返回了无效 JSON。") from error
        if not isinstance(parsed, dict):
            raise TranslationResponseError("模型返回的 JSON 必须是对象。")
        if validator is not None and not validator.is_valid(parsed):
            raise TranslationResponseError("模型返回的 JSON 不符合请求的 schema。")
        if savepath:
            self._save_json(result, savepath)
        return result

    def _translate(self, segment, from_lang="英文", to_lang="中文", args={}):
        role = args.get(ARG_ROLE) or (
            f"您作为一个资深的专业翻译官，把下面文本中的{from_lang}内容翻译为{to_lang}，并润色"
        )
        format_type = (self.response_format or {}).get("type")
        if format_type in ("json_object", "json_schema"):
            role += "\n请将译文放入一个 JSON 对象，只返回该 JSON 对象。"
        elif not args.get(ARG_ROLE):
            role += "（请勿回复翻译文本以外的内容）"
        request = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": role},
                {"role": "user", "content": segment},
            ],
        }
        if self.response_format is not None:
            request["response_format"] = self.response_format

        # 兼容尚未在方法签名中声明这些字段的 OpenAI SDK。
        generation_options = {
            option: args[option]
            for option in (ARG_MAX_COMPLETION_TOKENS, ARG_REASONING_EFFORT)
            if args.get(option) is not None
        }
        if generation_options:
            request["extra_body"] = generation_options

        response = self.ai_cli.chat.completions.create(**request)
        if not response.choices:
            raise TranslationResponseError("模型返回了空响应。")
        choice = response.choices[0]
        if choice.message.refusal:
            raise TranslationResponseError("模型拒绝生成译文。")
        if choice.finish_reason != "stop":
            raise TranslationResponseError(f"模型未完成翻译（finish_reason={choice.finish_reason}）。")
        result = choice.message.content
        if not result or not result.strip():
            raise TranslationResponseError("模型返回了空译文。")
        return result

    @staticmethod
    def _save_json(content, savepath):
        target = Path(savepath)
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=str(target.parent), delete=False,
        )
        try:
            with temp:
                temp.write(content)
            os.replace(temp.name, target)
        finally:
            Path(temp.name).unlink(missing_ok=True)
